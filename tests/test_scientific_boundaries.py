import numpy as np
import pandas as pd
import pytest

from core.convolution import (
    evaluate_safe_space_specifications, run_external_validation,
    run_internal_validation, simulate_multiple_dose_superposition,
)
from core.dissolution import compute_mdt_vitro
from core.deconvolution import (loo_riegelman_deconvolution, numerical_deconvolution,
                                wagner_nelson_deconvolution)
from core.ivivc import build_level_c_correlations
from core.metrics import compute_nca_parameters
from core.pk_models import convert_macro_to_micro
from core.vbe_engine import compute_vbe_individual_nca


IVIVC = dict(use_levy_scaling=False, level_a_slope=1., level_a_intercept=0.,
             mean_F_bioavail=1., calibration_range=(0., 90.))
UIR = dict(dose=100., macro_pairs=[(10., .2)])


def test_validation_keeps_intended_set(monkeypatch):
    observed = pd.DataFrame({"t": [0., 1., 2.], "c": [0., 2., 1.]})
    duplicate = observed.assign(t=[0., 1., 1.])
    monkeypatch.setattr("core.convolution.predict_plasma_from_dissolution",
                        lambda **kwargs: {"Cmax_pred": 2., "AUC_0_t_pred": 2.5})
    internal = run_internal_validation(
        ["A", "B", "C"], dict(A=observed, B=observed, C=duplicate),
        {}, dict.fromkeys("ABC", {}), IVIVC, UIR)
    assert not internal["overall_pass"] and not internal["complete"]
    assert set(internal["excluded"]) == {"C"}
    assert internal["by_formulation"]["B"]["PE_AUC"] == 0
    external = run_external_validation(
        df_ext_diss_dict=dict(A=observed), df_ext_plasma_dict=dict(A=observed),
        selected_formulations=["absent", "A"], locked_ivivc=IVIVC, locked_uir_model=UIR)
    assert external["status_code"] == "INCOMPLETE"
    assert external["batch_name"] == "A"


def test_observed_nca_blq_positions():
    baseline = compute_nca_parameters(range(6), [0, 8, 4, 2, 1, .5])
    tail = compute_nca_parameters(range(7), [0, 8, 4, 2, 1, .5, .01], lloq=.1)
    assert tail["blq_times"] == [0., 6.]
    for key in ("AUC_0_t", "AUC_0_inf", "pct_AUC_extrap", "lambda_z"):
        assert tail[key] == baseline[key]
    middle = compute_nca_parameters(range(4), [0, 1, .01, .5], lloq=.1)
    assert middle["AUC_0_t"] == 1.25
    with pytest.raises(ValueError):
        compute_nca_parameters(range(3), [0, np.nan, 1])


def test_mdt_requires_positive_monotone_release():
    for fractions in ([0, 0, 0], [0, 70, 60]):
        assert np.isnan(compute_mdt_vitro([0, 1, 2], fractions)["MDT_vitro"])
    assert compute_mdt_vitro([0, 1, 2], [0, 50, 100])["MDT_vitro"] == 1


@pytest.mark.parametrize("n", [1, 2, 64])
def test_last_interval_matches_geometric_sum(n):
    k = np.log(2) / 48
    t = np.arange(0, 25, .05)
    tau = 12.
    result = simulate_multiple_dose_superposition(
        t, np.exp(-k*t), dose_load=120., tau=tau, n_doses=n)
    ratio = np.exp(-k*tau)
    peak = 1.2*ratio**(n-1) + (1-ratio**(n-1))/(1-ratio)
    assert result["Cmax_last"] == pytest.approx(peak)
    assert result["AUC_tau_last"] == pytest.approx(peak*(1-ratio)/k, rel=1e-6)
    assert result["converged"] == (n == 64)
    assert np.isfinite(result["Cmax_ss"]) == result["converged"]


def test_missing_terminal_phase_and_safe_space():
    md = simulate_multiple_dose_superposition([0, 1, 2], [0, 1, 2], n_doses=2)
    assert not md["converged"] and np.isnan(md["AUC_tau_last"])
    frame = pd.DataFrame([[0, 0, 0, 0], [1, 50, 50, 50], [4, 90, 90, 90]])
    assert evaluate_safe_space_specifications(frame, 100, IVIVC, UIR, True)["fda_pass"]
    assert not evaluate_safe_space_specifications(frame, 100, IVIVC, UIR)["evaluable"]
    frame.iloc[-1, -1] = 91
    assert not evaluate_safe_space_specifications(frame, 100, IVIVC, UIR, True)["evaluable"]
    frame.iloc[:, 1:] = 0
    with pytest.raises(ValueError, match="Cmax"):
        evaluate_safe_space_specifications(frame, 100, IVIVC, UIR, True)


def test_vbe_preserves_low_exposures():
    frame = pd.DataFrame(dict(Time=range(6), Cplasma=[0, .04, .02, .01, .005, .0025],
                              Trial=1, Subject="S1", Sequence="TR", Period=1, Treatment="T"))
    original = compute_vbe_individual_nca(frame, lloq=.001).iloc[0]
    scaled = compute_vbe_individual_nca(frame.assign(Cplasma=frame.Cplasma*.001),
                                        lloq=.000001).iloc[0]
    for endpoint in ("Cmax", "AUC0-t", "AUC0-inf"):
        assert scaled[endpoint] == pytest.approx(original[endpoint]*.001, rel=1e-10)


@pytest.mark.parametrize("kernel", [[(.1, .2)], [(.06, .9), (.04, .12)]])
def test_recover_amount_for_constant_input(kernel):
    # Constant input of 5 mg/h. Integrate the impulse response analytically.
    t = np.linspace(0, 8, 81)
    rate = 5.
    c = sum(rate*a*(-np.expm1(-k*t))/k for a, k in kernel)
    pk = convert_macro_to_micro([(100*a, k) for a, k in kernel], 100.)
    assert pk["CL"] == pytest.approx(1/sum(a/k for a, k in kernel))
    if len(kernel) == 1:
        model = wagner_nelson_deconvolution(t, c, pk["k10"], vc=pk["Vc"])
    else:
        model = loo_riegelman_deconvolution(t, c, pk["k10"], pk["k12"], pk["k21"], vc=pk["Vc"])
    np.testing.assert_allclose(model["A_abs"], rate*t, atol=.006, rtol=0)
    for penalty in (0., .02):
        result = numerical_deconvolution(t, c, kernel, tikhonov_lambda=penalty)
        np.testing.assert_allclose(result["A_abs"], rate*t, atol=1e-8, rtol=0)


def test_two_formulations_do_not_validate_level_c():
    models = {name: dict(model_name="Wagner", params=dict(kd=kd, Fmax=100., Tlag=0.))
              for name, kd in (("A", .5), ("B", 1.))}
    pk = {name: dict(Cmax=v, AUC_0_t=v*10, AUC_0_inf=v*12)
          for name, v in (("A", 2), ("B", 3))}
    result = build_level_c_correlations(list(models), models, pk, multi_times_h=[4.])
    row = result["df_multi_matrix"].iloc[0]
    assert row["Bậc tự do dư Cmax"] == 0
    assert "Chưa đủ dữ liệu" in row["Đánh giá Tương quan"]


def test_auto_spec_limits_clips_fmax_over_100_and_enforces_monotonicity():
    from tabs.tab6_prediction_be import build_auto_spec_limits_df

    t_grid = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0])
    weibull_over = dict(
        model_name="Weibull",
        params={"alpha": 7.5, "beta": 0.84, "Fmax": 100.05, "Tlag": 0.0},
    )
    mb_declining = dict(
        model_name="Makoid-Banakar",
        params={"k_MB": 80.0, "n": 0.8, "c": 0.15},
    )
    for model in (weibull_over, mb_declining):
        spec_df = build_auto_spec_limits_df(model, t_grid, delta_pct=12.0)
        assert list(spec_df.iloc[0]) == [0.0, 0.0, 0.0, 0.0]
        arr = spec_df.iloc[:, 1:4].to_numpy(dtype=float)
        assert np.all((arr >= 0.0) & (arr <= 100.0))
        assert np.all(np.diff(arr, axis=1) >= 0.0)
        assert np.all(np.diff(arr, axis=0) >= 0.0)
        res = evaluate_safe_space_specifications(spec_df, 100.0, IVIVC, UIR, validated=True)
        assert np.isfinite(res["diff_Cmax_pct"]) and np.isfinite(res["diff_AUC_pct"])


def test_safe_space_origin_row_and_demo_calibration_range(monkeypatch):
    import streamlit as st
    from core.state_manager import init_session_state
    from tabs.tab4_ivivc_levels import ensure_tab4_calculated
    from tabs.tab5_validation import ensure_tab5_validated
    from tabs.tab6_prediction_be import _compute_tab6_safe_space

    ivivc_pos_min = dict(IVIVC, calibration_range=(2.0, 95.0))
    frame_ok = pd.DataFrame([[0.0, 0.0, 0.0, 0.0], [1.0, 5.0, 10.0, 15.0], [8.0, 80.0, 85.0, 90.0]])
    assert evaluate_safe_space_specifications(frame_ok, 100.0, ivivc_pos_min, UIR, validated=True)["evaluable"]

    ivivc_narrow = dict(IVIVC, calibration_range=(15.0, 95.0))
    frame_low_t1 = pd.DataFrame([[0.0, 0.0, 0.0, 0.0], [1.0, 10.0, 20.0, 30.0], [8.0, 80.0, 85.0, 90.0]])
    assert not evaluate_safe_space_specifications(frame_low_t1, 100.0, ivivc_narrow, UIR, validated=True)["evaluable"]

    monkeypatch.setattr(st, "session_state", {})
    init_session_state()
    ensure_tab4_calculated()
    ensure_tab5_validated()
    _compute_tab6_safe_space()
    assert st.session_state["locked_ivivc_model"]["calibration_range"][0] == 0.0
    ss = st.session_state["tab6_safe_space_stage"]
    assert ss is not None and ss["evaluable"] is True and ss["fda_pass"] is True
