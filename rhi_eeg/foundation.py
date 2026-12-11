"""EEGMamba as a feature extractor (frozen) and optional light fine-tuning.

Input:  X (N, C, 800) uV at 200 Hz  ->  reshape (N, C, 4, 200)  ->  / 100  (official scaling)
Backbone output H: (N, C, 4, 200)  (proj_out replaced by Identity)
  Method A  mean over channels and patches         -> 200-d   (Report-3 plan, + logistic regression)
  Method B  mean over the 4 patches, keep channels -> C*200-d (6,400 for 32 ch; channel-preserving)
EEGMamba accepts any channel count, so a channel subset (region-wise decoding) is just X[:, idx].
"""
import numpy as np
import torch
import torch.nn as nn

from . import eegmamba_torch as em

DEV = "cuda" if torch.cuda.is_available() else "cpu"


def _to_tensor(X):
    n, c, t = X.shape
    assert t % 200 == 0, "segments must be a multiple of 1 s at 200 Hz"
    return torch.tensor(X.reshape(n, c, t // 200, 200) / 100.0, dtype=torch.float32)


def load_backbone(weights, device=DEV):
    net = em.load_pretrained(str(weights) if weights else None, device)
    net.proj_out = nn.Identity()
    return net.eval()


@torch.no_grad()
def embed(X, weights, batch=32, device=DEV, net=None):
    """-> dict(A=(N,200), B=(N,C*200))"""
    net = net or load_backbone(weights, device)
    A, B = [], []
    xt = _to_tensor(X)
    for i in range(0, len(xt), batch):
        h = net(xt[i:i + batch].to(device))            # (b, C, n, 200)
        hb = h.mean(2)                                 # (b, C, 200)
        A.append(hb.mean(1).cpu().numpy())
        B.append(hb.flatten(1).cpu().numpy())
    return {"A": np.concatenate(A), "B": np.concatenate(B)}


class FTNet(nn.Module):
    """Backbone + small head: mean over patches -> flatten (C*200) -> BatchNorm -> dropout -> linear.
    The BatchNorm standardises each feature dimension: frozen EEGMamba features vary very little
    between samples (std ~0.002 around a mean ~0.03), so an unnormalised linear head barely moves
    and collapses to the majority class."""

    def __init__(self, backbone, n_ch, n_classes, dropout=0.5):
        super().__init__()
        self.backbone = backbone
        self.head = nn.Sequential(nn.BatchNorm1d(n_ch * 200), nn.Dropout(dropout), nn.Linear(n_ch * 200, n_classes))

    def forward(self, x):
        return self.head(self.backbone(x).mean(2).flatten(1))


def finetune_predict(Xtr, ytr, Xte, weights, n_classes, fcfg, seed=0, device=DEV):
    """Fine-tune the last `train_last_n_layers` Mamba2 blocks + head on one CV training fold,
    return class probabilities for the test fold. Small data -> few epochs, strong regularisation."""
    torch.manual_seed(seed)
    bb = load_backbone(weights, device)
    for p in bb.parameters():
        p.requires_grad = False
    k = int(fcfg["train_last_n_layers"])
    for layer in bb.encoder.layers[len(bb.encoder.layers) - k:]:
        for p in layer.parameters():
            p.requires_grad = True
    for p in bb.encoder.norm_f.parameters():
        p.requires_grad = True
    net = FTNet(bb, Xtr.shape[1], n_classes).to(device)
    opt = torch.optim.AdamW([{"params": [p for p in bb.parameters() if p.requires_grad], "lr": fcfg["lr_backbone"]},
                             {"params": net.head.parameters(), "lr": fcfg["lr_head"]}], weight_decay=0.05)
    cnt = np.bincount(np.asarray(ytr), minlength=n_classes).astype(float)
    w = torch.tensor(cnt.sum() / (n_classes * np.maximum(cnt, 1)), dtype=torch.float32, device=device)
    crit = nn.CrossEntropyLoss(weight=w, label_smoothing=0.1)   # class-balanced (tap vs rest is 5:3)
    xt, yt = _to_tensor(Xtr), torch.tensor(ytr, dtype=torch.long)
    rng = np.random.default_rng(seed)
    bs = int(fcfg["batch_size"])
    for _ in range(int(fcfg["epochs"])):
        net.train()
        perm = rng.permutation(len(xt))
        for i in range(0, len(xt), bs):
            idx = perm[i:i + bs]
            if len(idx) < 2:          # BatchNorm needs >1 sample
                continue
            loss = crit(net(xt[idx].to(device)), yt[idx].to(device))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
    net.eval()
    with torch.no_grad():
        out = [torch.softmax(net(_to_tensor(Xte[i:i + 32]).to(device)), -1).cpu().numpy() for i in range(0, len(Xte), 32)]
    return np.concatenate(out)
