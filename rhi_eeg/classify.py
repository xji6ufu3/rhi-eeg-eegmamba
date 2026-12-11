"""Within-participant classification with leave-one-round-out (LORO) cross-validation.

Why LORO: the 10 segments of one block are strongly correlated. Random K-fold would put
segments of the same block in train and test and inflate accuracy. With LORO every test
round's blocks are never seen in training; hyper-parameters are chosen by an inner LORO
on the training rounds only (nested CV).

Significance: block-level permutation test -- condition labels are shuffled between the
blocks of the same round (all segments of a block move together), the whole CV is rerun.
"""
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def models(cfg):
    C = cfg["classify"]
    return {
        "LDA":        (make_pipeline(StandardScaler(), LDA(solver="lsqr", shrinkage="auto")), None),
        "LR":         (make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
                       {"logisticregression__C": C["lr_C"]}),
        "SVM-linear": (make_pipeline(StandardScaler(), SVC(kernel="linear")), {"svc__C": C["svm_C"]}),
        "SVM-rbf":    (make_pipeline(StandardScaler(), SVC(kernel="rbf", gamma="scale")), {"svc__C": C["svm_C"]}),
    }


def _fit(est, grid, X, y, groups):
    if grid is None or len(np.unique(groups)) < 3:
        return est.fit(X, y)
    gs = GridSearchCV(est, grid, cv=LeaveOneGroupOut(), scoring="balanced_accuracy", n_jobs=1)
    gs.fit(X, y, groups=groups)
    return gs.best_estimator_


def loro_predict(est, grid, X, y, rounds, nested=True):
    pred = np.empty_like(y)
    for r in np.unique(rounds):
        tr, te = rounds != r, rounds == r
        m = _fit(est, grid if nested else None, X[tr], y[tr], rounds[tr])
        pred[te] = m.predict(X[te])
    return pred


def scores(y, pred, labels):
    return {"bal_acc": float(balanced_accuracy_score(y, pred)), "kappa": float(cohen_kappa_score(y, pred)),
            "macro_f1": float(f1_score(y, pred, average="macro")),
            "confusion": confusion_matrix(y, pred, labels=range(len(labels))).tolist(),
            "chance": 1.0 / len(labels)}


def block_permutation(est, X, y, rounds, blocks, n_perm=200, seed=0, fixed_params=None):
    """Null distribution of LORO balanced accuracy; labels permuted between blocks within a round.
    Uses the estimator without the inner grid search (fixed params) to keep it fast."""
    rng = np.random.default_rng(seed)
    if fixed_params:
        est = est.set_params(**fixed_params)
    blk_ids = np.unique(blocks)
    blk_lab = {b: y[blocks == b][0] for b in blk_ids}
    blk_round = {b: rounds[blocks == b][0] for b in blk_ids}
    null = []
    for _ in range(n_perm):
        yp = y.copy()
        for r in np.unique(rounds):
            bs = [b for b in blk_ids if blk_round[b] == r]
            perm = rng.permutation([blk_lab[b] for b in bs])
            for b, lab in zip(bs, perm):
                yp[blocks == b] = lab
        pred = loro_predict(est, None, X, yp, rounds, nested=False)
        null.append(balanced_accuracy_score(yp, pred))
    return np.array(null)
