# -*- coding: utf-8 -*-
"""(Copied from Assignment_3/bonus2, verified against the official checkpoint.)
Pure-PyTorch re-implementation of EEGMamba (Wang et al., Neural Networks 2025).

Why: the official code (github.com/wjq-learning/EEGMamba) relies on mamba-ssm
CUDA/Triton kernels that only build on Linux. This file reproduces the same
network with plain PyTorch ops so the released checkpoint
(huggingface.co/weighting666/EEGMamba, pretrained_EEGMamba.pth) loads with
identical parameter names and runs on Windows.

Correspondence with the official code
- PatchEmbedding: copied op-for-op from models/eegmamba.py.
- Encoder: mamba_ssm MixerModel with 12 Block(Mamba2) layers, RMSNorm,
  residual_in_fp32, d_intermediate = 0, and the repo-specific flip of the
  sequence (and residual) after every layer (bidirectional scanning).
- Mamba2 mixer: d_model 200, expand 2 (d_inner 400), headdim 50 (8 heads),
  d_state 64, ngroups 1, d_conv 4, no in/out-proj bias, conv bias, D per head,
  gated RMSNorm with norm_before_gate=False.
- The selective scan is computed in its exact "SSD" quadratic form
  (Dao & Gu, 2024): y_t = sum_{s<=t} (C_t . B_s) exp(sum_{s<k<=t} dt_k A) dt_s x_s + D x_t.
  This is mathematically identical to the recurrent / chunked kernels; it is
  O(L^2) in memory, which is fine for the short sequences used here.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class RMSNorm(nn.Module):
    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x):
        xf = x.float()
        y = xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + self.eps)
        return (y * self.weight.float()).to(x.dtype)


class GatedRMSNorm(nn.Module):
    """mamba_ssm.ops.triton.layernorm_gated.RMSNorm, norm_before_gate=False, group_size = d."""

    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x, z):
        x = x.float() * F.silu(z.float())
        y = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
        return y * self.weight.float()


class Mamba2(nn.Module):
    def __init__(self, d_model=200, d_state=64, d_conv=4, expand=2, headdim=50, ngroups=1):
        super().__init__()
        self.d_inner = expand * d_model
        self.headdim = headdim
        self.nheads = self.d_inner // headdim
        self.d_state = d_state
        self.ngroups = ngroups
        self.conv_dim = self.d_inner + 2 * ngroups * d_state
        d_in_proj = 2 * self.d_inner + 2 * ngroups * d_state + self.nheads
        self.in_proj = nn.Linear(d_model, d_in_proj, bias=False)
        self.conv1d = nn.Conv1d(self.conv_dim, self.conv_dim, d_conv, groups=self.conv_dim, padding=d_conv - 1, bias=True)
        self.dt_bias = nn.Parameter(torch.zeros(self.nheads))
        self.A_log = nn.Parameter(torch.zeros(self.nheads))
        self.D = nn.Parameter(torch.ones(self.nheads))
        self.norm = GatedRMSNorm(self.d_inner)
        self.out_proj = nn.Linear(self.d_inner, d_model, bias=False)

    def forward(self, u):
        b, L, _ = u.shape
        zxbcdt = self.in_proj(u)
        z, xBC, dt = torch.split(zxbcdt, [self.d_inner, self.conv_dim, self.nheads], dim=-1)
        dt = F.softplus(dt.float() + self.dt_bias.float())                       # (b, L, h)
        xBC = F.silu(self.conv1d(xBC.transpose(1, 2))[..., :L].transpose(1, 2))  # causal conv
        x, B, C = torch.split(xBC, [self.d_inner, self.ngroups * self.d_state, self.ngroups * self.d_state], dim=-1)
        x = x.reshape(b, L, self.nheads, self.headdim).float()
        B = B.float()                                                          # (b, L, n), ngroups = 1
        C = C.float()
        A = -torch.exp(self.A_log.float())                                     # (h,)
        dA = dt * A                                                            # (b, L, h)
        cs = torch.cumsum(dA, dim=1)                                           # (b, L, h)
        seg = cs.transpose(1, 2).unsqueeze(-1) - cs.transpose(1, 2).unsqueeze(-2)  # (b, h, t, s)
        causal = torch.tril(torch.ones(L, L, dtype=torch.bool, device=u.device))
        decay = torch.exp(seg.masked_fill(~causal, float("-inf")))             # (b, h, t, s)
        CB = torch.einsum("btn,bsn->bts", C, B)                                # (b, t, s)
        M = decay * CB.unsqueeze(1) * dt.transpose(1, 2).unsqueeze(-2)         # (b, h, t, s)
        y = torch.einsum("bhts,bshp->bthp", M, x)
        y = y + x * self.D.float().view(1, 1, -1, 1)
        y = y.reshape(b, L, self.d_inner)
        y = self.norm(y, z)
        return self.out_proj(y.to(u.dtype))


class Block(nn.Module):
    """mamba_ssm.modules.block.Block with prenorm residual (fused_add_norm semantics)."""

    def __init__(self, d_model):
        super().__init__()
        self.norm = RMSNorm(d_model)
        self.mixer = Mamba2(d_model)

    def forward(self, h, residual):
        residual = h.float() if residual is None else (h.float() + residual)
        h = self.mixer(self.norm(residual).to(h.dtype))
        return h, residual


class MixerModel(nn.Module):
    def __init__(self, d_model=200, n_layer=12):
        super().__init__()
        self.layers = nn.ModuleList([Block(d_model) for _ in range(n_layer)])
        self.norm_f = RMSNorm(d_model)

    def forward(self, h):
        residual = None
        for layer in self.layers:
            h, residual = layer(h, residual)
            h = h.flip(1)                     # EEGMamba: alternate forward / backward scanning
            residual = residual.flip(1)
        residual = h.float() + residual
        return self.norm_f(residual)


class PatchEmbedding(nn.Module):
    def __init__(self, in_dim=200, d_model=200):
        super().__init__()
        self.d_model = d_model
        self.positional_encoding = nn.Sequential(
            nn.Conv2d(d_model, d_model, kernel_size=(7, 7), stride=(1, 1), padding=(3, 3), groups=d_model, bias=False))
        self.mask_encoding = nn.Parameter(torch.zeros(in_dim), requires_grad=False)
        self.proj_in = nn.Sequential(
            nn.Conv2d(1, 25, kernel_size=(1, 49), stride=(1, 25), padding=(0, 24), bias=False),
            nn.GroupNorm(5, 25),
            nn.GELU())
        self.spectral_proj = nn.Sequential(nn.Linear(101, d_model, bias=False), nn.Dropout(0.1))

    def forward(self, x, mask=None):
        bz, ch, n, p = x.shape
        if mask is not None:
            x = x.clone()
            x[mask == 1] = self.mask_encoding
        time_x = x.reshape(bz, ch * n, p).unsqueeze(1)                     # (b, 1, c*n, 200)
        time_emb = self.proj_in(time_x)                                    # (b, 25, c*n, 8)
        time_emb = time_emb.permute(0, 2, 1, 3).contiguous().view(bz, ch, n, self.d_model)
        spectral = torch.abs(torch.fft.rfft(x, dim=-1, norm="forward"))    # (b, c, n, 101)
        patch_emb = time_emb + self.spectral_proj(spectral)
        pos = self.positional_encoding(patch_emb.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)
        return patch_emb + pos


class EEGMamba(nn.Module):
    def __init__(self, d_model=200, out_dim=200, n_layer=12):
        super().__init__()
        self.patch_embedding = PatchEmbedding(200, d_model)
        self.encoder = MixerModel(d_model, n_layer)
        self.proj_out = nn.Sequential(nn.Linear(d_model, out_dim))

    def forward(self, x, mask=None):
        bz, ch, n, _ = x.shape
        h = self.patch_embedding(x, mask=mask)
        h = self.encoder(h.reshape(bz, ch * n, -1))
        h = h.reshape(bz, ch, n, -1)
        return self.proj_out(h)


def load_pretrained(path, device="cpu"):
    """Load the official checkpoint (strict: every parameter name must match).
    path=None -> random weights (ONLY for pipeline tests before the weights are downloaded)."""
    model = EEGMamba()
    if path is None:
        import warnings
        warnings.warn("EEGMamba: no weights given -> RANDOM initialisation (pipeline test only)")
        return model.to(device)
    sd = torch.load(path, map_location="cpu", weights_only=True)
    if isinstance(sd, dict) and "model" in sd and not any(k.startswith("patch_embedding") for k in sd):
        sd = sd["model"]
    model.load_state_dict(sd, strict=True)
    return model.to(device)


if __name__ == "__main__":
    import sys
    m = load_pretrained(sys.argv[1])
    print(sum(p.numel() for p in m.parameters()))
    print(m(torch.randn(2, 19, 30, 200)).shape)
