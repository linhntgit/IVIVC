"""
Phân hệ 7 (Tab 7): Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)
Quy trình 5 bước tuần tự tích hợp trực tiếp với Mô hình IVIVC Mức A (Level A IVIVC) và Hàm Đáp ứng Xung (UIR):
1. Dữ liệu & Đánh giá Hòa tan In Vitro của Thuốc Đối chiếu (R) và Thuốc Thử nghiệm (T):
   - 1.1: Nhập & Kiểm tra Dữ liệu Hòa tan In Vitro (R & T)
   - 1.2: Đánh giá Tương đồng Hòa tan bằng Hệ số f1 / f2 theo Chế độ Pháp quy (US FDA & EMA)
   - 1.3: Khớp Mô hình Động học Hòa tan Độc lập cho R và T (6 mô hình có ràng buộc vật lý)
2. Thiết kế Nghiên cứu Tương đương Sinh học Ảo (2x2 Crossover, Parallel, Full/Partial Replicate & Phân tách Biến thiên)
3. Mô phỏng Đường cong Nồng độ Huyết tương Cá thể C_plasma(t) thông qua Mô hình Level A IVIVC
4. Phân tích Dược động học Không ngăn Cá thể (Individual Noncompartmental Analysis - NCA)
5. Phân tích Thống kê Tương đương Sinh học Pháp quy (TOST 90% CI, EMA ABEL / FDA RSABE), Tính P(BE) Đa thử nghiệm & Báo cáo.
"""

import io
from typing import Dict, Any, List
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from core.consistency import calculation, session_cached, input_signature
from core.be_planning import plan_be_sample_size
from core.be_rules import BE_MODES, allocation_weights, get_design_sequences, normalize_be_mode, primary_be_endpoints
from core.input_validation import parse_number

from components.report_content import report_dataframe, report_plot
from components.persistent_data_editor import read_uploaded_file_raw, render_persistent_editor, validate_and_parse_uploaded_file
from components.plot_utils import style_plotly_figure
from components.table_glossary import get_column_config, render_table_glossary_popover
from components.math_display import (
    format_canvas_column_label,
    format_html_math_symbols,
    format_katex_math_symbols,
)
from components.tab7_help_content import (
    render_tab7_contextual_quick_bar,
    render_tab7_step1_popover,
    render_tab7_step2_popover,
    render_tab7_step3_popover,
    render_tab7_step4_popover,
    render_tab7_step5_popover,
)
from core.state_manager import bump_editor_version
from core.vbe_engine import (
    STUDY_DESIGN_OPTIONS,
    REGULATORY_AUTHORITIES,
    VBE_DISSOLUTION_MODELS,
    normalize_vbe_model_name,
    validate_and_prepare_vbe_dissolution,
    validate_vbe_individual_format,
    evaluate_regulatory_f1_f2,
    fit_vbe_dissolution_models,
    generate_study_design_schedule,
    check_ivivc_applicability,
    simulate_vbe_trials_with_ivivc,
    compute_vbe_individual_nca,
    evaluate_regulatory_be_statistics,
    run_vbe_sensitivity_grid,
)
from data.sample_datasets import get_demo_vbe_dissolution_df
from tabs.tab4_ivivc_levels import ensure_tab4_calculated
from tabs.tab5_validation import ensure_tab5_validated

# Changing a statistical rule need not refit or resimulate identical inputs.
evaluate_regulatory_f1_f2 = session_cached(evaluate_regulatory_f1_f2)
fit_vbe_dissolution_models = session_cached(fit_vbe_dissolution_models)
simulate_vbe_trials_with_ivivc = session_cached(simulate_vbe_trials_with_ivivc, ignore=('progress_callback',))
compute_vbe_individual_nca = session_cached(compute_vbe_individual_nca)
evaluate_regulatory_be_statistics = session_cached(evaluate_regulatory_be_statistics)


BE_MODE_LABELS = {"ABE": "ABE 80,00–125,00%", "HVD": "HVD (EMA ABEL / FDA RSABE)",
                  "NTI": "NTI theo EMA hoặc FDA", "Custom": "ABE với giới hạn tùy chỉnh"}
DOSAGE_TYPES = ["Modified-Release (MR / ER)", "Immediate-Release (IR / ICH M13A)"]
PK_ENDPOINTS = ["Cmax", "AUC0-t", "AUC0-inf"]
PLANNING_FIELDS = {
    "vbe_expected_gmr_pct": ("ui_vbe_expected_gmr", 95.),
    "vbe_planning_cv_pct": ("ui_vbe_planning_cv", 20.),
    "vbe_planning_cv_t_pct": ("ui_vbe_planning_cv_t", 20.),
    "vbe_planning_separate_cv": ("ui_vbe_planning_separate_cv", False),
}


def _resolve_vbe_time_unit(unit_label: Any) -> str:
    """Chuẩn hóa nhãn đơn vị thời gian hòa tan ở Phân hệ 7 sang 'min' hoặc 'h'."""
    norm = str(unit_label or "").strip().lower()
    return "min" if ("phút" in norm or "min" in norm) else "h"


def _parse_pk_sampling_times(text):
    times = []
    for position, token in enumerate(text.split(','), 1):
        if not token.strip():
            raise ValueError(f'Mốc thứ {position} đang để trống. Ví dụ lịch hợp lệ là 0, 0.5, 1.')
        try:
            times.append(parse_number(token))
        except ValueError as exc:
            raise ValueError(f'Mốc thứ {position} {exc}.') from exc
    if len(times) < 3 or min(times) < 0 or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Cần ít nhất 3 mốc không âm, tăng dần và không trùng nhau.')
    return times


def _sync_regulatory_widget(source):
    for target in ('ui_vbe_reg_mode_s2', 'ui_vbe_reg_mode_s7', 'ui_vbe_reg_mode_plan'):
        if target != source:
            st.session_state[target] = st.session_state[source]


def _vbe_be_options():
    state = st.session_state
    mode = normalize_be_mode(state.get('vbe_be_criteria_mode'), state.get('vbe_enable_rsabe_hvd'),
                             state.get('vbe_is_nti_drug'))
    return dict(enable_rsabe_hvd=mode == 'HVD', is_nti_drug=mode == 'NTI',
                ema_nti_cmax=bool(state.get('vbe_ema_nti_cmax', False)),
                theta_low=float(state.get('vbe_theta_low', 80.)) if mode == 'Custom' else 80.,
                theta_high=float(state.get('vbe_theta_high', 125.)) if mode == 'Custom' else 125.)


def _select_planning_endpoint():
    state = st.session_state
    previous = state.get('vbe_planning_endpoint', 'Cmax')
    endpoint = state['ui_vbe_planning_endpoint']
    scenarios = dict(state.get('vbe_planning_scenarios', {}))
    scenarios[previous] = {key: state.get(key, default) for key, (_, default) in PLANNING_FIELDS.items()}
    for key, (widget, default) in PLANNING_FIELDS.items():
        state[widget] = state[key] = scenarios.get(endpoint, {}).get(key, default)
    state['vbe_planning_scenarios'] = scenarios
    state['vbe_planning_endpoint'] = endpoint


def _current_power_plan(endpoint=None):
    state = st.session_state
    options = _vbe_be_options()
    active_endpoint = state.get('vbe_planning_endpoint', 'Cmax')
    endpoint = endpoint or active_endpoint
    assumptions = state if endpoint == active_endpoint else state['vbe_planning_scenarios'][endpoint]
    design = state.get('vbe_study_design', STUDY_DESIGN_OPTIONS[0])
    _, periods = get_design_sequences(design)
    return plan_be_sample_size(
        int(state.get('vbe_n_subjects', 24)),
        float(state.get('vbe_target_power_pct', 80.)),
        float(assumptions.get('vbe_expected_gmr_pct', 95.)),
        float(assumptions.get('vbe_planning_cv_pct', 20.)),
        float(state.get('vbe_dropout_pct', 0.)),
        design,
        state.get('vbe_allocation_ratio'),
        options['theta_low'], options['theta_high'],
        scaled=options['enable_rsabe_hvd'], nti=options['is_nti_drug'],
        ema_nti_cmax=options['ema_nti_cmax'], endpoint=endpoint,
        regulatory_mode=state.get('vbe_regulatory_mode', REGULATORY_AUTHORITIES[0]),
        cv_test_pct=(float(assumptions.get('vbe_planning_cv_t_pct', 20.))
                     if periods >= 3 and assumptions.get('vbe_planning_separate_cv') else None),
        seed=int(state.get('vbe_random_seed', 202607)),
    )


def _render_power_planner():
    state = st.session_state
    st.markdown("##### 2.1. Cỡ mẫu và power trước nghiên cứu")
    framework, study, criteria, dosage = st.columns(4)
    with framework:
        authority = state.get('vbe_regulatory_mode', REGULATORY_AUTHORITIES[0])
        state['vbe_regulatory_mode'] = st.selectbox(
            "Cơ quan quản lý", REGULATORY_AUTHORITIES,
            index=int('EMA' in authority.upper()), key='ui_vbe_reg_mode_plan',
            on_change=_sync_regulatory_widget, args=('ui_vbe_reg_mode_plan',),
        )
    with study:
        previous = state.get('vbe_study_design', STUDY_DESIGN_OPTIONS[0])
        design = st.selectbox("Thiết kế nghiên cứu", STUDY_DESIGN_OPTIONS,
                              index=STUDY_DESIGN_OPTIONS.index(previous) if previous in STUDY_DESIGN_OPTIONS else 0,
                              key='ui_vbe_design')
        if design != previous:
            if len(get_design_sequences(design)[0]) != len(get_design_sequences(previous)[0]):
                state['vbe_allocation_ratio'] = ':'.join(['1'] * len(get_design_sequences(design)[0]))
            state['vbe_study_design'] = design
    with criteria:
        prior_mode = normalize_be_mode(state.get('vbe_be_criteria_mode'), state.get('vbe_enable_rsabe_hvd'),
                                       state.get('vbe_is_nti_drug'))
        mode = st.selectbox("Tiêu chí BE", BE_MODES, index=BE_MODES.index(prior_mode),
                            format_func=BE_MODE_LABELS.get, key='ui_vbe_be_mode')
        state['vbe_be_criteria_mode'] = mode
        state['vbe_is_nti_drug'] = mode == 'NTI'
        state['vbe_enable_rsabe_hvd'] = mode == 'HVD'
    with dosage:
        dosage_type = state.get('vbe_dosage_form_type', DOSAGE_TYPES[0])
        state['vbe_dosage_form_type'] = st.selectbox(
            "Dạng bào chế", DOSAGE_TYPES, index=int(dosage_type.upper().startswith(('IR', 'IMMEDIATE'))),
            key='ui_vbe_dft',
        )

    if mode == 'NTI' and 'EMA' in state['vbe_regulatory_mode'].upper():
        state['vbe_ema_nti_cmax'] = st.checkbox(
            "Áp dụng khoảng 90,00–111,11% cho Cmax", value=state.get('vbe_ema_nti_cmax', False),
            key='ui_vbe_ema_nti_cmax',
            help="Chọn khi Cmax đặc biệt quan trọng đối với an toàn, hiệu quả hoặc theo dõi nồng độ thuốc.",
        )
    if mode == 'Custom':
        low, high = st.columns(2)
        state['vbe_theta_low'] = low.number_input("Cận dưới BE (%)", 50., 120.,
                                                  float(state.get('vbe_theta_low', 80.)), key='ui_vbe_theta_low')
        state['vbe_theta_high'] = high.number_input("Cận trên BE (%)", 80., 200.,
                                                    float(state.get('vbe_theta_high', 125.)), key='ui_vbe_theta_high')

    primary = primary_be_endpoints(state['vbe_regulatory_mode'], state['vbe_dosage_form_type'])
    endpoint_col, gmr_col, cv_col, target_col = st.columns(4)
    endpoint = state.get('vbe_planning_endpoint', 'Cmax')
    state['vbe_planning_endpoint'] = endpoint_col.selectbox(
        "Chỉ tiêu PK", PK_ENDPOINTS, index=PK_ENDPOINTS.index(endpoint) if endpoint in PK_ENDPOINTS else 0,
        format_func=lambda ep: format_canvas_column_label(ep) + (' · phụ' if ep not in primary else ''),
        key='ui_vbe_planning_endpoint', on_change=_select_planning_endpoint,
    )
    state['vbe_expected_gmr_pct'] = gmr_col.number_input("GMR T/R dự kiến (%)", 50., 150.,
                                                       float(state.get('vbe_expected_gmr_pct', 95.)),
                                                       key='ui_vbe_expected_gmr')
    sequences, periods = get_design_sequences(design)
    cv_label = "CV tổng (%)" if periods == 1 else ("CV nội cá thể R (%)" if periods >= 3 else "CV nội cá thể chung (%)")
    state['vbe_planning_cv_pct'] = cv_col.number_input(cv_label, 1., 150.,
                                                      float(state.get('vbe_planning_cv_pct', 20.)),
                                                      key='ui_vbe_planning_cv')
    state['vbe_target_power_pct'] = target_col.number_input("Power mục tiêu (%)", 50., 99.9,
                                                           float(state.get('vbe_target_power_pct', 80.)),
                                                           key='ui_vbe_target_power')
    if periods >= 3:
        separate, cv_t_col = st.columns(2)
        state['vbe_planning_separate_cv'] = separate.checkbox(
            "Nhập CV nội cá thể riêng cho T", value=state.get('vbe_planning_separate_cv', False),
            key='ui_vbe_planning_separate_cv', help="Khi bỏ chọn, bộ tính giả định CV của T bằng CV của R.",
        )
        if state['vbe_planning_separate_cv']:
            state['vbe_planning_cv_t_pct'] = cv_t_col.number_input("CV nội cá thể T (%)", 1., 150.,
                                                                  float(state.get('vbe_planning_cv_t_pct', 20.)),
                                                                  key='ui_vbe_planning_cv_t')

    subjects, ratio, dropout, seed = st.columns(4)
    version = state.get('_ver_vbe_nsub', 0)
    state['vbe_n_subjects'] = subjects.number_input("Số người dự kiến tuyển", 6, 480,
                                                    int(state.get('vbe_n_subjects', 24)),
                                                    key=f'ui_vbe_nsub_{version}')
    default_ratio = ':'.join(['1'] * len(sequences))
    state['vbe_allocation_ratio'] = ratio.text_input(
        f"Tỷ lệ phân bổ ({' / '.join(sequences)})", value=state.get('vbe_allocation_ratio', default_ratio),
        key=f'ui_vbe_alloc_{len(sequences)}', help=f"Nhập các số nguyên dương. Ví dụ {default_ratio}.",
    )
    state['vbe_dropout_pct'] = dropout.number_input("Bỏ cuộc dự kiến (%)", 0., 40.,
                                                    float(state.get('vbe_dropout_pct', 0.)), key='ui_vbe_dropout')
    state['vbe_random_seed'] = seed.number_input("Seed mô phỏng", 1, 999999,
                                                 int(state.get('vbe_random_seed', 202607)), key='ui_vbe_seed')

    plan = _current_power_plan()
    if not plan['supported']:
        st.warning(plan['reason'])
    else:
        power, completed, recruited = st.columns(3)
        pct = plan['power_pct']
        power.metric("Power dự kiến với N đang chọn", f"{pct:.2f}%" if np.isfinite(pct) else "Chưa ước lượng được")
        completed.metric("N cần hoàn tất (Completers)", plan['required_completers'] or "Chưa xác định")
        recruited.metric("N cần tuyển sau bù bỏ cuộc", plan['recommended_recruits'] or "Chưa xác định")
        st.caption(f"{state['vbe_planning_endpoint']} · {plan['rule']} · {plan['method']} · "
                   f"{plan['analysis_model']}. Giới hạn ABE {plan['theta_low']:.2f}–{plan['theta_high']:.2f}%. "
                   f"Dự kiến {plan['expected_completers']} người hoàn tất. "
                   f"Tìm tối đa {plan['max_n']} người hoàn tất, với mức tối thiểu {plan['minimum']}.")
        if plan['power_ci95'] and plan['simulations']:
            lo, hi = plan['power_ci95']
            st.caption(f"CI Monte Carlo 95% của power tại N đang chọn [{lo:.2f}%, {hi:.2f}%]. "
                       f"{plan['simulations']:,} trial, seed {plan['seed']}.")
        if plan['required_power'] and plan['required_power'][3]:
            estimate, lo, hi, simulations = plan['required_power']
            st.caption(f"Kiểm tra độc lập tại N hoàn tất đề xuất đạt power {estimate:.2f}% "
                       f"(CI 95% [{lo:.2f}%, {hi:.2f}%], {simulations:,} trial).")
        if plan['unresolved_lower_n'] is not None:
            st.info(f"Từ N = {plan['unresolved_lower_n']}, có khối N nhỏ hơn chưa phân định được so với mục tiêu "
                    "với độ chính xác mô phỏng hiện tại.")
        if plan['required_completers'] is None and plan['unresolved_lower_n'] is None:
            st.info("Chưa tìm được cỡ mẫu đạt mục tiêu trong phạm vi tìm kiếm.")

    active = state['vbe_planning_endpoint']
    scenarios = state.get('vbe_planning_scenarios', {})
    rows = []
    study_recommendations = []
    for ep in primary:
        result = plan if ep == active else (_current_power_plan(ep) if ep in scenarios else None)
        if result and result['supported']:
            estimate = result['power_pct']
            recommended = result['recommended_recruits']
            if recommended:
                study_recommendations.append(recommended)
            rows.append([ep, result['rule'], f"{result['gmr_pct']:g}%", f"{result['cv_pct']:g} / {result['cv_test_pct']:g}%",
                         f"{estimate:.2f}%" if np.isfinite(estimate) else "—", str(recommended or "—")])
        else:
            rows.append([ep, (result['reason'] if result else "Chọn chỉ tiêu để nhập giả định"), "—", "—", "—", "—"])
    report_dataframe("Thiết kế nghiên cứu", "Các kịch bản cỡ mẫu và lực thống kê", pd.DataFrame(rows, columns=["Chỉ tiêu chính", "Tiêu chí", "GMR", "CV R / T", "Power", "N tuyển"]),
                 hide_index=True, width='stretch')
    rec_n = plan.get('recommended_recruits')
    scope = active
    if len(study_recommendations) == len(primary):
        rec_n = max(study_recommendations)
        scope = "lớn nhất trong các chỉ tiêu chính"
    if rec_n and rec_n != state['vbe_n_subjects'] and st.button(
        f"Áp dụng N = {rec_n} ({scope})", key='btn_apply_rec_n', type='primary',
    ):
        state['vbe_n_subjects'] = rec_n
        state['_ver_vbe_nsub'] = version + 1
        st.rerun()
    st.caption("Power được tính riêng cho từng chỉ tiêu. Bù tuyển dựa trên số hoàn tất kỳ vọng. "
               "Mô phỏng VBE dùng xác suất bỏ cuộc ở từng người và báo P(BE) đồng thời trên toàn bộ trial yêu cầu.")
    if plan.get('method') == 'Monte Carlo':
        st.caption("Mô hình lập kế hoạch giả định giá trị PK thang log, sai số theo kỳ độc lập, người giữ lại hoàn tất mọi kỳ "
                   "và không có tương tác cá thể–chế phẩm.")
    if plan.get('analysis_model') == 'Tương phản nội cá thể hiệu chỉnh theo trình tự':
        st.caption("Bộ tính dùng tương phản theo trình tự cho ABE replicate FDA. Phụ lục C mô tả mô hình hỗn hợp "
                   "có tương tác cá thể–chế phẩm cho phân tích ABE.")


def ensure_tab7_initialized() -> None:
    """Đảm bảo toàn bộ kết quả của Tab 7 luôn sẵn sàng ngay khi mở ứng dụng."""
    ensure_tab4_calculated()
    ensure_tab5_validated()

    if "df_vbe_diss" not in st.session_state or st.session_state["df_vbe_diss"] is None:
        st.session_state["df_vbe_diss"] = get_demo_vbe_dissolution_df()

    if st.session_state.get("vbe_stage") is None:
        run_full_vbe_pipeline(show_progress=False)


@calculation('vbe', memo=True)
def run_full_vbe_pipeline(show_progress: bool = False) -> None:
    """Thực thi tuần tự chuỗi tính toán VBE và lưu kết quả vào st.session_state['vbe_stage']."""
    ensure_tab4_calculated()
    ensure_tab5_validated()
    st.session_state.pop('_vbe_input_error', None)

    # Bước 1.1: Kiểm tra dữ liệu hòa tan R & T
    t_unit = st.session_state.get("vbe_diss_time_unit", "Giờ (h)")
    df_indiv = st.session_state.get("df_vbe_indiv_units", None)
    val_res = validate_and_prepare_vbe_dissolution(
        df_input=st.session_state["df_vbe_diss"],
        time_unit=_resolve_vbe_time_unit(t_unit),
        df_individual_units=df_indiv,
    )

    if not val_res["is_valid"] or val_res["df_clean"].empty:
        st.session_state["vbe_stage"] = {"step1_validation": val_res, "is_ready": False}
        return

    df_clean = val_res["df_clean"]

    # Bước 1.2: So sánh f1 / f2 theo FDA hoặc EMA
    reg_mode = st.session_state.get("vbe_regulatory_mode", REGULATORY_AUTHORITIES[0])
    use_85_rule = bool(st.session_state.get("vbe_f2_apply_85_rule", True))
    f1f2_res = evaluate_regulatory_f1_f2(
        df_clean=df_clean,
        regulatory_mode=reg_mode,
        apply_85_rule=use_85_rule,
        individual_info=val_res["individual_info"],
        n_boot=5000,
        seed=int(st.session_state.get("vbe_random_seed", 2026)),
    )

    # Bước 1.3: Khớp 6 mô hình động học hòa tan cho R & T
    allow_lag = bool(st.session_state.get("vbe_fit_allow_lag", False))
    weight_mode = str(st.session_state.get("vbe_fit_weighting", "Uniform (OLS)"))
    fit_res = fit_vbe_dissolution_models(
        df_clean=df_clean,
        allow_lag_time=allow_lag,
        weighting_mode=weight_mode,
    )

    sel_r_m = st.session_state.get("vbe_selected_model_R", "Auto (Theo AICc)")
    sel_t_m = st.session_state.get("vbe_selected_model_T", "Auto (Theo AICc)")
    r_m_raw = fit_res["recommended_R"] if ("Auto" in str(sel_r_m) or "Tự động" in str(sel_r_m)) else str(sel_r_m)
    t_m_raw = fit_res["recommended_T"] if ("Auto" in str(sel_t_m) or "Tự động" in str(sel_t_m)) else str(sel_t_m)
    r_m_name = normalize_vbe_model_name(r_m_raw)
    t_m_name = normalize_vbe_model_name(t_m_raw)
    r_model_info = fit_res["R"]["models"].get(r_m_name, fit_res["R"]["models"]["Weibull"])
    t_model_info = fit_res["T"]["models"].get(t_m_name, fit_res["T"]["models"]["Weibull"])

    # Bước 2: Thiết kế nghiên cứu & kiểm tra tính khả dụng của IVIVC
    n_subj = int(st.session_state.get("vbe_n_subjects", 24))
    design_name = str(st.session_state.get("vbe_study_design", STUDY_DESIGN_OPTIONS[0]))
    alloc_str = str(st.session_state.get("vbe_allocation_ratio", "1:1"))
    seed_val = int(st.session_state.get("vbe_random_seed", 2026))
    washout_d = float(st.session_state.get("vbe_washout_days", 7.0))

    sequences, _ = get_design_sequences(design_name)
    be_options = _vbe_be_options()
    if allocation_weights(alloc_str, len(sequences)) is None or not 0 < be_options['theta_low'] < be_options['theta_high']:
        st.session_state['_vbe_input_error'] = 'Tỷ lệ phân bổ hoặc giới hạn ABE không hợp lệ. Kiểm tra ở Bước 2.'
        st.session_state['vbe_stage'] = {'is_ready': False, 'step1_validation': val_res}
        return

    des_preview = generate_study_design_schedule(
        n_subjects=n_subj,
        study_design=design_name,
        allocation_ratio_str=alloc_str,
        seed=seed_val,
    )
    des_preview['power_plan'] = dict(_current_power_plan(),
                                    endpoint=st.session_state.get('vbe_planning_endpoint', 'Cmax'))
    des_preview['target_power_pct'] = float(st.session_state.get('vbe_target_power_pct', 80.))

    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    app_check = check_ivivc_applicability(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
        val_internal=st.session_state.get("validation_internal_stage"),
        val_external=st.session_state.get("validation_external_stage"),
        r_model_info=r_model_info,
        t_model_info=t_model_info,
        washout_days=washout_d,
    )
    if not app_check["is_applicable"]:
        st.session_state["vbe_stage"] = {
            "is_ready": False, "step1_validation": val_res,
            "step5_applicability": app_check,
        }
        return

    # Bước 3: Mô phỏng C_plasma cá thể qua Level A IVIVC
    n_trials = int(st.session_state.get("vbe_n_trials", 10))
    dose_mg = float(st.session_state.get("vbe_dose_mg", 100.0))
    cv_intra = float(st.session_state.get("vbe_cv_intra_pct", 12.0))
    cv_inter = float(st.session_state.get("vbe_cv_inter_pct", 20.0))
    use_sep_cv = bool(st.session_state.get("vbe_use_separate_intra_cv", False))
    cv_intra_r = float(st.session_state.get("vbe_cv_intra_R_pct", cv_intra)) if use_sep_cv else None
    cv_intra_t = float(st.session_state.get("vbe_cv_intra_T_pct", cv_intra)) if use_sep_cv else None
    deduct_diss = bool(st.session_state.get("vbe_deduct_diss_var", True))
    diss_mult = float(st.session_state.get("vbe_diss_cv_multiplier", 1.0))
    res_err_cv = float(st.session_state.get("vbe_residual_error_cv", 2.0))
    dropout_pct = float(st.session_state.get("vbe_dropout_pct", 0.0))

    # Phân tích chuỗi lịch lấy mẫu PK
    samp_str = str(
        st.session_state.get(
            "vbe_pk_sampling_str",
            "0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 30, 36",
        )
    )
    try:
        pk_times = _parse_pk_sampling_times(samp_str)
    except (ValueError, TypeError) as exc:
        message = f'Lịch lấy mẫu PK chưa hợp lệ: {exc}. Hãy sửa lịch và nhấn Cập nhật & Chạy Chuỗi VBE.'
        st.session_state['_vbe_input_error'] = message
        st.session_state['vbe_stage'] = {'is_ready': False, 'step1_validation': val_res}
        st.error(message)
        return

    prog_bar = st.progress(0.0, text="Đang chạy mô phỏng các thử nghiệm lâm sàng ảo...") if show_progress else None

    def _prog_cb(done_i: int, total_n: int) -> None:
        if prog_bar is not None:
            prog_bar.progress(done_i / max(total_n, 1), text=f"Đang mô phỏng thử nghiệm ảo {done_i}/{total_n}...")

    sim_res = simulate_vbe_trials_with_ivivc(
        df_clean=df_clean,
        r_model_info=r_model_info,
        t_model_info=t_model_info,
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
        n_subjects=n_subj,
        study_design=design_name,
        allocation_ratio_str=alloc_str,
        n_trials=n_trials,
        dose_mg=dose_mg,
        pk_sampling_times=pk_times,
        cv_inter_pct=cv_inter,
        cv_intra_pct=cv_intra,
        cv_intra_R_pct=cv_intra_r,
        cv_intra_T_pct=cv_intra_t,
        deduct_dissolution_var_from_intra=deduct_diss,
        diss_cv_multiplier=diss_mult,
        residual_error_cv_pct=res_err_cv,
        dropout_rate_pct=dropout_pct,
        washout_days=washout_d,
        seed=seed_val,
        progress_callback=_prog_cb,
    )
    if prog_bar is not None:
        prog_bar.empty()

    # Bước 4: Phân tích NCA cho từng hồ sơ cá thể
    nca_method = str(st.session_state.get("vbe_nca_method", "Linear-Up / Log-Down"))
    lloq_val = float(st.session_state.get("vbe_lloq", 0.0))
    nca_df = compute_vbe_individual_nca(
        cplasma_df=sim_res["full_cplasma_df"],
        integration_method=nca_method,
        lloq=lloq_val,
    )

    # Bước 5: Phân tích thống kê BE pháp quy & tính P(BE)
    dosage_type = str(st.session_state.get("vbe_dosage_form_type", "Modified-Release (MR - Giải phóng biến đổi)"))
    be_stats = evaluate_regulatory_be_statistics(
        nca_df=nca_df,
        n_trials_requested=n_trials,
        study_design=design_name,
        regulatory_mode=reg_mode,
        dosage_form_type=dosage_type,
        **be_options,
    )

    st.session_state["vbe_sensitivity_df"] = None
    st.session_state["vbe_stage"] = {
        "is_ready": True,
        "regulatory_ready": (app_check["validation_status"] != "UNVALIDATED") and not app_check.get("is_single_formulation", False),
        "step1_validation": val_res,
        "step2_f1f2": f1f2_res,
        "step3_fitting": fit_res,
        "selected_model_R_name": r_m_name,
        "selected_model_T_name": t_m_name,
        "r_model_info": r_model_info,
        "t_model_info": t_model_info,
        "step4_design": des_preview,
        "step5_applicability": app_check,
        "step5_simulation": {
            "stored_cplasma_df": sim_res["stored_cplasma_df"],
            "diss_trajectories_trial1": sim_res["diss_trajectories_trial1"],
            "trial_seeds": sim_res["trial_seeds"],
            "t_sample": sim_res["t_sample"],
            "variance_segregation_info": sim_res["variance_segregation_info"],
        },
        "step6_nca_df": nca_df,
        "step7_be_stats": be_stats,
    }


def render_tab7() -> None:
    ensure_tab7_initialized()
    if st.session_state.get("locked_ivivc_model") is None:
        st.markdown("## 🔬 Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (Virtual BE - VBE)")
        st.warning("⚠️ Thử nghiệm VBE cần mô hình IVIVC Mức A từ Phân hệ 4 để mô phỏng tích chập nồng độ in vivo. Hãy hoàn tất Phân hệ 4 trước.")
        _render_power_planner()
        return
    vbe = st.session_state["vbe_stage"]

    st.markdown("## 🧬 Phân hệ 7: Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)")
    st.caption(
        "Quy trình 5 bước đầu - cuối (End-to-End Workflow): **Bước 1:** Dữ liệu hòa tan (**R** & **T**), đánh giá $f_1/f_2$ (**US FDA / EMA**) và khớp 6 mô hình động học hòa tan (**Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar**) "
        "→ **Bước 2:** Thiết kế nghiên cứu VBE & cấu hình biến thiên → **Bước 3:** Sinh hồ sơ cá thể $C_{\\text{plasma}}(t)$ qua **Mô hình Level A IVIVC** "
        "→ **Bước 4:** Phân tích **NCA** cá thể → **Bước 5:** Đánh giá thống kê **TOST 90% CI / RSABE (ICH M13A, FDA, EMA)** và ước lượng **Xác suất Thành công $P(\\text{BE})$**."
    )

    # Thanh trạng thái tổng quan 5 bước
    if vbe.get("is_ready", False):
        f1f2 = vbe["step2_f1f2"]
        be_st = vbe["step7_be_stats"]
        app_chk = vbe["step5_applicability"]
        top_m1, top_m2, top_m3, top_m4 = st.columns(4)
        top_m1.metric(
            "1a. Dữ liệu & Hệ số $f_1 / f_2$",
            f"f₂ = {f1f2['f2']:.2f} | f₁ = {f1f2['f1']:.2f}",
            f1f2["status_code"],
        )
        top_m2.metric(
            "1b. Mô hình Hòa tan R & T",
            f"R: {vbe['selected_model_R_name']} | T: {vbe['selected_model_T_name']}",
            f"R²(R)={vbe['r_model_info']['R2']:.4f}, R²(T)={vbe['t_model_info']['R2']:.4f}",
        )
        top_m3.metric(
            "2–3. Thiết kế & Mô hình IVIVC",
            f"N = {vbe['step4_design']['n_subjects']} ({vbe['step4_design']['study_design'].split('(')[0].strip()})",
            app_chk["validation_status"],
        )
        itt_pct = be_st.get('P_BE_itt_pct')
        top_m4.metric(
            "4–5. P(BE) trên toàn bộ Trial yêu cầu",
            f"{itt_pct:.1f}%" if itt_pct is not None else "Chạy lại VBE",
            f"Đạt {be_st['n_passing']}/{be_st['n_requested']} trial",
        )
        if not vbe.get("regulatory_ready", False):
            if app_chk.get("is_single_formulation", False):
                st.warning(
                    "⚠️ **VBE Thăm dò (IVIVC 1 Công thức):** Mô hình Level A được xây dựng từ 1 công thức đơn lẻ (chưa chứng minh được tính độc lập công thức theo FDA 1997). "
                    "Các thống kê BE và xác suất thành công $P(\\text{BE})$ chỉ mang tính mô phỏng thăm dò, không thay thế kết luận pháp quy."
                )
            else:
                st.warning(
                    "⚠️ **VBE Thăm dò (Chưa đạt Thẩm định nội IVIVC):** Mô hình IVIVC Mức A chưa đạt tiêu chuẩn thẩm định nội theo FDA (1997). "
                    "Các thống kê BE và xác suất thành công $P(\\text{BE})$ chỉ mang tính mô phỏng thăm dò, không thay thế kết luận pháp quy."
                )
    elif vbe.get("step5_applicability", {}).get("errors"):
        for issue in vbe["step5_applicability"]["errors"]:
            st.error(issue)

    render_tab7_contextual_quick_bar()

    sub_tabs = st.tabs(
        [
            "📥 Bước 1: Dữ liệu & Đánh giá Hòa tan In Vitro (R & T)",
            "🗂️ Bước 2: Thiết kế Nghiên cứu VBE",
            r"🧪 Bước 3: Mô phỏng $C_{\text{plasma}}$ Cá thể",
            "📐 Bước 4: Phân tích NCA Cá thể",
            r"📊 Bước 5: Thống kê BE, $P(\text{BE})$ & Báo cáo",
        ]
    )

    # ==========================================================================
    # BƯỚC 1: DỮ LIỆU & ĐÁNH GIÁ HÒA TAN IN VITRO (R & T)
    # (Tích hợp: 1.1 Nhập dữ liệu R & T | 1.2 So sánh f1/f2 | 1.3 Khớp 6 mô hình)
    # ==========================================================================
    with sub_tabs[0]:
        c_h71, c_p71 = st.columns([4.0, 1.5])
        with c_h71:
            st.markdown("#### 📥 Bước 1: Dữ liệu & Đánh giá Hòa tan In Vitro của Thuốc Đối chiếu (R) và Thuốc Thử nghiệm (T)")
        with c_p71:
            render_tab7_step1_popover()
        st.caption(
            "Thực hiện liền mạch 3 tác vụ *in vitro* cốt lõi: **(1.1)** Nhập và kiểm tra toàn vẹn dữ liệu hòa tan của R & T → "
            "**(1.2)** Đánh giá tương đồng đường cong hòa tan qua hệ số $f_1 / f_2$ theo chuẩn US FDA & EMA → "
            "**(1.3)** Khớp độc lập 6 mô hình động học hòa tan để truyền vào mô hình Level A IVIVC."
        )

        # ----------------------------------------------------------------------
        # PHÂN MỤC 1.1: NHẬP & KIỂM TRA DỮ LIỆU HÒA TAN IN VITRO (R & T)
        # ----------------------------------------------------------------------
        st.markdown("##### 1️⃣ 1.1: Nhập & Kiểm tra Dữ liệu Hòa tan In Vitro (R & T)")
        st.info(
            "📌 **Quy tắc toàn vẹn dữ liệu:** Người dùng nhập giá trị **Trung bình (Mean %)**, **Hệ số biến thiên (CV %)** và **Số viên thử (n)** "
            "tại từng thời điểm. Hệ thống tự động tính $SD = \\text{Mean} \\times \\text{CV} / 100$ và bảo toàn nguyên vẹn số liệu thực nghiệm gốc."
        )

        s1_c1, s1_c2, s1_c3, s1_c4 = st.columns([1.1, 1.1, 1.1, 1.1], vertical_alignment="bottom")
        with s1_c1:
            t_units = ["Giờ (h)", "Phút (min — Tự động quy đổi sang giờ)"]
            cur_tu = st.session_state.get("vbe_diss_time_unit", t_units[0])
            tu_idx = 1 if _resolve_vbe_time_unit(cur_tu) == "min" else 0
            sel_tu = st.selectbox("Đơn vị Thời gian Hòa tan:", options=t_units, index=tu_idx, key="ui_vbe_diss_tu")
            st.session_state["vbe_diss_time_unit"] = sel_tu
        with s1_c2:
            err_modes = ["Độ lệch chuẩn (±1 SD)", "Sai số chuẩn (±1 SE = SD/√n)"]
            cur_eb = st.session_state.get("vbe_error_bar_mode", err_modes[0])
            eb_idx = err_modes.index(cur_eb) if cur_eb in err_modes else 0
            sel_eb = st.selectbox("Thanh sai số trên đồ thị:", options=err_modes, index=eb_idx, key="ui_vbe_err_mode")
            st.session_state["vbe_error_bar_mode"] = sel_eb
        with s1_c3:
            if st.button("🔄 Nạp Dữ liệu Mẫu R & T", width="stretch", key="btn_vbe_demo_diss"):
                st.session_state["df_vbe_diss"] = get_demo_vbe_dissolution_df()
                bump_editor_version("editor_vbe_diss")
                run_full_vbe_pipeline(show_progress=False)
                st.rerun()
        with s1_c4:
            if st.button("🚀 Cập nhật & Chạy Chuỗi VBE", type="primary", width="stretch", key="btn_vbe_run_s1"):
                run_full_vbe_pipeline(show_progress=True)
                vbe = st.session_state["vbe_stage"]
                st.toast("Đã cập nhật dữ liệu hòa tan và chạy lại toàn bộ chuỗi mô phỏng VBE!", icon="✅")

        with st.expander("🧪 Thông tin Điều kiện Thử nghiệm Hòa tan & Nạp Tệp CSV/Excel hoặc Dữ liệu Từng viên (Tùy chọn)", expanded=False):
            meta1, meta2, meta3, meta4 = st.columns(4, vertical_alignment="bottom")
            with meta1:
                st.session_state["vbe_meta_medium"] = st.text_input(
                    "Môi trường hòa tan & Thể tích:",
                    value=st.session_state.get("vbe_meta_medium", "Đệm Phosphat 900 mL"),
                    key="ui_vbe_meta_med",
                )
            with meta2:
                st.session_state["vbe_meta_ph"] = st.text_input(
                    "pH Môi trường:",
                    value=st.session_state.get("vbe_meta_ph", "pH 6.8"),
                    key="ui_vbe_meta_ph",
                )
            with meta3:
                st.session_state["vbe_meta_apparatus"] = st.text_input(
                    "Thiết bị thử (USP Apparatus):",
                    value=st.session_state.get("vbe_meta_apparatus", "USP Apparatus II (Cánh khuấy)"),
                    key="ui_vbe_meta_app",
                )
            with meta4:
                st.session_state["vbe_meta_rpm"] = st.text_input(
                    "Tốc độ quay (RPM) & Nhiệt độ:",
                    value=st.session_state.get("vbe_meta_rpm", "50 rpm, 37.0 ± 0.5 °C"),
                    key="ui_vbe_meta_rpm",
                )

            up_c1, up_c2, up_c3 = st.columns([1.2, 1.2, 1.0], vertical_alignment="bottom")
            with up_c1:
                uploaded_file = st.file_uploader(
                    "📂 Bảng hòa tan trung bình R & T (.csv/.xlsx):",
                    type=["csv", "xlsx"],
                    help="Bảng dữ liệu hòa tan trung bình gồm: Thời gian (h), R Mean (%), R CV (%), n_R, T Mean (%), T CV (%), n_T",
                    key="ui_vbe_upload_summary",
                )
                if uploaded_file is not None:
                    if st.button("📥 Áp dụng File Tải lên", key="btn_apply_vbe_upload"):
                        try:
                            target_c = list(st.session_state["df_vbe_diss"].columns)
                            df_up = validate_and_parse_uploaded_file(
                                file_obj=uploaded_file,
                                filename=uploaded_file.name,
                                target_cols=target_c,
                                min_rows=3,
                            )
                            verified = validate_and_prepare_vbe_dissolution(
                                df_up,
                                time_unit=_resolve_vbe_time_unit(sel_tu),
                            )
                            if not verified['is_valid']:
                                raise ValueError(' '.join(verified['errors']))
                            st.session_state["df_vbe_diss"] = df_up
                            bump_editor_version("editor_vbe_diss")
                            run_full_vbe_pipeline(show_progress=False)
                            st.success("Đã nạp và xác thực dữ liệu hòa tan R & T thành công!")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Lỗi kiểm tra tệp: {exc}")
            with up_c2:
                indiv_file = st.file_uploader(
                    "📂 Dữ liệu từng viên cho Bootstrap f2 (.csv/.xlsx):",
                    type=["csv", "xlsx"],
                    help="Cấu trúc bảng bắt buộc gồm 4 cột: Product, Unit_ID, Time, Dissolved (%)",
                    key="ui_vbe_upload_indiv",
                )
                if indiv_file is not None:
                    if st.button("📥 Nạp Dữ liệu Từng viên", key="btn_apply_vbe_indiv"):
                        try:
                            df_ind = validate_vbe_individual_format(read_uploaded_file_raw(indiv_file, indiv_file.name))
                            st.session_state["df_vbe_indiv_units"] = df_ind
                            run_full_vbe_pipeline(show_progress=False)
                            st.success("Đã nạp dữ liệu hòa tan từng viên thuốc phục vụ Bootstrap f2!")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Lỗi đọc file từng viên: {exc}")
            with up_c3:
                st.markdown("**📄 Tệp dữ liệu mẫu R & T:**")
                template_csv = get_demo_vbe_dissolution_df().to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "⬇️ Tải File Mẫu (.csv)",
                    data=template_csv,
                    file_name="Mau_Du_Lieu_Hoa_Tan_VBE_RT.csv",
                    mime="text/csv",
                    width="stretch",
                )

        col_ed, col_plt = st.columns([0.48, 0.52], gap="medium")
        with col_ed:
            st.markdown("**📋 Bảng Nhập Số liệu Hòa tan Thực nghiệm của R & T:**")
            render_persistent_editor(
                state_df_key="df_vbe_diss",
                editor_key="editor_vbe_diss",
                column_config={
                    "Time": st.column_config.NumberColumn("Time", format="%.2f", min_value=0.0),
                    "R Mean (%)": st.column_config.NumberColumn("R Mean (%)", format="%.2f", min_value=0.0, max_value=115.0),
                    "R CV (%)": st.column_config.NumberColumn("R CV (%)", format="%.2f", min_value=0.0, max_value=100.0),
                    "R n": st.column_config.NumberColumn("R n", format="%d", min_value=1, step=1),
                    "T Mean (%)": st.column_config.NumberColumn("T Mean (%)", format="%.2f", min_value=0.0, max_value=115.0),
                    "T CV (%)": st.column_config.NumberColumn("T CV (%)", format="%.2f", min_value=0.0, max_value=100.0),
                    "T n": st.column_config.NumberColumn("T n", format="%d", min_value=1, step=1),
                },
                height=340,
                enable_upload=True,
                upload_key="upload_vbe_diss_editor",
                apply_upload_key="apply_vbe_diss_editor",
                upload_help="Tệp tải lên gồm 7 cột: Time, R Mean (%), R CV (%), R n, T Mean (%), T CV (%), T n",
                min_rows=3,
                on_commit=lambda: run_full_vbe_pipeline(show_progress=False),
            )
            vbe = st.session_state["vbe_stage"]

        val_res = validate_and_prepare_vbe_dissolution(
            df_input=st.session_state["df_vbe_diss"],
            time_unit=_resolve_vbe_time_unit(sel_tu),
            df_individual_units=st.session_state.get("df_vbe_indiv_units", None),
        )
        for err_msg in val_res["errors"]:
            st.error(f"❌ **Lỗi dữ liệu đầu vào:** {err_msg}")
        for warn_msg in val_res["warnings"]:
            st.warning(f"⚠️ **Cảnh báo kiểm tra dữ liệu:** {warn_msg}")
        if val_res["is_valid"]:
            st.success(
                f"✅ **Trạng thái Kiểm tra Dữ liệu (Validation Status): HỢP LỆ** — "
                f"Đã xác nhận {len(val_res['df_clean'])} mốc thời gian lấy mẫu cho Thuốc Đối chiếu (R) và Thuốc Thử nghiệm (T)."
            )

        with col_plt:
            if not val_res["df_clean"].empty:
                df_c = val_res["df_clean"]
                err_r_col = "R SE (%)" if "SE" in str(sel_eb) else "R SD (%)"
                err_t_col = "T SE (%)" if "SE" in str(sel_eb) else "T SD (%)"

                fig_s1 = go.Figure()
                fig_s1.add_trace(
                    go.Scatter(
                        x=df_c["Time_h"],
                        y=df_c["R Mean (%)"],
                        error_y=dict(type="data", array=df_c[err_r_col], visible=True, thickness=1.5, width=4),
                        mode="lines+markers",
                        name=f"Reference (R) Mean ± {'SE' if 'SE' in str(sel_eb) else 'SD'}",
                        line=dict(color="#2563eb", width=2.5),
                        marker=dict(size=8, symbol="circle"),
                    )
                )
                fig_s1.add_trace(
                    go.Scatter(
                        x=df_c["Time_h"],
                        y=df_c["T Mean (%)"],
                        error_y=dict(type="data", array=df_c[err_t_col], visible=True, thickness=1.5, width=4),
                        mode="lines+markers",
                        name=f"Test (T) Mean ± {'SE' if 'SE' in str(sel_eb) else 'SD'}",
                        line=dict(color="#059669", width=2.5, dash="dash"),
                        marker=dict(size=8, symbol="square"),
                    )
                )
                fig_s1.add_hline(y=85.0, line_dash="dot", line_color="#94a3b8", annotation_text="Ngưỡng 85% (Quy tắc cắt f<sub>2</sub>)")
                fig_s1.update_xaxes(title_text="Thời gian Hòa tan Quy đổi (h)")
                fig_s1.update_yaxes(title_text="% Hòa tan Thực nghiệm (%)", range=[0, 108])
                style_plotly_figure(fig_s1, height=380, legend_y=-0.22, bottom_margin=75)
                report_plot("Hồ sơ hòa tan R và T", "Hồ sơ hòa tan và thanh sai số của R và T", fig_s1, width="stretch")

        st.divider()

        # ----------------------------------------------------------------------
        # PHÂN MỤC 1.2: ĐÁNH GIÁ TƯƠNG ĐỒNG HÒA TAN BẰNG f1 VÀ f2 (FDA & EMA)
        # ----------------------------------------------------------------------
        st.markdown("##### 2️⃣ 1.2: Đánh giá Tương đồng Đường cong Hòa tan bằng Hệ số $f_1$ và $f_2$ (US FDA & EMA)")
        st.warning(
            "⚠️ **Lưu ý Khoa học & Pháp quy Quan trọng:** Tương đồng hòa tan *in vitro* ($f_2 \\ge 50$) và Tương đương sinh học *in vivo* (BE) "
            "là hai kết luận khác nhau. Hệ thống tuyệt đối không đồng nhất $f_2 \\ge 50$ với khẳng định đạt BE lâm sàng."
        )

        f_c1, f_c2, f_c3 = st.columns([1.4, 1.2, 1.0], vertical_alignment="bottom")
        with f_c1:
            cur_reg = st.session_state.get("vbe_regulatory_mode", REGULATORY_AUTHORITIES[0])
            reg_idx = REGULATORY_AUTHORITIES.index(cur_reg) if cur_reg in REGULATORY_AUTHORITIES else 0
            sel_reg = st.selectbox(
                "Chọn Cơ quan Pháp quy Đánh giá (Regulatory Framework):",
                options=REGULATORY_AUTHORITIES,
                index=reg_idx,
                key="ui_vbe_reg_mode_s2",
                on_change=_sync_regulatory_widget,
                args=('ui_vbe_reg_mode_s2',),
                help="Chọn cơ quan quản lý dược phẩm (US FDA hoặc EMA) để áp dụng quy tắc tính $f_1/f_2$ và tiêu chuẩn đánh giá BE.",
            )
            if sel_reg != cur_reg:
                st.session_state["vbe_regulatory_mode"] = sel_reg
                run_full_vbe_pipeline(show_progress=False)
                vbe = st.session_state["vbe_stage"]
            else:
                st.session_state.setdefault("vbe_regulatory_mode", sel_reg)
        with f_c2:
            cur_85 = bool(st.session_state.get("vbe_f2_apply_85_rule", True))
            chk_85 = st.checkbox(
                "Áp dụng quy tắc lấy tối đa 1 mốc sau khi cả R & T > 85%",
                value=cur_85,
                key="ui_vbe_85_rule",
                help="Quy tắc FDA/EMA: Chỉ lấy tối đa 1 mốc thời gian sau khi cả thuốc thử và đối chứng đều đạt mức hòa tan trên 85%.",
            )
            if chk_85 != cur_85:
                st.session_state["vbe_f2_apply_85_rule"] = chk_85
                run_full_vbe_pipeline(show_progress=False)
                vbe = st.session_state["vbe_stage"]
            else:
                st.session_state.setdefault("vbe_f2_apply_85_rule", chk_85)
        with f_c3:
            st.latex(r"f_2 = 50 \cdot \log_{10}\left\{\frac{100}{\sqrt{1 + \frac{1}{n}\sum (R_t - T_t)^2}}\right\}")

        if vbe.get("is_ready", False):
            f1f2 = vbe["step2_f1f2"]
            fm1, fm2, fm3, fm4 = st.columns(4)
            fm1.metric("Hệ số Tương đồng $f_2$ [Chuẩn 50–100]", f"{f1f2['f2']:.2f}" if np.isfinite(f1f2["f2"]) else "N/A")
            fm2.metric("Hệ số Khác biệt $f_1$ [FDA 0–15]", f"{f1f2['f1']:.2f}" if np.isfinite(f1f2["f1"]) else "N/A")
            fm3.metric("Số mốc thời gian dùng tính $f_2$ ($n$)", f"{f1f2['n_points_used']} mốc")
            fm4.metric("Chế độ Pháp quy", "EMA / EU" if "EMA" in sel_reg else "US FDA")

            if "PASS" in f1f2["status_code"]:
                st.success(f"✅ **KẾT LUẬN ĐÁNH GIÁ HÒA TAN:** {f1f2['status_label']}")
            elif "NOT_ASSESSABLE" in f1f2["status_code"] or "WARNING" in f1f2["status_code"]:
                st.warning(f"⚠️ **TRẠNG THÁI ĐÁNH GIÁ HÒA TAN:** {f1f2['status_label']}")
            else:
                st.error(f"❌ **KẾT LUẬN ĐÁNH GIÁ HÒA TAN:** {f1f2['status_label']}")

            for v_msg in f1f2["violations"]:
                st.caption(f"🔸 **Chi tiết tiêu chí chưa thỏa mãn:** {v_msg}")

            if f1f2.get("bootstrap_info") is not None:
                b_info = f1f2["bootstrap_info"]
                st.info(
                    f"📊 **Phân tích Đường dẫn Biến thiên Cao / Bootstrap $f_2$ ({b_info['mode']}):** "
                    f"Trung bình $f_2 = {b_info['boot_mean_f2']:.2f}$ | Trung vị $f_2 = {b_info['boot_median_f2']:.2f}$ | "
                    f"Phân vị thứ 5 (Cận dưới 90% CI) = **{b_info['boot_ci5_lower']:.2f}**. \n\n{b_info['note']}"
                )

            tb_l, tb_r = st.columns([0.48, 0.52], gap="medium")
            with tb_l:
                st.markdown("**1. Bảng Kiểm tra Các Tiêu chí Pháp quy (FDA / EMA Criteria Checklist):**")
                render_table_glossary_popover(f1f2["criteria_df"].columns, key_prefix="tab7_f1f2_crit")
                report_dataframe(
                    "So sánh hòa tan", "Điều kiện đánh giá hệ số f2",
                    f1f2["criteria_df"],
                    column_config=get_column_config(f1f2["criteria_df"].columns),
                    width="stretch",
                    hide_index=True,
                )
            with tb_r:
                st.markdown("**2. Bảng Chi tiết Từng Mốc Thời gian & Trạng thái Chọn Tính $f_1/f_2$:**")
                f1f2_sub_cols = [
                    "Time_h",
                    "R Mean (%)",
                    "T Mean (%)",
                    "R CV (%)",
                    "T CV (%)",
                    "|Rt - Tt| (%)",
                    "(Rt - Tt)²",
                    "Được chọn tính f1/f2",
                ]
                render_table_glossary_popover(f1f2_sub_cols, key_prefix="tab7_f1f2_comp")
                report_dataframe(
                    "So sánh hòa tan", "Dữ liệu so sánh hòa tan R và T",
                    f1f2["comparison_df"][f1f2_sub_cols],
                    column_config=get_column_config(f1f2_sub_cols),
                    width="stretch",
                    hide_index=True,
                )

        st.divider()

        # ----------------------------------------------------------------------
        # PHÂN MỤC 1.3: KHỚP MÔ HÌNH ĐỘNG HỌC HÒA TAN (6 MÔ HÌNH) CHO R VÀ T
        # ----------------------------------------------------------------------
        st.markdown("##### 3️⃣ 1.3: Khớp Mô hình Động học Hòa tan Độc lập cho R và T (6 Mô hình)")
        st.caption(
            "Khớp độc lập đường cong hòa tan của **Reference (R)** và **Test (T)** bằng 6 phương trình động học hòa tan có ràng buộc vật lý: "
            "**Weibull, Hill (Sigmoid Emax), Wagner (Bậc 1), Korsmeyer-Peppas, Higuchi, Makoid-Banakar**. "
            "Hàm hòa tan được chọn ở bước này sẽ truyền trực tiếp vào **Mô hình Level A IVIVC đã khóa ở Phân hệ 4** (tuyệt đối không khớp lại IVIVC)."
        )

        s3_c1, s3_c2, s3_c3, s3_c4 = st.columns(4, vertical_alignment="bottom")
        with s3_c1:
            m_opts = [
                "Auto (Theo AICc)",
                "Weibull",
                "Hill (Sigmoid Emax)",
                "Wagner (Bậc 1)",
                "Korsmeyer-Peppas",
                "Higuchi",
                "Makoid-Banakar",
            ]
            cur_mr = st.session_state.get("vbe_selected_model_R", m_opts[0])
            sel_mr = st.selectbox(
                "Chọn Mô hình Hòa tan cho Reference (R):",
                options=m_opts,
                index=m_opts.index(cur_mr) if cur_mr in m_opts else 0,
                key="ui_vbe_sel_mr",
                help="Chọn mô hình động học hòa tan đại diện cho Thuốc Đối chiếu Reference (R). Tùy chọn Auto sẽ tự động chọn mô hình có $AIC_c$ nhỏ nhất.",
            )
        with s3_c2:
            cur_mt = st.session_state.get("vbe_selected_model_T", m_opts[0])
            sel_mt = st.selectbox(
                "Chọn Mô hình Hòa tan cho Test (T):",
                options=m_opts,
                index=m_opts.index(cur_mt) if cur_mt in m_opts else 0,
                key="ui_vbe_sel_mt",
                help="Chọn mô hình động học hòa tan đại diện cho Thuốc Thử nghiệm Test (T). Tùy chọn Auto sẽ tự động chọn mô hình có $AIC_c$ nhỏ nhất.",
            )
        with s3_c3:
            w_opts = ["Uniform (OLS)", "Weighted by Stabilized SE (CV/√n)"]
            cur_wm = st.session_state.get("vbe_fit_weighting", w_opts[0])
            sel_wm = st.selectbox(
                "Phương pháp Trọng số Khớp (Weighting):",
                options=w_opts,
                index=w_opts.index(cur_wm) if cur_wm in w_opts else 0,
                key="ui_vbe_fit_wm",
                help="Phương pháp trọng số khi tối ưu phi tuyến: Uniform OLS (trọng số đều = 1) hoặc Weighted SE (nghịch đảo bình phương sai số chuẩn).",
            )
        with s3_c4:
            cur_lag = bool(st.session_state.get("vbe_fit_allow_lag", False))
            chk_lag = st.checkbox(
                r"Cho phép Thời gian trễ hòa tan ($T_{\text{lag}} \ge 0$)",
                value=cur_lag,
                key="ui_vbe_fit_lag",
                help=r"Ước lượng thêm tham số thời gian trễ $T_{\text{lag}}$ (h) trước khi bắt đầu giải phóng hoạt chất.",
            )

        if (
            sel_mr != cur_mr
            or sel_mt != cur_mt
            or sel_wm != cur_wm
            or chk_lag != cur_lag
        ):
            st.session_state["vbe_selected_model_R"] = sel_mr
            st.session_state["vbe_selected_model_T"] = sel_mt
            st.session_state["vbe_fit_weighting"] = sel_wm
            st.session_state["vbe_fit_allow_lag"] = chk_lag
            run_full_vbe_pipeline(show_progress=False)
            vbe = st.session_state["vbe_stage"]
        else:
            st.session_state.setdefault("vbe_selected_model_R", sel_mr)
            st.session_state.setdefault("vbe_selected_model_T", sel_mt)
            st.session_state.setdefault("vbe_fit_weighting", sel_wm)
            st.session_state.setdefault("vbe_fit_allow_lag", chk_lag)

        if vbe.get("is_ready", False):
            fit_res = vbe["step3_fitting"]
            r_mod = vbe["r_model_info"]
            t_mod = vbe["t_model_info"]

            st.markdown(r"**🏆 Bảng Tổng hợp Tham số & Chẩn đoán Độ phù hợp 6 Mô hình Hòa tan ($RMSE$, $R^2$, $AIC$, $AIC_c$, $BIC$):**")
            render_table_glossary_popover(fit_res["diagnostics_df"].columns, key_prefix="tab7_fit_diag")
            report_dataframe(
                "Mô hình động học hòa tan", "Chẩn đoán khớp mô hình cho R và T",
                fit_res["diagnostics_df"],
                column_config=get_column_config(fit_res["diagnostics_df"].columns),
                width="stretch",
                hide_index=True,
            )

            eq_l, eq_r = st.columns(2)
            with eq_l:
                st.success(f"**Mô hình Reference (R) đang sử dụng ({vbe['selected_model_R_name']}):**\n\n`{r_mod['equation_str']}`")
                for w_msg in r_mod.get("warnings", []):
                    st.warning(f"⚠️ R ({r_mod['model_name']}): {w_msg}")
            with eq_r:
                st.success(f"**Mô hình Test (T) đang sử dụng ({vbe['selected_model_T_name']}):**\n\n`{t_mod['equation_str']}`")
                for w_msg in t_mod.get("warnings", []):
                    st.warning(f"⚠️ T ({t_mod['model_name']}): {w_msg}")

            fig_fit = make_subplots(
                rows=1,
                cols=3,
                subplot_titles=(
                    "1. Reference (R): Thực nghiệm & 6 Mô hình",
                    "2. Test (T): Thực nghiệm & 6 Mô hình",
                    "3. Phần dư Có Trọng số (Weighted Residuals)",
                ),
                horizontal_spacing=0.09,
            )

            MODEL_CONFIG_R = {
                "Weibull": {"color": "#2563eb", "dash": "solid"},
                "Hill": {"color": "#dc2626", "dash": "dash"},
                "Wagner": {"color": "#7c3aed", "dash": "dot"},
                "Korsmeyer-Peppas": {"color": "#ea580c", "dash": "dashdot"},
                "Higuchi": {"color": "#0891b2", "dash": "longdash"},
                "Makoid-Banakar": {"color": "#4f46e5", "dash": "dash"},
            }
            MODEL_CONFIG_T = {
                "Weibull": {"color": "#059669", "dash": "solid"},
                "Hill": {"color": "#d97706", "dash": "dash"},
                "Wagner": {"color": "#9333ea", "dash": "dot"},
                "Korsmeyer-Peppas": {"color": "#f97316", "dash": "dashdot"},
                "Higuchi": {"color": "#06b6d4", "dash": "longdash"},
                "Makoid-Banakar": {"color": "#10b981", "dash": "dash"},
            }

            # R subplot
            first_r_mod = next(iter(fit_res["R"]["models"].values()))
            fig_fit.add_trace(
                go.Scatter(x=first_r_mod["t_obs"], y=first_r_mod["y_obs"], mode="markers", name="R Thực nghiệm", marker=dict(size=8, color="#1e3a8a")),
                row=1,
                col=1,
            )
            for m_k, m_obj in fit_res["R"]["models"].items():
                cfg = MODEL_CONFIG_R.get(m_k, {"color": "#64748b", "dash": "solid"})
                is_sel = (m_k == vbe["selected_model_R_name"])
                tr_name = f"R - {m_k} (RMSE={m_obj['RMSE']:.2f}%)" + (" ★" if is_sel else "")
                fig_fit.add_trace(
                    go.Scatter(
                        x=m_obj["t_smooth"],
                        y=m_obj["y_smooth"],
                        mode="lines",
                        name=tr_name,
                        line=dict(color=cfg["color"], width=2.8 if is_sel else 1.4, dash=cfg["dash"]),
                    ),
                    row=1,
                    col=1,
                )

            # T subplot
            first_t_mod = next(iter(fit_res["T"]["models"].values()))
            fig_fit.add_trace(
                go.Scatter(x=first_t_mod["t_obs"], y=first_t_mod["y_obs"], mode="markers", name="T Thực nghiệm", marker=dict(size=8, color="#065f46", symbol="square")),
                row=1,
                col=2,
            )
            for m_k, m_obj in fit_res["T"]["models"].items():
                cfg = MODEL_CONFIG_T.get(m_k, {"color": "#64748b", "dash": "solid"})
                is_sel = (m_k == vbe["selected_model_T_name"])
                tr_name = f"T - {m_k} (RMSE={m_obj['RMSE']:.2f}%)" + (" ★" if is_sel else "")
                fig_fit.add_trace(
                    go.Scatter(
                        x=m_obj["t_smooth"],
                        y=m_obj["y_smooth"],
                        mode="lines",
                        name=tr_name,
                        line=dict(color=cfg["color"], width=2.8 if is_sel else 1.4, dash=cfg["dash"]),
                    ),
                    row=1,
                    col=2,
                )

            # Residuals subplot
            fig_fit.add_trace(
                go.Scatter(x=r_mod["t_obs"], y=r_mod["weighted_residuals"], mode="markers+lines", name=f"WRES - R ({r_mod['model_name']})", marker=dict(size=7, color="#2563eb")),
                row=1,
                col=3,
            )
            fig_fit.add_trace(
                go.Scatter(x=t_mod["t_obs"], y=t_mod["weighted_residuals"], mode="markers+lines", name=f"WRES - T ({t_mod['model_name']})", marker=dict(size=7, color="#059669")),
                row=1,
                col=3,
            )
            fig_fit.add_hline(y=0.0, line_dash="dash", line_color="#64748b", row=1, col=3)

            fig_fit.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
            fig_fit.update_yaxes(title_text="% Hòa tan R (%)", row=1, col=1)
            fig_fit.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
            fig_fit.update_yaxes(title_text="% Hòa tan T (%)", row=1, col=2)
            fig_fit.update_xaxes(title_text="Thời gian (h)", row=1, col=3)
            fig_fit.update_yaxes(title_text="Phần dư có trọng số (WRES)", row=1, col=3)
            style_plotly_figure(fig_fit, height=400, legend_y=-0.24, bottom_margin=85)
            report_plot("Mô hình động học hòa tan", "Hồ sơ hòa tan quan sát và khớp mô hình cho R và T", fig_fit, width="stretch")

    # ==========================================================================
    # BƯỚC 2: THIẾT KẾ NGHIÊN CỨU TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BE DESIGN)
    # ==========================================================================
    with sub_tabs[1]:
        c_h72, c_p72 = st.columns([4.0, 1.5])
        with c_h72:
            st.markdown("#### 🗂️ Bước 2: Thiết kế Nghiên cứu Tương đương Sinh học Ảo & Cấu hình Các Nguồn Biến thiên")
        with c_p72:
            render_tab7_step2_popover()
        _render_power_planner()

        st.divider()

        # ======================================================================
        # 2.2: THIẾT LẬP NGHIÊN CỨU & TẠO SƠ ĐỒ PHÂN BỔ (STUDY SETUP & RANDOMIZATION)
        # ======================================================================
        st.markdown("##### 2️⃣ 2.2: Thiết lập Phác đồ Nghiên cứu & Tạo Sơ đồ Phân bổ (Randomization Schedule)")
        st.caption("Khởi tạo danh sách phân bổ ngẫu nhiên người tình nguyện vào các trình tự và giai đoạn thử nghiệm lâm sàng.")

        d_r1c1, d_r1c2, d_r1c3, d_r1c4 = st.columns(4, vertical_alignment="bottom")
        with d_r1c1:
            st.metric("Số người trong lịch", int(st.session_state.get("vbe_n_subjects", 24)))
        with d_r1c2:
            st.metric("Seed phân bổ", int(st.session_state.get("vbe_random_seed", 202607)))
        with d_r1c3:
            dose_in = st.number_input(
                "Liều dùng (mg):",
                min_value=0.1,
                max_value=2000.0,
                value=float(st.session_state.get("vbe_dose_mg", 100.0)),
                step=10.0,
                key="ui_vbe_dose",
                help="Liều dùng một lần (mg) cho mỗi người tình nguyện trong từng thời kỳ.",
            )
            st.session_state["vbe_dose_mg"] = float(dose_in)
        with d_r1c4:
            fast_opts = ["Uống lúc đói (Fasted State)", "Uống lúc no (Fed State)"]
            cur_ff = st.session_state.get("vbe_fasted_fed", fast_opts[0])
            sel_ff = st.selectbox(
                "Chế độ dùng thuốc (Fasted / Fed):",
                options=fast_opts,
                index=fast_opts.index(cur_ff) if cur_ff in fast_opts else 0,
                key="ui_vbe_ff",
                help="Trạng thái dùng thuốc: Fasted (lúc đói) hoặc Fed (sau bữa ăn tiêu chuẩn giàu chất béo theo quy định FDA/EMA).",
            )
            st.session_state["vbe_fasted_fed"] = sel_ff

        d_r2c1, d_r2c2, d_r2c3 = st.columns([2.0, 1.0, 1.0], vertical_alignment="bottom")
        with d_r2c1:
            samp_in = st.text_input(
                "Lịch lấy mẫu máu PK (giờ, cách nhau bởi dấu phẩy):",
                value=str(
                    st.session_state.get(
                        "vbe_pk_sampling_str",
                        "0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 30, 36",
                    )
                ),
                key="ui_vbe_pk_sched",
                help="Phân cách các mốc bằng dấu phẩy và dùng dấu chấm thập phân. Ví dụ 0, 0.5, 1, 2.",
            )
            st.session_state["vbe_pk_sampling_str"] = samp_in
            try:
                _parse_pk_sampling_times(samp_in)
            except ValueError as exc:
                st.error(f'Lịch lấy mẫu PK chưa hợp lệ. {exc}')
        with d_r2c2:
            wash_in = st.number_input(
                "Thời gian nghỉ rửa thuốc — Washout (ngày):",
                min_value=0.5,
                max_value=60.0,
                value=float(st.session_state.get("vbe_washout_days", 7.0)),
                step=1.0,
                key="ui_vbe_washout",
                help=r"Thời gian nghỉ giữa các thời kỳ dùng thuốc (ngày). Tối thiểu phải bằng 5–7 lần $t_{1/2}$ để nồng độ thuốc về 0.",
            )
            st.session_state["vbe_washout_days"] = float(wash_in)
        with d_r2c3:
            if st.button("🎲 Tạo Sơ đồ Phân bổ Nghiên cứu", type="secondary", width="stretch", key="btn_vbe_gen_schedule", help="Tạo lại bảng phân bổ ngẫu nhiên các người tình nguyện vào từng nhánh và thời kỳ."):
                st.session_state["vbe_preview_schedule"] = generate_study_design_schedule(
                    n_subjects=int(st.session_state["vbe_n_subjects"]),
                    study_design=str(st.session_state["vbe_study_design"]),
                    allocation_ratio_str=str(st.session_state["vbe_allocation_ratio"]),
                    seed=int(st.session_state["vbe_random_seed"]),
                )
                st.toast("Đã tạo mới Sơ đồ Phân bổ Ngẫu nhiên!", icon="🎲")
                st.rerun()

        # Hiển thị bảng Sơ đồ Phân bổ Ngẫu nhiên
        sched_obj = st.session_state.get("vbe_preview_schedule")
        if sched_obj is None and vbe.get("is_ready", False) and "step4_design" in vbe:
            sched_obj = vbe.get("step4_design")
        schedule_key = tuple(st.session_state.get(key) for key in (
            'vbe_n_subjects', 'vbe_study_design', 'vbe_allocation_ratio', 'vbe_random_seed',
        ))
        if (
            sched_obj is None
            or st.session_state.get('_vbe_schedule_key') != schedule_key
            or sched_obj.get("n_subjects") != int(st.session_state["vbe_n_subjects"])
            or sched_obj.get("study_design") != str(st.session_state["vbe_study_design"])
        ):
            sched_obj = generate_study_design_schedule(
                n_subjects=int(st.session_state["vbe_n_subjects"]),
                study_design=str(st.session_state["vbe_study_design"]),
                allocation_ratio_str=str(st.session_state["vbe_allocation_ratio"]),
                seed=int(st.session_state["vbe_random_seed"]),
            )
            st.session_state["vbe_preview_schedule"] = sched_obj
            st.session_state['_vbe_schedule_key'] = schedule_key

        sched_df = sched_obj["schedule_df"]
        st.markdown(
            f"**📋 [KẾT QUẢ CỦA TRIAL 1] Tóm tắt Sơ đồ Phân bổ Ngẫu nhiên (Thử nghiệm #1 / Trial 1):** "
            f"Thiết kế **{sched_obj['study_design']}** | Số giai đoạn = **{sched_obj['n_periods']}** | "
            f"Phân bổ trình tự: `{sched_obj['sequence_counts']}`"
        )
        c_dl, c_cnt = st.columns([0.35, 0.65], vertical_alignment="center")
        with c_dl:
            csv_sched = sched_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "⬇️ Tải Sơ đồ Phân bổ Trial 1 (.csv)",
                data=csv_sched,
                file_name=f"So_Do_Phan_Bo_VBE_Trial1_{sched_obj['n_subjects']}N.csv",
                mime="text/csv",
                key="btn_dl_sched_csv",
            )
        with c_cnt:
            st.caption(
                f"Bảng hiển thị toàn bộ {len(sched_df)} lượt phân bổ **của riêng Trial 1** ({sched_obj['n_subjects']} tình nguyện viên × {sched_obj['n_periods']} giai đoạn). "
                f"Khi chạy nhiều Trial ($N_{{\\text{{trials}}}} > 1$), mỗi Trial được khởi tạo một sơ đồ phân bổ ngẫu nhiên độc lập."
            )
        render_table_glossary_popover(sched_df.columns, key_prefix="tab7_sched_summary")
        report_dataframe(
            "Thiết kế nghiên cứu", "Lịch phân bổ trình tự, giai đoạn và điều trị",
            sched_df,
            column_config=get_column_config(sched_df.columns, overrides={
                "Subject": st.column_config.TextColumn("Mã Đối tượng (Subject)", help="Mã định danh cá thể duy nhất"),
                "Sequence": st.column_config.TextColumn("Trình tự (Sequence)", help="Trình tự dùng thuốc"),
                "Period": st.column_config.NumberColumn("Giai đoạn (Period)", format="%d"),
                "Treatment": st.column_config.TextColumn("Thuốc sử dụng", help="R: Reference (Đối chứng), T: Test (Thử nghiệm)"),
            }),
            width="stretch",
            hide_index=True,
            height=280,
        )

        st.divider()

        # ======================================================================
        # 2.3: CẤU HÌNH BIẾN THIÊN & KHỞI CHẠY MÔ PHỎNG VBE (SIMULATION ENGINE)
        # ======================================================================
        st.markdown("##### 3️⃣ 2.3: Cấu hình Các Nguồn Biến thiên & Khởi chạy Mô phỏng VBE")
        st.caption("Cấu hình các thành phần phương sai sinh học (BSV, WSV, Nhiễu định lượng) và khởi chạy thử nghiệm ảo qua Level A IVIVC.")
        st.info(
            "💡 **Nguyên tắc Tách biệt 3 Nguồn Biến thiên (Variance Segregation):** \n"
            "1. **Biến thiên Hòa tan (In Vitro Dissolution Variability):** Biến thiên giữa các viên thuốc tạo ra qua nhiễu có tương quan trên tham số đường cong hòa tan $(\\tau/t_{50}, \\beta/h, D_{max})$. \n"
            "2. **Biến thiên Liên cá thể (Inter-Subject PK Variability - BSV):** Khác biệt sinh lý giữa các người tình nguyện ($CL_i, V_{c,i}, F_i$), giữ cố định cho cùng một cá thể qua tất cả các giai đoạn. \n"
            "3. **Biến thiên Nội cá thể (Intra-Subject PK Variability - WSV/IOV):** Dao động sinh học giữa các đợt dùng thuốc trên cùng một người tình nguyện ($\\sigma = \\sqrt{\\ln(1 + CV^2)}$), có tùy chọn khấu trừ phần biến thiên hòa tan để không tính trùng lặp."
        )

        s_r1c1, s_r1c2, s_r1c3, s_r1c4 = st.columns(4, vertical_alignment="bottom")
        with s_r1c1:
            ntrials_val = st.number_input(
                r"Số thử nghiệm lâm sàng ảo ($N_{\text{trials}}$):",
                min_value=1,
                max_value=200,
                value=int(st.session_state.get("vbe_n_trials", 10)),
                step=1,
                key="ui_vbe_ntrials",
                help=r"Số lượng thử nghiệm lâm sàng ảo (Monte Carlo trials) độc lập cần mô phỏng để tính xác suất $P(\text{BE})$. Thường từ 10 - 100.",
            )
            st.session_state["vbe_n_trials"] = int(ntrials_val)
        with s_r1c2:
            cvb_val = st.number_input(
                r"CV Liên cá thể ($CV_{\text{inter}}$, %):",
                min_value=1.0,
                max_value=100.0,
                value=float(st.session_state.get("vbe_cv_inter_pct", 20.0)),
                step=1.0,
                key="ui_vbe_cv_inter",
                help="Hệ số biến thiên liên cá thể (Between-Subject Variability - BSV, %). Phản ánh sự khác nhau về độ thanh thải và thể tích phân bố giữa các người tình nguyện.",
            )
            st.session_state["vbe_cv_inter_pct"] = float(cvb_val)
        with s_r1c3:
            cvi_val = st.number_input(
                r"CV Nội cá thể chung ($CV_{\text{intra}}$, %):",
                min_value=1.0,
                max_value=80.0,
                value=float(st.session_state.get("vbe_cv_intra_pct", 12.0)),
                step=1.0,
                key="ui_vbe_cv_intra",
                help="Hệ số biến thiên nội cá thể (Within-Subject Variability - WSV, %). Phản ánh dao động sinh học giữa các lần dùng thuốc của cùng một người.",
            )
            st.session_state["vbe_cv_intra_pct"] = float(cvi_val)
        with s_r1c4:
            res_in = st.number_input(
                r"Sai số dư / Phân tích sinh học ($CV_{\text{res}}$, %):",
                min_value=0.0,
                max_value=15.0,
                value=float(st.session_state.get("vbe_residual_error_cv", 2.0)),
                step=0.5,
                key="ui_vbe_res_err",
                help="Sai số phân tích định lượng (Residual Assay Error, %). Phản ánh độ không đảm bảo đo của phương pháp HPLC/LC-MS.",
            )
            st.session_state["vbe_residual_error_cv"] = float(res_in)

        with st.expander("⚙️ Cài đặt Nâng cao: CV Nội cá thể riêng cho R/T, Khấu trừ Biến thiên Hòa tan & Độ nhạy", expanded=False):
            adv1, adv2, adv3 = st.columns(3)
            with adv1:
                ded_val = st.checkbox(
                    "Khấu trừ phần biến thiên hòa tan khỏi tổng CV nội cá thể",
                    value=bool(st.session_state.get("vbe_deduct_diss_var", True)),
                    key="ui_vbe_deduct",
                    help="Tự động trừ phương sai hòa tan in vitro khỏi tổng phương sai nội cá thể để tránh nhân đôi biến thiên.",
                )
                st.session_state["vbe_deduct_diss_var"] = ded_val
                sep_cv = st.checkbox(
                    "Thiết lập CV nội cá thể riêng biệt cho R và T",
                    value=bool(st.session_state.get("vbe_use_separate_intra_cv", False)),
                    key="ui_vbe_sep_cv",
                    help="Cho phép gán mức độ biến thiên nội cá thể khác nhau cho thuốc thử (T) và thuốc đối chứng (R).",
                )
                st.session_state["vbe_use_separate_intra_cv"] = sep_cv
            with adv2:
                if sep_cv:
                    cv_r_in = st.number_input(r"CV Nội cá thể của R ($CV_{\text{intra,R}}$, %):", min_value=1.0, max_value=80.0, value=float(st.session_state.get("vbe_cv_intra_R_pct", cvi_val)), key="ui_vbe_cv_r", help="CV nội cá thể thuốc đối chứng R (%)")
                    cv_t_in = st.number_input(r"CV Nội cá thể của T ($CV_{\text{intra,T}}$, %):", min_value=1.0, max_value=80.0, value=float(st.session_state.get("vbe_cv_intra_T_pct", cvi_val)), key="ui_vbe_cv_t", help="CV nội cá thể thuốc thử T (%)")
                    st.session_state["vbe_cv_intra_R_pct"] = float(cv_r_in)
                    st.session_state["vbe_cv_intra_T_pct"] = float(cv_t_in)
                else:
                    st.caption("Đang dùng chung CV nội cá thể cho cả R và T.")
            with adv3:
                d_mult = st.slider(
                    "Hệ số co giãn biến thiên hòa tan (Sensitivity Multiplier):",
                    min_value=0.0,
                    max_value=2.5,
                    value=float(st.session_state.get("vbe_diss_cv_multiplier", 1.0)),
                    step=0.1,
                    key="ui_vbe_diss_mult",
                    help="Hệ số khuếch đại độ biến thiên hòa tan (1.0 = giữ nguyên theo thực nghiệm, >1.0 = tăng độ phân tán).",
                )
                st.session_state["vbe_diss_cv_multiplier"] = float(d_mult)

        if st.button("🚀 Áp dụng Thiết kế & Chạy Mô phỏng Thử nghiệm VBE", type="primary", width="stretch", key="btn_vbe_run_s4", help="Thực hiện chuỗi mô phỏng toàn diện qua tích chập số học với mô hình IVIVC Mức A đã khóa."):
            run_full_vbe_pipeline(show_progress=True)
            vbe = st.session_state["vbe_stage"]
            st.toast("Đã chạy xong mô phỏng thử nghiệm lâm sàng ảo theo thiết kế mới!", icon="🧬")

        if vbe.get("is_ready", False):
            var_seg = vbe["step5_simulation"]["variance_segregation_info"]
            st.success(
                f"✅ **Chuỗi Mô phỏng VBE đã sẵn sàng:** "
                f"$\\sigma_{{BSV}} = {var_seg['sigma_bsv']:.4f}$, "
                f"$\\sigma_{{WSV,R,sys}} = {var_seg['sigma_wsv_R_systemic']:.4f}$, "
                f"$\\sigma_{{WSV,T,sys}} = {var_seg['sigma_wsv_T_systemic']:.4f}$."
            )

    # ==========================================================================
    # BƯỚC 3: MÔ PHỎNG ĐƯỜNG CONG CPLASMA CÁ THỂ QUA MÔ HÌNH LEVEL A IVIVC
    # ==========================================================================
    with sub_tabs[2]:
        c_h73, c_p73 = st.columns([4.0, 1.5])
        with c_h73:
            st.markdown(r"#### 🧪 Bước 3: Mô phỏng Nồng độ Huyết tương Cá thể $C_{\mathrm{plasma}}(t)$ qua Chuỗi Tích chập IVIVC Mức A")
        with c_p73:
            render_tab7_step3_popover()
        if vbe.get("is_ready", False):
            app_chk = vbe["step5_applicability"]
            locked_ivivc = st.session_state["locked_ivivc_model"]
            locked_uir = st.session_state["locked_uir_model"]
            levy_eq = locked_ivivc.get("levy_reg", {}).get("formula_text", "")
            la_eq = locked_ivivc.get("level_a_reg", {}).get("formula_text", "")
            if locked_ivivc.get("ivivc_response_mode", "normalized_f_abs") == "dose_fraction_tcutoff":
                tc_part = (
                    f", $T_{{\\text{{cutoff}}}} = {float(locked_ivivc.get('tcutoff_h', 12.0)):.2f}\\text{{ h}}$"
                    if locked_ivivc.get("use_tcutoff", False)
                    else ""
                )
                bio_vbe_txt = f"Chế độ `%F(t) (% Liều)`{tc_part}"
            else:
                bio_vbe_txt = f"$F_{{tb}} = {locked_ivivc['mean_F_bioavail']:.3f}$"

            st.info(
                f"🔗 **Chuỗi Mô hình Đang Liên kết Thực tế (Provenance & Model Lineage):** \n"
                f"- **Đáp ứng xung hệ thống (Phân hệ 1):** `{locked_uir['model_name']}` ($t_{{1/2}} = {app_chk['t_half_systemic_h']:.2f}\\text{{ h}}$, Washout tối thiểu khuyến nghị $\\ge {app_chk['min_washout_recommended_h']:.1f}\\text{{ h}}$) \n"
                f"- **Phương trình Levy Plot (Phân hệ 4):** `{levy_eq}` \n"
                f"- **Phương trình Tương quan Level A (Phân hệ 4):** `{la_eq}` ({bio_vbe_txt}) \n"
                f"- **Trạng thái Thẩm định Mô hình (Phân hệ 5):** `{app_chk['validation_status']}`"
            )
            for w_app in app_chk["warnings"]:
                st.warning(f"⚠️ {w_app}")

            sim_info = vbe["step5_simulation"]
            cp_df = sim_info["stored_cplasma_df"]
            trajs = sim_info["diss_trajectories_trial1"]
            n_req_trials_s3 = int(st.session_state.get("vbe_n_trials", 10))

            st.markdown(
                "##### 📈 [KẾT QUẢ CỦA TRIAL 1] Đồ thị hoà tan & Đường cong Nồng độ Huyết tương $C_{\\mathrm{plasma}}(t)$ (Chỉ riêng Trial 1)"
            )
            st.caption(
                f"📌 **Phân định phạm vi kết quả ở Bước 3:** "
                f"**(1) Ba đồ thị bên dưới** là **kết quả của riêng Trial 1 (Thử nghiệm #1)**. "
                f"**(2) Dữ liệu chạy nhiều Trial ({n_req_trials_s3} Trials)** đã được mô phỏng đầy đủ trong bộ nhớ để chuyển sang phân tích NCA ở Bước 4 và tính $P(\\text{{BE}})$ ở Bước 5."
            )

            fig_sim = make_subplots(
                rows=1,
                cols=3,
                subplot_titles=(
                    "1. Đồ thị hoà tan Cá thể (Trial 1)",
                    "2. C<sub>plasma</sub> TB Quần thể ± 90% PI (Trial 1)",
                    "3. Đường cong C<sub>plasma</sub> Cá thể — Spaghetti (Trial 1)",
                ),
                horizontal_spacing=0.09,
            )

            # Subplot 1: Synthetic individual dissolution trajectories
            r_shown, t_shown = False, False
            for trj in trajs[:40]:
                is_r = trj["Treatment"] == "R"
                fig_sim.add_trace(
                    go.Scatter(
                        x=trj["t_grid"],
                        y=trj["diss_pct"],
                        mode="lines",
                        name="Viên cá thể R" if is_r else "Viên cá thể T",
                        line=dict(color="rgba(37, 99, 235, 0.25)" if is_r else "rgba(5, 150, 105, 0.25)", width=1.2),
                        showlegend=(not r_shown if is_r else not t_shown),
                    ),
                    row=1,
                    col=1,
                )
                if is_r:
                    r_shown = True
                else:
                    t_shown = True

            # Subplot 2 & 3: Population mean & Spaghetti from Trial 1
            if not cp_df.empty:
                cp_tr1 = cp_df[cp_df["Trial"] == 1]
                agg_df = (
                    cp_tr1.groupby(["Treatment", "Time"])["Cplasma"]
                    .agg(
                        mean_c="mean",
                        p05=lambda s: np.percentile(s, 5),
                        p95=lambda s: np.percentile(s, 95),
                    )
                    .reset_index()
                )
                for trt_code, col_hex, fill_rgba in [
                    ("R", "#2563eb", "rgba(37, 99, 235, 0.14)"),
                    ("T", "#059669", "rgba(5, 150, 105, 0.14)"),
                ]:
                    sub_a = agg_df[agg_df["Treatment"] == trt_code]
                    if not sub_a.empty:
                        fig_sim.add_trace(
                            go.Scatter(
                                x=np.concatenate([sub_a["Time"], sub_a["Time"][::-1]]),
                                y=np.concatenate([sub_a["p95"], sub_a["p05"][::-1]]),
                                fill="toself",
                                fillcolor=fill_rgba,
                                line=dict(color="rgba(255,255,255,0)"),
                                name=f"Dải 5–95% ({trt_code})",
                            ),
                            row=1,
                            col=2,
                        )
                        fig_sim.add_trace(
                            go.Scatter(
                                x=sub_a["Time"],
                                y=sub_a["mean_c"],
                                mode="lines+markers",
                                name=f"C<sub>plasma</sub> TB ({trt_code})",
                                line=dict(color=col_hex, width=2.8),
                                marker=dict(size=6),
                            ),
                            row=1,
                            col=2,
                        )

                # Spaghetti plot (tối đa 36 hồ sơ trong Trial 1)
                spag_groups = list(cp_tr1.groupby(["Subject", "Period", "Treatment"]))[:36]
                r_sp_shown, t_sp_shown = False, False
                for (s_id, p_id, trt_c), grp_s in spag_groups:
                    is_r = trt_c == "R"
                    fig_sim.add_trace(
                        go.Scatter(
                            x=grp_s["Time"],
                            y=grp_s["Cplasma"],
                            mode="lines",
                            name=f"Cá thể ({trt_c})",
                            line=dict(color="rgba(37, 99, 235, 0.30)" if is_r else "rgba(5, 150, 105, 0.30)", width=1.2),
                            showlegend=(not r_sp_shown if is_r else not t_sp_shown),
                            hovertemplate=f"Subject {s_id} | Period {p_id} ({trt_c})<br>t=%{{x}}h, C=%{{y:.3f}} mg/L<extra></extra>",
                        ),
                        row=1,
                        col=3,
                    )
                    if is_r:
                        r_sp_shown = True
                    else:
                        t_sp_shown = True

            fig_sim.update_xaxes(title_text="Thời gian Hòa tan (h)", row=1, col=1)
            fig_sim.update_yaxes(title_text="% Hòa tan Cá thể (%)", row=1, col=1)
            fig_sim.update_xaxes(title_text="Thời gian Lấy mẫu (h)", row=1, col=2)
            fig_sim.update_yaxes(title_text="Nồng độ C<sub>plasma</sub> (mg/L)", row=1, col=2)
            fig_sim.update_xaxes(title_text="Thời gian Lấy mẫu (h)", row=1, col=3)
            fig_sim.update_yaxes(title_text="Nồng độ C<sub>plasma</sub> Cá thể (mg/L)", row=1, col=3)
            style_plotly_figure(fig_sim, height=410, legend_y=-0.24, bottom_margin=85)
            report_plot("Mô phỏng nồng độ", "Hòa tan cá thể và hồ sơ nồng độ mô phỏng", fig_sim, width="stretch")

            st.markdown("**📋 Bảng Dữ liệu Nồng độ Huyết tương Mô phỏng Định dạng Chuẩn (Hỗ trợ lọc riêng Trial 1 hoặc Gộp các Trial đã lưu):**")
            if not cp_df.empty:
                trials_avail = sorted(list(cp_df["Trial"].unique()))
                n_req_trials = int(st.session_state.get("vbe_n_trials", 20))
                st.info(
                    f"💡 **Phân định dữ liệu Chạy nhiều Trial vs. Trial 1 & Tối ưu Bộ nhớ RAM:**\n\n"
                    f"- **Chạy nhiều Trial ({n_req_trials} Trials):** Hệ thống đã mô phỏng đầy đủ **{n_req_trials} thử nghiệm lâm sàng ảo** để tính toán toàn diện các thông số PK ($C_{{\\max}}, AUC_{{0-t}}, AUC_{{0-\\infty}}$) và xác định xác suất $P(\\mathrm{{BE}})$ ở Bước 4 & Bước 5.\n"
                    f"- **Bảng dữ liệu chi tiết bên dưới:** Lưu trữ chi tiết hồ sơ nồng độ từng mốc thời gian ($C_{{\\mathrm{{plasma}}}}(t)$) cho **{len(trials_avail)} thử nghiệm đầu tiên (Trial 1 – {len(trials_avail)})**. Mặc định bộ lọc đang hiển thị **Kết quả của Trial 1**."
                )
                f_c1, f_c2, f_c3 = st.columns([0.35, 0.35, 0.30], vertical_alignment="bottom")
                with f_c1:
                    sel_tr_filt = st.selectbox(
                        "Lọc theo Thử nghiệm (Trial):",
                        options=["Tất cả các thử nghiệm được lưu"] + [f"Trial #{t}" for t in trials_avail],
                        index=1 if 1 in trials_avail else 0,
                        key="ui_vbe_cp_trial_filter",
                        help=f"Mặc định hiển thị Trial #1. Có thể chọn xem gộp {len(trials_avail)} trials đầu tiên được lưu trong RAM. Toàn bộ {n_req_trials} trials đều được phân tích đầy đủ ở Bước 4 & 5."
                    )
                with f_c2:
                    subjs_avail = sorted([str(s) for s in cp_df["Subject"].unique()])
                    sel_sub_filt = st.selectbox(
                        "Lọc theo Người tình nguyện (Subject):",
                        options=["Tất cả người tình nguyện"] + subjs_avail,
                        index=0,
                        key="ui_vbe_cp_subj_filter",
                        help="Lọc hiển thị dữ liệu nồng độ của một cá thể tình nguyện cụ thể.",
                    )
                with f_c3:
                    csv_cp = cp_df.to_csv(index=False).encode("utf-8-sig")
                    st.download_button(
                        "⬇️ Tải Dữ liệu Nồng độ (.csv)",
                        data=csv_cp,
                        file_name="VBE_Simulated_Individual_Cplasma.csv",
                        mime="text/csv",
                        width="stretch",
                        key="btn_dl_cplasma_csv",
                    )

                display_cp = cp_df.copy()
                if sel_tr_filt != "Tất cả các thử nghiệm được lưu":
                    tr_val = int(sel_tr_filt.replace("Trial #", "").strip())
                    display_cp = display_cp[display_cp["Trial"] == tr_val]
                    cp_scope_badge = f"🔬 [KẾT QUẢ CỦA TRIAL 1]" if tr_val == 1 else f"🔬 [KẾT QUẢ CỦA RIÊNG {sel_tr_filt.upper()}]"
                else:
                    cp_scope_badge = f"🌐 [KẾT QUẢ NHIỀU TRIAL ĐÃ LƯU: GỘP {len(trials_avail)} TRIALS (Trial 1 – {len(trials_avail)})]"
                if sel_sub_filt != "Tất cả người tình nguyện":
                    display_cp = display_cp[display_cp["Subject"] == sel_sub_filt]

                st.caption(
                    f"**{cp_scope_badge}** — Bảng đang hiển thị **{len(display_cp):,}** dòng nồng độ máu ({len(display_cp['Subject'].unique())} người tình nguyện, {len(display_cp['Period'].unique())} giai đoạn, {len(display_cp['Time'].unique())} mốc thời gian)."
                )
                render_table_glossary_popover(display_cp.columns, key_prefix="tab7_cp_summary")
                report_dataframe(
                    "Mô phỏng nồng độ", f"Nồng độ huyết tương mô phỏng ({sel_tr_filt}, {sel_sub_filt})",
                    display_cp,
                    column_config=get_column_config(display_cp.columns, overrides={
                        "Trial": st.column_config.NumberColumn("Thử nghiệm", format="%d", help="Số thứ tự thử nghiệm ảo"),
                        "Subject": st.column_config.TextColumn("Mã Đối tượng (Subject)", help="Mã người tình nguyện"),
                        "Sequence": st.column_config.TextColumn("Trình tự (Sequence)"),
                        "Period": st.column_config.NumberColumn("Giai đoạn (Period)", format="%d"),
                        "Treatment": st.column_config.TextColumn("Thuốc (R/T)", help="R: Reference, T: Test"),
                        "Time": st.column_config.NumberColumn("Thời gian (h)", format="%.2f"),
                        "Cplasma": st.column_config.NumberColumn("Cplasma (mg/L)", format="%.4f"),
                    }),
                    width="stretch",
                    hide_index=True,
                    height=300,
                )
            else:
                st.info("Chưa có dữ liệu nồng độ huyết tương mô phỏng.")

    # ==========================================================================
    # BƯỚC 4: PHÂN TÍCH DƯỢC ĐỘNG HỌC KHÔNG NGĂN CÁ THỂ (INDIVIDUAL NCA)
    # ==========================================================================
    with sub_tabs[3]:
        c_h74, c_p74 = st.columns([4.0, 1.5])
        with c_h74:
            st.markdown("#### 📐 Bước 4: Phân tích Dược động học Không ngăn (NCA) cho Từng Hồ sơ Cá thể")
        with c_p74:
            render_tab7_step4_popover()
        nca_c1, nca_c2, nca_c3 = st.columns([1.4, 1.0, 1.0], vertical_alignment="bottom")
        with nca_c1:
            nca_opts = ["Linear-Up / Log-Down", "Linear Trapezoidal (Hình thang tuyến tính)"]
            cur_nm = st.session_state.get("vbe_nca_method", nca_opts[0])
            sel_nm = st.selectbox(
                "Phương pháp Tích phân Diện tích Dưới Đường cong (AUC):",
                options=nca_opts,
                index=nca_opts.index(cur_nm) if cur_nm in nca_opts else 0,
                key="ui_vbe_nca_method",
            )
        with nca_c2:
            lloq_in = st.number_input(
                "Giới hạn định lượng dưới — LLOQ (mg/L, 0 = Không lọc BLQ):",
                min_value=0.0,
                max_value=5.0,
                value=float(st.session_state.get("vbe_lloq", 0.0)),
                step=0.05,
                key="ui_vbe_lloq",
            )
        with nca_c3:
            if st.button("🔄 Tính lại NCA Cá thể", width="stretch", key="btn_vbe_recalc_nca"):
                st.session_state["vbe_nca_method"] = sel_nm
                st.session_state["vbe_lloq"] = float(lloq_in)
                run_full_vbe_pipeline(show_progress=False)
                vbe = st.session_state["vbe_stage"]

        if vbe.get("is_ready", False):
            nca_df = vbe["step6_nca_df"]
            n_trials_nca = int(nca_df["Trial"].nunique()) if not nca_df.empty and "Trial" in nca_df.columns else 1
            n_valid = int((nca_df["NCA status"] == "VALID").sum())
            n_tot_prof = len(nca_df)
            nca_tr1_df = nca_df[nca_df["Trial"] == 1].copy() if not nca_df.empty and "Trial" in nca_df.columns else nca_df.copy()
            n_tr1_prof = len(nca_tr1_df)

            st.caption(
                f"**[KẾT QUẢ CHẠY NHIỀU TRIAL — TOÀN BỘ {n_trials_nca} TRIALS]:** Đã tính toán độc lập **{n_tot_prof}** hồ sơ cá thể (`Trial × Subject × Period × Treatment`), "
                f"trong đó **Trial 1** có **{n_tr1_prof}** hồ sơ cá thể. "
                f"Tổng số hồ sơ đạt đầy đủ tiêu chuẩn pha thải trừ cuối (`VALID`): **{n_valid}/{n_tot_prof}**."
            )
            st.info(
                "🧠 **Thuật toán Chọn Số Thời điểm Cuối Tính $\\lambda_z$ Thông minh (Smart $\\lambda_z$ Selection — Phoenix WinNonlin & EMA/FDA):** "
                "Hệ thống tự động rà soát mọi tổ hợp thời điểm $k \\ge 3$ sau $T_{\\max}$, lựa chọn khoảng thời gian tối đa hóa hệ số xác định hiệu chỉnh $R^2_{\\text{adj}}$ "
                "và tối thiểu hóa tiêu chuẩn thông tin Akaike ($\\text{AIC} = k \\ln(\\text{SSR}/k) + 2p$) nhằm phản ánh chính xác nhất tốc độ thải trừ thực tế."
            )

            nca_scope_opts = [
                f"🌐 Kết quả chạy nhiều Trial (Gộp toàn bộ {n_trials_nca} Trials — {n_tot_prof} hồ sơ)",
                f"🔬 Kết quả của riêng Trial 1 (Chỉ Thử nghiệm #1 — {n_tr1_prof} hồ sơ)",
            ]
            sel_nca_scope = st.radio(
                "Chọn phạm vi kết quả NCA muốn xem trên Đồ thị Boxplot & Bảng dữ liệu:",
                options=nca_scope_opts,
                horizontal=True,
                key="rb_vbe_nca_scope",
                help="Chọn hiển thị kết quả NCA gộp của toàn bộ nhiều Trial (Multi-Trial) hoặc chỉ riêng của Trial 1.",
            )
            is_nca_trial1_only = sel_nca_scope == nca_scope_opts[1]
            nca_view_df = nca_tr1_df if is_nca_trial1_only else nca_df
            nca_scope_tag = "Chỉ riêng Trial 1" if is_nca_trial1_only else f"Chạy nhiều Trial: Gộp {n_trials_nca} Trials"

            if is_nca_trial1_only:
                st.markdown(f"##### 🔬 [KẾT QUẢ CỦA TRIAL 1] Đồ thị Phân phối & Bảng NCA Cá thể ({n_tr1_prof} hồ sơ của Trial 1)")
            else:
                st.markdown(f"##### 🌐 [KẾT QUẢ CHẠY NHIỀU TRIAL] Đồ thị Phân phối & Bảng NCA Cá thể (Gộp toàn bộ {n_trials_nca} Trials — {n_tot_prof} hồ sơ)")

            fig_nca = make_subplots(
                rows=1,
                cols=3,
                subplot_titles=(
                    f"1. Phân phối C<sub>max</sub> ({nca_scope_tag})",
                    f"2. Phân phối AUC<sub>0-t</sub> ({nca_scope_tag})",
                    f"3. Phân phối AUC<sub>0-∞</sub> ({nca_scope_tag})",
                ),
                horizontal_spacing=0.10,
            )
            for col_idx, ep_col in enumerate(["Cmax", "AUC0-t", "AUC0-inf"], start=1):
                for trt_code, col_hex in [("R", "#2563eb"), ("T", "#059669")]:
                    sub_e = nca_view_df[nca_view_df["Treatment"] == trt_code]
                    fig_nca.add_trace(
                        go.Box(
                            y=sub_e[ep_col],
                            x=sub_e["Treatment"],
                            name=f"{trt_code} ({format_html_math_symbols(ep_col)})",
                            marker_color=col_hex,
                            boxmean=True,
                            showlegend=(col_idx == 1),
                        ),
                        row=1,
                        col=col_idx,
                    )
            fig_nca.update_yaxes(title_text="C<sub>max</sub> (mg/L)", row=1, col=1)
            fig_nca.update_yaxes(title_text="AUC<sub>0-t</sub> (mg·h/L)", row=1, col=2)
            fig_nca.update_yaxes(title_text="AUC<sub>0-∞</sub> (mg·h/L)", row=1, col=3)
            style_plotly_figure(fig_nca, height=370, legend_y=-0.20, bottom_margin=65)
            report_plot("Phân tích dược động học cá thể", "Phân bố thông số dược động học cá thể", fig_nca, width="stretch")

            st.markdown(
                f"**📋 {'[KẾT QUẢ CỦA TRIAL 1]' if is_nca_trial1_only else f'[KẾT QUẢ CHẠY NHIỀU TRIAL — {n_trials_nca} TRIALS]'} "
                f"Bảng Thông số Dược động học Không ngăn Cá thể ({nca_scope_tag} — {len(nca_view_df)} hồ sơ):**"
            )
            render_table_glossary_popover(nca_view_df.columns, key_prefix="tab7_nca_summary")
            report_dataframe(
                "Phân tích dược động học cá thể", "Thông số dược động học cá thể",
                nca_view_df,
                column_config=get_column_config(nca_view_df.columns),
                width="stretch",
                hide_index=True,
                height=280,
            )
            nca_dl1, nca_dl2 = st.columns(2)
            with nca_dl1:
                st.download_button(
                    f"⬇️ Tải Bảng NCA Cá thể — Toàn bộ {n_trials_nca} Trials [Nhiều Trial] (.csv)",
                    data=nca_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_Subject_Level_NCA_AllTrials.csv",
                    mime="text/csv",
                    width="stretch",
                    key="btn_dl_nca_all_trials",
                )
            with nca_dl2:
                st.download_button(
                    "⬇️ Tải Bảng NCA Cá thể — Chỉ riêng Trial 1 [Trial 1] (.csv)",
                    data=nca_tr1_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_Subject_Level_NCA_Trial1.csv",
                    mime="text/csv",
                    width="stretch",
                    key="btn_dl_nca_trial1",
                )

    # ==========================================================================
    # BƯỚC 5: PHÂN TÍCH THỐNG KÊ BE PHÁP QUY, XÁC SUẤT P(BE) & BÁO CÁO
    # ==========================================================================
    with sub_tabs[4]:
        c_h75, c_p75 = st.columns([4.0, 1.5])
        with c_h75:
            st.markdown("#### 📊 Bước 5: Phân tích Thống kê Tương đương Sinh học Pháp quy (FDA / EMA / ICH M13A) & Xác suất $P(\\text{BE})$")
        with c_p75:
            render_tab7_step5_popover()
        st.warning(
            "📌 **Lưu ý Giải thích Kết quả $P(\\text{BE})$:** Xác suất $P(\\text{BE})$ là ước lượng xác suất dựa trên mô phỏng dưới các giả định của mô hình IVIVC và phân bố biến thiên, "
            "không phải bằng chứng lâm sàng trực tiếp thay thế cho kết quả thử nghiệm lâm sàng thực tế. Một thử nghiệm đơn lẻ đạt không đồng nghĩa toàn bộ dự án đạt nếu $P(\\text{BE})$ tổng hợp thấp."
        )

        cur_reg7 = st.session_state.get("vbe_regulatory_mode", REGULATORY_AUTHORITIES[0])
        sel_reg7 = st.selectbox(
            "Khung pháp quy đánh giá BE", REGULATORY_AUTHORITIES,
            index=REGULATORY_AUTHORITIES.index(cur_reg7) if cur_reg7 in REGULATORY_AUTHORITIES else 0,
            key="ui_vbe_reg_mode_s7", on_change=_sync_regulatory_widget, args=('ui_vbe_reg_mode_s7',),
        )
        mode = st.session_state.get('vbe_be_criteria_mode', 'ABE')
        st.caption(f"{BE_MODE_LABELS[mode]}. Điều chỉnh thiết kế, dạng bào chế và tiêu chí tại Bước 2.")
        vbe_current = st.session_state.get('_calculation_versions', {}).get('vbe') == input_signature('vbe')
        if vbe.get('is_ready') and not vbe_current:
            st.warning("Kết quả VBE bên dưới dùng cấu hình của lần chạy trước. Chạy lại VBE để đánh giá cấu hình hiện tại.")

        if vbe.get("is_ready", False):
            be_st = vbe["step7_be_stats"]
            p_be = be_st["P_BE_pct"]
            n_comp_trials = int(be_st.get("n_completed", 1))

            st.info(
                f"🧭 **Bảng Phân định Rõ ràng: Kết quả VBE Chạy nhiều Trial vs. Kết quả VBE của Trial 1**\n\n"
                f"1. **🌐 Kết quả VBE chạy nhiều Trial (Đa thử nghiệm — Tổng hợp trên toàn bộ {n_comp_trials} Trials, từ `Trial #1` đến `Trial #{n_comp_trials}`):**\n"
                f"   - **Mục I.1:** Số lượng Trial Đạt / Không đạt và **Xác suất thành công tổng hợp $P(\\text{{BE}})$** (kèm 95% CI Wilson & MCSE).\n"
                f"   - **Mục I.2:** **Biểu đồ Forest Plot** biểu diễn GMR T/R (%) và 90% CI của từng Trial (`Trial #1` $\\to$ `Trial #{n_comp_trials}`).\n"
                f"   - **Mục I.3:** **Bảng Tổng hợp Kết quả Từng Thử nghiệm Ảo** (`trial_summary_df`) và **Bảng Chi tiết TOST của Toàn bộ {n_comp_trials} Trials** (`endpoint_details_df`).\n"
                f"   - **Phần III:** **Phân tích Độ nhạy Đa kịch bản** (mỗi kịch bản chạy lặp lại 5 Trials độc lập).\n"
                f"2. **🔬 Kết quả VBE của riêng Trial 1 (Thử nghiệm #1 — Báo cáo thống kê lâm sàng đại diện đơn lẻ):**\n"
                f"   - **Mục II.1:** **Bảng Kết quả Kiểm định TOST (90% CI) Chi tiết của Trial 1** (`trial1_endpoint_df`).\n"
                f"   - **Mục II.2:** **Bảng Phân tích Phương sai ANOVA, $CV_{{\\text{{intra}}}}, CV_{{\\text{{inter}}}}$ & Lực thống kê TOST (Post-hoc Power %) của Trial 1**.\n"
                f"   - **Mục II.3:** **Phân tích Thống kê Phi tham số $T_{{\\max}}$ (Wilcoxon & Hodges-Lehmann 90% CI) của Trial 1**.\n"
                f"   - **Mục II.4:** **Chẩn đoán Sai số Thô (Outliers $|r| > 3.0$, Tukey IQR) & Phân tích Độ nhạy Loại trừ Ngoại lai của Trial 1**."
            )

            # ==================================================================
            # PHẦN I: KẾT QUẢ VBE CHẠY NHIỀU TRIAL (MULTI-TRIAL RESULTS)
            # ==================================================================
            st.markdown(
                f"### 🌐 PHẦN I: KẾT QUẢ VBE CHẠY NHIỀU TRIAL (Đa thử nghiệm: Tổng hợp trên {n_comp_trials} Trials — Trial #1 → Trial #{n_comp_trials})"
            )
            st.markdown(
                f"**I.1. [KẾT QUẢ CHẠY NHIỀU TRIAL] Các Chỉ số Tổng hợp Đa thử nghiệm & Xác suất Tương đương Sinh học $P(\\text{{BE}})$ ({n_comp_trials} Trials):**"
            )
            itt_p = float(be_st.get("P_BE_itt_pct", p_be))
            itt_lo = float(be_st.get("P_BE_itt_ci95_low", be_st["P_BE_ci95_low"]))
            itt_hi = float(be_st.get("P_BE_itt_ci95_high", be_st["P_BE_ci95_high"]))
            cv_real_cmax = float(be_st.get("realized_cv_intra_cmax_pct", np.nan))
            cv_real_auc = float(be_st.get("realized_cv_intra_auc_pct", np.nan))
            mcse_val = float(be_st.get("P_BE_itt_mcse_pct", np.nan))
            st.caption(
                f"Sai số chuẩn Monte Carlo của $P(\\text{{BE}})$ trên {be_st['n_requested']} trial yêu cầu: {mcse_val:.2f} điểm phần trăm. "
                + rf"$P(\text{{BE}})_{{\text{{ITT}}}}$ (trên {be_st['n_requested']} Trials yêu cầu): **{itt_p:.1f}%** "
                + f"(95% CI: [{itt_lo:.1f}%, {itt_hi:.1f}%]) | "
                + rf"CV thực chứng trung vị: $C_{{\max}} = {cv_real_cmax:.1f}\%$, "
                + rf"$\mathrm{{AUC}}_{{0-t}} = {cv_real_auc:.1f}\%$."
            )

            sm1, sm2, sm3, sm4, sm5 = st.columns(5)
            sm1.metric("Số Trial Hoàn thành / Yêu cầu [Nhiều Trial]", f"{be_st['n_completed']} / {be_st['n_requested']}")
            sm2.metric("Số Trial Hợp lệ [Nhiều Trial]", f"{be_st['n_evaluable']} (Loại: {be_st['n_non_evaluable']})")
            sm3.metric("Số Trial ĐẠT BE [Nhiều Trial]", f"{be_st['n_passing']} trials")
            sm4.metric("Số Trial KHÔNG ĐẠT [Nhiều Trial]", f"{be_st['n_failing']} trials")
            sm5.metric(
                "P(BE) trên toàn bộ Trial yêu cầu",
                f"{itt_p:.1f}%",
                f"95% CI: [{itt_lo:.1f}%, {itt_hi:.1f}%]",
            )

            target = float(vbe.get('step4_design', {}).get('target_power_pct', 80.))
            st.caption(f"Power mục tiêu đã dùng: {target:.1f}%. Đối chiếu P(BE) trên toàn bộ {be_st['n_requested']} trial yêu cầu. $P(\\text{{BE}})$ là xác suất đồng thời các endpoint đạt qua chuỗi {n_comp_trials} Trials mô phỏng; GMR/$CV$ lập cỡ mẫu không tự thay đổi đường cong IVIVC.")
            if not vbe_current or be_st['n_evaluable'] == 0:
                st.info('Cần kết quả VBE hiện hành có trial đánh giá được để đối chiếu với mục tiêu.')
            elif itt_lo >= target:
                st.success(f"[Đánh giá Đa thử nghiệm — {n_comp_trials} Trials] Cận dưới CI 95% của $P(\\text{{BE}})$ đạt mục tiêu {target:.1f}%.")
            elif itt_hi < target:
                st.warning(f"[Đánh giá Đa thử nghiệm — {n_comp_trials} Trials] CI 95% của $P(\\text{{BE}})$ nằm dưới mục tiêu {target:.1f}%; xem lại $N$ và giả định thiết kế.")
            else:
                st.info(f"[Đánh giá Đa thử nghiệm — {n_comp_trials} Trials] CI 95% còn chứa mục tiêu {target:.1f}%; cần thêm thử nghiệm mô phỏng để giảm bất định Monte Carlo.")

            # Biểu đồ Forest Plot của GMR & 90% CI qua các thử nghiệm ảo (Multi-Trial)
            st.markdown(
                f"**I.2. [KẾT QUẢ CHẠY NHIỀU TRIAL] Biểu đồ Forest Plot: Phân bố GMR & 90% CI qua Toàn bộ {n_comp_trials} Thử nghiệm (Trial #1 → Trial #{n_comp_trials}):**"
            )
            ep_df = be_st["endpoint_details_df"]
            if not ep_df.empty:
                fig_be = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        f"1. Forest Plot C<sub>max</sub> qua {n_comp_trials} Trials (Chạy nhiều Trial)",
                        f"2. Forest Plot AUC<sub>0-t</sub> qua {n_comp_trials} Trials (Chạy nhiều Trial)",
                    ),
                    horizontal_spacing=0.12,
                )
                for c_idx, ep_name in enumerate(["Cmax", "AUC0-t"], start=1):
                    sub_e = ep_df[ep_df["Thông số PK"] == ep_name]
                    if not sub_e.empty:
                        ep_html = format_html_math_symbols(ep_name)
                        err_plus = sub_e["90% CI Cận Trên (%)"] - sub_e["GMR T/R (%)"]
                        err_minus = sub_e["GMR T/R (%)"] - sub_e["90% CI Cận Dưới (%)"]
                        colors_pt = [
                            "#059669" if "PASS" in str(st_v) else "#dc2626"
                            for st_v in sub_e["Kết luận Chỉ tiêu"]
                        ]
                        fig_be.add_trace(
                            go.Scatter(
                                x=sub_e["GMR T/R (%)"],
                                y=[f"Trial #{int(t)}" for t in sub_e["Trial"]],
                                error_x=dict(
                                    type="data",
                                    symmetric=False,
                                    array=err_plus,
                                    arrayminus=err_minus,
                                    thickness=2.0,
                                    width=5,
                                ),
                                mode="markers",
                                name=f"{ep_html} (90% CI)",
                                marker=dict(size=9, color=colors_pt),
                            ),
                            row=1,
                            col=c_idx,
                        )
                        limits = sub_e["Khoảng Chấp nhận (%)"].dropna().unique()
                        if len(limits) == 1 and not limits[0].startswith("GMR"):
                            for limit in limits[0].replace("%", "").split(" – "):
                                fig_be.add_vline(x=float(limit), line_dash="dash", line_color="#dc2626", row=1, col=c_idx)
                        fig_be.add_vline(x=100.0, line_dash="dot", line_color="#64748b", row=1, col=c_idx)
                        fig_be.update_xaxes(title_text=f"GMR & 90% CI — {ep_html} (%)", row=1, col=c_idx)

                style_plotly_figure(fig_be, height=390, legend_y=-0.22, bottom_margin=75)
                report_plot("Phân tích tương đương sinh học", "GMR và khoảng tin cậy theo từng thử nghiệm", fig_be, width="stretch")

            st.markdown(
                f"**I.3. [KẾT QUẢ CHẠY NHIỀU TRIAL] Bảng Tổng hợp Kết quả Từng Thử nghiệm Ảo (Trial-Level Summary Table: Trial #1 → Trial #{n_comp_trials}):**"
            )
            render_table_glossary_popover(be_st["trial_summary_df"].columns, key_prefix="tab7_be_trial_sum")
            report_dataframe(
                "Phân tích tương đương sinh học", "Tổng hợp kết quả từng thử nghiệm ảo",
                be_st["trial_summary_df"],
                column_config=get_column_config(be_st["trial_summary_df"].columns),
                width="stretch",
                hide_index=True,
                height=240,
            )

            with st.expander(
                f"📋 Xem Bảng Chi tiết TOST 90% CI của Toàn bộ {n_comp_trials} Trials × Các Chỉ tiêu PK [KẾT QUẢ CHẠY NHIỀU TRIAL]",
                expanded=False,
            ):
                render_table_glossary_popover(be_st["endpoint_details_df"].columns, key_prefix="tab7_be_all_ep")
                report_dataframe(
                    "Phân tích tương đương sinh học", "Chi tiết chỉ tiêu tương đương sinh học theo thử nghiệm",
                    be_st["endpoint_details_df"],
                    column_config=get_column_config(be_st["endpoint_details_df"].columns),
                    width="stretch",
                    hide_index=True,
                    height=260,
                )

            st.divider()

            # ==================================================================
            # PHẦN II: KẾT QUẢ VBE CỦA RIÊNG TRIAL 1 (SINGLE-TRIAL DETAILED REPORT)
            # ==================================================================
            st.markdown("### 🔬 PHẦN II: KẾT QUẢ VBE CỦA RIÊNG TRIAL 1 (Phân tích Chuyên sâu Thử nghiệm #1)")
            st.caption(
                "📌 **Lưu ý:** Toàn bộ các bảng phân tích dưới đây (Mục II.1 đến II.4: Bảng TOST chi tiết, Bảng ANOVA, Post-hoc Power, "
                "Kiểm định phi tham số $T_{\\max}$ và Chẩn đoán Outliers) đều là **kết quả tính toán của riêng Trial 1 (Thử nghiệm #1)** — "
                "đại diện cho báo cáo thống kê của một nghiên cứu lâm sàng đơn lẻ theo chuẩn EMA / US FDA / ICH M13A."
            )

            st.markdown("**II.1. [KẾT QUẢ CỦA TRIAL 1] Bảng Kết quả Hai Kiểm định Một Phía (TOST — Khoảng tin cậy 90%) Chi tiết của Trial 1:**")
            render_table_glossary_popover(be_st["trial1_endpoint_df"].columns, key_prefix="tab7_be_t1_ep")
            report_dataframe(
                "Phân tích tương đương sinh học", "Kết quả tương đương sinh học của thử nghiệm thứ nhất",
                be_st["trial1_endpoint_df"],
                column_config=get_column_config(be_st["trial1_endpoint_df"].columns),
                width="stretch",
                hide_index=True,
            )

            # ==================================================================
            # II.2. BẢNG PHÂN TÍCH PHƯƠNG SAI ANOVA, CV VÀ LỰC THỐNG KÊ TOST (TRIAL 1)
            # ==================================================================
            with st.expander(
                "📊 II.2. [KẾT QUẢ CỦA TRIAL 1] Bảng Phân tích Phương sai ANOVA, Hệ số Biến thiên ($CV_{\\text{intra}}, CV_{\\text{inter}}$) & Lực Thống kê TOST (Power %) — Chỉ tính trên Trial 1",
                expanded=True,
            ):
                st.markdown(
                    "📌 **Phạm vi dữ liệu: Chỉ riêng Trial 1 (Thử nghiệm #1).** "
                    "Theo hướng dẫn **EMA (CPMP/EWP/QWP/1401/98 Rev. 1)** và **US FDA Guidance on Bioequivalence Studies**, "
                    "mô hình phân tích phương sai ANOVA cho thiết kế chéo $2 \\times 2$ (hoặc mô hình tuyến tính tổng quát) trên dữ liệu của **Trial 1** phân tách các thành phần biến thiên: "
                    "**Sequence** (kiểm định qua biến thiên giữa các cá thể), **Period**, **Treatment** và **Sai số Dư (Residual Error)**. "
                    "Từ phương sai dư thang log của **Trial 1**, hệ số biến thiên nội cá thể $CV_{\\text{intra}}$ và liên cá thể $CV_{\\text{inter}}$ được ước lượng cùng Lực thống kê hậu nghiệm (Post-hoc Power TOST của Trial 1)."
                )

                sel_anova_ep = st.radio(
                    "Chọn Chỉ tiêu Dược động học để xem Bảng ANOVA & Power TOST (của Trial 1):",
                    options=["Cmax", "AUC0-t", "AUC0-inf"],
                    format_func=format_katex_math_symbols,
                    horizontal=True,
                    key="rb_vbe_anova_ep",
                    help=r"Chọn chỉ tiêu PK ($C_{\max}$, $AUC_{0-t}$, $AUC_{0-\infty}$) để xem chi tiết bảng phân tích phương sai ANOVA và tính Power TOST của riêng Trial 1.",
                )
                ep_disp_anova = format_katex_math_symbols(sel_anova_ep)

                t1_anova_map = be_st.get("trial1_anova", {})
                t1_power_map = be_st.get("trial1_power_tost", {})

                ep_anova = t1_anova_map.get(sel_anova_ep, {})
                ep_power = t1_power_map.get(sel_anova_ep, {})

                ap1, ap2, ap3 = st.columns(3)
                cv_in_val = ep_anova.get("cv_intra_pct", np.nan)
                cv_bet_val = ep_anova.get("cv_inter_pct", np.nan)
                pow_val = ep_power.get("power_pct", np.nan)

                with ap1:
                    st.metric(
                        f"$CV_{{\\text{{intra}}}}$ ({ep_disp_anova}) [Trial 1]",
                        f"{cv_in_val:.2f}%" if np.isfinite(cv_in_val) else "N/A",
                        help=r"$CV_{\text{intra}} = \sqrt{\exp(MS_{\text{res}}) - 1} \times 100\%$ ước lượng từ phương sai dư mô hình ANOVA của riêng Trial 1."
                    )
                with ap2:
                    st.metric(
                        f"$CV_{{\\text{{inter}}}}$ ({ep_disp_anova}) [Trial 1]",
                        f"{cv_bet_val:.2f}%" if np.isfinite(cv_bet_val) else "N/A",
                        help=r"$CV_{\text{inter}} = \sqrt{\exp(s_b^2) - 1} \times 100\%$ ước lượng từ thành phần phương sai giữa các cá thể của riêng Trial 1."
                    )
                with ap3:
                    st.metric(
                        f"Power TOST hậu nghiệm ({ep_disp_anova}) [Trial 1]",
                        f"{pow_val:.1f}%" if np.isfinite(pow_val) else "N/A",
                        help="Mô tả theo GMR và CV quan sát của Trial 1. Chế độ có scaling không dùng chỉ số này.",
                    )

                if ep_anova.get("is_valid", False):
                    st.markdown(f"**Bảng Phân tích Phương sai ANOVA của Trial 1 (Mô hình Log-Linear Model — {ep_disp_anova}):**")
                    render_table_glossary_popover(ep_anova["anova_table"].columns, key_prefix=f"tab7_anova_{sel_anova_ep}")
                    report_dataframe(
                        "Thử nghiệm thứ nhất", f"Phân tích phương sai cho {ep_disp_anova}",
                        ep_anova["anova_table"],
                        column_config=get_column_config(ep_anova["anova_table"].columns),
                        width="stretch",
                        hide_index=True,
                    )
                else:
                    st.info(f"Không có dữ liệu ANOVA hợp lệ cho chỉ tiêu {ep_disp_anova} ở Trial 1.")

            # ==================================================================
            # II.3. PHÂN TÍCH PHI THAM SỐ CHO TMAX (TRIAL 1)
            # ==================================================================
            with st.expander(
                "⏱️ II.3. [KẾT QUẢ CỦA TRIAL 1] Phân tích Thống kê Phi tham số cho $T_{\\max}$ (Non-parametric $T_{\\max}$ — EMA / FDA) — Chỉ tính trên Trial 1",
                expanded=True,
            ):
                st.markdown(
                    "📌 **Phạm vi dữ liệu: Chỉ riêng Trial 1 (Thử nghiệm #1).** "
                    "**Cơ sở Khoa học & Hướng dẫn Pháp quy (EMA Section 4.1.8 & US FDA):** "
                    "Thời gian đạt nồng độ đỉnh ($T_{\\max}$) là đại lượng động học rời rạc phụ thuộc vào lịch lấy mẫu, "
                    "không tuân theo phân phối chuẩn và không thích hợp để phân tích bằng ANOVA trên thang log. "
                    "Dữ liệu $T_{\\max}$ của **Trial 1** được đánh giá qua thống kê phi tham số: **Trung vị**, khoảng giá trị [Min – Max], "
                    "**Kiểm định Dấu xếp hạng Wilcoxon** (Wilcoxon Signed-Rank Test) và **Ước lượng điểm Hodges-Lehmann** kèm **Khoảng tin cậy phi tham số 90%**."
                )
                tmax_st = be_st.get("trial1_tmax_nonpar", {})
                if tmax_st.get("is_valid", False):
                    render_table_glossary_popover(tmax_st["summary_df"].columns, key_prefix="tab7_tmax_nonpar")
                    report_dataframe(
                        "Thử nghiệm thứ nhất", "So sánh Tmax bằng phương pháp phi tham số",
                        tmax_st["summary_df"],
                        column_config=get_column_config(tmax_st["summary_df"].columns),
                        width="stretch",
                        hide_index=True,
                    )
                    hl_val = tmax_st.get("hl_est", np.nan)
                    ci90_v = tmax_st.get("ci90", (np.nan, np.nan))
                    p_val = tmax_st.get("p_val", np.nan)
                    if np.isfinite(p_val) and p_val >= 0.05:
                        st.success(
                            f"✅ **[Kết quả của Trial 1] Đánh giá $T_{{\\max}}$ (Trial 1):** Không có sự khác biệt có ý nghĩa thống kê về thời gian đạt nồng độ đỉnh giữa Chế phẩm Thử và Chế phẩm Đối chiếu trong Trial 1 "
                            f"(Kiểm định Wilcoxon: $p = {p_val:.4f} \\ge 0.05$; Ước lượng điểm Hodges-Lehmann: $\\hat{{\\Delta}}_{{\\text{{HL}}}} = {hl_val:+.2f}$ h, "
                            f"90% CI: $[{ci90_v[0]:+.2f}, {ci90_v[1]:+.2f}]$ h)."
                        )
                    elif np.isfinite(p_val):
                        st.warning(
                            f"⚠️ **[Kết quả của Trial 1] Cảnh báo Khác biệt $T_{{\\max}}$ (Trial 1):** Phát hiện sự khác biệt có ý nghĩa thống kê về tốc độ đạt nồng độ đỉnh trong Trial 1 ($p = {p_val:.4f} < 0.05$). "
                            f"Ước lượng Hodges-Lehmann cho thấy chế phẩm Thử dịch chuyển {hl_val:+.2f} h so với Đối chiếu. "
                            f"Cần biện luận lâm sàng nếu thuốc yêu cầu khởi phát tác dụng nhanh."
                        )
                else:
                    st.info("Chưa có đủ dữ liệu để thực hiện phân tích phi tham số $T_{\\max}$ cho Trial 1.")

            # ==================================================================
            # II.4. CHẨN ĐOÁN SAI SỐ THÔ & PHÂN TÍCH ĐỘ NHẠY (TRIAL 1)
            # ==================================================================
            with st.expander(
                "⚠️ II.4. [KẾT QUẢ CỦA TRIAL 1] Chẩn đoán Sai số Thô & Phân tích Độ nhạy Loại trừ Ngoại lai (Outlier Diagnostics — EMA / FDA) — Chỉ tính trên Trial 1",
                expanded=True,
            ):
                st.markdown(
                    "📌 **Phạm vi dữ liệu: Chỉ riêng Trial 1 (Thử nghiệm #1).** "
                    "**Quy định Nghiêm ngặt của EMA (Section 4.1.10) & FDA về Xử lý Điểm Ngoại lai (Outliers):**\n"
                    "Cơ quan quản lý **nghiêm cấm loại bỏ điểm ngoại lai** khỏi đánh giá tương đương sinh học chính thức trừ khi có nguyên nhân kỹ thuật hoặc lâm sàng được lập tài liệu trước. "
                    "Phương pháp chuẩn tắc được EMA và FDA chấp thuận trên dữ liệu **Trial 1** là: (1) Nhận diện điểm nghi ngờ ngoại lai qua **Phần dư chuẩn hóa ngoại hóa (Studentized Residuals $|r| > 3.0$)** "
                    "và **Khoảng tứ phân vị Tukey ($3.0 \\times IQR$)**, (2) Thực hiện **Phân tích Độ nhạy (Sensitivity Analysis)** so sánh kết quả BE của **Trial 1** khi có và khi loại bỏ ngoại lai "
                    "để chứng minh kết luận nghiên cứu hoàn toàn vững chắc (robust)."
                )

                sel_out_ep = st.selectbox(
                    "Chọn Chỉ tiêu Dược động học để Kiểm tra Sai số Thô (trên dữ liệu Trial 1):",
                    options=["Cmax", "AUC0-t", "AUC0-inf"],
                    format_func=format_canvas_column_label,
                    key="sb_vbe_outlier_ep",
                    help=r"Chọn chỉ tiêu PK ($C_{\max}$, $AUC_{0-t}$, $AUC_{0-\infty}$) để kiểm tra các điểm nghi ngờ ngoại lai của riêng Trial 1 theo chuẩn Studentized Residuals và Tukey IQR.",
                )
                ep_disp_out = format_katex_math_symbols(sel_out_ep)
                t1_out_map = be_st.get("trial1_outliers", {})
                ep_out = t1_out_map.get(sel_out_ep, {})

                if ep_out and ep_out.get("diagnostics_df") is not None and not ep_out["diagnostics_df"].empty:
                    has_out = ep_out.get("has_outliers", False)
                    n_out = ep_out.get("n_outliers", 0)
                    out_subjs = ep_out.get("outlier_subjects", [])

                    if has_out:
                        st.warning(
                            f"⚠️ **[Kết quả của Trial 1] Phát hiện {n_out} cá thể trong Trial 1 có giá trị nghi ngờ ngoại lai vi phạm tiêu chuẩn Studentized $|r| > 3.0$ hoặc Tukey $3.0 \\times IQR$:** "
                            f"**{', '.join(map(str, out_subjs))}**. Dưới đây là bảng phân tích độ nhạy của Trial 1 đối chiếu ảnh hưởng của việc loại trừ cá thể này."
                        )
                    else:
                        st.success(
                            f"✅ **[Kết quả của Trial 1] Không phát hiện sai số thô nghiêm trọng trong Trial 1:** Toàn bộ quan sát của chỉ tiêu {ep_disp_out} (Trial 1) đều nằm trong giới hạn phần dư chuẩn hóa an toàn ($|r| \\le 3.0$)."
                        )

                    # Bảng Phân tích độ nhạy của Trial 1
                    if not ep_out.get("sensitivity_df", pd.DataFrame()).empty:
                        st.markdown(f"**Bảng Phân tích Độ nhạy Đánh giá Tương đương Sinh học của Trial 1 (Sensitivity Analysis — {ep_disp_out}):**")
                        render_table_glossary_popover(ep_out["sensitivity_df"].columns, key_prefix=f"tab7_sens_{sel_out_ep}")
                        report_dataframe(
                            "Chẩn đoán ngoại lai", f"Phân tích độ nhạy khi loại từng đối tượng ({sel_out_ep})",
                            ep_out["sensitivity_df"],
                            column_config=get_column_config(ep_out["sensitivity_df"].columns),
                            width="stretch",
                            hide_index=True,
                        )

                    # Bảng chẩn đoán phần dư chi tiết của Trial 1
                    with st.expander(f"📋 Xem Bảng Chẩn đoán Phần dư Chi tiết từng Quan sát của Trial 1 ({ep_disp_out})", expanded=False):
                        diag_df = ep_out["diagnostics_df"]
                        only_flagged = st.checkbox(
                            "Chỉ hiển thị các quan sát trong Trial 1 có cảnh báo bất thường ($|r| > 2.5$ hoặc Tukey)",
                            value=has_out,
                            key=f"chk_only_flagged_{sel_out_ep}",
                        )
                        if only_flagged:
                            filtered_diag = diag_df[
                                (diag_df["Cảnh báo Studentized (|r| > 3.0)"] != "Normal")
                                | (diag_df["Cảnh báo Tukey IQR (Hiệu số T-R)"] != "Normal")
                            ]
                            render_table_glossary_popover(filtered_diag.columns, key_prefix=f"tab7_diag_filt_{sel_out_ep}")
                            report_dataframe(
                                "Chẩn đoán ngoại lai", f"Chẩn đoán các trường hợp được đánh dấu ({sel_out_ep})",
                                filtered_diag,
                                column_config=get_column_config(filtered_diag.columns),
                                width="stretch",
                                hide_index=True,
                            )
                        else:
                            render_table_glossary_popover(diag_df.columns, key_prefix=f"tab7_diag_all_{sel_out_ep}")
                            report_dataframe(
                                "Chẩn đoán ngoại lai", f"Chẩn đoán theo từng đối tượng ({sel_out_ep})",
                                diag_df,
                                column_config=get_column_config(diag_df.columns),
                                width="stretch",
                                hide_index=True,
                            )
                else:
                    st.info(f"Chưa có dữ liệu chẩn đoán sai số thô cho chỉ tiêu {sel_out_ep} ở Trial 1.")

            st.divider()

            # ==================================================================
            # PHẦN III: PHÂN TÍCH ĐỘ NHẠY ĐA KỊCH BẢN (MULTI-SCENARIO SENSITIVITY GRID)
            # ==================================================================
            st.markdown("### 🧪 PHẦN III: KẾT QUẢ CHẠY NHIỀU TRIAL — PHÂN TÍCH ĐỘ NHẠY ĐA KỊCH BẢN (5 Trials / Kịch bản)")
            with st.expander(
                "🔬 III.1. [KẾT QUẢ CHẠY NHIỀU TRIAL — 5 TRIALS/KỊCH BẢN] Phân tích Độ nhạy Đa kịch bản (Multi-Scenario: Biến thiên Hòa tan, CV Nội, CV Liên)",
                expanded=False,
            ):
                st.caption(
                    "📌 **Phạm vi dữ liệu: Chạy nhiều Trial (5 Trials độc lập cho mỗi kịch bản × 6 kịch bản = 30 Trials mô phỏng)** "
                    "để đánh giá sự thay đổi của GMR trung bình và xác suất $P(\\text{BE})$ khi biến thiên hòa tan, $CV_{\\text{intra}}$ và $CV_{\\text{inter}}$ thay đổi."
                )
                if st.button("▶️ Chạy Phân tích Độ nhạy Đa kịch bản (5 Trials / kịch bản)", key="btn_vbe_sens", disabled=not vbe_current, help="Kích hoạt mô phỏng 6 kịch bản biến thiên khác nhau (mỗi kịch bản chạy 5 Trials) để khảo sát độ vững của kết luận BE."):
                    with st.spinner("Đang chạy 6 kịch bản phân tích độ nhạy (5 Trials / kịch bản)..."):
                        st.session_state["vbe_sensitivity_df"] = run_vbe_sensitivity_grid(
                            df_clean=vbe["step1_validation"]["df_clean"],
                            r_model_info=vbe["r_model_info"],
                            t_model_info=vbe["t_model_info"],
                            locked_ivivc=st.session_state["locked_ivivc_model"],
                            locked_uir_model=st.session_state["locked_uir_model"],
                            n_subjects=int(st.session_state.get("vbe_n_subjects", 24)),
                            study_design=str(st.session_state.get("vbe_study_design", STUDY_DESIGN_OPTIONS[0])),
                            regulatory_mode=sel_reg7,
                            dose_mg=float(st.session_state.get("vbe_dose_mg", 100.0)),
                            base_cv_intra=float(st.session_state.get("vbe_cv_intra_pct", 12.0)),
                            base_cv_inter=float(st.session_state.get("vbe_cv_inter_pct", 20.0)),
                            n_trials_per_scenario=5,
                            allocation_ratio_str=st.session_state['vbe_allocation_ratio'],
                            dosage_form_type=st.session_state['vbe_dosage_form_type'],
                            **_vbe_be_options(),
                        )
                if st.session_state.get("vbe_sensitivity_df") is not None:
                    render_table_glossary_popover(st.session_state["vbe_sensitivity_df"].columns, key_prefix="tab7_sens_grid")
                    report_dataframe(
                        "Phân tích độ nhạy", "Kết quả phân tích độ nhạy của mô phỏng",
                        st.session_state["vbe_sensitivity_df"],
                        column_config=get_column_config(st.session_state["vbe_sensitivity_df"].columns),
                        width="stretch",
                        hide_index=True,
                    )

            # Xuất dữ liệu kết quả VBE
            st.markdown("#### 📥 Xuất Dữ liệu Kết quả VBE (Phân định rõ File Nhiều Trial & File Trial 1)")
            dl1, dl2, dl3, dl4 = st.columns(4)
            with dl1:
                st.download_button(
                    f"⬇️ Bảng TOST Chi tiết {n_comp_trials} Trials [Nhiều Trial] (.csv)",
                    data=be_st["endpoint_details_df"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_MultiTrial_Endpoint_Statistical_Results.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with dl2:
                st.download_button(
                    f"⬇️ Bảng Tổng hợp Từng Trial [Nhiều Trial] (.csv)",
                    data=be_st["trial_summary_df"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_MultiTrial_Level_Summary.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with dl3:
                st.download_button(
                    "⬇️ Bảng TOST Chi tiết của Trial 1 [Trial 1] (.csv)",
                    data=be_st["trial1_endpoint_df"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_Trial1_Endpoint_TOST_Results.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with dl4:
                current_version = input_signature('vbe')
                synced = st.session_state.get('_calculation_versions', {}).get('vbe') == current_version
                if st.button('📦 Chuẩn bị Excel VBE', key='prepare_vbe_excel', disabled=not synced, width='stretch'):
                    buf_xlsx = io.BytesIO()
                    with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                        vbe["step1_validation"]["df_clean"].to_excel(writer, sheet_name="1_Dissolution_RT", index=False)
                        vbe["step2_f1f2"]["criteria_df"].to_excel(writer, sheet_name="2_f1_f2_Criteria", index=False)
                        vbe["step3_fitting"]["diagnostics_df"].to_excel(writer, sheet_name="3_Dissolution_Fit_6Models", index=False)
                        vbe["step6_nca_df"].to_excel(writer, sheet_name="6_MultiTrial_Subject_NCA", index=False)
                        be_st["trial1_endpoint_df"].to_excel(writer, sheet_name="7a_Trial1_BE_TOST", index=False)
                        if be_st.get("trial1_tmax_nonpar", {}).get("is_valid", False):
                            be_st["trial1_tmax_nonpar"]["summary_df"].to_excel(writer, sheet_name="7b_Trial1_Tmax_Nonpar", index=False)
                        be_st["endpoint_details_df"].to_excel(writer, sheet_name="7c_MultiTrial_BE_Details", index=False)
                        be_st["trial_summary_df"].to_excel(writer, sheet_name="7d_MultiTrial_Summary_PBE", index=False)
                    st.session_state['_export_vbe_excel'] = (current_version, buf_xlsx.getvalue())
                prepared = st.session_state.get('_export_vbe_excel')
                if prepared and prepared[0] == current_version and synced:
                    st.download_button(
                        '📊 Tải toàn bộ kết quả VBE (.xlsx)', data=prepared[1],
                        file_name='Bao_Cao_Ket_Qua_VBE_Tab7.xlsx',
                        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        on_click='ignore', width='stretch',
                    )
