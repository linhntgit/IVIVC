# Audit remediation status — 2026-10-29

Implemented: FDA scaled UCB95 and NTI variance-ratio criterion, sequence-adjusted
replicate contrasts, IR/MR primary endpoint selection, terminal-NCA NaN handling,
applicability gating when locked models are absent, dissolution time-column
alignment and individual-unit bootstrap, preservation of requested PK sample
times, project scalar/array/DataFrame roundtrips and reset on import, HTML
escaping and complete multi-trial CSV export. Excel NCA export is partitioned
at the sheet row limit instead of truncating records.

Verification completed:

| Suite | Passing |
|---|---:|
| test_vbe_tab7.py (including Streamlit AppTest) | 16 |
| test_state_consistency.py | 11 |
| test_be_advanced_stats.py | 5 |
| test_validation_metrics.py | 3 |
| test_absorption_rate_continuity.py | 7 |
| test_audit_regressions.py | 8 |

Python compilation also passes. pytest is not installed; suites were run through
their Python entry points and unittest, without installing dependencies.

## Remaining scientific validation

The new contrast fixture is synthetic and analytically specified; it is not
an independently published clinical dataset. It verifies reference variance,
contrast SE and numerical Howe bounds, but is not a SAS/Phoenix cross-validation.
Published reference dataset comparisons for FDA RSABE/NTI, unbalanced and
incomplete replicate designs, and expected-f2 percentile CI remain outstanding.
The EMA equation image could not be retrieved in this environment; the exact
expected-f2 variance correction still requires independent numerical validation.
The generic MR endpoint selection does not implement product-specific partial
AUC requirements. Applicability checking does not establish a full calibrated
formulation domain. These limitations prevent claiming regulatory validation.

Sources checked:

- FDA May 2026, Appendices F/G: https://www.fda.gov/media/163638/download
- EMA Q&A 3.11: https://www.ema.europa.eu/bg/node/68788

Existing unrelated workspace changes were retained. No commit or push was made.
