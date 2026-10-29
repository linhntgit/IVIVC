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
