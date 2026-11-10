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


if __name__ == '__main__':
    unittest.main()
