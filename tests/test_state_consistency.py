"""Regression checks for committed edits, provenance and project restoration."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from core.consistency import GROUPS, calculation, input_signature, stale_groups, session_cached
from core.state_manager import init_session_state, export_project_json, import_project_json

def edit(at, delta, index=0):
    states = at._tree.get_widget_states()
    widget = states.widgets.add()
    df_proto = at.dataframe[index].proto
    widget.id = df_proto.id
    widget.string_value = json.dumps(delta)
    if df_proto.form_id:
        for btn in at.button:
            if btn.proto.form_id == df_proto.form_id:
                sub = states.widgets.add()
                sub.id = btn.proto.id
                sub.bool_value = True
                break
    at._run(states)
    assert not at.exception, [e.message for e in at.exception]


def editor_app():
    return AppTest.from_string(f'''
import sys
sys.path.insert(0, {str(ROOT)!r})
import streamlit as st
import pandas as pd
from components.persistent_data_editor import render_persistent_editor
page = st.radio('Page', ['A', 'B'])
show = st.toggle('Help fullscreen', value=False)
if 'df' not in st.session_state:
    st.session_state['df'] = pd.DataFrame({{'x': [10., 20., 30.]}})
if page == 'A' and not show:
    render_persistent_editor('df', 'regression_editor', height=300)
''').run()


def test_editor_commits_once_and_survives_hidden_widget():
    at = editor_app()
    edit(at, {'edited_rows': {}, 'added_rows': [{'x': 40.}], 'deleted_rows': []})
    edit(at, {'edited_rows': {'0': {'x': 99.}}, 'added_rows': [], 'deleted_rows': []})
    edit(at, {'edited_rows': {}, 'added_rows': [], 'deleted_rows': [1]})
    assert at.session_state['df'].x.tolist() == [99., 30., 40.]
    at.radio[0].set_value('B').run()
    at.radio[0].set_value('A').run()
    at.toggle[0].set_value(True).run()
    at.toggle[0].set_value(False).run()
    assert at.session_state['df'].x.tolist() == [99., 30., 40.]


def test_invalid_edit_is_preserved_and_never_becomes_zero():
    at = editor_app()
    edit(at, {'edited_rows': {'0': {'x': None}}, 'added_rows': [], 'deleted_rows': []})
    assert at.session_state['df'].x.tolist() == [10., 20., 30.]
    assert pd.isna(at.session_state['_editor_draft_regression_editor'].iloc[0, 0])
    assert at.error and 'chưa hợp lệ' in at.error[0].value
    at.radio[0].set_value('B').run()
    at.radio[0].set_value('A').run()
    assert at.error
    edit(at, {'edited_rows': {'0': {'x': 88.}}, 'added_rows': [], 'deleted_rows': []})
    assert at.session_state['df'].iloc[0, 0] == 88.
    assert not at.error


def test_changed_input_invalidates_transitive_provenance(monkeypatch):
    monkeypatch.setattr(st, 'session_state', {})
    init_session_state()
    for group, (_, _, _, outputs) in GROUPS.items():
        st.session_state[outputs[0]] = {'result': 1}
    st.session_state['_calculation_versions'] = {g: input_signature(g) for g in GROUPS}
    assert stale_groups() == []
    st.session_state['df_iv'].iloc[0, 1] += 1
    assert {'iv', 'oral', 'ivivc', 'validation', 'single', 'multi', 'spec', 'vbe'} <= set(stale_groups())
    assert 'diss' not in stale_groups()


def test_memoization_tracks_inputs_and_does_not_stamp_failed_update(monkeypatch):
    monkeypatch.setattr(st, 'session_state', {'df_iv': pd.DataFrame({'t': [0.], 'c': [1.]})})
    calls = []
    @calculation('iv', memo=True)
    def compute():
        calls.append(1)
        st.session_state['iv_fit_stage'] = {'answer': len(calls)}
    compute(); compute()
    assert len(calls) == 1
    st.session_state['iv_dose'] = 200
    compute()
    assert len(calls) == 2
    @calculation('iv', memo=True)
    def unsuccessful():
        return
    st.session_state['iv_dose'] = 300
    unsuccessful()
    assert 'iv' in stale_groups()


def test_numerical_cache_uses_every_numerical_argument(monkeypatch):
    monkeypatch.setattr(st, 'session_state', {})
    calls = []
    def simulate(dose, seed, progress_callback=None):
        calls.append((dose, seed))
        return dose * seed
    cached = session_cached(simulate, ignore=('progress_callback',))
    assert cached(100, 42) == cached(100, 42, progress_callback=lambda: None)
    cached(200, 42); cached(200, 43)
    assert len(calls) == 3


def test_import_clears_real_widget_keys_and_omitted_results(monkeypatch):
    monkeypatch.setattr(st, 'session_state', {})
    init_session_state()
    payload = export_project_json()
    st.session_state['ui_tab1_dose'] = 777.
    st.session_state['ui_tab4_sel_forms'] = ['wrong project']
    st.session_state['vbe_stage'] = {'previous_project': True}
    import_project_json(payload)
    init_session_state()
    assert st.session_state['iv_dose'] == 100.
    assert 'ui_tab1_dose' not in st.session_state
    assert 'ui_tab4_sel_forms' not in st.session_state
    assert st.session_state['vbe_stage'] is None


def test_bad_project_formats_do_not_replace_current_data(monkeypatch):
    monkeypatch.setattr(st, 'session_state', {})
    init_session_state()
    baseline = export_project_json()
    payload = json.loads(baseline)
    payload['state']['iv_dose'] = 'abc'
    try:
        import_project_json(json.dumps(payload))
        assert False, 'A malformed dose must be rejected on import'
    except ValueError as exc:
        assert 'iv_dose' in str(exc) and 'không phải số' in str(exc)
    assert export_project_json() == baseline

    payload = json.loads(baseline)
    table = next(iter(payload['state']['df_ext_plasma_dict'].values()))
    table['data']['data'][0][1] = '19/11/2026'
    try:
        import_project_json(json.dumps(payload))
        assert False, 'A date in a concentration column must be rejected'
    except ValueError as exc:
        assert 'df_ext_plasma_dict' in str(exc) and 'Dòng 1' in str(exc)
    assert export_project_json() == baseline


def test_uploaded_file_does_not_overwrite_committed_edit():
    from data.sample_datasets import get_demo_iv_dataframe
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
    original = get_demo_iv_dataframe('IV Bolus')
    at.file_uploader(key='upload_tab1_iv').upload('reference.csv', original.to_csv(index=False).encode(), 'text/csv').run()
    at.button(key='apply_tab1_upload').click().run()
    edit(at, {'edited_rows': {'0': {'Nồng độ (mg/L)': 9.1234}}, 'added_rows': [], 'deleted_rows': []})
    assert at.session_state['df_iv'].iloc[0, 1] == 9.1234
    tabs = at.radio(key='persist_active_tab_radio').options
    at.radio(key='persist_active_tab_radio').set_value(tabs[2]).run()
    at.radio(key='persist_active_tab_radio').set_value(tabs[0]).run()
    assert not at.exception
    assert at.session_state['df_iv'].iloc[0, 1] == 9.1234


def test_sidebar_does_not_generate_reports_during_interaction(monkeypatch):
    import components.word_report_generator as word
    def forbidden():
        raise AssertionError('Reports must only be generated on demand')
    monkeypatch.setattr(word, 'generate_word_report_bytes', forbidden)
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
    at.toggle(key='ui_top_help_toggle').set_value(False).run()
    assert not at.exception


def test_changed_scalar_warns_until_result_matches_display():
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
    at.number_input(key='ui_tab1_dose').set_value(200.).run()
    assert at.session_state['iv_dose'] == 200.
    assert any('Kết quả cũ' in w.value for w in at.warning)
    assert at.button(key='prepare_export_report').disabled
    at.button(key='sync_calculations').click().run()
    assert not at.exception
    assert at.session_state['iv_fit_stage']['models'][at.session_state['selected_uir_comp']]['dose'] == 200.
    assert not any('Kết quả cũ' in w.value for w in at.warning)


def test_restore_project_updates_visible_widgets_and_export_snapshot():
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
    from core.state_manager import _serialize_item, EXPORTABLE_KEYS, CALCULATED_STAGE_KEYS
    payload = json.dumps({'state': {k: _serialize_item(at.session_state[k]) for k in EXPORTABLE_KEYS if k in at.session_state},
        'stages': {k: _serialize_item(at.session_state[k]) for k in CALCULATED_STAGE_KEYS if k in at.session_state},
        'calculation_versions': dict(at.session_state['_calculation_versions'])})
    at.number_input(key='ui_tab1_dose').set_value(777.).run()
    at.file_uploader(key='ui_load_project_json').upload('project.json', payload.encode(), 'application/json').run()
    at.button(key='btn_restore_json').click().run()
    assert not at.exception
    assert at.number_input(key='ui_tab1_dose').value == 100.
    at.selectbox(key='export_format_project').set_value('Dự án JSON').run()
    at.button(key='prepare_export_project').click().run()
    exported = json.loads(at.session_state['_export_project'][1])
    assert exported['state']['iv_dose'] == 100.
    at.number_input(key='ui_tab1_dose').set_value(200.).run()
    assert not at.get('download_button')


def test_vbe_shared_controls_cache_and_invalid_schedule():
    at = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=60).run()
    at.session_state['vbe_n_trials'] = 2
    at.radio(key='persist_active_tab_radio').set_value(at.radio(key='persist_active_tab_radio').options[6]).run()
    assert not at.exception
    sim_signature = at.session_state['_numerical_cache']['simulate_vbe_trials_with_ivivc'][0]
    assert '_export_vbe_excel' not in at.session_state
    alternate = at.selectbox(key='ui_vbe_reg_mode_s2').options[1]
    at.selectbox(key='ui_vbe_reg_mode_s2').set_value(alternate).run()
    assert not at.exception
    assert at.selectbox(key='ui_vbe_reg_mode_s7').value == alternate
    assert at.session_state['vbe_regulatory_mode'] == alternate
    assert at.session_state['_numerical_cache']['simulate_vbe_trials_with_ivivc'][0] == sim_signature
    at.text_input(key='ui_vbe_pk_sched').set_value('0, broken, 4').run()
    assert any('Mốc thứ 2 không phải số' in message.value for message in at.error)
    at.button(key='btn_vbe_run_s4').click().run()
    assert not at.exception
    assert at.error and not at.session_state['vbe_stage']['is_ready']
    assert at.button(key='prepare_export_report').disabled
    at.text_input(key='ui_vbe_pk_sched').set_value('0, 1, 2, 4, 8, 12, 24').run()
    at.button(key='btn_vbe_run_s4').click().run()
    assert not at.exception
    assert at.session_state['vbe_stage']['is_ready']
    at.button(key='prepare_vbe_excel').click().run()
    assert at.session_state['_export_vbe_excel'][1].startswith(b'PK')


if __name__ == '__main__':
    # Also runnable with the standard library in installations without pytest.
    from contextlib import ExitStack
    from unittest.mock import patch
    import inspect
    import logging
    logging.getLogger('streamlit.runtime.scriptrunner_utils.script_run_context').setLevel(logging.ERROR)

    class MonkeyPatch:
        def __init__(self, stack):
            self.stack = stack

        def setattr(self, obj, name, value):
            self.stack.enter_context(patch.object(obj, name, value))

    tests = [fn for name, fn in list(globals().items()) if name.startswith('test_') and callable(fn)]
    for test in tests:
        with ExitStack() as stack:
            test(**({'monkeypatch': MonkeyPatch(stack)} if 'monkeypatch' in inspect.signature(test).parameters else {}))
        print(f'PASS {test.__name__}', flush=True)
    print(f'{len(tests)}/{len(tests)} state consistency tests passed.')
