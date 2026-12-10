"""Tokeniser and vocabulary for the neural model (owner: Neural Model Owner). Pure Python, no torch.

Words are lower-cased [a-z0-9'] runs. We also keep word PAIRS (bigrams) that occur at least
MIN_PAIR times in training, because "not recognised" means something a bag of single words loses.
Index 0 is <unk>. The vocabulary is built from the TRAINING split only.
"""
import re
from collections import Counter

TOKEN = re.compile(r"[a-z0-9']+")
UNK = 0
MIN_PAIR = 2


def words(text):
    if text is None or (isinstance(text, float) and text != text):
        return []
    return TOKEN.findall(str(text).lower())


def grams(text):
    w = words(text)
    return w + [a + "_" + b for a, b in zip(w, w[1:])]


def build_vocab(texts):
    uni, pair = Counter(), Counter()
    for t in texts:
        w = words(t)
        uni.update(w)
        pair.update(a + "_" + b for a, b in zip(w, w[1:]))
    keep = sorted(uni) + sorted(p for p, c in pair.items() if c >= MIN_PAIR)
    return {tok: i + 1 for i, tok in enumerate(keep)}  # 0 is <unk>


def encode(text, vocab):
    ids = [vocab.get(g, UNK) for g in grams(text)]
    return ids or [UNK]


def known_words(text, vocab):
    """How many single words of the text are in the vocabulary (used to spot nonsense input)."""
    return sum(1 for w in words(text) if w in vocab)
