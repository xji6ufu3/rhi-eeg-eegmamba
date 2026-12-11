"""Decoding analysis: WHERE (channels, regions), WHICH band and WHEN is the condition decodable?

All use shrinkage-LDA on log band power with leave-one-round-out CV (no inner tuning needed).
  channelwise   one classifier per electrode (its 5 band powers)            -> accuracy topomap
  bandwise      one classifier per band (all electrodes)                    -> accuracy per band
  regionwise    one classifier per region (all bands of the region's chans) -> visual vs somatosensory
  by_position   LORO predictions of the all-feature model scored separately for each
                4-s position inside the 20-60 s window                      -> accuracy vs time-in-block
  time_resolved press-locked epochs, one classifier per time sample (channels as features)
"""
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.metrics import balanced_accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .classify import loro_predict


def _lda():
    return make_pipeline(StandardScaler(), LDA(solver="lsqr", shrinkage="auto"))


def _acc(F, y, rounds):
    pred = loro_predict(_lda(), None, F.reshape(len(F), -1), y, rounds, nested=False)
    return balanced_accuracy_score(y, pred), pred


def channelwise(BP, y, rounds):
    return np.array([_acc(BP[:, c, :], y, rounds)[0] for c in range(BP.shape[1])])


def bandwise(BP, y, rounds):
    return np.array([_acc(BP[:, :, b], y, rounds)[0] for b in range(BP.shape[2])])


def regionwise(BP, y, rounds, ch_names, regions):
    out = {}
    for name, chans in regions.items():
        idx = [ch_names.index(c) for c in chans if c in ch_names]
        out[name] = float(_acc(BP[:, idx, :], y, rounds)[0])
    out["all"] = float(_acc(BP, y, rounds)[0])
    return out


def by_position(BP, y, rounds, positions):
    _, pred = _acc(BP, y, rounds)
    return {float(p): float(np.mean(pred[positions == p] == y[positions == p])) for p in np.unique(positions)}


def time_resolved(X, y, rounds, decim=5):
    """X (n_epochs, C, T) -> accuracy per (decimated) time sample, LORO."""
    Xd = X[..., ::decim]
    acc = np.zeros(Xd.shape[-1])
    for t in range(Xd.shape[-1]):
        acc[t] = _acc(Xd[..., t], y, rounds)[0]
    return acc
