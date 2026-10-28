"""
Unit Test Suite for Bioequivalence Advanced Statistics according to EMA & US FDA Guidelines:
- Smart lambda_z selection (AIC, R^2_adj, min k >= 3 points)
- Full 2x2 Crossover & Replicate ANOVA (Sequence, Subj(Seq), Period, Treatment, Residual, CV_intra, CV_inter)
- TOST Statistical Power (Phillips 1990 numerical integration)
- Non-parametric analysis of Tmax (Wilcoxon signed-rank test & Hodges-Lehmann 90% CI - EMA Sec 4.1.8)
- Outlier detection (Studentized residuals |r| > 3.0 & Tukey IQR) and Sensitivity Analysis (EMA Sec 4.1.10)
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.vbe_engine import (
    compute_single_profile_nca,
    compute_crossover_anova,
    compute_power_tost,
    analyze_tmax_nonparametric,
    detect_pk_outliers,
    evaluate_regulatory_be_statistics,
    generate_study_design_schedule,
    cv_to_lognormal_sigma,
)


def test_smart_lambda_z_aic_and_r2_adj():
    # Construct a concentration profile with true lambda_z = 0.20 (half-life ~ 3.47 h)
    t = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
    # Absorption phase (0-2h), Peak at 2h, Elimination (4-24h)
    c = 15.0 * (np.exp(-0.20 * t) - np.exp(-1.5 * t))
    res = compute_single_profile_nca(t, c, method="Linear-Up / Log-Down")
    assert np.isclose(res["lambda_z"], 0.20, atol=1e-3)
    assert res["lambda_z_points"] >= 3
    assert res["lambda_z_r2_adj"] > 0.999
    assert res["NCA_status"] == "VALID"


def test_crossover_anova_orthogonal_decomposition():
    np.random.seed(42)
    n_sub = 24
    seqs = ["TR"] * 12 + ["RT"] * 12
    subjs = [f"S{i+1:02d}" for i in range(n_sub)]

    data = []
    for i in range(n_sub):
        s = subjs[i]
        sq = seqs[i]
        subj_eff = np.random.normal(0, 0.20)
        if sq == "TR":
            y1 = 5.0 + 0.10 + subj_eff + np.random.normal(0, 0.12)  # T in P1
            y2 = 5.0 + 0.00 + subj_eff + np.random.normal(0, 0.12)  # R in P2
            data.append({"Subject": s, "Sequence": sq, "Period": 1, "Treatment": "T", "Cmax": np.exp(y1), "Tmax": 2.0})
            data.append({"Subject": s, "Sequence": sq, "Period": 2, "Treatment": "R", "Cmax": np.exp(y2), "Tmax": 2.0})
        else:
            y1 = 5.0 + 0.00 + subj_eff + np.random.normal(0, 0.12)  # R in P1
            y2 = 5.0 + 0.10 + subj_eff + np.random.normal(0, 0.12)  # T in P2
            data.append({"Subject": s, "Sequence": sq, "Period": 1, "Treatment": "R", "Cmax": np.exp(y1), "Tmax": 2.0})
            data.append({"Subject": s, "Sequence": sq, "Period": 2, "Treatment": "T", "Cmax": np.exp(y2), "Tmax": 2.0})

    df = pd.DataFrame(data)
    anova_res = compute_crossover_anova(df, endpoint_col="Cmax", study_design="2x2 Crossover (TR / RT)")
    assert anova_res["is_valid"] is True
    a_df = anova_res["anova_table"].set_index("Nguồn Biến thiên")

    assert "Trình tự (Sequence)" in a_df.index
    assert "Cá thể lồng trong Trình tự [Subject(Sequence)]" in a_df.index
    assert "Thời kỳ (Period)" in a_df.index
    assert "Chế phẩm (Treatment)" in a_df.index
    assert "Sai số Dư Nội cá thể (Residual Error)" in a_df.index
    assert "Tổng cộng (Total)" in a_df.index

    # Check degrees of freedom: df_seq = 1, df_subj_seq = 22, df_per = 1, df_trt = 1, df_res = 22, total = 47
    assert a_df.loc["Trình tự (Sequence)", "Bậc Tự do (DF)"] == 1
    assert a_df.loc["Cá thể lồng trong Trình tự [Subject(Sequence)]", "Bậc Tự do (DF)"] == 22
    assert a_df.loc["Thời kỳ (Period)", "Bậc Tự do (DF)"] == 1
    assert a_df.loc["Chế phẩm (Treatment)", "Bậc Tự do (DF)"] == 1
    assert a_df.loc["Sai số Dư Nội cá thể (Residual Error)", "Bậc Tự do (DF)"] == 22
    assert a_df.loc["Tổng cộng (Total)", "Bậc Tự do (DF)"] == 47

    # CV_intra and CV_inter must be finite and positive
    assert 5.0 <= anova_res["cv_intra_pct"] <= 25.0
    assert 5.0 <= anova_res["cv_inter_pct"] <= 35.0


def test_power_tost_calculation():
    # 24 subjects, CV = 15%, GMR = 95% -> Power should be ~98.7%
    pow_res = compute_power_tost(n_subjects=24, cv_intra_pct=15.0, gmr_pct=95.0, study_design="2x2 Crossover (TR / RT)")
    assert pow_res["is_adequate"] is True
    assert 95.0 <= pow_res["power_pct"] <= 100.0

    # 12 subjects, CV = 30%, GMR = 95% -> Low power (<50%)
    pow_low = compute_power_tost(n_subjects=12, cv_intra_pct=30.0, gmr_pct=95.0, study_design="2x2 Crossover (TR / RT)")
    assert pow_low["is_adequate"] is False
    assert pow_low["power_pct"] < 50.0


def test_tmax_nonparametric_wilcoxon_and_hodges_lehmann():
    np.random.seed(42)
    n = 20
    # Simulate Tmax values where T is on average slightly delayed by 0.5h
    t_r = np.array([1.0, 1.5, 2.0, 2.0, 2.5] * 4)
    t_t = t_r + np.array([0.0, 0.5, 0.5, 0.5, 1.0] * 4)

    rows = []
    for i in range(n):
        rows.append({"Subject": f"S{i+1:02d}", "Treatment": "R", "Period": 1, "Tmax": t_r[i]})
        rows.append({"Subject": f"S{i+1:02d}", "Treatment": "T", "Period": 2, "Tmax": t_t[i]})
    df = pd.DataFrame(rows)

    res = analyze_tmax_nonparametric(df, confidence_level=0.90, study_design="2x2 Crossover (TR / RT)")
    assert res["is_valid"] is True
    assert res["median_t"] > res["median_r"]
    assert np.isclose(res["hl_est"], 0.50, atol=0.1)
    assert res["p_val"] < 0.05  # Significant difference detected
    assert len(res["summary_df"]) >= 5


def test_outlier_detection_and_sensitivity_analysis():
    np.random.seed(42)
    n_sub = 24
    sched = generate_study_design_schedule(n_subjects=n_sub, study_design="2x2 Crossover (TR / RT)", seed=42)["schedule_df"]
    rows = []
    for _, r in sched.iterrows():
        subj = str(r["Subject"])
        trt = str(r["Treatment"])
        cmax = 10.0 + np.random.normal(0, 0.5)
        # Inject an extreme outlier for Subject '005' in Period 2
        if subj == "005" and int(r["Period"]) == 2:
            cmax = 85.0  # Massive spike
        rows.append({
            "Trial": 1,
            "Subject": subj,
            "Sequence": r["Sequence"],
            "Period": int(r["Period"]),
            "Treatment": trt,
            "Cmax": cmax,
            "AUC0-t": 50.0,
            "AUC0-inf": 55.0,
            "Tmax": 2.0,
        })
    df = pd.DataFrame(rows)

    outlier_res = detect_pk_outliers(df, endpoint_col="Cmax", studentized_threshold=3.0, study_design="2x2 Crossover (TR / RT)")
    assert outlier_res["has_outliers"] is True
    assert "005" in outlier_res["outlier_subjects"]
    assert not outlier_res["sensitivity_df"].empty
    # Row 1 is All Subjects, Row 2 is Without Outliers
    assert len(outlier_res["sensitivity_df"]) == 2


if __name__ == "__main__":
    test_funcs = [
        obj for name, obj in list(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    passed = 0
    for fn in test_funcs:
        print(f"Running {fn.__name__} ...", end=" ", flush=True)
        fn()
        print("PASSED")
        passed += 1
    print(f"\nALL {passed}/{len(test_funcs)} ADVANCED STATS TESTS PASSED SUCCESSFULLY!")
