"""Regression for artificial absorption-rate impulses in Tab 5 convolution."""

import unittest

import numpy as np

import pandas as pd

from core.convolution import predict_plasma_from_dissolution
from core.dissolution import evaluate_dissolution_model
from core.ivivc import build_levy_plot_and_level_a, physical_absorption_fraction
from core.vbe_engine import (
    fit_vbe_dissolution_models,
    simulate_vbe_trials_with_ivivc,
    validate_and_prepare_vbe_dissolution,
)


class AbsorptionRateContinuityTest(unittest.TestCase):
    def test_positive_ivivc_intercept_preserves_mass_without_join_impulse(self):
        uir = {"dose": 100.0, "macro_pairs": [(10.0, 0.25)]}
        dissolution = {"model_name": "Weibull", "params": {"alpha": 4.0, "beta": 1.2, "Fmax": 100.0, "Tlag": 0.0}}
        for levy_a in (0.0, 0.2, 0.6):
            for dt in (0.01, 0.005):
                ivivc = {
                    "use_levy_scaling": True, "levy_a": levy_a, "levy_b": 1.0,
                    "level_a_slope": 0.85, "level_a_intercept": 12.0,
                    "mean_F_bioavail": 0.8,
                }
                prediction = predict_plasma_from_dissolution(
                    ivivc, uir, dose_oral=100.0,
                    diss_model_info=dissolution, dt_fine=dt,
                )
                t = prediction["t_grid"]
                rate = prediction["R_in_grid"]
                amount = prediction["A_abs_grid"]
                self.assertTrue(np.all(np.isfinite(rate)))
                self.assertTrue(np.all(rate >= 0))
                self.assertAlmostEqual(np.sum(rate) * dt, amount[-1], places=8)
                self.assertLessEqual(amount[-1], 80.0 + 1e-8)
                self.assertAlmostEqual(rate[0], 0.0)
                self.assertTrue(np.all(np.diff(amount) >= -1e-10))
                # The early intercept must not be compressed into a narrow
                # artificial release peak; maximum rate is stable with dt.
                self.assertLess(np.max(rate), 25.0)
                self.assertGreater(t[np.argmax(rate)], levy_a + 0.3)

    def test_zero_intercept_and_grid_convergence(self):
        uir = {"dose": 100.0, "macro_pairs": [(10.0, 0.25)]}
        dissolution = {"model_name": "Weibull", "params": {"alpha": 4.0, "beta": 1.2, "Fmax": 95.0, "Tlag": 0.0}}
        ivivc = {"use_levy_scaling": False, "level_a_slope": 0.85,
                 "level_a_intercept": 0.0, "mean_F_bioavail": 0.8}
        predictions = [predict_plasma_from_dissolution(
            ivivc, uir, diss_model_info=dissolution, dt_fine=dt,
            t_sample_eval=np.array([0., .5, 1., 2., 4., 8., 12., 24., 36.])
        ) for dt in (0.02, 0.01, 0.005)]
        for prediction in predictions:
            self.assertAlmostEqual(np.sum(prediction["R_in_grid"]) *
                                   (prediction["t_grid"][1] - prediction["t_grid"][0]),
                                   prediction["A_abs_grid"][-1], places=7)
            self.assertTrue(np.all(prediction["R_in_grid"] >= 0))
            self.assertTrue(np.all(np.isfinite(prediction["c_pred_grid"])))
        np.testing.assert_allclose(predictions[1]["c_pred_sample"],
                                   predictions[2]["c_pred_sample"], rtol=0.02, atol=0.002)

    def test_first_order_input_matches_analytic_one_compartment_pk(self):
        # A(t)=D*(1-exp(-ka*t)); UIR(t)=exp(-ke*t)/V.
        # Analytic convolution: C(t)=D/V*ka/(ka-ke)*(exp(-ke*t)-exp(-ka*t)).
        ka, ke, dose, volume = 0.6, 0.2, 100.0, 10.0
        t_sample = np.array([0., .5, 1., 2., 4., 8., 12., 24.])
        result = predict_plasma_from_dissolution(
            {"use_levy_scaling": False, "level_a_slope": 1.0,
             "level_a_intercept": 0.0, "mean_F_bioavail": 1.0},
            {"dose": dose, "macro_pairs": [(dose / volume, ke)]},
            dose_oral=dose,
            diss_model_info={"model_name": "Wagner (Bậc 1)",
                             "params": {"kd": ka, "Fmax": 100.0, "Tlag": 0.0}},
            t_sample_eval=t_sample, dt_fine=0.005,
        )
        expected = dose / volume * ka / (ka - ke) * (
            np.exp(-ke * t_sample) - np.exp(-ka * t_sample))
        np.testing.assert_allclose(result["c_pred_sample"], expected, atol=0.015, rtol=0.006)

    def test_nonlinear_level_a_monotonicity_and_terminal_fraction(self):
        dissolution = {"model_name": "Wagner (Bậc 1)",
                       "params": {"kd": 0.8, "Fmax": 100.0, "Tlag": 0.0}}
        uir = {"dose": 100.0, "macro_pairs": [(10.0, 0.25)]}
        # The positive intercept is a regression offset, not drug absorbed at t=0.
        models = (
            ({"model_code": "quadratic", "params": {"b0": 8., "b1": .6, "b2": .002}}, 88.),
            ({"model_code": "michaelis_menten", "params": {"Vmax": 100., "Km": 25.}}, 80.),
        )
        for model, terminal in models:
            result = predict_plasma_from_dissolution(
                {"use_levy_scaling": False, "level_a_reg": model,
                 "mean_F_bioavail": .85}, uir, diss_model_info=dissolution)
            amount = result["A_abs_grid"]
            self.assertAlmostEqual(amount[0], 0.)
            self.assertTrue(np.all(np.diff(amount) >= -1e-10))
            self.assertTrue(np.all(result["R_in_grid"] >= 0.))
            self.assertAlmostEqual(np.sum(result["R_in_grid"]) * .01, amount[-1], places=8)
            self.assertAlmostEqual(amount[-1], terminal * .85, delta=.05)

    def test_negative_levy_intercept_does_not_create_time_zero_bolus(self):
        # Negative regression offsets in the Levy plot imply a nonzero
        # in-vitro-equivalent dissolution fraction at oral dose time zero.
        # That extrapolation is not evidence for a systemic bolus at t=0.
        result = predict_plasma_from_dissolution(
            {"use_levy_scaling": True, "levy_a": -.5, "levy_b": 1.0,
             "level_a_slope": .85, "level_a_intercept": 12.,
             "mean_F_bioavail": .8},
            {"dose": 100., "macro_pairs": [(10., .25)]},
            diss_model_info={"model_name": "Wagner (Bậc 1)",
                             "params": {"kd": .5, "Fmax": 100., "Tlag": 0.}},
            dt_fine=.005,
        )
        self.assertGreater(result["initial_dissolution_pct"], 20.)
        self.assertEqual(result["R_in_grid"][0], 0.)
        # A fast real first-order release can have a high initial rate.
        # The signature of a numerical impulse is its 1/dt dependence;
        # a smooth rate should barely vary over the first two fine bins.
        self.assertLess(np.max(result["R_in_grid"]), 50.)
        self.assertLess(abs(result["R_in_grid"][1] - result["R_in_grid"][2]), 1.)
        self.assertAlmostEqual(np.sum(result["R_in_grid"]) * .005,
                               result["A_abs_grid"][-1], places=8)

    def test_full_release_above_100_pct_caps_terminal_without_early_saturation(self):
        model = {"model_code": "linear", "params": {"slope": 1., "intercept": 20.}}
        f_diss = np.linspace(0., 100., 101)
        pct = physical_absorption_fraction(f_diss, model)
        self.assertAlmostEqual(pct[0], 0.)
        self.assertAlmostEqual(pct[50], 50.)
        self.assertAlmostEqual(pct[-1], 100.)
        self.assertTrue(np.all(np.diff(pct) >= 0.))

    def test_external_observed_dissolution_no_initial_impulse(self):
        result = predict_plasma_from_dissolution(
            {"use_levy_scaling": False, "level_a_slope": .9,
             "level_a_intercept": 25., "mean_F_bioavail": .8},
            {"dose": 100., "macro_pairs": [(10., .25)]},
            t_vitro_obs=np.array([0., 1., 2., 4., 8., 12., 24.]),
            f_diss_obs=np.array([0., 10., 27., 55., 76., 90., 100.]),
        )
        self.assertAlmostEqual(result["A_abs_grid"][0], 0.)
        self.assertAlmostEqual(result["R_in_grid"][0], 0.)
        self.assertLess(result["R_in_grid"][1], 20.)
        self.assertTrue(np.all(result["R_in_grid"] >= 0.))
        self.assertAlmostEqual(.01 * np.sum(result["R_in_grid"]),
                               result["A_abs_grid"][-1], places=7)

    def test_dose_fraction_tcutoff_stops_absorption_and_skips_f_tb_multiplier(self):
        uir = {"dose": 100.0, "macro_pairs": [(10.0, 0.25)]}
        dissolution = {"model_name": "Wagner (Bậc 1)", "params": {"kd": 0.2, "Fmax": 100.0, "Tlag": 0.0}}
        t_cut = 8.0
        ivivc = {
            "ivivc_response_mode": "dose_fraction_tcutoff",
            "use_tcutoff": True,
            "tcutoff_h": t_cut,
            "use_levy_scaling": False,
            "level_a_slope": 0.90,
            "level_a_intercept": 0.0,
            "mean_F_bioavail": 0.65,
        }
        res = predict_plasma_from_dissolution(
            ivivc, uir, dose_oral=100.0, diss_model_info=dissolution,
            t_sample_eval=np.array([0.0, 2.0, 4.0, 8.0, 12.0, 24.0]), dt_fine=0.01,
        )
        t_grid = res["t_grid"]
        self.assertTrue(np.all(res["R_in_grid"][t_grid > (t_cut + 1e-9)] == 0.0))
        expected_f_8h = 0.90 * float(evaluate_dissolution_model(dissolution, np.array([t_cut]))[0]) / 100.0
        self.assertAlmostEqual(res["A_abs_grid"][-1], 100.0 * expected_f_8h, delta=0.1)
        # Must NOT multiply redundantly by mean_F_bioavail (= 0.65)
        self.assertAlmostEqual(res["F_predicted"], expected_f_8h, delta=1e-3)
        self.assertEqual(float(res["step_df"].loc[res["step_df"]["t_vivo lấy mẫu (h)"] == 12.0, "R_in,pred(t) (mg/h)"].iloc[0]), 0.0)

    def test_dose_fraction_tcutoff_recovers_window_and_reduces_auc_pe_vs_normalized(self):
        t_obs = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
        t_cut_true = 8.0
        f_perm = 0.90
        ke = 0.25
        uir = {"dose": 100.0, "macro_pairs": [(10.0, ke)]}
        kds = {"Fast": 0.45, "Med": 0.20, "Slow": 0.09}
        diss_models = {
            name: {"model_name": "Wagner (Bậc 1)", "params": {"kd": kd, "Fmax": 100.0, "Tlag": 0.0}, "t_obs": t_obs}
            for name, kd in kds.items()
        }
        deconv_by_form = {}
        f_true_by_form = {}
        for name, dm in diss_models.items():
            f_diss_eff = evaluate_dissolution_model(dm, np.minimum(t_obs, t_cut_true))
            pct_f = f_perm * f_diss_eff
            f_est = float(pct_f[-1] / 100.0)
            pct_f_abs = 100.0 * pct_f / max(pct_f[-1], 1e-9)
            deconv_by_form[name] = {
                "t": t_obs,
                "pct_F": pct_f,
                "pct_F_abs": pct_f_abs,
                "F_estimated": f_est,
            }
            f_true_by_form[name] = f_est

        forms = ["Slow", "Med", "Fast"]
        res_norm_default = build_levy_plot_and_level_a(forms, deconv_by_form, diss_models, use_levy_scaling=False)
        res_norm_explicit = build_levy_plot_and_level_a(
            forms, deconv_by_form, diss_models, use_levy_scaling=False,
            response_mode="normalized_f_abs", use_tcutoff=False,
        )
        self.assertAlmostEqual(res_norm_default["level_a_slope"], res_norm_explicit["level_a_slope"], places=10)
        self.assertGreater(res_norm_default["f_bio_spread"], 0.30)

        res_tcut = build_levy_plot_and_level_a(
            forms, deconv_by_form, diss_models, use_levy_scaling=False,
            response_mode="dose_fraction_tcutoff", use_tcutoff=True, auto_tcutoff=True,
        )
        self.assertLessEqual(abs(res_tcut["tcutoff_h"] - t_cut_true), 1.0)
        self.assertGreater(res_tcut["level_a_reg"]["R2"], 0.99)

        locked_norm = {
            "use_levy_scaling": False,
            "level_a_reg": res_norm_explicit["level_a_reg"],
            "level_a_slope": res_norm_explicit["level_a_slope"],
            "level_a_intercept": res_norm_explicit["level_a_intercept"],
            "mean_F_bioavail": res_norm_explicit["mean_F_bioavail"],
            "ivivc_response_mode": "normalized_f_abs",
            "use_tcutoff": False,
        }
        locked_tcut = {
            "use_levy_scaling": False,
            "level_a_reg": res_tcut["level_a_reg"],
            "level_a_slope": res_tcut["level_a_slope"],
            "level_a_intercept": res_tcut["level_a_intercept"],
            "mean_F_bioavail": res_tcut["mean_F_bioavail"],
            "ivivc_response_mode": "dose_fraction_tcutoff",
            "use_tcutoff": True,
            "tcutoff_h": res_tcut["tcutoff_h"],
        }

        pe_f_norm = []
        pe_f_tcut = []
        for name, dm in diss_models.items():
            p_n = predict_plasma_from_dissolution(locked_norm, uir, dose_oral=100.0, diss_model_info=dm)
            p_t = predict_plasma_from_dissolution(locked_tcut, uir, dose_oral=100.0, diss_model_info=dm)
            f_true = f_true_by_form[name]
            pe_f_norm.append(abs(p_n["F_predicted"] - f_true) / f_true * 100.0)
            pe_f_tcut.append(abs(p_t["F_predicted"] - f_true) / f_true * 100.0)

        self.assertLess(np.mean(pe_f_tcut), 3.0)
        self.assertGreater(np.mean(pe_f_norm), 15.0)

    def test_vbe_dose_fraction_tcutoff_stops_absorption_and_skips_f_tb(self):
        t_obs = np.array([0.0, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0])
        mean_pct = 100.0 * (1.0 - np.exp(-0.15 * t_obs))
        df_raw = pd.DataFrame({
            "Time": t_obs,
            "R Mean (%)": mean_pct,
            "R CV (%)": [0.0] + [3.0] * (len(t_obs) - 1),
            "R n": [12] * len(t_obs),
            "T Mean (%)": mean_pct,
            "T CV (%)": [0.0] + [3.0] * (len(t_obs) - 1),
            "T n": [12] * len(t_obs),
        })
        df_clean = validate_and_prepare_vbe_dissolution(df_raw, time_unit="h")["df_clean"]
        fit_res = fit_vbe_dissolution_models(df_clean, allow_lag_time=False, weighting_mode="Uniform (OLS)")
        r_mod = fit_res["R"]["models"]["Wagner"]
        t_mod = fit_res["T"]["models"]["Wagner"]
        uir_dummy = {
            "model_name": "2-compartment IV",
            "route": "IV Bolus",
            "dose": 100.0,
            "pk_params": {"Vc": 25.0, "CL": 5.0, "k10": 0.20, "k12": 0.15, "k21": 0.25, "Vss": 40.0},
        }
        common_kwargs = dict(
            df_clean=df_clean,
            r_model_info=r_mod,
            t_model_info=t_mod,
            locked_uir_model=uir_dummy,
            n_subjects=4,
            study_design="2x2 Crossover (TR / RT)",
            allocation_ratio_str="1:1",
            n_trials=1,
            dose_mg=100.0,
            cv_inter_pct=0.0,
            cv_intra_pct=0.0,
            cv_intra_R_pct=0.0,
            cv_intra_T_pct=0.0,
            diss_cv_multiplier=0.0,
            residual_error_cv_pct=0.0,
            seed=2026,
        )
        ivivc_cut6_f50 = {
            "ivivc_response_mode": "dose_fraction_tcutoff",
            "use_tcutoff": True,
            "tcutoff_h": 6.0,
            "use_levy_scaling": False,
            "levy_a": 0.0,
            "levy_b": 1.0,
            "level_a_slope": 0.90,
            "level_a_intercept": 0.0,
            "mean_F_bioavail": 0.50,
        }
        ivivc_cut6_f95 = {**ivivc_cut6_f50, "mean_F_bioavail": 0.95}
        ivivc_cut24_f50 = {**ivivc_cut6_f50, "tcutoff_h": 24.0}

        cp_cut6_f50 = simulate_vbe_trials_with_ivivc(locked_ivivc=ivivc_cut6_f50, **common_kwargs)["full_cplasma_df"]
        cp_cut6_f95 = simulate_vbe_trials_with_ivivc(locked_ivivc=ivivc_cut6_f95, **common_kwargs)["full_cplasma_df"]
        cp_cut24_f50 = simulate_vbe_trials_with_ivivc(locked_ivivc=ivivc_cut24_f50, **common_kwargs)["full_cplasma_df"]

        # Mode %F(t) + T_cutoff must not multiply redundantly by mean_F_bioavail
        np.testing.assert_allclose(cp_cut6_f50["Cplasma"].values, cp_cut6_f95["Cplasma"].values, rtol=1e-7, atol=1e-9)

        # Before or at T_cutoff = 6h, concentrations match unrestricted 24h cutoff
        mask_le6 = cp_cut6_f50["Time"].values <= 6.0 + 1e-9
        np.testing.assert_allclose(
            cp_cut6_f50.loc[mask_le6, "Cplasma"].values,
            cp_cut24_f50.loc[mask_le6, "Cplasma"].values,
            rtol=1e-6,
            atol=1e-8,
        )
        # After T_cutoff = 6h, absorption halts so concentrations are strictly lower than 24h cutoff
        mask_ge12 = cp_cut6_f50["Time"].values >= 12.0 - 1e-9
        self.assertTrue(np.all(cp_cut6_f50.loc[mask_ge12, "Cplasma"].values < cp_cut24_f50.loc[mask_ge12, "Cplasma"].values * 0.95))


if __name__ == "__main__":
    unittest.main()
