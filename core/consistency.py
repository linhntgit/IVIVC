"""Version calculation inputs independently of Streamlit widget lifetimes."""
import hashlib
import json
from functools import wraps

import streamlit as st

GROUPS = {
    'iv': ('Phân hệ 1', ['df_iv', 'iv_route', 'iv_dose', 'iv_t_inf', 'iv_use_tlag', 'iv_weighting', 'dose_unit', 'conc_unit', 'time_unit'], [], ['iv_fit_stage', 'locked_uir_model']),
    'oral': ('Phân hệ 2', ['df_oral_dict', 'oral_doses_dict', 'oral_lloq', 'deconv_tikhonov_lambda', 'locked_uir_model'], ['iv'], ['oral_nca_stage', 'deconv_stage', 'oral_comp_fit_stage']),
    'diss': ('Phân hệ 3', ['df_diss_dict'], [], ['calibration_dissolution_stage', 'locked_diss_models']),
    'ivivc': ('Phân hệ 4', ['ivivc_selected_formulations', 'ivivc_deconv_source', 'ivivc_use_levy_scaling', 'ivivc_response_mode', 'ivivc_use_tcutoff', 'ivivc_tcutoff_h', 'ivivc_auto_tcutoff', 'levy_scaling_model', 'level_a_corr_model', 'level_b_corr_model', 'level_c_corr_model', 'level_c_single_time', 'level_c_single_pk', 'level_c_multi_times', 'locked_diss_models', 'locked_uir_model'], ['oral', 'diss'], ['ivivc_stage', 'locked_ivivc_model']),
    'validation': ('Phân hệ 5', ['df_ext_diss_dict', 'df_ext_plasma_dict', 'ext_val_doses_dict', 'ext_selected_formulations', 'locked_ivivc_model', 'locked_uir_model'], ['ivivc'], ['validation_internal_stage', 'validation_external_stage']),
    'single': ('Phân hệ 6 — đơn liều', ['df_pred_diss', 'tab6_input_mode', 'tab6_weibull_alpha', 'tab6_weibull_beta', 'tab6_weibull_fmax', 'tab6_weibull_tlag', 'tab6_test_dose', 'tab6_ref_formulation', 'locked_ivivc_model', 'locked_uir_model'], ['ivivc'], ['tab6_single_dose_stage']),
    'multi': ('Phân hệ 6 — đa liều', ['tab6_md_maint_dose', 'tab6_md_load_dose', 'tab6_md_tau', 'tab6_md_n_doses', 'tab6_mec', 'tab6_mtc'], ['single'], ['tab6_multi_dose_stage']),
    'spec': ('Phân hệ 6 — biên hòa tan', ['df_spec_limits', 'tab6_test_dose', 'locked_ivivc_model', 'locked_uir_model'], ['validation'], ['tab6_safe_space_stage']),
    'vbe': ('Phân hệ 7', [], ['validation'], ['vbe_stage', 'vbe_sensitivity_df']),
}


def fingerprint(value):
    from core.state_manager import _serialize_item
    raw = json.dumps(_serialize_item(value), sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def input_signature(group):
    _, keys, parents, _ = GROUPS[group]
    if group == 'vbe':
        from core.state_manager import EXPORTABLE_KEYS
        keys = [k for k in EXPORTABLE_KEYS if k.startswith('vbe_') and k != 'vbe_error_bar_mode'] + ['df_vbe_diss', 'df_vbe_indiv_units']
    return fingerprint({'algorithm_version': 3 if group == 'vbe' else 2, 'inputs': {k: st.session_state.get(k) for k in keys},
                        'parents': {p: input_signature(p) for p in parents}})


def stale_groups():
    stamps = st.session_state.get('_calculation_versions', {})
    return [g for g, (_, _, _, outputs) in GROUPS.items()
            if st.session_state.get(outputs[0]) is not None
            and stamps.get(g) != input_signature(g)]


def calculation(group, *, memo=False):
    """Ensure functions refresh stale inputs; explicit calculations record provenance."""
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            stamps = st.session_state.setdefault('_calculation_versions', {})
            sig = input_signature(group)
            outputs = GROUPS[group][3]
            if memo and stamps.get(group) == sig and st.session_state.get(outputs[0]) is not None:
                return
            if fn.__name__.startswith('ensure_') and stamps.get(group) != sig:
                for key in outputs:
                    st.session_state[key] = {} if key in ('locked_diss_models', 'oral_comp_fit_stage') else None
            before = id(st.session_state.get(outputs[0]))
            result = fn(*args, **kwargs)
            if id(st.session_state.get(outputs[0])) != before:
                stamps[group] = input_signature(group)
            return result
        return wrapped
    return decorate


def session_cached(fn, *, ignore=()):
    """Reuse a numerical step only for identical explicit arguments, per session.

    Keep one entry per function to bound simulation memory. UI-only callbacks
    may be excluded; every numerical input remains part of the key.
    """
    @wraps(fn)
    def wrapped(*args, **kwargs):
        sig = fingerprint({'algorithm_version': 2, 'args': args, 'kwargs': {k: v for k, v in kwargs.items() if k not in ignore}})
        cache = st.session_state.setdefault('_numerical_cache', {})
        entry = cache.get(fn.__name__)
        if entry is not None and entry[0] == sig:
            return entry[1]
        result = fn(*args, **kwargs)
        cache[fn.__name__] = (sig, result)
        return result
    return wrapped


def invalidate_stale():
    """Refresh all previously calculated stale stages as one explicit action."""
    from tabs.tab1_iv_reference import ensure_tab1_fitted
    from tabs.tab2_oral_deconv import ensure_tab2_calculated
    from tabs.tab3_dissolution import ensure_tab3_fitted
    from tabs.tab4_ivivc_levels import ensure_tab4_calculated
    from tabs.tab5_validation import ensure_tab5_validated
    from tabs.tab6_prediction_be import _compute_tab6_single_dose, _compute_tab6_multi_dose, _compute_tab6_safe_space
    from tabs.tab7_virtual_be import run_full_vbe_pipeline
    refreshers = dict(zip(GROUPS, [ensure_tab1_fitted, ensure_tab2_calculated, ensure_tab3_fitted,
        ensure_tab4_calculated, ensure_tab5_validated, _compute_tab6_single_dose,
        _compute_tab6_multi_dose, _compute_tab6_safe_space, run_full_vbe_pipeline]))
    stale = stale_groups()
    previous = {key: st.session_state.get(key) for group in GROUPS for key in GROUPS[group][3]}
    versions = dict(st.session_state.get('_calculation_versions', {}))
    try:
        for group in stale:
            refreshers[group]()
        st.session_state.pop('_calculation_error', None)
    except Exception as exc:
        for key, value in previous.items():
            st.session_state[key] = value
        st.session_state['_calculation_versions'] = versions
        st.session_state['_calculation_error'] = f'Chưa cập nhật được kết quả: {exc}. Dữ liệu đã nhập được giữ nguyên; kết quả cũ vẫn cần cập nhật. Hãy kiểm tra đầu vào rồi thử lại.'


def render_consistency_status():
    pending = [k for k in st.session_state if k.startswith('_editor_invalid_') and st.session_state[k]]
    stale = stale_groups()
    vbe = st.session_state.get('vbe_stage')
    invalid_vbe = isinstance(vbe, dict) and not vbe.get('is_ready', False)
    if st.session_state.get('_calculation_error'):
        st.error(st.session_state['_calculation_error'])
    if invalid_vbe:
        st.error(st.session_state.get('_vbe_input_error') or 'Phân hệ 7 chưa có kết quả hợp lệ. Hãy kiểm tra dữ liệu ở bước 1 và nhấn Cập nhật & Chạy Chuỗi VBE.')
    if pending:
        st.error('Có ô trống hoặc giá trị không hợp lệ chưa được áp dụng. App vẫn sử dụng bảng hợp lệ gần nhất. Hãy sửa các ô được cảnh báo trong bảng hoặc chọn Hoàn tác dữ liệu chưa hợp lệ.')
    if stale:
        names = ', '.join(GROUPS[g][0] for g in stale)
        st.warning(f'Dữ liệu hiển thị đã thay đổi hoặc kết quả chưa được xác minh phiên bản đầu vào: {names}. Kết quả cũ đang hiển thị chưa đại diện cho dữ liệu hiện tại. Nhấn Cập nhật kết quả theo dữ liệu đang hiển thị để tính lại các kết quả liên quan. Không dùng kết luận cũ trước khi cập nhật.')
        st.button('🔄 Cập nhật kết quả theo dữ liệu đang hiển thị', key='sync_calculations', on_click=invalidate_stale, disabled=bool(pending))
    return bool(stale or pending or invalid_vbe or st.session_state.get('_calculation_error'))
