"""Build 3 neural classifier. Run from repository root: python src/neural.py --help."""
import argparse
import copy
import csv
import json
import random
import re
import subprocess
import sys
from pathlib import Path
from collections import Counter
import torch
from torch import nn
from torch.utils.data import DataLoader
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from client import accept

QUEUES = accept.QUEUES
OOS = accept.OOS

def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    if not rows or not {'id', 'text'} <= rows[0].keys():
        raise ValueError(f'{path}: expected nonempty CSV with id,text')
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError(f'Duplicate IDs in {path}')
    return rows

def write_csv(path, rows):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)

def save_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2), encoding='utf-8')

def tokenize(text, bigrams=False):
    words = re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text.lower(), flags=re.UNICODE)
    return words + ([a+'::'+b for a,b in zip(words, words[1:])] if bigrams else [])

def build_vocabulary(rows, config):
    counts = Counter(t for row in rows for t in tokenize(row['text'], config['bigrams']))
    vocab = {'<PAD>': 0, '<UNK>': 1}
    for token in sorted(counts):
        if counts[token] >= config['min_frequency']:
            vocab[token] = len(vocab)
    return vocab

def encode(text, vocab, config):
    return [vocab.get(t, 1) for t in tokenize(text, config['bigrams'])] or [1]

class NeuralClassifier(nn.Module):
    def __init__(self, vocab_size, classes, config):
        super().__init__()
        dim = config['embedding_dim']; architecture = config['architecture']
        if architecture not in {'embeddingbag', 'mlp', 'lstm'}:
            raise ValueError(f'Unsupported architecture: {architecture!r}. Use embeddingbag, mlp or lstm.')
        self.architecture = architecture
        self.embedding = (nn.EmbeddingBag(vocab_size, dim, mode='mean', padding_idx=0)
                          if architecture != 'lstm' else nn.Embedding(vocab_size, dim, padding_idx=0))
        self.dropout = nn.Dropout(config['dropout'])
        if architecture == 'lstm':
            self.lstm = nn.LSTM(dim, dim, batch_first=True)
        self.head = (nn.Sequential(nn.Linear(dim, dim), nn.ReLU(), nn.Dropout(config['dropout']), nn.Linear(dim, classes))
                     if architecture == 'mlp' else nn.Linear(dim, classes))

    def forward(self, tokens, lengths):
        if self.architecture == 'lstm':
            embedded = self.embedding(tokens)
            packed = nn.utils.rnn.pack_padded_sequence(embedded, lengths.cpu(), batch_first=True, enforce_sorted=False)
            _, (hidden, _) = self.lstm(packed)
            vector = hidden[-1]
        else:
            vector = self.embedding(tokens)
        return self.head(self.dropout(vector))

def make_loader(rows, vocab, labels, config, shuffle=False):
    index = {label:i for i,label in enumerate(labels)}
    def collate(batch):
        sequences = [torch.tensor(encode(r['text'], vocab, config)) for r in batch]
        lengths = torch.tensor([len(s) for s in sequences])
        tokens = nn.utils.rnn.pad_sequence(sequences, batch_first=True, padding_value=0)
        targets = torch.tensor([index.get(r.get('intent'), -1) for r in batch])
        return tokens, lengths, targets
    return DataLoader(rows, batch_size=config['batch_size'], shuffle=shuffle, collate_fn=collate,
                      generator=torch.Generator().manual_seed(config['seed']))

def run_epoch(model, loader, criterion, device, optimizer=None):
    model.train(optimizer is not None)
    total = count = 0
    with torch.set_grad_enabled(optimizer is not None):
        for tokens, lengths, targets in loader:
            tokens, targets = tokens.to(device), targets.to(device)
            if optimizer is not None: optimizer.zero_grad()
            logits = model(tokens, lengths)
            loss = criterion(logits, targets)
            if optimizer is not None:
                loss.backward(); optimizer.step()
            total += loss.item()*len(targets); count += len(targets)
    return total/count

@torch.no_grad()
def probabilities(model, rows, vocab, labels, mapping, config, device):
    model.eval()
    matrix = torch.zeros(len(labels), len(QUEUES))
    for i,label in enumerate(labels): matrix[i, QUEUES.index(mapping[label])] = 1
    batches = []
    for tokens, lengths, _ in make_loader(rows, vocab, labels, config):
        batches.append(model(tokens.to(device), lengths).softmax(dim=1).cpu() @ matrix)
    return torch.cat(batches)

def route(rows, probs, vocab, config, threshold, fraud_threshold, known_threshold):
    predictions = []
    for row, scores in zip(rows, probs):
        confidence, idx = scores.max(dim=0); queue = QUEUES[int(idx)]
        tokens = tokenize(row['text'], config['bigrams'])
        known = sum(t in vocab for t in tokens)/max(1,len(tokens))
        reason = 'auto'
        if not tokens or known == 0 or known < known_threshold: reason = 'unknown_vocabulary'
        elif float(confidence) < threshold: reason = 'low_confidence'
        elif queue != 'FRAUD' and float(scores[QUEUES.index('FRAUD')]) >= fraud_threshold: reason = 'fraud_guardrail'
        predictions.append({'id':row['id'], 'queue':queue if reason=='auto' else 'HUMAN',
                            'confidence':round(float(confidence), 6), 'reason':reason})
    return predictions

def select_threshold(rows, probs, vocab, config, output):
    gold = {r['id']:r['queue'] for r in rows}; trials = []
    for threshold in config['thresholds']:
        for fraud in config['fraud_thresholds']:
            for known in config['known_thresholds']:
                pred = route(rows, probs, vocab, config, threshold, fraud, known)
                m = accept.metrics(gold, {r['id']:r['queue'] for r in pred})
                verdict = accept.summary(m)
                failures = sum(v is False for v in verdict['terms'].values())
                # Safety margin: keep fraud and out-of-scope errors at most `margin` x the client limit,
                # so the chosen point is not sitting on the edge of the limit (see DECISIONS).
                margin = config.get('margin', 1.0)
                safe = (m['fraud_missed'] <= margin*m['fraud']*accept.MAX_FRAUD_MISSED_RATE + 1e-9
                        and m['oos_auto'] <= margin*m['oos']*accept.MAX_OOS_AUTO_RATE + 1e-9)
                trials.append(dict(threshold=threshold, fraud_threshold=fraud, known_threshold=known,
                                   failures=failures, safe=safe, cost=m['cost'], coverage=m['auto']/m['n'],
                                   misroute_rate=m['mis']/max(1,m['auto']), fraud_missed=m['fraud_missed'], oos_auto=m['oos_auto']))
    # If no feasible point exists, prioritize fraud and OOS safety before cost.
    best = min(trials, key=lambda r:(r['failures'] != 0, (not r['safe']) if not r['failures'] else 0,
                                    r['fraud_missed'] if r['failures'] else 0,
                                    r['oos_auto'] if r['failures'] else 0, r['failures'], r['cost'], -r['coverage']))
    write_csv(output/'neural_thresholds.csv', trials)
    plot_thresholds(output)
    return {k:best[k] for k in ('threshold','fraud_threshold','known_threshold')}

def plot_thresholds(output):
    with (output/'neural_thresholds.csv').open(encoding='utf-8', newline='') as file: rows = list(csv.DictReader(file))
    fig, ax = plt.subplots()
    points = ax.scatter([float(r['coverage'])*100 for r in rows], [float(r['misroute_rate'])*100 for r in rows],
                        c=[float(r['cost']) for r in rows], s=15)
    ax.axvline(70, linestyle='--'); ax.axhline(3, linestyle='--')
    ax.set(xlabel='Automation coverage (%)', ylabel='Misroutes among auto-routes (%)', title='Neural operating points (validation)')
    fig.colorbar(points, label='Cost per 1,000 messages (INR)'); fig.tight_layout()
    fig.savefig(output/'neural_tradeoff.png', dpi=150); plt.close(fig)

def with_ext(path, ext):
    path = Path(path)
    base = path.with_suffix('') if path.suffix in ('.csv', '.json') else path
    return Path(str(base) + ext)

def score(rows, predictions, gold_path, output_path):
    write_csv(with_ext(output_path, '.csv'), predictions)
    subprocess.run([sys.executable, str(ROOT/'client/accept.py'), 'score', '--gold', str(gold_path),
                    '--pred', str(with_ext(output_path, '.csv')), '--out', str(with_ext(output_path, '.json'))], check=True)

def train(args):
    config = json.loads(Path(args.config).read_text(encoding='utf-8'))
    config['architecture'] = config['architecture'].strip().lower()
    if config['architecture'] not in {'embeddingbag', 'mlp', 'lstm'}:
        raise ValueError('Unsupported architecture')
    if config['architecture'] == 'lstm' and config['bigrams']:
        raise ValueError('Disable appended bigrams for LSTM to preserve word sequence')
    random.seed(config['seed'])
    torch.manual_seed(config['seed'])
    torch.set_num_threads(config['threads']); torch.use_deterministic_algorithms(True)
    device = torch.device('cpu')
    train_rows = read_csv(args.train); val_rows = read_csv(args.val)
    if not any(r.get('queue') == OOS for r in val_rows): raise ValueError('Validation must include OOS rows')
    with open(ROOT/'client/intent_to_queue.csv', encoding='utf-8-sig', newline='') as file: mapping = {r['intent']:r['queue'] for r in csv.DictReader(file)}
    labels = sorted(mapping); vocab = build_vocabulary(train_rows, config)
    if any(r.get('intent') not in mapping or mapping[r['intent']] != r.get('queue') for r in train_rows):
        raise ValueError('Training must contain only Banking77 rows with official intent/queue labels')
    banking_val = [r for r in val_rows if r['queue'] != OOS]
    if any(r.get('intent') not in mapping or mapping[r['intent']] != r['queue'] for r in banking_val): raise ValueError('Invalid validation labels')
    subprocess.run([sys.executable,str(ROOT/'client/accept.py'),'leaks','--train',args.train,'--val',args.val],check=True)
    model = NeuralClassifier(len(vocab),len(labels),config).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=config['learning_rate'], weight_decay=config['weight_decay'])
    criterion = nn.CrossEntropyLoss()
    train_loader = make_loader(train_rows,vocab,labels,config,True)
    val_loader = make_loader(banking_val,vocab,labels,config)
    best_loss = float('inf'); stale = 0; history = []
    for epoch in range(1,config['epochs']+1):
        tl = run_epoch(model,train_loader,criterion,device,optimizer)
        vl = run_epoch(model,val_loader,criterion,device)
        history.append({'epoch':epoch,'train_loss':tl,'val_loss':vl}); print(f'Epoch {epoch}: train={tl:.4f} val={vl:.4f}')
        if vl < best_loss:
            best_loss = vl; best_state = copy.deepcopy(model.state_dict()); best_epoch = epoch; stale = 0
        else:
            stale += 1
            if stale >= config['patience']: break
    model.load_state_dict(best_state)
    output = Path(args.output); output.mkdir(parents=True,exist_ok=True)
    write_csv(output/'neural_loss.csv',history)
    fig,ax=plt.subplots(); ax.plot([r['epoch'] for r in history],[r['train_loss'] for r in history],label='Train'); ax.plot([r['epoch'] for r in history],[r['val_loss'] for r in history],label='Validation'); ax.axvline(best_epoch,linestyle='--',label='Best epoch'); ax.set(xlabel='Epoch',ylabel='Cross-entropy'); ax.legend(); fig.tight_layout(); fig.savefig(output/'neural_loss.png',dpi=150); plt.close(fig)
    probs = probabilities(model,val_rows,vocab,labels,mapping,config,device)
    operating = select_threshold(val_rows,probs,vocab,config,output)
    pred = route(val_rows,probs,vocab,config,**operating)
    score(val_rows,pred,args.val,output/'neural')
    write_csv(output/'neural_probabilities.csv',[{'id':r['id'],**{q:float(p[i]) for i,q in enumerate(QUEUES)}} for r,p in zip(val_rows,probs)])
    errors = [{'id':r['id'],'text':r['text'],'gold_queue':r['queue'],'predicted_queue':p['queue'],'confidence':p['confidence'],'cause':'','proposed_change':''} for r,p in zip(val_rows,pred) if p['queue']!='HUMAN' and p['queue']!=r['queue']]
    if errors: write_csv(output/'neural_error_candidates.csv',errors)
    else: (output/'neural_error_candidates.csv').unlink(missing_ok=True)
    bundle=Path(args.model); bundle.parent.mkdir(parents=True,exist_ok=True)
    torch.save(best_state,bundle)
    save_json(bundle.with_suffix('.json'),dict(config=config,vocabulary=vocab,labels=labels,mapping=mapping,operating=operating,best_epoch=best_epoch,best_val_loss=best_loss))

def load_model(path):
    path=Path(path); meta=json.loads(path.with_suffix('.json').read_text(encoding='utf-8')); model=NeuralClassifier(len(meta['vocabulary']),len(meta['labels']),meta['config']); model.load_state_dict(torch.load(path,map_location='cpu',weights_only=True)); model.eval(); return model,meta

def predict_rows(rows,path):
    model,m=load_model(path); probs=probabilities(model,rows,m['vocabulary'],m['labels'],m['mapping'],m['config'],torch.device('cpu')); return route(rows,probs,m['vocabulary'],m['config'],**m['operating'])

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('train'); p.add_argument('--config',default=str(ROOT/'src/neural_settings.json')); p.add_argument('--train',default=str(ROOT/'data/splits/train.csv')); p.add_argument('--val',default=str(ROOT/'data/splits/val.csv')); p.add_argument('--output',default=str(ROOT/'results/val')); p.add_argument('--model',default=str(ROOT/'models/neural_model.pt'))
    for name in ('predict','evaluate'):
        p=sub.add_parser(name); p.add_argument('--model',default=str(ROOT/'models/neural_model.pt'))
        if name=='predict': p.add_argument('--text',required=True)
        else: p.add_argument('--input',required=True); p.add_argument('--output',required=True); p.add_argument('--predictions-only',action='store_true')
    p=sub.add_parser('chart'); p.add_argument('--output',default=str(ROOT/'results/val'))
    args=parser.parse_args()
    if args.command=='train': train(args)
    elif args.command=='predict': print(json.dumps(predict_rows([{'id':'single','text':args.text}],args.model)[0]))
    elif args.command=='chart': plot_thresholds(Path(args.output))
    else:
        if Path(args.input).name=='frozen_test.csv' and not args.predictions_only: parser.error('Frozen test requires --predictions-only; use official accept.py test at the tag.')
        rows=read_csv(args.input); pred=predict_rows(rows,args.model); out=Path(args.output)
        if args.predictions_only: write_csv(with_ext(out,'.csv'),pred)
        else: score(rows,pred,args.input,out)

if __name__=='__main__': main()