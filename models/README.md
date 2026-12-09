# Saved models

Commit the models your `predict` command and your final results use, so that anyone can route a message right after cloning, without training (demo step D1).

- Keep each file under 50 MiB. GitHub warns above 50 MiB and refuses files above 100 MiB.
- Save everything a model needs to run: the scikit-learn model and its vectoriser together, and for the PyTorch model the weights (the state dictionary) together with the vocabulary and the settings that rebuild the network.
- Name files by system and tag, for example `baseline_v1.joblib` or `neural_v1.pt` with `neural_v1_vocab.json`.
- For each model, write in `docs/DECISIONS.md` or the README the commit that trained it and the command that reproduces it.
- Load only model files your own team produced; a pickled file can run code when it is loaded.
