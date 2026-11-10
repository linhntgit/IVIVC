"""
Unit tests for the Modified Wagner-Nelson deconvolution method and its integration.
"""

import numpy as np
import pandas as pd
import pytest

from core.deconvolution import (
    modified_wagner_nelson_deconvolution,
    wagner_nelson_deconvolution,
    run_all_deconvolutions_for_formulation,
)


@pytest.fixture
def sample_oral_data():
    t = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
    c = np.array([0.0, 1.5, 4.2, 7.8, 9.6, 8.9, 7.4, 5.1, 3.5, 1.6, 0.7, 0.15])
    return t, c


def test_modified_wagner_nelson_plateau_fat_monotonicity_and_bounds(sample_oral_data):
    t, c = sample_oral_data
    res = modified_wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=0.15,
        vc=10.0,
        dose_oral=100.0,
        mode="plateau_fat",
    )

    f_abs = res["pct_F_abs"]
    f_bio = res["pct_F"]
    r_in = res["R_in"]

    # Monotonicity check
    diffs = np.diff(f_abs)
    assert np.all(diffs >= -1e-6), f"F_abs must be monotonic non-decreasing, got diffs: {diffs}"

    # Boundary checks
    assert f_abs[0] == pytest.approx(0.0, abs=1e-5)
    assert np.all((f_abs >= 0.0) & (f_abs <= 100.0 + 1e-5))
    assert f_abs[-1] == pytest.approx(100.0, abs=1e-3)

    # Input rate non-negative
    assert np.all(r_in >= 0.0)

    # Cutoff time detected
    assert "t_cutoff" in res
    assert 2.0 <= res["t_cutoff"] <= 24.0

    # Step dataframe
    step_df = res["step_df"]
    assert isinstance(step_df, pd.DataFrame)
    assert len(step_df) == len(t)
    assert not step_df.isna().any().any()


def test_modified_wagner_nelson_two_compartment_feathering(sample_oral_data):
    t, c = sample_oral_data
    res = modified_wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=0.15,
        vc=10.0,
        dose_oral=100.0,
        mode="two_compartment_feathering",
        k12=0.45,
        k21=0.32,
    )

    f_abs = res["pct_F_abs"]
    diffs = np.diff(f_abs)
    assert np.all(diffs >= -1e-6)
    assert f_abs[0] == pytest.approx(0.0, abs=1e-5)
    assert np.all((f_abs >= 0.0) & (f_abs <= 100.0 + 1e-5))

    # Verify Xp/Vc is present in step_df
    step_df = res["step_df"]
    assert "Xp(t) / Vc (mg/L)" in step_df.columns
    assert "Hiệu chỉnh phân bố Xp (mg)" in step_df.columns
    assert np.any(step_df["Xp(t) / Vc (mg/L)"] > 0)


def test_modified_wagner_nelson_michaelis_menten(sample_oral_data):
    t, c = sample_oral_data
    res = modified_wagner_nelson_deconvolution(
        t=t,
        c=c,
        k10=0.15,
        vc=10.0,
        dose_oral=100.0,
        mode="michaelis_menten",
        vmax=18.0,
        km=3.0,
    )

    f_abs = res["pct_F_abs"]
    diffs = np.diff(f_abs)
    assert np.all(diffs >= -1e-6)
    assert f_abs[0] == pytest.approx(0.0, abs=1e-5)
    assert np.all((f_abs >= 0.0) & (f_abs <= 100.0 + 1e-5))

    # Verify v_elim in step_df
    step_df = res["step_df"]
    assert "Tốc độ thải trừ v_elim (mg/h)" in step_df.columns
    assert "Lượng thải trừ tích lũy (mg)" in step_df.columns
    assert np.all(step_df["Tốc độ thải trừ v_elim (mg/h)"] >= 0)


def test_run_all_deconvolutions_returns_four_methods(sample_oral_data):
    t, c = sample_oral_data
    df_oral = pd.DataFrame({"Thời gian (h)": t, "Nồng độ (mg/L)": c})

    locked_uir = {
        "pk_params": {
            "k10": 0.15,
            "k12": 0.35,
            "k21": 0.28,
            "Vc": 10.0,
            "AUC_0_inf": 66.67,
        },
        "dose": 100.0,
        "macro_pairs": [(7.0, 0.70), (3.0, 0.12)],
    }

    nca_res = {
        "lambda_z": 0.15,
        "AUC_0_inf": 65.0,
    }

    all_res = run_all_deconvolutions_for_formulation(
        df_oral=df_oral,
        dose_oral=100.0,
        locked_uir_model=locked_uir,
        nca_res=nca_res,
    )

    expected_methods = [
        "Wagner-Nelson (1 ngăn)",
        "Wagner-Nelson hiệu chỉnh (Modified W-N)",
        "Loo-Riegelman (2 ngăn - Proost 1985)",
        "Giải chập Số học (Volterra - Tikhonov)",
    ]

    for m in expected_methods:
        assert m in all_res, f"Method '{m}' missing from deconvolution results!"
        mr = all_res[m]
        assert "pct_F_abs" in mr
        assert "R_in" in mr
        assert "step_df" in mr
        assert len(mr["pct_F_abs"]) == len(t)
