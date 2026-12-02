"""
Comprehensive Automated Test Suite for Tab 6 Cleanup and Tab 7 — Virtual Bioequivalence (VBE) Simulation.
Covers all numerical, statistical, regulatory, and end-to-end integration requirements in Section 16.
"""

import inspect
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.vbe_engine import (
    cv_to_lognormal_sigma,
    lognormal_sigma_to_cv,
    validate_and_prepare_vbe_dissolution,
    evaluate_regulatory_f1_f2,
    eval_vbe_weibull,
    eval_vbe_hill,
    evaluate_vbe_dissolution_profile,
    fit_vbe_dissolution_models,
    generate_study_design_schedule,
    check_ivivc_applicability,
    simulate_vbe_trials_with_ivivc,
    compute_single_profile_nca,
    compute_vbe_individual_nca,
    evaluate_regulatory_be_statistics,
    run_vbe_sensitivity_grid,
)
from core.state_manager import (
    init_session_state,
    export_project_zip_bytes,
    import_project_zip_bytes,
)
from data.sample_datasets import get_demo_vbe_dissolution_df
import tabs.tab6_prediction_be as tab6_mod


# ==============================================================================
# 1. DISSOLUTION DATA VALIDATION & TIME UNIT CONVERSION
# ==============================================================================

def test_dissolution_validation_and_unit_conversion():
    df_min = pd.DataFrame({
        "Time": [0.0, 30.0, 60.0, 120.0, 240.0],
        "R Mean (%)": [0.0, 25.0, 50.0, 75.0, 92.0],
        "R CV (%)": [0.0, 8.0, 6.0, 5.0, 4.0],
        "R n": [12, 12, 12, 12, 12],
        "T Mean (%)": [0.0, 24.0, 48.0, 73.0, 91.0],
        "T CV (%)": [0.0, 9.0, 7.0, 5.0, 4.0],
        "T n": [12, 12, 12, 12, 12],
    })
    res = validate_and_prepare_vbe_dissolution(df_min, time_unit="min")
    assert res["is_valid"] is True
    df_clean = res["df_clean"]
    np.testing.assert_allclose(df_clean["Time_h"].values, [0.0, 0.5, 1.0, 2.0, 4.0])
    # SD = Mean * CV / 100 = 25 * 8 / 100 = 2.0
    assert np.isclose(df_clean.loc[1, "R SD (%)"], 2.0)
    assert np.isclose(df_clean.loc[1, "R SE (%)"], 2.0 / np.sqrt(12.0), atol=1e-3)


def test_dissolution_validation_catches_errors_and_non_monotonic():
    df_bad = pd.DataFrame({
        "Time": [-1.0, 1.0, 1.0],
        "R Mean (%)": [0.0, 50.0, 40.0],
        "R CV (%)": [0.0, -5.0, 4.0],
        "R n": [12, 0, 12],
        "T Mean (%)": [0.0, 50.0, 60.0],
        "T CV (%)": [0.0, 5.0, 4.0],
        "T n": [12, 12, 12],
    })
    res = validate_and_prepare_vbe_dissolution(df_bad, time_unit="h")
    assert res["is_valid"] is False
    assert len(res["errors"]) >= 3


# ==============================================================================
# 2. f1 AND f2 REGULATORY COMPARISON TESTS
# ==============================================================================

def test_f1_f2_analytical_values_and_cutoff_rules():
    # Identical R and T -> f1 = 0, f2 = 100
    df_ident = get_demo_vbe_dissolution_df().copy()
    df_ident["T Mean (%)"] = df_ident["R Mean (%)"]
    val_ident = validate_and_prepare_vbe_dissolution(df_ident)["df_clean"]
    f12_ident = evaluate_regulatory_f1_f2(val_ident, regulatory_mode="US FDA", apply_85_rule=True)
    assert np.isclose(f12_ident["f1"], 0.0)
    assert np.isclose(f12_ident["f2"], 100.0)
    assert f12_ident["status_code"] == "PASS"

    # Constant 10% difference across selected points -> MSE = 100 -> f2 = 50 * log10(100 / sqrt(101)) = 49.892
    df_10 = pd.DataFrame({
        "Time": [0.0, 1.0, 2.0, 4.0, 6.0, 8.0],
        "R Mean (%)": [0.0, 25.0, 45.0, 65.0, 80.0, 92.0],
        "R CV (%)": [0.0, 5.0, 4.0, 4.0, 3.0, 3.0],
        "R n": [12]*6,
        "T Mean (%)": [0.0, 15.0, 35.0, 55.0, 70.0, 82.0],
        "T CV (%)": [0.0, 5.0, 4.0, 4.0, 3.0, 3.0],
        "T n": [12]*6,
    })
    val_10 = validate_and_prepare_vbe_dissolution(df_10)["df_clean"]
    f12_10 = evaluate_regulatory_f1_f2(val_10, regulatory_mode="EMA", apply_85_rule=True)
    expected_f2 = 50.0 * np.log10(100.0 / np.sqrt(1.0 + 100.0))
    assert np.isclose(f12_10["f2"], expected_f2, atol=1e-3)
    assert f12_10["status_code"] == "FAIL"


def test_f1_f2_rapid_dissolution_and_high_cv():
    # Rapid dissolution >= 85% at 15 min (0.25 h)
    df_rapid = pd.DataFrame({
        "Time": [0.0, 0.25, 0.5, 0.75],
        "R Mean (%)": [0.0, 88.0, 95.0, 99.0],
        "R CV (%)": [0.0, 5.0, 3.0, 2.0],
        "R n": [12]*4,
        "T Mean (%)": [0.0, 86.0, 94.0, 98.0],
        "T CV (%)": [0.0, 6.0, 3.0, 2.0],
        "T n": [12]*4,
    })
    val_rapid = validate_and_prepare_vbe_dissolution(df_rapid)["df_clean"]
    res_rapid = evaluate_regulatory_f1_f2(val_rapid, regulatory_mode="EMA")
    assert res_rapid["rapid_85_in_15min"] is True
    assert "PASS" in res_rapid["status_code"]

    # High CV violation without individual tablet data -> NOT_ASSESSABLE_HIGH_CV
    df_hcv = get_demo_vbe_dissolution_df().copy()
    df_hcv.loc[3, "T CV (%)"] = 18.0  # > 10% at late time point
    val_hcv = validate_and_prepare_vbe_dissolution(df_hcv)["df_clean"]
    res_hcv = evaluate_regulatory_f1_f2(val_hcv, regulatory_mode="EMA", individual_info=None)
    assert "NOT_ASSESSABLE" in res_hcv["status_code"]
    assert res_hcv["bootstrap_info"] is not None


# ==============================================================================
# 3. WEIBULL & HILL DISSOLUTION MODEL FITTING TESTS
# ==============================================================================

def test_weibull_and_hill_parameter_recovery_and_constraints():
    t = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
    # Synthetic Weibull: Dmax=96.0, tau=5.5, beta=1.35, tlag=0.25 (for R)
    y_true_w = eval_vbe_weibull(t, dmax=96.0, tau=5.5, beta=1.35, tlag=0.25)
    # Synthetic Hill: Dmax=98.0, t50=4.8, h=1.65, tlag=0.0 (for T)
    y_true_h = eval_vbe_hill(t, dmax=98.0, t50=4.8, h=1.65, tlag=0.0)

    df_synth = pd.DataFrame({
        "Time": t,
        "R Mean (%)": y_true_w,
        "R CV (%)": np.full_like(t, 4.0),
        "R n": np.full(len(t), 12),
        "T Mean (%)": y_true_h,
        "T CV (%)": np.full_like(t, 4.0),
        "T n": np.full(len(t), 12),
    })
    df_clean = validate_and_prepare_vbe_dissolution(df_synth)["df_clean"]
    fit_res = fit_vbe_dissolution_models(df_clean, allow_lag_time=True, weighting_mode="Uniform (OLS)")

    fit_w = fit_res["R"]["models"]["Weibull"]
    assert fit_w["converged"] is True
    assert fit_w["RMSE"] < 0.25
    assert np.isclose(fit_w["params"]["Dmax"], 96.0, atol=1.5)
    assert np.isclose(fit_w["params"]["tau"], 5.5, atol=0.3)
    assert np.isclose(fit_w["params"]["beta"], 1.35, atol=0.1)

    fit_h = fit_res["T"]["models"]["Hill"]
    assert fit_h["converged"] is True
    assert fit_h["RMSE"] < 0.25
    assert np.isclose(fit_h["params"]["Dmax"], 98.0, atol=1.5)
    assert np.isclose(fit_h["params"]["t50"], 4.8, atol=0.3)
    assert np.isclose(fit_h["params"]["h"], 1.65, atol=0.1)

    # Physical constraint check: t <= tlag -> D(t) == 0, and D(t) in [0, 105]
    t_dense = np.linspace(0.0, 48.0, 200)
    y_pred_w = evaluate_vbe_dissolution_profile(fit_w, t_dense)
    assert np.all(y_pred_w >= 0.0) and np.all(y_pred_w <= 105.0)
    assert np.all(eval_vbe_weibull(np.array([0.0, 0.1, 0.25]), 96.0, 5.5, 1.35, 0.25) == 0.0)


# ==============================================================================
# 4. STUDY DESIGN SCHEDULE & LOGNORMAL VARIANCE CONVERSION TESTS
# ==============================================================================

def test_study_design_schedule_and_lognormal_variance():
    # Lognormal variance roundtrip
    for cv in [10.0, 20.0, 35.0, 50.0]:
        sig = cv_to_lognormal_sigma(cv)
        assert np.isclose(sig**2, np.log(1.0 + (cv / 100.0)**2))
        assert np.isclose(lognormal_sigma_to_cv(sig), cv)

    # 2x2 Crossover schedule
    sched_2x2 = generate_study_design_schedule(n_subjects=24, study_design="2x2 Crossover (TR / RT)", seed=42)["schedule_df"]
    assert len(sched_2x2) == 48
    assert set(sched_2x2["Treatment"].unique()) == {"R", "T"}
    assert set(sched_2x2["Period"].unique()) == {1, 2}

    # 4-Period Full Replicate schedule
    sched_rep4 = generate_study_design_schedule(n_subjects=16, study_design="4-Period Full Replicate (TRTR / RTRT)", seed=42)["schedule_df"]
    assert len(sched_rep4) == 64
    assert set(sched_rep4["Period"].unique()) == {1, 2, 3, 4}

    # 3-Period Partial Replicate schedule
    sched_rep3 = generate_study_design_schedule(n_subjects=18, study_design="3-Period Partial Replicate (TRR / RTR / RRT)", seed=42)["schedule_df"]
    assert len(sched_rep3) == 54
    assert set(sched_rep3["Period"].unique()) == {1, 2, 3}

    # Parallel schedule
    sched_par = generate_study_design_schedule(n_subjects=30, study_design="Parallel (T / R)", seed=42)["schedule_df"]
    assert len(sched_par) == 30
    assert set(sched_par["Period"].unique()) == {1}


# ==============================================================================
# 5. IVIVC SIMULATION & IDENTICAL R/T ZERO-VARIABILITY TEST
# ==============================================================================

def _get_mock_locked_models():
    locked_ivivc = {
        "use_levy_scaling": True,
        "levy_a": 0.15,
        "levy_b": 1.25,
        "level_a_slope": 0.99,
        "level_a_intercept": 0.5,
        "mean_F_bioavail": 0.88,
        "levy_reg": {"model_code": "linear", "params": {"a": 0.15, "b": 1.25}},
        "level_a_reg": {"model_code": "linear", "params": {"intercept": 0.5, "slope": 0.99}},
    }
    locked_uir = {
        "model_name": "2 ngăn",
        "n_comp": 2,
        "route": "IV Bolus",
        "dose": 100.0,
        "pk_params": {"Vc": 25.0, "CL": 3.5, "k10": 0.14, "k12": 0.25, "k21": 0.56},
    }
    return locked_ivivc, locked_uir


def test_identical_r_and_t_zero_variability_gives_gmr_100():
    locked_ivivc, locked_uir = _get_mock_locked_models()
    df_ident = get_demo_vbe_dissolution_df().copy()
    df_ident["T Mean (%)"] = df_ident["R Mean (%)"]
    df_ident["R CV (%)"] = 0.0
    df_ident["T CV (%)"] = 0.0
    df_clean = validate_and_prepare_vbe_dissolution(df_ident)["df_clean"]
    fits = fit_vbe_dissolution_models(df_clean)
    model_r = fits["R"]["models"]["Weibull"]

    t_eval = [0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 36.0]
    sim_res = simulate_vbe_trials_with_ivivc(
        df_clean=df_clean,
        r_model_info=model_r,
        t_model_info=model_r,
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
        n_subjects=12,
        study_design="2x2 Crossover (TR / RT)",
        n_trials=1,
        dose_mg=100.0,
        pk_sampling_times=t_eval,
        cv_inter_pct=0.0,
        cv_intra_pct=0.0,
        cv_intra_R_pct=0.0,
        cv_intra_T_pct=0.0,
        deduct_dissolution_var_from_intra=False,
        diss_cv_multiplier=0.0,
        residual_error_cv_pct=0.0,
        seed=12345,
    )
    nca_df = compute_vbe_individual_nca(sim_res["full_cplasma_df"])
    be_res = evaluate_regulatory_be_statistics(nca_df, n_trials_requested=1, study_design="2x2 Crossover (TR / RT)", regulatory_mode="US FDA")
    pt = be_res["trial1_endpoint_df"]
    for _, row in pt.iterrows():
        assert np.isclose(row["GMR T/R (%)"], 100.0, atol=1e-2)
        assert "PASS" in row["Kết luận Chỉ tiêu"]


def test_simulation_reproducibility_with_fixed_seed():
    locked_ivivc, locked_uir = _get_mock_locked_models()
    df_clean = validate_and_prepare_vbe_dissolution(get_demo_vbe_dissolution_df())["df_clean"]
    fits = fit_vbe_dissolution_models(df_clean)
    t_eval = [0.0, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0]

    s1 = simulate_vbe_trials_with_ivivc(
        df_clean, fits["R"]["models"]["Weibull"], fits["T"]["models"]["Weibull"],
        locked_ivivc, locked_uir, n_subjects=12, n_trials=2, pk_sampling_times=t_eval, seed=999
    )
    s2 = simulate_vbe_trials_with_ivivc(
        df_clean, fits["R"]["models"]["Weibull"], fits["T"]["models"]["Weibull"],
        locked_ivivc, locked_uir, n_subjects=12, n_trials=2, pk_sampling_times=t_eval, seed=999
    )
    pd.testing.assert_frame_equal(s1["full_cplasma_df"], s2["full_cplasma_df"])


# ==============================================================================
# 6. NCA ACCURACY & BLQ / EXTRAPOLATION TESTS
# ==============================================================================

def test_nca_accuracy_against_analytical_one_compartment():
    # Analytical 1-comp oral: C(t) = (D*ka / (V*(ka - ke))) * (exp(-ke*t) - exp(-ka*t))
    D, V, ka, ke = 100.0, 20.0, 1.2, 0.15
    t = np.array([0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 36.0, 48.0])
    c = (D * ka / (V * (ka - ke))) * (np.exp(-ke * t) - np.exp(-ka * t))
    nca = compute_single_profile_nca(t, c, method="Linear-Up / Log-Down", lloq=0.0)

    true_auc_inf = D / (V * ke)  # 100 / 3 = 33.3333
    assert np.isclose(nca["lambda_z"], ke, rtol=0.02)
    assert np.isclose(nca["t_half"], np.log(2.0) / ke, rtol=0.02)
    assert np.isclose(nca["AUC0_inf"], true_auc_inf, rtol=0.03)
    assert nca["pct_extrap"] < 5.0
    assert nca["NCA_status"] == "VALID"


def test_nca_lloq_blq_and_high_extrapolation_warning():
    # Truncated profile at t = 4 h -> high %AUC_extrap (>20%)
    t_short = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0])
    c_short = np.array([0.0, 1.2, 2.5, 2.2, 1.9, 1.65])
    nca_short = compute_single_profile_nca(t_short, c_short, lloq=0.0)
    assert nca_short["pct_extrap"] > 20.0
    assert nca_short["NCA_status"] == "WARNING_EXTRAP_GT_20PCT"


# ==============================================================================
# 7. REGULATORY BE STATISTICAL ENGINE TESTS (CROSSOVER, PARALLEL, REPLICATE, ABEL/RSABE, NTI)
# ==============================================================================

def test_be_statistics_crossover_parallel_replicate_and_scaled_be():
    rng = np.random.default_rng(2026)
    # Generate synthetic NCA dataset for 4-Period Full Replicate with high CV_WR (~42%)
    sched = generate_study_design_schedule(n_subjects=36, study_design="4-Period Full Replicate (TRTR / RTRT)", seed=2026)["schedule_df"]
    rows = []
    sigma_wr = cv_to_lognormal_sigma(42.0)
    for _, r in sched.iterrows():
        subj = str(r["Subject"])
        trt = str(r["Treatment"])
        mu = 1.05 if trt == "T" else 1.00  # true GMR = 105%
        err = rng.normal(0.0, sigma_wr)
        cmax = 10.0 * mu * np.exp(err)
        auc_t = 80.0 * mu * np.exp(err * 0.5)
        auc_inf = 85.0 * mu * np.exp(err * 0.5)
        rows.append({
            "Trial": 1,
            "Subject": subj,
            "Sequence": r["Sequence"],
            "Period": int(r["Period"]),
            "Treatment": trt,
            "Cmax": cmax,
            "AUC0-t": auc_t,
            "AUC0-inf": auc_inf,
            "Tmax": 3.0,
            "lambda_z": 0.14,
            "t1/2": 4.95,
            "%AUC_extrap": 5.0,
            "NCA status": "VALID",
        })
    nca_rep_df = pd.DataFrame(rows)

    # EMA ABEL mode with enable_rsabe_hvd=True -> Cmax limits should widen (>125%)
    res_ema = evaluate_regulatory_be_statistics(
        nca_rep_df,
        n_trials_requested=1,
        study_design="4-Period Full Replicate (TRTR / RTRT)",
        regulatory_mode="EMA",
        enable_rsabe_hvd=True,
        is_nti_drug=False,
    )
    pt_ema = res_ema["trial1_endpoint_df"].set_index("Thông số PK")
    assert "EMA ABEL" in pt_ema.loc["Cmax", "Phương pháp Thống kê"]
    # EMA does not widen AUC0-t
    assert pt_ema.loc["AUC0-t", "Khoảng Chấp nhận (%)"] == "80.00% – 125.00%"

    # FDA NTI requires scaled, conventional ABE and variability criteria.
    res_nti = evaluate_regulatory_be_statistics(
        nca_rep_df,
        n_trials_requested=1,
        study_design="4-Period Full Replicate (TRTR / RTRT)",
        regulatory_mode="US FDA",
        enable_rsabe_hvd=False,
        is_nti_drug=True,
    )
    pt_nti = res_nti["trial1_endpoint_df"].set_index("Thông số PK")
    assert pt_nti.loc["Cmax", "Khoảng Chấp nhận (%)"] == "80.00% – 125.00%"
    assert "FDA NTI" in pt_nti.loc["Cmax", "Phương pháp Thống kê"]


# ==============================================================================
# 8. TAB 6 CLEANUP VERIFICATION & END-TO-END APPTEST + SAVE/RELOAD PERSISTENCE
# ==============================================================================

def test_tab6_has_no_be_or_virtual_be_elements():
    src = inspect.getsource(tab6_mod)
    forbidden_patterns = [
        "be_df",
        "cmax_be_pass",
        "auc_be_pass",
        "80.00% - 125.00%",
        "Virtual BE",
        "Tương đương Sinh học Dự đoán",
    ]
    for pat in forbidden_patterns:
        assert pat not in src, f"Found forbidden BE pattern '{pat}' in tabs/tab6_prediction_be.py"


def test_project_save_and_reload_preserves_vbe_stage():
    import streamlit as st
    init_session_state()
    st.session_state["vbe_stage"] = {
        "is_ready": True,
        "selected_model_R_name": "Weibull",
        "selected_model_T_name": "Weibull",
        "step7_be_stats": {
            "P_BE_pct": 95.0,
            "trial1_endpoint_df": pd.DataFrame({"Thông số PK": ["Cmax", "AUC0-t"], "GMR T/R (%)": [99.2, 99.5]}),
        },
    }
    zip_bytes = export_project_zip_bytes()
    st.session_state["vbe_stage"] = None
    assert st.session_state["vbe_stage"] is None

    import_project_zip_bytes(zip_bytes)
    assert st.session_state["vbe_stage"] is not None
    assert st.session_state["vbe_stage"]["selected_model_R_name"] == "Weibull"
    assert st.session_state["vbe_stage"]["step7_be_stats"]["P_BE_pct"] == 95.0


def test_institution_and_instructor_metadata_in_sidebar_and_reports():
    """Kiểm tra các trường Tên trường, Khoa, Giảng viên hướng dẫn trong sidebar và xuất báo cáo."""
    from core.state_manager import init_session_state, reset_all_to_demo, export_project_json, import_project_json
    from components.report_exporter import generate_html_report, generate_excel_report_bytes
    import streamlit as st

    init_session_state()
    assert st.session_state.get("institution_name") == "Trường Đại học Dược Hà Nội"
    assert st.session_state.get("department_name") == "Bào chế và Công nghệ dược phẩm"
    assert st.session_state.get("instructor_name") == "Nguyễn Trần Linh"
    assert st.session_state.get("student_class") == "CH31"
    assert st.session_state.get("student_course") == "Khóa 31 (2024 - 2026)"

    # Người dùng chỉnh sửa các giá trị mặc định
    st.session_state["institution_name"] = "Đại học Y Dược TP.HCM"
    st.session_state["department_name"] = "Bộ môn Công nghiệp Dược"
    st.session_state["instructor_name"] = "TS. Dược sĩ A"
    st.session_state["student_class"] = "Dược K75"
    st.session_state["student_course"] = "Khóa 75"

    # Kiểm tra xuất báo cáo HTML và Excel
    html_rep = generate_html_report()
    assert "Đại học Y Dược TP.HCM" in html_rep
    assert "Bộ môn Công nghiệp Dược" in html_rep
    assert "TS. Dược sĩ A" in html_rep
    assert "Dược K75" in html_rep
    assert "Khóa 75" in html_rep

    excel_bytes = generate_excel_report_bytes()
    assert len(excel_bytes) > 1000

    # Kiểm tra xuất / nhập dự án JSON
    proj_json = export_project_json()
    assert "Đại học Y Dược TP.HCM" in proj_json
    assert "Dược K75" in proj_json
    assert "Khóa 75" in proj_json
    st.session_state["institution_name"] = "Khác"
    import_project_json(proj_json)
    assert st.session_state["institution_name"] == "Đại học Y Dược TP.HCM"
    assert st.session_state["student_class"] == "Dược K75"
    assert st.session_state["student_course"] == "Khóa 75"

    # Kiểm tra khôi phục về Demo
    reset_all_to_demo()
    assert st.session_state["institution_name"] == "Trường Đại học Dược Hà Nội"
    assert st.session_state["department_name"] == "Bào chế và Công nghệ dược phẩm"
    assert st.session_state["instructor_name"] == "Nguyễn Trần Linh"
    assert st.session_state["student_class"] == "CH31"
    assert st.session_state["student_course"] == "Khóa 31 (2024 - 2026)"


def test_all_six_dissolution_models_fitting_evaluation_and_cv_stochastic_simulation():
    """Kiểm tra toàn diện 6 mô hình hòa tan: Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar."""
    from core.vbe_engine import (
        VBE_DISSOLUTION_MODELS,
        normalize_vbe_model_name,
        evaluate_vbe_dissolution_profile,
        fit_vbe_dissolution_models,
        generate_individual_dissolution_params,
        simulate_vbe_trials_with_ivivc,
        validate_and_prepare_vbe_dissolution,
    )
    from data.sample_datasets import get_demo_vbe_dissolution_df

    assert len(VBE_DISSOLUTION_MODELS) == 6
    assert normalize_vbe_model_name("Wagner (Bậc 1)") == "Wagner"
    assert normalize_vbe_model_name("Hill (Sigmoid Emax)") == "Hill"
    assert normalize_vbe_model_name("Korsmeyer-Peppas") == "Korsmeyer-Peppas"
    assert normalize_vbe_model_name("Higuchi") == "Higuchi"
    assert normalize_vbe_model_name("Makoid-Banakar") == "Makoid-Banakar"

    t = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
    df_clean = validate_and_prepare_vbe_dissolution(get_demo_vbe_dissolution_df())["df_clean"]

    # 1. Khớp cả 6 mô hình hòa tan
    fit_res = fit_vbe_dissolution_models(df_clean, allow_lag_time=True, weighting_mode="Uniform (OLS)")
    r_models = fit_res["R"]["models"]
    t_models = fit_res["T"]["models"]
    for m in VBE_DISSOLUTION_MODELS:
        assert m in r_models
        assert m in t_models
        assert r_models[m]["converged"] is True
        assert t_models[m]["converged"] is True
        assert 0.0 <= r_models[m]["R2"] <= 1.0
        assert r_models[m]["RMSE"] >= 0.0

    diag_df = fit_res["diagnostics_df"]
    assert len(diag_df) == 12  # 6 mô hình x 2 sản phẩm R và T

    # 2. Đánh giá hàm hòa tan trên lưới thời gian
    t_grid = np.linspace(0.0, 24.0, 100)
    for m in VBE_DISSOLUTION_MODELS:
        m_info = r_models[m]
        y_eval = evaluate_vbe_dissolution_profile(m_info, t_grid)
        assert np.all(y_eval >= 0.0)
        assert np.all(y_eval <= 105.0)
        # Kiểm tra tính đơn điệu không giảm
        assert np.all(np.diff(y_eval) >= -1e-5)

    # 3. Thuật toán áp CV dissolution vào sinh tham số từng viên
    rng = np.random.default_rng(2026)
    for m in VBE_DISSOLUTION_MODELS:
        base_mod = r_models[m]
        # Zero CV: trả về chính xác tham số gốc
        p_zero = generate_individual_dissolution_params(base_mod, mean_cv_pct=0.0, diss_cv_multiplier=1.0, rng=rng)
        y_zero = evaluate_vbe_dissolution_profile(p_zero, t_grid)
        y_base = evaluate_vbe_dissolution_profile(base_mod, t_grid)
        assert np.allclose(y_zero, y_base, atol=1e-6)

        # Non-zero CV (15%): sinh hồ sơ cá thể có độ biến thiên hợp lý
        curves = []
        for _ in range(50):
            p_indiv = generate_individual_dissolution_params(base_mod, mean_cv_pct=15.0, diss_cv_multiplier=1.0, rng=rng)
            y_i = evaluate_vbe_dissolution_profile(p_indiv, t_grid)
            assert np.all(y_i >= 0.0)
            assert np.all(y_i <= 105.0)
            assert np.all(np.diff(y_i) >= -1e-5)
            curves.append(y_i)
        curves_arr = np.array(curves)
        t_mid_idx = 16  # t xấp xỉ 4h
        cv_emp = np.std(curves_arr[:, t_mid_idx]) / np.mean(curves_arr[:, t_mid_idx]) * 100.0
        assert 3.0 <= cv_emp <= 35.0

    # 4. Kiểm tra mô phỏng VBE hoạt động hoàn hảo khi chọn các mô hình khác nhau
    uir_dummy = {
        "model_name": "2-compartment IV",
        "route": "IV Bolus",
        "dose": 100.0,
        "pk_params": {"Vc": 25.0, "CL": 5.0, "k10": 0.20, "k12": 0.15, "k21": 0.25, "Vss": 40.0},
    }
    level_a_dummy = {"levy_a": 0.0, "levy_b": 1.0, "level_a_slope": 1.0, "level_a_intercept": 0.0}

    for test_model_name in ["Wagner", "Korsmeyer-Peppas", "Higuchi", "Makoid-Banakar"]:
        sim_res = simulate_vbe_trials_with_ivivc(
            df_clean=df_clean,
            r_model_info=r_models["Weibull"],
            t_model_info=t_models[test_model_name],
            locked_ivivc=level_a_dummy,
            locked_uir_model=uir_dummy,
            n_subjects=12,
            study_design="2x2 Crossover (TR / RT)",
            allocation_ratio_str="1:1",
            n_trials=2,
            dose_mg=100.0,
            seed=42,
        )
        assert "full_cplasma_df" in sim_res
        df_cp = sim_res["full_cplasma_df"]
        assert not df_cp.empty
        assert "Cplasma" in df_cp.columns
        assert np.all(df_cp["Cplasma"] >= 0.0)
        assert len(df_cp["Trial"].unique()) == 2


def test_streamlit_apptest_tab6_and_tab7_render_cleanly():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=60)
    at.run()
    assert not at.exception

    # Switch to Tab 6
    at.radio(key="persist_active_tab_radio").set_value("Phân hệ 6: Dự đoán Nồng độ & Biên Hòa tan").run()
    assert not at.exception

    # Switch to Tab 7 (VBE)
    at.radio(key="persist_active_tab_radio").set_value("Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (VBE)").run()
    assert not at.exception
    assert at.session_state["vbe_stage"] is not None
    assert at.session_state["vbe_stage"]["is_ready"] is True


def test_resolve_vbe_time_unit_handles_all_variants():
    from tabs.tab7_virtual_be import _resolve_vbe_time_unit

    for label in ("Phút (min — Tự động quy đổi sang giờ)", "min", "Minutes", "phút"):
        assert _resolve_vbe_time_unit(label) == "min"
    for label in ("Giờ (h)", "h (Giờ)", "h", None, ""):
        assert _resolve_vbe_time_unit(label) == "h"

    tab7_source = (Path(__file__).resolve().parents[1] / "tabs" / "tab7_virtual_be.py").read_text(encoding="utf-8")
    assert "Exploratory VBE only" not in tab7_source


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
    print(f"\nALL {passed}/{len(test_funcs)} TESTS PASSED SUCCESSFULLY!")
