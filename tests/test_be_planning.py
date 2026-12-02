import sys
import unittest
from pathlib import Path
import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.be_planning import plan_be_sample_size
from core.be_rules import EMA_ABEL_THRESHOLD, decide_be, resolve_be_rule
from core.vbe_engine import STUDY_DESIGN_OPTIONS, _analyze_endpoint_single_trial, generate_study_design_schedule


FULL, PARTIAL = STUDY_DESIGN_OPTIONS[2:]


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
        self.assertTrue(plan_be_sample_size(24, 80, 95, 20, study_design=FULL)['supported'])
        self.assertFalse(plan_be_sample_size(24, 80, 95, 20, scaled=True)['supported'])
        self.assertFalse(plan_be_sample_size(24, 80, 95, 20, allocation='bad')['supported'])
        self.assertIsNone(plan_be_sample_size(24, 90, 130, 20)['required_completers'])
        self.assertFalse(plan_be_sample_size(6, 80, 100, 1)['adequate'])

    def test_replicate_abe_and_unequal_sequence_counts(self):
        results = [plan_be_sample_size(24, 80, 95, 30, study_design=design) for design in (PARTIAL, FULL)]
        self.assertGreater(results[1]['power_pct'], results[0]['power_pct'])
        self.assertEqual(results[0]['required_completers'] % 3, 0)
        self.assertEqual(results[1]['required_completers'] % 2, 0)
        unbalanced = plan_be_sample_size(25, 80, 95, 30, study_design=PARTIAL, allocation='2:1:1')
        schedule = generate_study_design_schedule(25, PARTIAL, '2:1:1')
        self.assertEqual(unbalanced['expected_sequence_counts'], schedule['sequence_counts'])
        self.assertLess(unbalanced['power_pct'], plan_be_sample_size(25, 80, 95, 30, study_design=PARTIAL)['power_pct'])

    def test_power_against_documented_powertost_examples(self):
        # Published package examples at fixed N. Monte Carlo estimates have sampling error.
        # https://cran.r-project.org/web/packages/PowerTOST/refman/PowerTOST.html
        cases = (
            (24, 95., 25., {}, 73.91155, 0.001),
            (29, 90., 40., dict(study_design=PARTIAL, scaled=True), 66.113, 0.8),
            (36, 90., 40., dict(study_design=PARTIAL, scaled=True, regulatory_mode='FDA'), 83.634, 0.8),
            (12, 97.5, 10., dict(study_design=FULL, nti=True, regulatory_mode='FDA'), 62.553, 0.8),
        )
        for n, gmr, cv, options, expected, tolerance in cases:
            with self.subTest(options=options):
                result = plan_be_sample_size(n, 80, gmr, cv, max_n=1, min_simulations=65536,
                                             max_simulations=65536, **options)
                self.assertAlmostEqual(result['power_pct'], expected, delta=tolerance)

    def test_scaled_search_rounding_and_confirmation(self):
        # PowerTOST sampleN.scABEL(CV=.30), using its default partial replicate design.
        abel = plan_be_sample_size(24, 80, 90, 30, study_design=PARTIAL, scaled=True)
        self.assertEqual(abel['required_completers'], 54)
        self.assertGreaterEqual(abel['required_power'][1], 80)
        self.assertLess(abel['previous_block_power'][0], 80)
        fda = plan_be_sample_size(24, 80, 95, 40, study_design=PARTIAL, dropout_pct=20,
                                  scaled=True, regulatory_mode='FDA')
        self.assertGreaterEqual(fda['required_completers'], 24)
        self.assertEqual(fda['recommended_recruits'] % 3, 0)
        self.assertGreaterEqual(fda['recommended_recruits'] * .8, fda['required_completers'])
        self.assertIsNotNone(fda['power_ci95'])

    def test_thresholds_and_ema_nti_endpoint_rules(self):
        abel = resolve_be_rule(PARTIAL, 'EMA', 'Cmax', hvd=True)
        self.assertFalse(decide_be(abel, 0., .02, 25, EMA_ABEL_THRESHOLD**2, 23)['scaled'])
        self.assertTrue(decide_be(abel, 0., .02, 25, (EMA_ABEL_THRESHOLD + .00001)**2, 23)['scaled'])
        self.assertAlmostEqual(float(decide_be(abel, 0., .02, 25, .8**2, 23)['hi']), 143.19, places=2)
        self.assertEqual(resolve_be_rule(PARTIAL, 'EMA', 'AUC0-t', hvd=True).limits, (80, 125))
        rsabe = resolve_be_rule(FULL, 'FDA', 'AUC0-t', hvd=True)
        self.assertFalse(decide_be(rsabe, 0., .02, 25, .293999**2, 23)['scaled'])
        self.assertTrue(decide_be(rsabe, 0., .02, 25, .294**2, 23)['scaled'])
        self.assertFalse(decide_be(rsabe, 0., .02, 25)['evaluable'])
        cmax = plan_be_sample_size(24, 80, 95, 20, study_design=FULL, nti=True)
        auc = plan_be_sample_size(24, 80, 95, 20, study_design=FULL, nti=True, endpoint='AUC0-t')
        narrow_cmax = plan_be_sample_size(24, 80, 95, 20, study_design=FULL, nti=True, ema_nti_cmax=True)
        self.assertGreater(cmax['power_pct'], auc['power_pct'])
        self.assertEqual(narrow_cmax['power_pct'], auc['power_pct'])

    def test_fda_nti_requires_all_conditions_and_evaluable_repeats(self):
        rule = resolve_be_rule(FULL, 'FDA', 'Cmax', nti=True)
        common = (rule, 0., .02, 28, .01, 28)
        self.assertTrue(decide_be(*common, .01, 28)['passed'])
        excessive = decide_be(*common, .07, 28)
        self.assertLess(excessive['scaled_ucb'], 0)
        self.assertGreater(excessive['sd_ratio_ucl'], 2.5)
        self.assertFalse(excessive['passed'])
        self.assertFalse(decide_be(rule, .10, .01, 28, .003, 28, .003, 28)['passed'])
        self.assertFalse(decide_be(rule, 0., .15, 28, 1., 28, 1., 28)['passed'])

        for design in (PARTIAL, FULL):
            with self.subTest(design=design):
                frame = generate_study_design_schedule(24, design)['schedule_df']
                if design == FULL:
                    frame = frame[~(frame['Treatment'].eq('T') & frame['Period'].ge(3))].copy()
                frame['Cmax'] = np.exp(np.random.default_rng(22).normal(0, .02, len(frame)))
                outcome = _analyze_endpoint_single_trial(frame, 'Cmax', design, 'FDA', is_nti_drug=True,
                                                         include_trial_diagnostics=False)
                self.assertFalse(outcome['evaluable'])
                self.assertFalse(outcome['pass_be'])

    def test_ui_replicate_planner_and_endpoint_specific_assumptions(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_string('''
from core.state_manager import init_session_state
from tabs.tab7_virtual_be import _render_power_planner
init_session_state()
_render_power_planner()
''', default_timeout=60).run()
        app.selectbox(key='ui_vbe_be_mode').set_value('NTI').run()
        self.assertTrue(any('FDA NTI yêu cầu full replicate' in warning.value for warning in app.warning))
        self.assertFalse(app.metric)
        app.selectbox(key='ui_vbe_design').set_value(FULL).run()
        app.button(key='btn_apply_rec_n').click().run()
        self.assertEqual(app.session_state['vbe_n_subjects'], 18)
        authority = app.selectbox(key='ui_vbe_reg_mode_plan')
        authority.set_value(authority.options[1]).run()
        self.assertTrue(any('80.00–125.00%' in item.value for item in app.caption))
        app.checkbox(key='ui_vbe_ema_nti_cmax').check().run()
        self.assertTrue(any('90.00–111.11%' in item.value for item in app.caption))
        app.number_input(key='ui_vbe_expected_gmr').set_value(97.).run()
        app.selectbox(key='ui_vbe_planning_endpoint').set_value('AUC0-t').run()
        self.assertEqual(app.number_input(key='ui_vbe_expected_gmr').value, 95.)
        app.selectbox(key='ui_vbe_planning_endpoint').set_value('Cmax').run()
        self.assertEqual(app.number_input(key='ui_vbe_expected_gmr').value, 97.)
        self.assertFalse(app.exception)

    def test_ui_target_and_project_roundtrip(self):
        from streamlit.testing.v1 import AppTest
        from core.state_manager import export_project_json, import_project_json
        import streamlit as st
        app = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py', default_timeout=60).run()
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
        st.session_state['vbe_ema_nti_cmax'] = True
        st.session_state['vbe_planning_scenarios'] = {'Cmax': {'vbe_expected_gmr_pct': 98.}}
        snapshot = export_project_json()
        st.session_state['vbe_target_power_pct'] = 80.
        import_project_json(snapshot)
        self.assertEqual(st.session_state['vbe_target_power_pct'], 90.)
        self.assertEqual(st.session_state['vbe_planning_endpoint'], 'AUC0-t')
        self.assertTrue(st.session_state['vbe_ema_nti_cmax'])
        self.assertEqual(st.session_state['vbe_planning_scenarios']['Cmax']['vbe_expected_gmr_pct'], 98.)


if __name__ == '__main__':
    unittest.main()
