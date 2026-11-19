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

## EMA full-replicate benchmark — 2026-11-19

EMA Annex II Data Set I contains 298 observations from 77 subjects, eight of
whom have incomplete profiles. The VBE statistics engine reproduced the EMA
Method A GMR of 115.66% and 90% CI of 107.11–124.89%. The R-only analysis used
73 subjects with two R observations and gave a CV of 46.96% (47.0% at the
precision in Annex I). When tested as Cmax under EMA ABEL, the expanded limits
were 71.23–140.40% and the endpoint passed. See the
[EMA Annex I](https://www.ema.europa.eu/en/documents/other/31-annex-i-statistical-analysis-methods-compatible-ema-bioequivalence-guideline_en.pdf)
and [fixture notes](tests/fixtures/README.md).

`python -m unittest discover -s tests -p test_audit_regressions.py -v`
runs the saved benchmark, including the outlier diagnostics for numeric IDs.

## Remaining scientific validation

The new contrast fixture is synthetic and analytically specified; it is not
an independently published clinical dataset. It verifies reference variance,
contrast SE and numerical Howe bounds, but is not a SAS/Phoenix cross-validation.
Comparisons against SAS for FDA Appendix C and published FDA RSABE/NTI
reference datasets remain outstanding. The expected-f2 percentile CI also
remains to be verified against an independent reference.
The EMA equation image could not be retrieved in this environment; the exact
expected-f2 variance correction still requires independent numerical validation.
The generic MR endpoint selection does not implement product-specific partial
AUC requirements. Applicability checking does not establish a full calibrated
formulation domain. These limitations prevent claiming regulatory validation.

Sources checked:

- FDA May 2026, Appendices F/G: https://www.fda.gov/media/163638/download
- EMA Q&A 3.11: https://www.ema.europa.eu/bg/node/68788

Existing unrelated workspace changes were retained. No commit or push was made.
