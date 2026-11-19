# Replicate contrast reference

`replicate_contrasts.csv` is an analytical synthetic fixture, not patient data
or a published SAS validation dataset. It contains two sequences with three
subjects each. Within each sequence I = (0, .1, .2), D_R = (-.6, 0, .6),
and D_T = (-.2, 0, .2), where I = mean(log T) - mean(log R).

Thus residual df = 4, MS(I) = .01, sWR² = .18, sWT² = .02,
estimate = .1 and SE = sqrt(.01/6). Fixed numerical Howe upper bounds
are checked independently of the subject-contrast calculation.
Formula source: FDA Statistical Approaches to Establishing Bioequivalence,
May 2026, Appendices F/G: https://www.fda.gov/media/163638/download

This verifies the algebra and guards regressions. Independent comparison
against a published dataset and SAS output is still required before claiming
regulatory software validation.

## EMA four-period full replicate with missing observations

`ema_annex_ii_dataset_i.csv` transcribes the 298 numeric observations in
[EMA Annex II, Data Set I](https://www.ema.europa.eu/en/documents/other/31-annex-ii-statistical-analysis-bioequivalence-study-example-data-set_en.pdf).
The sequence codes ABAB and BABA map to TRTR and RTRT. Missing subject-period
rows were left absent and the log was calculated from the original `DATA`
column for analysis. All extracted observations were also checked against
[replicateBE DS01](https://raw.githubusercontent.com/cran/replicateBE/master/inst/extdata/DS01.csv).

Of the 77 subjects, 69 provided four observations, six provided three and two
provided two. The regression checks the Method A point estimate and 90% CI
from [EMA Annex I](https://www.ema.europa.eu/en/documents/other/31-annex-i-statistical-analysis-methods-compatible-ema-bioequivalence-guideline_en.pdf).
It also checks the reference CV and ABEL limits reported at two decimal places
in the [replicateBE vignette](https://cloud.r-project.org/web/packages/replicateBE/vignettes/vignette.html).
The single published endpoint is routed through Cmax to exercise ABEL.
