"""Deterministic audit regression; reference construction in fixtures/README.md."""
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.vbe_engine import (_replicate_fda_statistics, _fda_scaled_upper_bound,
                             evaluate_regulatory_be_statistics)
from core.metrics import compute_nca_parameters
from core.state_manager import _serialize_item, _deserialize_item


class AuditRegression(unittest.TestCase):
    def reference(self):
        df = pd.read_csv(Path(__file__).parent / 'fixtures' / 'replicate_contrasts.csv')
        df['ln_val'] = np.log(df['PK'])
        return df

    def test_sequence_adjusted_reference(self):
        result = _replicate_fda_statistics(self.reference(), require_test_repeats=True)
        self.assertEqual(result['n_complete_subjects'], 6)
        self.assertEqual(result['dof'], 4)
        self.assertAlmostEqual(result['diff_log'], .1, places=10)
        self.assertAlmostEqual(result['se_diff'], np.sqrt(.01 / 6), places=10)
        self.assertAlmostEqual(result['s_wr2'], .18, places=10)
        self.assertAlmostEqual(result['s_wt2'], .02, places=10)

    def test_howe_reference_bounds(self):
        args = (.1, np.sqrt(.01 / 6), .18, 4, 4)
        self.assertAlmostEqual(_fda_scaled_upper_bound(*args), -.04794992726701823, places=12)
        self.assertAlmostEqual(_fda_scaled_upper_bound(*args, nti=True), -.0728758505722811, places=12)
        # A positive plug-in scaled criterion must never become a pass.
        self.assertGreater(_fda_scaled_upper_bound(.5, .1, .18, 4, 4), 0)
        self.assertTrue(np.isnan(_fda_scaled_upper_bound(.1, .1, 0, 4, 4)))

    def test_missing_test_repeat_excludes_subject_from_nti(self):
        frame = self.reference().iloc[1:]
        self.assertEqual(_replicate_fda_statistics(frame, require_test_repeats=True)['n_complete_subjects'], 5)

    def test_ema_annex_ii_incomplete_full_replicate(self):
        data = pd.read_csv(Path(__file__).parent / 'fixtures' / 'ema_annex_ii_dataset_i.csv')
        self.assertEqual(data.groupby('subject').size().value_counts().to_dict(), {4: 69, 3: 6, 2: 2})
        frame = data.rename(columns={'subject': 'Subject', 'period': 'Period', 'sequence': 'Sequence',
                                     'treatment': 'Treatment', 'PK': 'Cmax'})
        frame = frame.assign(Trial=1, Tmax=np.nan, **{'AUC0-t': np.nan, 'AUC0-inf': np.nan})
        for hvd, limits in ((False, '80.00% – 125.00%'), (True, '71.23% – 140.40%')):
            with self.subTest(hvd=hvd):
                results = evaluate_regulatory_be_statistics(
                    frame, 1, '4-Period Full Replicate (TRTR / RTRT)', regulatory_mode='EMA',
                    enable_rsabe_hvd=hvd,
                )
                endpoint = results['trial1_endpoint_df'].set_index('Thông số PK').loc['Cmax']
                self.assertEqual(endpoint['GMR T/R (%)'], 115.66)
                self.assertEqual(endpoint['90% CI Cận Dưới (%)'], 107.11)
                self.assertEqual(endpoint['90% CI Cận Trên (%)'], 124.89)
                self.assertEqual(endpoint['CV_wR (%)'], 46.96)
                self.assertEqual(endpoint['Số cá thể replicate hợp lệ'], 73)
                self.assertEqual(endpoint['Khoảng Chấp nhận (%)'], limits)
                self.assertEqual(endpoint['Kết luận Chỉ tiêu'], 'PASS (ĐẠT)')
                diagnostics = results['trial1_outliers']['Cmax']
                self.assertTrue(diagnostics['has_outliers'])
                self.assertEqual(len(diagnostics['sensitivity_df']), 2)

    def test_terminal_phase_not_fabricated(self):
        result = compute_nca_parameters([0, 1, 2], [0, 1, 2])
        self.assertTrue(np.isnan(result['lambda_z']))
        # Two post-peak points cannot establish a terminal regression.
        result = compute_nca_parameters([0, 1, 2, 3], [0, 3, 2, 1])
        self.assertTrue(np.isnan(result['lambda_z']))

    def test_nca_rejects_duplicate_times(self):
        with self.assertRaises(ValueError):
            compute_nca_parameters([0, 1, 1], [0, 2, 1])

    def test_project_types_roundtrip(self):
        self.assertIs(_deserialize_item(_serialize_item(True)), True)
        a = np.array(['R', 'T'])
        np.testing.assert_array_equal(_deserialize_item(_serialize_item(a)), a)
        frame = pd.DataFrame({'value': [1., 2.]}, index=['a', 'b'])
        pd.testing.assert_frame_equal(_deserialize_item(_serialize_item(frame)), frame)

    def test_ir_mr_endpoints_and_nti_diagnostics(self):
        frame = self.reference()
        frame['Trial'] = 1
        frame['Tmax'] = 1.
        for col in ['Cmax', 'AUC0-t', 'AUC0-inf']:
            frame[col] = frame['PK']
        common = dict(n_trials_requested=1,
                      study_design='4-Period Full Replicate (TRTR / RTRT)',
                      regulatory_mode='US FDA', is_nti_drug=True)
        ir = evaluate_regulatory_be_statistics(frame, dosage_form_type='Immediate-Release (IR)', **common)
        mr = evaluate_regulatory_be_statistics(frame, dosage_form_type='Modified-Release (MR)', **common)
        self.assertEqual(ir['primary_endpoints'], ['Cmax', 'AUC0-t'])
        self.assertEqual(mr['primary_endpoints'], ['Cmax', 'AUC0-t', 'AUC0-inf'])

    def test_iv_does_not_invent_predose_zero(self):
        result = compute_nca_parameters([1, 2, 3, 4], [8, 4, 2, 1], is_iv=True)
        self.assertAlmostEqual(result['AUC_0_t'], 10.5)

    def test_level_bc_latex_symbols_valid_katex(self):
        from core.ivivc import fit_level_bc_models
        x = np.array([10.0, 30.0, 60.0])
        y = np.array([1.2, 3.4, 5.6])
        res_b = fit_level_bc_models(x, y, x_symbol="MDT_vitro", y_symbol="MRT_oral")
        for m_name, m_info in res_b["models"].items():
            lat = m_info["formula_latex"]
            self.assertNotIn(r"\text{MRT_oral}", lat)
            self.assertIn(r"\mathrm{MRT}_{\mathrm{oral}}", lat)
            self.assertIn(r"\mathrm{MDT}_{\mathrm{vitro}}", lat)

        res_c = fit_level_bc_models(x, y, x_symbol="%Fdiss(4h)", y_symbol="Cmax")
        for m_name, m_info in res_c["models"].items():
            lat = m_info["formula_latex"]
            self.assertNotIn(r"\text{%Fdiss(4h)}", lat)
            self.assertIn(r"C_{\max}", lat)
            self.assertIn(r"\%F_{\mathrm{diss}}", lat)

    def test_c1_mrt_iv_alias_and_consistency(self):
        from core.pk_models import convert_macro_to_micro
        res = convert_macro_to_micro([(7.0, 0.8), (3.0, 0.15)], dose=100.0)
        self.assertIn("MRT", res)
        self.assertIn("MRT_iv", res)
        self.assertTrue(np.isfinite(res["MRT"]))
        self.assertAlmostEqual(res["MRT"], res["MRT_iv"], places=12)

    def test_c2_three_comp_subject_uir_grid_exact(self):
        from core.vbe_engine import _evaluate_subject_uir_grid
        vc_pop, k10_pop = 10.0, 0.25
        locked = {
            "n_comp": 3,
            "dose": 100.0,
            "pk_params": {
                "Vc": vc_pop,
                "k10": k10_pop,
                "k12": 0.4,
                "k21": 0.2,
                "k13": 0.15,
                "k31": 0.05,
            },
        }
        cl_f, vc_f = 1.4, 1.2
        t_grid = np.linspace(0.0, 250.0, 25001)
        u_grid = _evaluate_subject_uir_grid(locked, t_grid, cl_factor=cl_f, vc_factor=vc_f)
        self.assertAlmostEqual(u_grid[0], 1.0 / (vc_pop * vc_f), places=10)
        trap_fn = getattr(np, "trapezoid", None) or getattr(np, "trapz")
        auc_num = float(trap_fn(u_grid, t_grid))
        auc_exact = 1.0 / (vc_pop * k10_pop * cl_f)
        self.assertAlmostEqual(auc_num, auc_exact, delta=0.01 * auc_exact)

        locked_macro = {
            "n_comp": 3,
            "dose": 100.0,
            "pk_params": {"Vc": 10.0, "k10": 0.25},
            "macro_pairs": [(50.0, 1.2), (30.0, 0.3), (20.0, 0.05)],
        }
        u_fb = _evaluate_subject_uir_grid(locked_macro, np.array([0.0, 10.0]), cl_factor=1.0, vc_factor=1.0)
        expected_fb_10 = 0.5 * np.exp(-12.0) + 0.3 * np.exp(-3.0) + 0.2 * np.exp(-0.5)
        self.assertAlmostEqual(u_fb[0], 1.0, places=10)
        self.assertAlmostEqual(u_fb[1], expected_fb_10, places=10)

    def test_m1_m2_superposition_zero_terminal_and_ref_dose(self):
        from core.convolution import simulate_multiple_dose_superposition
        res_zero = simulate_multiple_dose_superposition(
            t_single=np.array([0.0, 1.0, 2.0, 4.0, 8.0]),
            c_single=np.array([0.0, 5.0, 3.0, 1.0, 0.0]),
            dose_single=100.0,
            dose_maint=100.0,
            dose_load=100.0,
            tau=12.0,
            n_doses=4,
        )
        self.assertTrue(np.all(np.isfinite(res_zero["c_multi"])))
        self.assertTrue(np.isfinite(res_zero["Cmax_last"]))
        self.assertTrue(np.isfinite(res_zero["Cmin_last"]))
        self.assertTrue(np.isfinite(res_zero["AUC_tau_last"]))

        res_pos = simulate_multiple_dose_superposition(
            t_single=np.array([0.0, 1.0, 2.0]),
            c_single=np.array([0.0, 2.0, 3.0]),
            dose_single=100.0,
            dose_maint=100.0,
            dose_load=100.0,
            tau=12.0,
            n_doses=4,
        )
        self.assertTrue(np.isnan(res_pos["AUC_tau_last"]))

        res_scaled = simulate_multiple_dose_superposition(
            t_single=np.array([0.0, 1.0, 2.0, 4.0, 8.0]),
            c_single=np.array([0.0, 5.0, 3.0, 1.0, 0.0]),
            dose_single=200.0,
            dose_maint=100.0,
            dose_load=100.0,
            tau=12.0,
            n_doses=4,
        )
        self.assertAlmostEqual(res_scaled["Cmax_last"], 0.5 * res_zero["Cmax_last"], places=6)

    def test_m3_oral_compartmental_weighting_active(self):
        from core.pk_models import fit_oral_compartmental_model
        t = np.array([0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 24.0])
        c_true = 15.0 * (np.exp(-0.2 * t) - np.exp(-1.5 * t))
        c_noisy = np.array([0.0, 3.8, 6.2, 10.5, 9.8, 6.4, 4.8, 3.0, 1.4, 0.12])
        self.assertEqual(len(c_true), len(c_noisy))
        r1 = fit_oral_compartmental_model(t, c_noisy, n_comp=1, use_tlag=False, weighting="1")
        r2 = fit_oral_compartmental_model(t, c_noisy, n_comp=1, use_tlag=False, weighting="1/Y")
        r3 = fit_oral_compartmental_model(t, c_noisy, n_comp=1, use_tlag=False, weighting="1/Y^2")
        self.assertNotAlmostEqual(r1["ka"], r3["ka"], places=3)
        self.assertNotAlmostEqual(r1["gof"]["WSS"], r2["gof"]["WSS"], places=4)
        self.assertNotAlmostEqual(r2["gof"]["WSS"], r3["gof"]["WSS"], places=4)

    def test_d1_d2_d3_deconvolution_and_relative_f_flags(self):
        from core.pk_models import fit_single_reference_model
        from core.deconvolution import (
            wagner_nelson_deconvolution,
            modified_wagner_nelson_deconvolution,
            run_all_deconvolutions_for_formulation,
        )
        t_iv = np.array([0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0])
        c_iv = 10.0 * np.exp(-0.3 * t_iv)
        res_iv = fit_single_reference_model(
            t_iv, c_iv, n_comp=1, dose=100.0, route="Tiêm tĩnh mạch nhanh (IV Bolus)"
        )
        self.assertFalse(res_iv["is_relative_f"])
        self.assertFalse(res_iv["pk_params"]["is_relative_f"])

        t_sol = np.array([0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0, 24.0])
        c_sol = 8.0 * (np.exp(-0.2 * t_sol) - np.exp(-2.0 * t_sol))
        res_sol = fit_single_reference_model(
            t_sol, c_sol, n_comp=1, dose=100.0, route="Dung dịch uống đối chiếu (Oral Solution)"
        )
        self.assertTrue(res_sol["is_relative_f"])
        self.assertTrue(res_sol["pk_params"]["is_relative_f"])

        locked_2c = {
            "n_comp": 2,
            "dose": 100.0,
            "macro_pairs": [(6.0, 0.9), (4.0, 0.12)],
            "pk_params": {"n_comp": 2, "k10": 0.4, "k12": 0.3, "k21": 0.25, "Vc": 10.0, "CL": 4.0, "lambda_z": 0.12},
        }
        t_oral = np.array([0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 24.0])
        c_oral = 4.5 * (np.exp(-0.12 * t_oral) - np.exp(-0.9 * t_oral))
        df_oral = pd.DataFrame({"t": t_oral, "c": c_oral})
        nca_oral = compute_nca_parameters(t_oral, c_oral, dose=100.0)
        deconv_all = run_all_deconvolutions_for_formulation(df_oral, 100.0, locked_2c, nca_oral)
        wn = deconv_all["Wagner-Nelson (1 ngăn)"]
        self.assertTrue(wn["wn_multicomp_warning"])
        self.assertAlmostEqual(wn["ke_used"], 0.12, places=8)
        self.assertAlmostEqual(wn["v_used"], 4.0 / 0.12, places=8)

        wn_trunc = wagner_nelson_deconvolution(
            np.array([0.0, 1.0, 2.0, 4.0]),
            np.array([0.0, 4.0, 3.5, 2.5]),
            k10=0.2,
            vc=10.0,
            dose_oral=100.0,
            auc_0_inf=20.0,
        )
        self.assertTrue(wn_trunc["incomplete_absorption_warning"])

        mod_mm = modified_wagner_nelson_deconvolution(
            t_oral, c_oral, k10=0.2, vc=10.0, dose_oral=100.0, mode="michaelis_menten", km=None
        )
        self.assertTrue(mod_mm["km_is_heuristic_default"])

    def test_d4_d6_ivivc_effective_mapping_bounds_and_levels(self):
        from core.ivivc import (
            LEVEL_A_MODEL_NAMES,
            describe_effective_level_a_mapping,
            fit_level_a_models,
            build_level_b_correlation,
            build_level_d_correlation,
        )
        from core.dissolution import fit_all_dissolution_models

        eff = describe_effective_level_a_mapping(slope=0.9, intercept=5.0)
        self.assertTrue(eff["boundary_correction_applied"])
        self.assertAlmostEqual(eff["origin"], 5.0, places=8)
        self.assertAlmostEqual(eff["terminal_capped"], 95.0, places=8)

        x_low = np.array([10.0, 25.0, 45.0, 65.0, 85.0, 98.0])
        y_low = 35.0 * x_low / (30.0 + x_low)
        fit_low = fit_level_a_models(x_low, y_low)
        mm_params = fit_low["models"][LEVEL_A_MODEL_NAMES[4]]["params"]
        hill_params = fit_low["models"][LEVEL_A_MODEL_NAMES[6]]["params"]
        self.assertLess(mm_params["Vmax"], 50.0)
        self.assertLess(hill_params["Ymax"], 50.0)

        y_neg = 90.0 - 0.8 * x_low
        fit_neg = fit_level_a_models(x_low, y_neg)
        quad_neg = fit_neg["models"][LEVEL_A_MODEL_NAMES[1]]
        self.assertLess(quad_neg["r_value"], 0.0)

        diss_df1 = pd.DataFrame({"t": [0.0, 1.0, 2.0, 4.0, 8.0], "f": [0.0, 30.0, 60.0, 90.0, 99.0]})
        diss_df2 = pd.DataFrame({"t": [0.0, 1.0, 2.0, 4.0, 8.0], "f": [0.0, 15.0, 35.0, 65.0, 95.0]})
        dm1 = fit_all_dissolution_models(diss_df1)
        dm2 = fit_all_dissolution_models(diss_df2)

        lvl_b = build_level_b_correlation(
            selected_formulations=["F_fast", "F_slow"],
            diss_stage_by_form={"F_fast": {"mdt_info": {"MDT_vitro": 2.0}}, "F_slow": {"mdt_info": {"MDT_vitro": 4.0}}},
            oral_nca_by_form={"F_fast": {"MRT": 3.0, "Cmax": 12.0, "Tmax": 1.0}, "F_slow": {"MRT": 6.0, "Cmax": 6.0, "Tmax": 3.0}},
            mrt_iv=4.0,
        )
        self.assertTrue(lvl_b["has_nonpositive_mat"])
        self.assertIn("F_fast", lvl_b["nonpositive_mat_forms"])
        self.assertLess(lvl_b["df_level_b"]["MAT_vivo = MRT_oral - MRT_IV (h)"].iloc[0], 0.0)

        lvl_d = build_level_d_correlation(
            selected_formulations=["F_fast", "F_slow"],
            diss_stage_by_form={"F_fast": {"mdt_info": {"MDT_vitro": 2.0}}, "F_slow": {"mdt_info": {"MDT_vitro": 4.0}}},
            diss_models_by_form={
                "F_fast": dm1["models"][dm1["best_model_name"]],
                "F_slow": dm2["models"][dm2["best_model_name"]],
            },
            oral_nca_by_form={"F_fast": {"MRT": 3.0, "Cmax": 12.0, "Tmax": 1.0}, "F_slow": {"MRT": 6.0, "Cmax": 6.0, "Tmax": 3.0}},
            eval_time_h=6.0,
        )
        self.assertEqual(lvl_d["eval_time_h"], 6.0)
        self.assertEqual(lvl_d["diss_col_name"], "% Hòa tan tại 6h (%)")
        self.assertIn("% Hòa tan tại 6h (%)", lvl_d["df_level_d"].columns)

    def test_d7_d8_d9_d10_vbe_power_ema_abel_and_itt(self):
        from core.vbe_engine import (
            compute_power_tost,
            _analyze_endpoint_single_trial,
        )

        p_3p = compute_power_tost(
            n_subjects=18,
            cv_intra_pct=25.0,
            study_design="3-Period Partial Replicate (TRR / RTR / RRT)",
        )
        p_4p = compute_power_tost(
            n_subjects=18,
            cv_intra_pct=25.0,
            study_design="4-Period Full Replicate (TRTR / RTRT)",
        )
        self.assertLess(p_3p["power_pct"], p_4p["power_pct"])

        unbal = self.reference().iloc[1:].copy()
        unbal["Cmax"] = unbal["PK"]
        res_fda = _analyze_endpoint_single_trial(
            unbal,
            endpoint_col="Cmax",
            study_design="4-Period Full Replicate (TRTR / RTRT)",
            regulatory_mode="US FDA (ICH M13A / FDA Guidance)",
        )
        res_ema = _analyze_endpoint_single_trial(
            unbal,
            endpoint_col="Cmax",
            study_design="4-Period Full Replicate (TRTR / RTRT)",
            regulatory_mode="EU EMA (EMA Guideline / Method A)",
        )
        self.assertNotAlmostEqual(res_fda["CI90_lower_pct"], res_ema["CI90_lower_pct"], places=4)
        self.assertAlmostEqual(res_fda["CV_wR_pct"], res_ema["CV_wR_pct"], places=6)

        rows = []
        for idx, seq in enumerate(["TR", "TR", "TR", "RT", "RT", "RT"], start=1):
            subj = f"S{idx}"
            for per, trt in enumerate(seq, start=1):
                pk_val = 10.0 * (1.02 if (idx % 2 == 0) else 0.98) * (1.005 if trt == "T" else 0.995)
                rows.append(
                    {
                        "Trial": 1,
                        "Subject": subj,
                        "Sequence": seq,
                        "Period": per,
                        "Treatment": trt,
                        "Cmax": pk_val,
                        "AUC0-t": pk_val * 5.0,
                        "AUC0-inf": pk_val * 5.2,
                        "Tmax": 2.0,
                    }
                )
        df_itt = pd.DataFrame(rows)
        stats_itt = evaluate_regulatory_be_statistics(
            df_itt,
            n_trials_requested=2,
            study_design="2x2 Crossover (TR / RT)",
            dosage_form_type="Immediate-Release (IR)",
        )
        self.assertAlmostEqual(stats_itt["P_BE_pct"], 100.0, places=4)
        self.assertAlmostEqual(stats_itt["P_BE_itt_pct"], 50.0, places=4)
        self.assertIn("P_BE_itt_ci95_low", stats_itt)
        self.assertIn("P_BE_itt_ci95_high", stats_itt)
        self.assertTrue(np.isfinite(stats_itt["realized_cv_intra_cmax_pct"]))
        self.assertTrue(np.isfinite(stats_itt["realized_cv_intra_auc_pct"]))

    def test_section3_minor_fixes(self):
        from core.unit_converter import TIME_TO_HOURS
        from core.metrics import compute_gof_metrics, compute_f1_f2
        from core.dissolution import compute_mdt_vitro, fit_all_dissolution_models
        from core.pk_models import _compute_parameter_uncertainty

        self.assertEqual(TIME_TO_HOURS["day"], 24.0)

        y_obs = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
        y_pred = np.array([1.1, 1.9, 3.2, 3.8, 5.1, 5.9])
        gof = compute_gof_metrics(y_obs, y_pred, n_params=2)
        expected_r2_adj = 1.0 - (1.0 - gof["R2"]) * (6 - 1) / (6 - 2)
        self.assertAlmostEqual(gof["R2_adj"], expected_r2_adj, places=12)

        t_decay = np.array([0.5, 1.0, 2.0, 4.0, 6.0, 8.0])
        c_decay = 10.0 * np.exp(-0.5 * t_decay)
        nca_lin = compute_nca_parameters(t_decay, c_decay, is_iv=True, auc_method="linear")
        nca_log = compute_nca_parameters(t_decay, c_decay, is_iv=True, auc_method="lin-log")
        self.assertTrue(np.isfinite(nca_lin["C0_back_extrap"]))
        self.assertGreater(nca_lin["C0_back_extrap"], c_decay[0])
        self.assertLess(nca_log["AUC_0_t"], nca_lin["AUC_0_t"])

        f_mismatched = compute_f1_f2(
            np.array([0.0, 1.0, 2.0, 4.0]),
            np.array([0.0, 40.0, 88.0, 98.0]),
            np.array([0.0, 1.5, 3.0, 5.0]),
            np.array([0.0, 55.0, 92.0, 99.0]),
        )
        self.assertTrue(f_mismatched["interpolated"])
        self.assertFalse(f_mismatched["regulatory_valid_points"])
        self.assertTrue(len(f_mismatched["warning"]) > 0)

        mdt_dip = compute_mdt_vitro(np.array([0.0, 1.0, 2.0, 4.0]), np.array([0.0, 40.0, 39.2, 80.0]), monotone_tol=1.5)
        self.assertTrue(np.isfinite(mdt_dip["MDT_vitro"]))
        self.assertTrue(mdt_dip["monotonicity_adjusted"])
        mdt_drop = compute_mdt_vitro(np.array([0.0, 1.0, 2.0, 4.0]), np.array([0.0, 50.0, 40.0, 80.0]), monotone_tol=1.5)
        self.assertTrue(np.isnan(mdt_drop["MDT_vitro"]))

        diss_df = pd.DataFrame(
            {"t": [0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 12.0], "f": [0.0, 15.0, 28.0, 45.0, 68.0, 82.0, 91.0, 97.0]}
        )
        diss_fit = fit_all_dissolution_models(diss_df)
        kp_gof = diss_fit["models"]["Korsmeyer-Peppas"]["gof"]
        self.assertIn("AIC_full_curve", kp_gof)
        self.assertIn("n_fit_points", kp_gof)
        self.assertLess(kp_gof["n_fit_points"], len(diss_df))

        cov_corr = np.array([[1.0, 0.8], [0.8, 1.0]])
        unc = _compute_parameter_uncertainty(np.array([10.0, 0.5]), cov_corr, n_comp=1, dose=100.0, n_obs=10)
        diag = unc["identifiability_diag"]
        self.assertAlmostEqual(diag["condition_number"], 9.0, places=6)
        self.assertAlmostEqual(diag["singular_value_ratio"], 3.0, places=6)


if __name__ == '__main__':
    unittest.main()
