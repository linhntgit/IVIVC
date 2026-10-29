import sys
import unittest
from pathlib import Path
import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.be_planning import plan_be_sample_size


class PlanningTests(unittest.TestCase):
    def test_exact_integration_against_independent_monte_carlo(self):
        result = plan_be_sample_size(24, 80, 95, 20)
        rng = np.random.default_rng(49)
        se = np.sqrt(np.log1p(.2 ** 2) * 2 / 24)
        estimates = rng.normal(np.log(.95), se, 300000)
        halfwidth = stats.t.ppf(.95, 22) * se * np.sqrt(rng.chisquare(22, 300000) / 22)
        passed = (estimates - halfwidth > np.log(.8)) & (estimates + halfwidth < np.log(1.25))
        self.assertAlmostEqual(result['power_pct'], passed.mean() * 100, delta=.3)

    def test_target_cv_dropout_and_allocation(self):
        base = plan_be_sample_size(24, 80, 95, 20)
        higher = plan_be_sample_size(24, 90, 95, 20)
        self.assertEqual(base['required_completers'], 20)
        self.assertEqual(higher['required_completers'], 26)
        self.assertFalse(higher['adequate'])
        inflated = plan_be_sample_size(24, 90, 95, 20, dropout_pct=20)
        self.assertEqual(inflated['recommended_recruits'], 34)
        self.assertLess(inflated['power_pct'], higher['power_pct'])
        unequal = plan_be_sample_size(24, 90, 95, 20, allocation='2:1')
        self.assertEqual(unequal['recommended_recruits'] % 3, 0)
        self.assertGreaterEqual(unequal['required_completers'], higher['required_completers'])

    def test_parallel_needs_more_and_no_false_scaled_recommendation(self):
        cross = plan_be_sample_size(24, 90, 95, 20)
        parallel = plan_be_sample_size(24, 90, 95, 20, study_design='Parallel')
        self.assertGreater(parallel['required_completers'], cross['required_completers'])
        self.assertFalse(plan_be_sample_size(24, 80, 95, 20, study_design='4-Period Full Replicate')['supported'])
        self.assertFalse(plan_be_sample_size(24, 80, 95, 20, scaled=True)['supported'])
        self.assertFalse(plan_be_sample_size(24, 80, 95, 20, allocation='bad')['supported'])
        self.assertIsNone(plan_be_sample_size(24, 90, 130, 20)['required_completers'])
        self.assertFalse(plan_be_sample_size(6, 80, 100, 1)['adequate'])

    def test_ui_target_and_project_roundtrip(self):
        from streamlit.testing.v1 import AppTest
        from core.state_manager import export_project_json, import_project_json
        import streamlit as st
        app = AppTest.from_file('app.py', default_timeout=60).run()
        app.radio(key='persist_active_tab_radio').set_value(
            'Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (VBE)').run()
        self.assertFalse(app.exception)
        app.number_input(key='ui_vbe_target_power').set_value(90.).run()
        app.number_input(key='ui_vbe_expected_gmr').set_value(97.).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['vbe_target_power_pct'], 90.)
        self.assertEqual(app.session_state['vbe_expected_gmr_pct'], 97.)
        st.session_state['vbe_target_power_pct'] = 90.
        st.session_state['vbe_expected_gmr_pct'] = 97.
        st.session_state['vbe_planning_cv_pct'] = 25.
        st.session_state['vbe_planning_endpoint'] = 'AUC0-t'
        snapshot = export_project_json()
        st.session_state['vbe_target_power_pct'] = 80.
        import_project_json(snapshot)
        self.assertEqual(st.session_state['vbe_target_power_pct'], 90.)
        self.assertEqual(st.session_state['vbe_planning_endpoint'], 'AUC0-t')


if __name__ == '__main__':
    unittest.main()
