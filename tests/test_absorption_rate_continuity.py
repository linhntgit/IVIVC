"""Regression for artificial absorption-rate impulses in Tab 5 convolution."""

import unittest

import numpy as np

from core.convolution import predict_plasma_from_dissolution
from core.ivivc import physical_absorption_fraction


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


if __name__ == "__main__":
    unittest.main()
