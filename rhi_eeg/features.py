"""Hand-crafted features: log band power per channel (Welch, 2-s windows)."""
import numpy as np
from scipy.signal import welch


def psd(X, sf=200.0, nperseg=400):
    """X (N, C, T) uV -> freqs, P (N, C, F) uV^2/Hz."""
    f, p = welch(X, fs=sf, nperseg=min(nperseg, X.shape[-1]), axis=-1)
    return f, p


def band_power(X, bands, sf=200.0, log=True):
    """-> BP (N, C, B) and band names. log10 of mean PSD in each band."""
    f, p = psd(X, sf)
    names = list(bands)
    bp = np.stack([p[..., (f >= lo) & (f < hi)].mean(-1) for lo, hi in bands.values()], -1)
    return (np.log10(bp + 1e-12) if log else bp), names
