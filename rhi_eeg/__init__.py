"""rhi_eeg: shared code for the RHI-like visuo-tactile EEG project (Group 3).

Modules
  config       load YAML configs, resolve project paths
  event_codes  trigger code table shared by the experiment and the analysis
  schedule     condition order per participant (used by the experiment and the simulator)
  io           read EEG (CURRY / FIF / EDF / BDF / SET / BrainVision) + events + PsychoPy log
  preprocess   filtering, bad channels, ICA, re-reference, resample
  epoching     40-s analysis window -> 4-s segments (N x 32 x 800), rest segments, tap epochs
  features     band power
  stats        statistics (permutation F test, Wilcoxon, Friedman) and figures
  decoding     channel / band / region / time-resolved decoding
  eegmamba_torch  pure-PyTorch EEGMamba (loads official weights, runs on Windows)
  foundation   EEGMamba embedding extraction (Method A / B) and optional fine-tuning
  classify     leave-one-round-out classification + block-level permutation test
  synthetic    fake recording that follows the real protocol (pipeline test before recording)
"""
__version__ = "1.0.0"
