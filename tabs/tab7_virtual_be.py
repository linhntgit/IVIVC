"""
Phân hệ 7 (Tab 7): Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)
Quy trình 7 bước tuần tự tích hợp trực tiếp với Mô hình IVIVC Mức A (Level A IVIVC) và Hàm Đáp ứng Xung (UIR):
1. Nhập & Kiểm tra Dữ liệu Hòa tan In Vitro của Thuốc Đối chiếu (R) và Thuốc Thử nghiệm (T)
2. Đánh giá Tương đồng Hòa tan bằng Hệ số f1 / f2 theo Chế độ Pháp quy (US FDA & EMA)
3. Khớp Mô hình Động học Hòa tan Độc lập cho R và T (Weibull & Hill có ràng buộc vật lý)
4. Thiết kế Nghiên cứu Tương đương Sinh học Ảo (2x2 Crossover, Parallel, Full/Partial Replicate & Phân tách Biến thiên)
5. Mô phỏng Đường cong Nồng độ Huyết tương Cá thể C_plasma(t) thông qua Mô hình Level A IVIVC
6. Phân tích Dược động học Không ngăn Cá thể (Individual Noncompartmental Analysis - NCA)
7. Phân tích Thống kê Tương đương Sinh học Pháp quy (TOST 90% CI, EMA ABEL / FDA RSABE), Tính P(BE) Đa thử nghiệm & Báo cáo.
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

from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from core.state_manager import bump_editor_version
from core.vbe_engine import (
    STUDY_DESIGN_OPTIONS,
    REGULATORY_AUTHORITIES,
    VBE_DISSOLUTION_MODELS,
    normalize_vbe_model_name,
    validate_and_prepare_vbe_dissolution,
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


def _sync_regulatory_widget(source, target):
    # These controls edit one setting. Synchronize before either is rendered.
    st.session_state[target] = st.session_state[source]


def _current_power_plan():
    state = st.session_state
    ema = 'EMA' in str(state.get('vbe_regulatory_mode', '')).upper()
    nti = bool(state.get('vbe_is_nti_drug', False))
    return plan_be_sample_size(
        int(state.get('vbe_n_subjects', 24)), float(state.get('vbe_target_power_pct', 80.)),
        float(state.get('vbe_expected_gmr_pct', 95.)), float(state.get('vbe_planning_cv_pct', 20.)),
        float(state.get('vbe_dropout_pct', 0.)), str(state.get('vbe_study_design', STUDY_DESIGN_OPTIONS[0])),
        str(state.get('vbe_allocation_ratio', '1:1')),
        90. if nti and ema else 80., 10000. / 90. if nti and ema else 125.,
        scaled=bool(state.get('vbe_enable_rsabe_hvd', False)) or (nti and not ema))


def ensure_tab7_initialized() -> None:
    """Đảm bảo toàn bộ kết quả 7 bước của Tab 7 luôn sẵn sàng ngay khi mở ứng dụng."""
    ensure_tab4_calculated()
    ensure_tab5_validated()

    if "df_vbe_diss" not in st.session_state or st.session_state["df_vbe_diss"] is None:
        st.session_state["df_vbe_diss"] = get_demo_vbe_dissolution_df()

    if st.session_state.get("vbe_stage") is None:
        run_full_vbe_pipeline(show_progress=False)


@calculation('vbe', memo=True)
def run_full_vbe_pipeline(show_progress: bool = False) -> None:
    """Thực thi tuần tự chuỗi 7 bước VBE và lưu kết quả vào st.session_state['vbe_stage']."""
    ensure_tab4_calculated()
    ensure_tab5_validated()
    st.session_state.pop('_vbe_input_error', None)

    # Bước 1: Kiểm tra dữ liệu hòa tan R & T
    t_unit = st.session_state.get("vbe_diss_time_unit", "Giờ (h)")
    df_indiv = st.session_state.get("df_vbe_indiv_units", None)
    val_res = validate_and_prepare_vbe_dissolution(
        df_input=st.session_state["df_vbe_diss"],
        time_unit="min" if "phút" in str(t_unit).lower() or "min" in str(t_unit).lower() else "h",
        df_individual_units=df_indiv,
    )

    if not val_res["is_valid"] or val_res["df_clean"].empty:
        st.session_state["vbe_stage"] = {"step1_validation": val_res, "is_ready": False}
        return

    df_clean = val_res["df_clean"]

    # Bước 2: So sánh f1 / f2 theo FDA hoặc EMA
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

    # Bước 3: Khớp mô hình Weibull và Hill cho R & T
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

    # Bước 4: Thiết kế nghiên cứu & kiểm tra tính khả dụng của IVIVC
    n_subj = int(st.session_state.get("vbe_n_subjects", 24))
    design_name = str(st.session_state.get("vbe_study_design", STUDY_DESIGN_OPTIONS[0]))
    alloc_str = str(st.session_state.get("vbe_allocation_ratio", "1:1"))
    seed_val = int(st.session_state.get("vbe_random_seed", 2026))
    washout_d = float(st.session_state.get("vbe_washout_days", 7.0))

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

    # Bước 5: Mô phỏng C_plasma cá thể qua Level A IVIVC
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
        pk_times = [float(x.strip()) for x in samp_str.split(",") if x.strip() != ""]
        if len(pk_times) < 3 or not np.isfinite(pk_times).all() or min(pk_times) < 0 or any(b <= a for a, b in zip(pk_times, pk_times[1:])):
            raise ValueError('Cần ít nhất 3 mốc không âm, tăng dần và không trùng nhau.')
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

    # Bước 6: Phân tích NCA cho từng hồ sơ cá thể
    nca_method = str(st.session_state.get("vbe_nca_method", "Linear-Up / Log-Down"))
    lloq_val = float(st.session_state.get("vbe_lloq", 0.0))
    nca_df = compute_vbe_individual_nca(
        cplasma_df=sim_res["full_cplasma_df"],
        integration_method=nca_method,
        lloq=lloq_val,
    )

    # Bước 7: Phân tích thống kê BE pháp quy & tính P(BE)
    dosage_type = str(st.session_state.get("vbe_dosage_form_type", "Modified-Release (MR - Giải phóng biến đổi)"))
    enable_hvd = bool(st.session_state.get("vbe_enable_rsabe_hvd", False))
    is_nti = bool(st.session_state.get("vbe_is_nti_drug", False))

    be_stats = evaluate_regulatory_be_statistics(
        nca_df=nca_df,
        n_trials_requested=n_trials,
        study_design=design_name,
        regulatory_mode=reg_mode,
        dosage_form_type=dosage_type,
        enable_rsabe_hvd=enable_hvd,
        is_nti_drug=is_nti,
    )

    st.session_state["vbe_sensitivity_df"] = None
    st.session_state["vbe_stage"] = {
        "is_ready": True,
        "regulatory_ready": app_check["validation_status"] != "UNVALIDATED",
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
        return
    vbe = st.session_state["vbe_stage"]

    st.markdown("## 🧬 Phân hệ 7: Mô phỏng Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE)")
    st.caption(
        "Quy trình đầu - cuối (End-to-End Workflow) từ dữ liệu hòa tan của 2 sản phẩm mới (**Thuốc Đối chiếu — R** và **Thuốc Thử nghiệm — T**) "
        "→ Đánh giá $f_1/f_2$ theo chuẩn **US FDA / EMA** → Khớp 6 mô hình hòa tan (**Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar**) → Sinh hồ sơ cá thể qua **Mô hình Level A IVIVC** "
        "→ Phân tích **NCA** → Đánh giá thống kê **TOST 90% CI / RSABE (ICH M13A, FDA, EMA)** và ước lượng **Xác suất Thành công $P(\\text{BE})$**."
    )

    # Thanh trạng thái tổng quan 7 bước
    if vbe.get("is_ready", False):
        f1f2 = vbe["step2_f1f2"]
        be_st = vbe["step7_be_stats"]
        app_chk = vbe["step5_applicability"]
        top_m1, top_m2, top_m3, top_m4 = st.columns(4)
        top_m1.metric(
            "1–2. Dữ liệu & Hệ số f1 / f2",
            f"f2 = {f1f2['f2']:.2f} | f1 = {f1f2['f1']:.2f}",
            f1f2["status_code"],
        )
        top_m2.metric(
            "3. Mô hình Hòa tan R & T",
            f"R: {vbe['selected_model_R_name']} | T: {vbe['selected_model_T_name']}",
            f"R²(R)={vbe['r_model_info']['R2']:.4f}, R²(T)={vbe['t_model_info']['R2']:.4f}",
        )
        top_m3.metric(
            "4–5. Thiết kế & Mô hình IVIVC",
            f"N = {vbe['step4_design']['n_subjects']} ({vbe['step4_design']['study_design'].split('(')[0].strip()})",
            app_chk["validation_status"],
        )
        top_m4.metric(
            "6–7. Xác suất Tương đương Sinh học P(BE)",
            f"P(BE) = {be_st['P_BE_pct']:.1f}%",
            f"Đạt {be_st['n_passing']}/{be_st['n_evaluable']} thử nghiệm (95% CI: {be_st['P_BE_ci95_low']:.1f}–{be_st['P_BE_ci95_high']:.1f}%)",
        )
        if not vbe.get("regulatory_ready", False):
            st.warning("Exploratory VBE only: internal IVIVC validation is not established. "
                       "The BE statistics and P(BE) are simulations, not validated regulatory conclusions.")
    elif vbe.get("step5_applicability", {}).get("errors"):
        for issue in vbe["step5_applicability"]["errors"]:
            st.error(issue)

    sub_tabs = st.tabs(
        [
            "📥 Bước 1: Dữ liệu Hòa tan (R & T)",
            "⚖️ Bước 2: So sánh f1 / f2 (FDA & EMA)",
            "📈 Bước 3: Khớp Mô hình Hòa tan (6 Mô hình)",
            "🗂️ Bước 4: Thiết kế Nghiên cứu VBE",
            "🧪 Bước 5: Mô phỏng C_plasma Cá thể",
            "📐 Bước 6: Phân tích NCA Cá thể",
            "📊 Bước 7: Thống kê BE, P(BE) & Báo cáo",
        ]
    )

    # ==========================================================================
    # BƯỚC 1: NHẬP & KIỂM TRA DỮ LIỆU HÒA TAN (R & T)
    # ==========================================================================
    with sub_tabs[0]:
        st.markdown("#### 📥 Bước 1: Nhập & Kiểm tra Dữ liệu Hòa tan In Vitro của Thuốc Đối chiếu (R) và Thuốc Thử nghiệm (T)")
        st.info(
            "📌 **Quy tắc toàn vẹn dữ liệu:** Người dùng nhập giá trị **Trung bình (Mean %)**, **Hệ số biến thiên (CV %)** và **Số viên thử (n)** "
            "tại từng thời điểm. Hệ thống tự động tính $SD = \\text{Mean} \\times \\text{CV} / 100$ và bảo toàn nguyên vẹn số liệu thực nghiệm gốc."
        )

        s1_c1, s1_c2, s1_c3, s1_c4 = st.columns([1.1, 1.1, 1.1, 1.1], vertical_alignment="bottom")
        with s1_c1:
            t_units = ["Giờ (h)", "Phút (min — Tự động quy đổi sang giờ)"]
            cur_tu = st.session_state.get("vbe_diss_time_unit", t_units[0])
            tu_idx = t_units.index(cur_tu) if cur_tu in t_units else 0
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
                            from components.persistent_data_editor import validate_and_parse_uploaded_file
                            target_c = list(st.session_state["df_vbe_diss"].columns)
                            df_up = validate_and_parse_uploaded_file(
                                file_obj=uploaded_file,
                                filename=uploaded_file.name,
                                target_cols=target_c,
                                min_rows=3,
                            )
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
                            df_ind = pd.read_csv(indiv_file, encoding="utf-8-sig") if indiv_file.name.lower().endswith(".csv") else pd.read_excel(indiv_file)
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
                enable_upload=False,
                min_rows=3,
                on_commit=lambda: run_full_vbe_pipeline(show_progress=False),
            )

        val_res = validate_and_prepare_vbe_dissolution(
            df_input=st.session_state["df_vbe_diss"],
            time_unit="min" if "phút" in str(sel_tu).lower() else "h",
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
                fig_s1.add_hline(y=85.0, line_dash="dot", line_color="#94a3b8", annotation_text="Ngưỡng 85% (Quy tắc cắt f2)")
                fig_s1.update_xaxes(title_text="Thời gian Hòa tan Quy đổi (h)")
                fig_s1.update_yaxes(title_text="% Hòa tan Thực nghiệm (%)", range=[0, 108])
                style_plotly_figure(fig_s1, height=380, legend_y=-0.22, bottom_margin=75)
                st.plotly_chart(fig_s1, width="stretch")

    # ==========================================================================
    # BƯỚC 2: SO SÁNH TƯƠNG ĐỒNG HÒA TAN BẰNG f1 VÀ f2 (FDA & EMA)
    # ==========================================================================
    with sub_tabs[1]:
        st.markdown("#### ⚖️ Bước 2: Đánh giá Tương đồng Đường cong Hòa tan bằng Hệ số f1 và f2 (US FDA & EMA)")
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
                args=('ui_vbe_reg_mode_s2', 'ui_vbe_reg_mode_s7'),
            )
            if sel_reg != st.session_state.get("vbe_regulatory_mode"):
                st.session_state["vbe_regulatory_mode"] = sel_reg
                run_full_vbe_pipeline(show_progress=False)
                vbe = st.session_state["vbe_stage"]
        with f_c2:
            chk_85 = st.checkbox(
                "Áp dụng quy tắc lấy tối đa 1 mốc sau khi cả R & T > 85%",
                value=bool(st.session_state.get("vbe_f2_apply_85_rule", True)),
                key="ui_vbe_85_rule",
            )
            if chk_85 != st.session_state.get("vbe_f2_apply_85_rule"):
                st.session_state["vbe_f2_apply_85_rule"] = chk_85
                run_full_vbe_pipeline(show_progress=False)
                vbe = st.session_state["vbe_stage"]
        with f_c3:
            st.latex(r"f_2 = 50 \cdot \log_{10}\left\{\frac{100}{\sqrt{1 + \frac{1}{n}\sum (R_t - T_t)^2}}\right\}")

        if vbe.get("is_ready", False):
            f1f2 = vbe["step2_f1f2"]
            fm1, fm2, fm3, fm4 = st.columns(4)
            fm1.metric("Hệ số Tương đồng f2 [Chuẩn 50–100]", f"{f1f2['f2']:.2f}" if np.isfinite(f1f2["f2"]) else "N/A")
            fm2.metric("Hệ số Khác biệt f1 [FDA 0–15]", f"{f1f2['f1']:.2f}" if np.isfinite(f1f2["f1"]) else "N/A")
            fm3.metric("Số mốc thời gian dùng tính f2 (n)", f"{f1f2['n_points_used']} mốc")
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
                    f"📊 **Phân tích Đường dẫn Biến thiên Cao / Bootstrap f2 ({b_info['mode']}):** "
                    f"Trung bình $f_2 = {b_info['boot_mean_f2']:.2f}$ | Trung vị $f_2 = {b_info['boot_median_f2']:.2f}$ | "
                    f"Phân vị thứ 5 (Cận dưới 90% CI) = **{b_info['boot_ci5_lower']:.2f}**. \n\n{b_info['note']}"
                )

            tb_l, tb_r = st.columns([0.48, 0.52], gap="medium")
            with tb_l:
                st.markdown("**1. Bảng Kiểm tra Các Tiêu chí Pháp quy (FDA / EMA Criteria Checklist):**")
                st.dataframe(f1f2["criteria_df"], width="stretch", hide_index=True)
            with tb_r:
                st.markdown("**2. Bảng Chi tiết Từng Mốc Thời gian & Trạng thái Chọn Tính f1/f2:**")
                st.dataframe(
                    f1f2["comparison_df"][
                        [
                            "Time_h",
                            "R Mean (%)",
                            "T Mean (%)",
                            "R CV (%)",
                            "T CV (%)",
                            "|Rt - Tt| (%)",
                            "(Rt - Tt)²",
                            "Được chọn tính f1/f2",
                        ]
                    ],
                    width="stretch",
                    hide_index=True,
                )

    # ==========================================================================
    # BƯỚC 3: KHỚP MÔ HÌNH ĐỘNG HỌC HÒA TAN (6 MÔ HÌNH) CHO R VÀ T
    # ==========================================================================
    with sub_tabs[2]:
        st.markdown("#### 📈 Bước 3: Khớp Mô hình Động học Hòa tan Độc lập cho R và T (6 Mô hình)")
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
            )
        with s3_c2:
            cur_mt = st.session_state.get("vbe_selected_model_T", m_opts[0])
            sel_mt = st.selectbox(
                "Chọn Mô hình Hòa tan cho Test (T):",
                options=m_opts,
                index=m_opts.index(cur_mt) if cur_mt in m_opts else 0,
                key="ui_vbe_sel_mt",
            )
        with s3_c3:
            w_opts = ["Uniform (OLS)", "Weighted by Stabilized SE (CV/√n)"]
            cur_wm = st.session_state.get("vbe_fit_weighting", w_opts[0])
            sel_wm = st.selectbox(
                "Phương pháp Trọng số Khớp (Weighting):",
                options=w_opts,
                index=w_opts.index(cur_wm) if cur_wm in w_opts else 0,
                key="ui_vbe_fit_wm",
            )
        with s3_c4:
            chk_lag = st.checkbox(
                "Cho phép Thời gian trễ hòa tan (T_lag ≥ 0)",
                value=bool(st.session_state.get("vbe_fit_allow_lag", False)),
                key="ui_vbe_fit_lag",
            )

        if (
            sel_mr != st.session_state.get("vbe_selected_model_R")
            or sel_mt != st.session_state.get("vbe_selected_model_T")
            or sel_wm != st.session_state.get("vbe_fit_weighting")
            or chk_lag != st.session_state.get("vbe_fit_allow_lag")
        ):
            st.session_state["vbe_selected_model_R"] = sel_mr
            st.session_state["vbe_selected_model_T"] = sel_mt
            st.session_state["vbe_fit_weighting"] = sel_wm
            st.session_state["vbe_fit_allow_lag"] = chk_lag
            run_full_vbe_pipeline(show_progress=False)
            vbe = st.session_state["vbe_stage"]

        if vbe.get("is_ready", False):
            fit_res = vbe["step3_fitting"]
            r_mod = vbe["r_model_info"]
            t_mod = vbe["t_model_info"]

            st.markdown("**🏆 Bảng Tổng hợp Tham số & Chẩn đoán Độ phù hợp 6 Mô hình Hòa tan (RMSE, R², AIC, AICc, BIC):**")
            st.dataframe(fit_res["diagnostics_df"], width="stretch", hide_index=True)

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
            st.plotly_chart(fig_fit, width="stretch")

    # ==========================================================================
    # BƯỚC 4: THIẾT KẾ NGHIÊN CỨU TƯƠNG ĐƯƠNG SINH HỌC ẢO (VIRTUAL BE DESIGN)
    # ==========================================================================
    with sub_tabs[3]:
        st.markdown("#### 🗂️ Bước 4: Thiết kế Nghiên cứu Tương đương Sinh học Ảo & Cấu hình Các Nguồn Biến thiên")
        st.info(
            "💡 **Nguyên tắc Tách biệt 3 Nguồn Biến thiên (Variance Segregation):** \n"
            "1. **Biến thiên Hòa tan (In Vitro Dissolution Variability):** Biến thiên giữa các viên thuốc tạo ra qua nhiễu có tương quan trên tham số đường cong hòa tan $(\\tau/t_{50}, \\beta/h, D_{max})$. \n"
            "2. **Biến thiên Liên cá thể (Inter-Subject PK Variability - BSV):** Khác biệt sinh lý giữa các người tình nguyện ($CL_i, V_{c,i}, F_i$), giữ cố định cho cùng một cá thể qua tất cả các giai đoạn. \n"
            "3. **Biến thiên Nội cá thể (Intra-Subject PK Variability - WSV/IOV):** Dao động sinh học giữa các đợt dùng thuốc trên cùng một người tình nguyện ($\\sigma = \\sqrt{\\ln(1 + CV^2)}$), có tùy chọn khấu trừ phần biến thiên hòa tan để không tính trùng lặp."
        )

        d_r1c1, d_r1c2, d_r1c3, d_r1c4 = st.columns(4, vertical_alignment="bottom")
        with d_r1c1:
            cur_des = st.session_state.get("vbe_study_design", STUDY_DESIGN_OPTIONS[0])
            des_idx = STUDY_DESIGN_OPTIONS.index(cur_des) if cur_des in STUDY_DESIGN_OPTIONS else 0
            sel_des = st.selectbox("Thiết kế Nghiên cứu (Study Design):", options=STUDY_DESIGN_OPTIONS, index=des_idx, key="ui_vbe_design")
            st.session_state["vbe_study_design"] = sel_des
        with d_r1c2:
            n_sub_val = st.number_input(
                "Số người tình nguyện (N_subjects):",
                min_value=6,
                max_value=240,
                value=int(st.session_state.get("vbe_n_subjects", 24)),
                step=2,
                key="ui_vbe_nsub",
            )
            st.session_state["vbe_n_subjects"] = int(n_sub_val)
        with d_r1c3:
            default_alloc = "1:1:1" if "3-Period" in sel_des else "1:1"
            cur_alloc = st.session_state.get("vbe_allocation_ratio", default_alloc)
            alloc_val = st.text_input("Tỷ lệ phân bổ trình tự (Allocation Ratio):", value=cur_alloc, key="ui_vbe_alloc")
            st.session_state["vbe_allocation_ratio"] = alloc_val
        with d_r1c4:
            seed_in = st.number_input(
                "Hạt giống Ngẫu nhiên (Random Seed):",
                min_value=1,
                max_value=999999,
                value=int(st.session_state.get("vbe_random_seed", 2026)),
                step=1,
                key="ui_vbe_seed",
            )
            st.session_state["vbe_random_seed"] = int(seed_in)

        d_r2c1, d_r2c2, d_r2c3, d_r2c4 = st.columns(4, vertical_alignment="bottom")
        with d_r2c1:
            cvi_val = st.number_input(
                "CV Nội cá thể — Intra-subject CV (%):",
                min_value=1.0,
                max_value=80.0,
                value=float(st.session_state.get("vbe_cv_intra_pct", 12.0)),
                step=1.0,
                key="ui_vbe_cv_intra",
            )
            st.session_state["vbe_cv_intra_pct"] = float(cvi_val)
        with d_r2c2:
            cvb_val = st.number_input(
                "CV Liên cá thể — Inter-subject CV (%):",
                min_value=1.0,
                max_value=100.0,
                value=float(st.session_state.get("vbe_cv_inter_pct", 20.0)),
                step=1.0,
                key="ui_vbe_cv_inter",
            )
            st.session_state["vbe_cv_inter_pct"] = float(cvb_val)
        with d_r2c3:
            ntrials_val = st.number_input(
                "Số thử nghiệm lâm sàng ảo (N_trials):",
                min_value=1,
                max_value=200,
                value=int(st.session_state.get("vbe_n_trials", 10)),
                step=1,
                key="ui_vbe_ntrials",
            )
            st.session_state["vbe_n_trials"] = int(ntrials_val)
        with d_r2c4:
            dose_in = st.number_input(
                "Liều dùng (mg):",
                min_value=0.1,
                max_value=2000.0,
                value=float(st.session_state.get("vbe_dose_mg", 100.0)),
                step=10.0,
                key="ui_vbe_dose",
            )
            st.session_state["vbe_dose_mg"] = float(dose_in)

        d_r3c1, d_r3c2, d_r3c3 = st.columns([2.0, 1.0, 1.0], vertical_alignment="bottom")
        with d_r3c1:
            samp_in = st.text_input(
                "Lịch lấy mẫu máu PK (giờ, cách nhau bởi dấu phẩy):",
                value=str(
                    st.session_state.get(
                        "vbe_pk_sampling_str",
                        "0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 30, 36",
                    )
                ),
                key="ui_vbe_pk_sched",
            )
            st.session_state["vbe_pk_sampling_str"] = samp_in
        with d_r3c2:
            wash_in = st.number_input(
                "Thời gian nghỉ rửa thuốc — Washout (ngày):",
                min_value=0.5,
                max_value=60.0,
                value=float(st.session_state.get("vbe_washout_days", 7.0)),
                step=1.0,
                key="ui_vbe_washout",
            )
            st.session_state["vbe_washout_days"] = float(wash_in)
        with d_r3c3:
            fast_opts = ["Uống lúc đói (Fasted State)", "Uống lúc no (Fed State)"]
            cur_ff = st.session_state.get("vbe_fasted_fed", fast_opts[0])
            sel_ff = st.selectbox(
                "Chế độ dùng thuốc (Fasted / Fed):",
                options=fast_opts,
                index=fast_opts.index(cur_ff) if cur_ff in fast_opts else 0,
                key="ui_vbe_ff",
            )
            st.session_state["vbe_fasted_fed"] = sel_ff

        with st.expander("⚙️ Cài đặt Nâng cao: CV Nội cá thể riêng cho R/T, Tỷ lệ Bỏ cuộc (Dropout), Nhiễu Định lượng & Khấu trừ Phương sai", expanded=False):
            adv1, adv2, adv3, adv4 = st.columns(4)
            with adv1:
                ded_val = st.checkbox(
                    "Khấu trừ phần biến thiên hòa tan khỏi tổng CV nội cá thể",
                    value=bool(st.session_state.get("vbe_deduct_diss_var", True)),
                    key="ui_vbe_deduct",
                )
                st.session_state["vbe_deduct_diss_var"] = ded_val
                sep_cv = st.checkbox(
                    "Thiết lập CV nội cá thể riêng biệt cho R và T",
                    value=bool(st.session_state.get("vbe_use_separate_intra_cv", False)),
                    key="ui_vbe_sep_cv",
                )
                st.session_state["vbe_use_separate_intra_cv"] = sep_cv
            with adv2:
                if sep_cv:
                    cv_r_in = st.number_input("CV Nội cá thể của R (%):", min_value=1.0, max_value=80.0, value=float(st.session_state.get("vbe_cv_intra_R_pct", cvi_val)), key="ui_vbe_cv_r")
                    cv_t_in = st.number_input("CV Nội cá thể của T (%):", min_value=1.0, max_value=80.0, value=float(st.session_state.get("vbe_cv_intra_T_pct", cvi_val)), key="ui_vbe_cv_t")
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
                )
                st.session_state["vbe_diss_cv_multiplier"] = float(d_mult)
            with adv4:
                drop_in = st.number_input(
                    "Tỷ lệ bỏ cuộc — Subject Dropout (%):",
                    min_value=0.0,
                    max_value=40.0,
                    value=float(st.session_state.get("vbe_dropout_pct", 0.0)),
                    step=1.0,
                    key="ui_vbe_dropout",
                )
                st.session_state["vbe_dropout_pct"] = float(drop_in)
                res_in = st.number_input(
                    "Sai số dư / Phân tích sinh học — Residual Assay CV (%):",
                    min_value=0.0,
                    max_value=15.0,
                    value=float(st.session_state.get("vbe_residual_error_cv", 2.0)),
                    step=0.5,
                    key="ui_vbe_res_err",
                )
                st.session_state["vbe_residual_error_cv"] = float(res_in)

        st.markdown("##### Power TOST mục tiêu & lập cỡ mẫu dự kiến")
        pc1, pc2, pc3, pc4 = st.columns(4)
        with pc1:
            st.session_state['vbe_target_power_pct'] = st.number_input(
                "Power TOST mong muốn (%):", min_value=50., max_value=99.9,
                value=float(st.session_state.get('vbe_target_power_pct', 80.)), step=5., key='ui_vbe_target_power')
        with pc2:
            st.session_state['vbe_expected_gmr_pct'] = st.number_input(
                "GMR T/R dự kiến (%):", min_value=50., max_value=150.,
                value=float(st.session_state.get('vbe_expected_gmr_pct', 95.)), step=1., key='ui_vbe_expected_gmr',
                help="Giả định từ pilot/tài liệu trước nghiên cứu; không lấy GMR quan sát để thay thế giả định thiết kế.")
        with pc3:
            options = ['Cmax', 'AUC0-t', 'AUC0-inf']
            st.session_state['vbe_planning_endpoint'] = st.selectbox(
                "Chỉ tiêu quyết định cỡ mẫu:", options,
                index=options.index(st.session_state.get('vbe_planning_endpoint', 'Cmax')), key='ui_vbe_planning_endpoint')
        with pc4:
            st.session_state['vbe_planning_cv_pct'] = st.number_input(
                "CV PK dự kiến của chỉ tiêu (%):", min_value=1., max_value=150.,
                value=float(st.session_state.get('vbe_planning_cv_pct', 20.)), step=1., key='ui_vbe_planning_cv',
                help="Crossover: CV nội cá thể của endpoint; parallel: CV tổng giữa người của endpoint. Đây là CV PK tổng từ pilot, không phải CV của riêng CL/V trong mô phỏng.")
        plan = _current_power_plan()
        if st.session_state['vbe_target_power_pct'] < 80.:
            st.warning("Power mục tiêu dưới 80%; cần xem lại mục tiêu trước khi chốt thiết kế BE.")
        st.caption("α = 0,05 mỗi phía (CI 90%); giới hạn ABE 80–125%, hoặc 90–111,11% cho giả định NTI EMA. Power theo từng endpoint, không phải xác suất đồng thời tất cả endpoint đạt BE.")
        if plan['supported']:
            pp1, pp2, pp3 = st.columns(3)
            pp1.metric("Power dự kiến với N đang chọn", f"{plan['power_pct']:.1f}%")
            pp2.metric("N cần hoàn tất", str(plan['required_completers'] or 'Chưa xác định'))
            pp3.metric("N cần tuyển sau bù bỏ cuộc", str(plan['recommended_recruits'] or 'Chưa xác định'))
            if plan['adequate']:
                st.success(f"Power dự kiến đạt mục tiêu {plan['target_power_pct']:.1f}% với khoảng {plan['expected_completers']} người hoàn tất.")
            else:
                st.warning(f"Power dự kiến chưa đạt mục tiêu {plan['target_power_pct']:.1f}%. Điều chỉnh N hoặc xem lại giả định GMR/CV.")
            st.caption("Áp dụng sàn 12 người hoàn tất cho đề xuất N. N cần tuyển làm tròn theo tỷ lệ phân bổ; bù dropout theo số hoàn tất kỳ vọng, không bảo đảm đủ người ở từng trình tự. Giới hạn tìm kiếm: 240 người hoàn tất; GMR ngoài giới hạn BE không cho đề xuất N. Nếu đề xuất tuyển >240, vượt mức N hiện được hỗ trợ trong giao diện.")
        else:
            st.info(plan['reason'])
        with st.expander("Các giả định cần xác định trước khi chốt thiết kế BE"):
            st.markdown(
                "- Chọn endpoint chính theo IR/MR; tính riêng GMR/CV cho từng endpoint rồi chọn N lớn nhất.\n"
                "- Crossover dùng CV nội cá thể; parallel cần CV tổng giữa người. CV inter ảnh hưởng mô phỏng nhưng không thay thế CV nội cá thể trong thiết kế crossover.\n"
                "- Ghi nguồn pilot/tài liệu và khảo sát kịch bản GMR bất lợi, CV cao hơn; không dùng power sau nghiên cứu để thay cho power thiết kế.\n"
                "- Xác định tỷ lệ bỏ cuộc/không đánh giá được, phân bổ trình tự, HVD/NTI và quy tắc pháp quy phù hợp sản phẩm.\n"
                "- Xác định liều, đối tượng, fasted/fed, washout, lấy mẫu quanh Tmax và pha cuối, LLOQ và sai số định lượng.\n"
                "- Với P(BE) mô phỏng, tăng số thử nghiệm và xem CI Monte Carlo trước khi so với power mục tiêu.")
            st.markdown("[FDA — Sample Size Determination, mục II.A.3](https://www.fda.gov/media/163638/download)")

        if st.button("🚀 Áp dụng Thiết kế & Chạy Mô phỏng Thử nghiệm VBE", type="primary", width="stretch", key="btn_vbe_run_s4"):
            run_full_vbe_pipeline(show_progress=True)
            vbe = st.session_state["vbe_stage"]
            st.toast("Đã chạy xong mô phỏng thử nghiệm lâm sàng ảo theo thiết kế mới!", icon="🧬")

        if vbe.get("is_ready", False):
            des_obj = vbe["step4_design"]
            var_seg = vbe["step5_simulation"]["variance_segregation_info"]
            st.markdown(
                f"**📋 Tóm tắt Sơ đồ Phân bổ Ngẫu nhiên (Thử nghiệm #1):** "
                f"Thiết kế **{des_obj['study_design']}** | Số giai đoạn = **{des_obj['n_periods']}** | "
                f"Phân bổ trình tự: `{des_obj['sequence_counts']}` | "
                f"$\\sigma_{{BSV}} = {var_seg['sigma_bsv']:.4f}$, $\\sigma_{{WSV,R,sys}} = {var_seg['sigma_wsv_R_systemic']:.4f}$, $\\sigma_{{WSV,T,sys}} = {var_seg['sigma_wsv_T_systemic']:.4f}$."
            )
            st.dataframe(des_obj["schedule_df"].head(24), width="stretch", hide_index=True, height=220)

    # ==========================================================================
    # BƯỚC 5: MÔ PHỎNG ĐƯỜNG CONG CPLASMA CÁ THỂ QUA MÔ HÌNH LEVEL A IVIVC
    # ==========================================================================
    with sub_tabs[4]:
        st.markdown(r"#### 🧪 Bước 5: Mô phỏng Nồng độ Huyết tương Cá thể $C_{\mathrm{plasma}}(t)$ qua Chuỗi Tích chập IVIVC Mức A")
        if vbe.get("is_ready", False):
            app_chk = vbe["step5_applicability"]
            locked_ivivc = st.session_state["locked_ivivc_model"]
            locked_uir = st.session_state["locked_uir_model"]
            levy_eq = locked_ivivc.get("levy_reg", {}).get("formula_text", "")
            la_eq = locked_ivivc.get("level_a_reg", {}).get("formula_text", "")

            st.info(
                f"🔗 **Chuỗi Mô hình Đang Liên kết Thực tế (Provenance & Model Lineage):** \n"
                f"- **Đáp ứng xung hệ thống (Phân hệ 1):** `{locked_uir['model_name']}` ($t_{{1/2}} = {app_chk['t_half_systemic_h']:.2f}\\text{{ h}}$, Washout tối thiểu khuyến nghị $\\ge {app_chk['min_washout_recommended_h']:.1f}\\text{{ h}}$) \n"
                f"- **Phương trình Levy Plot (Phân hệ 4):** `{levy_eq}` \n"
                f"- **Phương trình Tương quan Level A (Phân hệ 4):** `{la_eq}` ($F_{{tb}} = {locked_ivivc['mean_F_bioavail']:.3f}$) \n"
                f"- **Trạng thái Thẩm định Mô hình (Phân hệ 5):** `{app_chk['validation_status']}`"
            )
            for w_app in app_chk["warnings"]:
                st.warning(f"⚠️ {w_app}")

            sim_info = vbe["step5_simulation"]
            cp_df = sim_info["stored_cplasma_df"]
            trajs = sim_info["diss_trajectories_trial1"]

            fig_sim = make_subplots(
                rows=1,
                cols=3,
                subplot_titles=(
                    "1. Quỹ đạo Hòa tan Cá thể (Trial #1)",
                    "2. C_plasma Trung bình Quần thể ± 90% PI",
                    "3. Đường cong C_plasma Cá thể (Spaghetti Plot)",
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
                                name=f"C_plasma TB ({trt_code})",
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
            fig_sim.update_yaxes(title_text="Nồng độ C_plasma (mg/L)", row=1, col=2)
            fig_sim.update_xaxes(title_text="Thời gian Lấy mẫu (h)", row=1, col=3)
            fig_sim.update_yaxes(title_text="Nồng độ C_plasma Cá thể (mg/L)", row=1, col=3)
            style_plotly_figure(fig_sim, height=410, legend_y=-0.24, bottom_margin=85)
            st.plotly_chart(fig_sim, width="stretch")

            st.markdown("**📋 Bảng Dữ liệu Nồng độ Huyết tương Mô phỏng Định dạng Chuẩn (Long-Format Simulation Dataset):**")
            st.dataframe(cp_df.head(300), width="stretch", hide_index=True, height=260)
            st.download_button(
                "⬇️ Tải xuống Dữ liệu Nồng độ Cá thể (.csv)",
                data=cp_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="VBE_Simulated_Individual_Cplasma.csv",
                mime="text/csv",
            )

    # ==========================================================================
    # BƯỚC 6: PHÂN TÍCH DƯỢC ĐỘNG HỌC KHÔNG NGĂN CÁ THỂ (INDIVIDUAL NCA)
    # ==========================================================================
    with sub_tabs[5]:
        st.markdown("#### 📐 Bước 6: Phân tích Dược động học Không ngăn (NCA) cho Từng Hồ sơ Cá thể")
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
            n_valid = int((nca_df["NCA status"] == "VALID").sum())
            n_tot_prof = len(nca_df)
            st.caption(
                f"Đã tính toán độc lập **{n_tot_prof}** hồ sơ cá thể (`Trial × Subject × Period × Treatment`). "
                f"Số hồ sơ đạt đầy đủ tiêu chuẩn pha thải trừ cuối (`VALID`): **{n_valid}/{n_tot_prof}**."
            )
            st.info(
                "🧠 **Thuật toán Chọn Số Thời điểm Cuối Tính λz Thông minh (Smart λz Selection — Phoenix WinNonlin & EMA/FDA):** "
                "Hệ thống tự động rà soát mọi tổ hợp thời điểm $k \\ge 3$ sau $T_{max}$, lựa chọn khoảng thời gian tối đa hóa hệ số xác định hiệu chỉnh $R^2_{adj}$ "
                "và tối thiểu hóa tiêu chuẩn thông tin Akaike ($AIC = k \\ln(SSR/k) + 2p$) nhằm phản ánh chính xác nhất tốc độ thải trừ thực tế."
            )

            fig_nca = make_subplots(
                rows=1,
                cols=3,
                subplot_titles=(
                    "1. Phân phối Cmax Cá thể (R vs T)",
                    "2. Phân phối AUC0-t Cá thể (R vs T)",
                    "3. Phân phối AUC0-inf Cá thể (R vs T)",
                ),
                horizontal_spacing=0.10,
            )
            for col_idx, ep_col in enumerate(["Cmax", "AUC0-t", "AUC0-inf"], start=1):
                for trt_code, col_hex in [("R", "#2563eb"), ("T", "#059669")]:
                    sub_e = nca_df[nca_df["Treatment"] == trt_code]
                    fig_nca.add_trace(
                        go.Box(
                            y=sub_e[ep_col],
                            x=sub_e["Treatment"],
                            name=f"{trt_code} ({ep_col})",
                            marker_color=col_hex,
                            boxmean=True,
                            showlegend=(col_idx == 1),
                        ),
                        row=1,
                        col=col_idx,
                    )
            fig_nca.update_yaxes(title_text="Cmax (mg/L)", row=1, col=1)
            fig_nca.update_yaxes(title_text="AUC0-t (mg·h/L)", row=1, col=2)
            fig_nca.update_yaxes(title_text="AUC0-inf (mg·h/L)", row=1, col=3)
            style_plotly_figure(fig_nca, height=370, legend_y=-0.20, bottom_margin=65)
            st.plotly_chart(fig_nca, width="stretch")

            st.markdown("**📋 Bảng Thông số Dược động học Không ngăn Cá thể (Individual Subject-Level NCA Table):**")
            st.dataframe(nca_df, width="stretch", hide_index=True, height=280)
            st.download_button(
                "⬇️ Tải xuống Bảng NCA Cá thể (.csv)",
                data=nca_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="VBE_Subject_Level_NCA.csv",
                mime="text/csv",
            )

    # ==========================================================================
    # BƯỚC 7: PHÂN TÍCH THỐNG KÊ BE PHÁP QUY, XÁC SUẤT P(BE) & BÁO CÁO
    # ==========================================================================
    with sub_tabs[6]:
        st.markdown("#### 📊 Bước 7: Phân tích Thống kê Tương đương Sinh học Pháp quy (FDA / EMA / ICH M13A) & Xác suất P(BE)")
        st.warning(
            "📌 **Lưu ý Giải thích Kết quả P(BE):** Xác suất $P(\\text{BE})$ là ước lượng xác suất dựa trên mô phỏng dưới các giả định của mô hình IVIVC và phân bố biến thiên, "
            "không phải bằng chứng lâm sàng trực tiếp thay thế cho kết quả thử nghiệm lâm sàng thực tế. Một thử nghiệm đơn lẻ đạt không đồng nghĩa toàn bộ dự án đạt nếu $P(\\text{BE})$ tổng hợp thấp."
        )

        b7_c1, b7_c2, b7_c3, b7_c4 = st.columns([1.35, 1.25, 1.1, 1.0], vertical_alignment="bottom")
        with b7_c1:
            cur_reg7 = st.session_state.get("vbe_regulatory_mode", REGULATORY_AUTHORITIES[0])
            sel_reg7 = st.selectbox(
                "Khung Pháp quy Đánh giá BE:",
                options=REGULATORY_AUTHORITIES,
                index=REGULATORY_AUTHORITIES.index(cur_reg7) if cur_reg7 in REGULATORY_AUTHORITIES else 0,
                key="ui_vbe_reg_mode_s7",
                on_change=_sync_regulatory_widget,
                args=('ui_vbe_reg_mode_s7', 'ui_vbe_reg_mode_s2'),
            )
        with b7_c2:
            df_types = [
                "Modified-Release (MR - Giải phóng biến đổi)",
                "Immediate-Release (IR - Giải phóng ngay / ICH M13A)",
            ]
            cur_dft = st.session_state.get("vbe_dosage_form_type", df_types[0])
            sel_dft = st.selectbox(
                "Phân loại Dạng bào chế:",
                options=df_types,
                index=df_types.index(cur_dft) if cur_dft in df_types else 0,
                key="ui_vbe_dft",
            )
        with b7_c3:
            chk_hvd = st.checkbox(
                "Cho phép Mở rộng Giới hạn / RSABE cho Thuốc Biến thiên Cao (HVD, Thiết kế Replicate)",
                value=bool(st.session_state.get("vbe_enable_rsabe_hvd", False)),
                key="ui_vbe_hvd",
            )
        with b7_c4:
            chk_nti = st.checkbox(
                "Thuốc Khoảng trị liệu Hẹp (NTI: 90.00% – 111.11%)",
                value=bool(st.session_state.get("vbe_is_nti_drug", False)),
                key="ui_vbe_nti",
            )

        if (
            sel_reg7 != st.session_state.get("vbe_regulatory_mode")
            or sel_dft != st.session_state.get("vbe_dosage_form_type")
            or chk_hvd != st.session_state.get("vbe_enable_rsabe_hvd")
            or chk_nti != st.session_state.get("vbe_is_nti_drug")
        ):
            st.session_state["vbe_regulatory_mode"] = sel_reg7
            st.session_state["vbe_dosage_form_type"] = sel_dft
            st.session_state["vbe_enable_rsabe_hvd"] = chk_hvd
            st.session_state["vbe_is_nti_drug"] = chk_nti
            run_full_vbe_pipeline(show_progress=False)
            vbe = st.session_state["vbe_stage"]

        if vbe.get("is_ready", False):
            be_st = vbe["step7_be_stats"]
            p_be = be_st["P_BE_pct"]

            sm1, sm2, sm3, sm4, sm5 = st.columns(5)
            sm1.metric("Số Thử nghiệm Yêu cầu / Hoàn thành", f"{be_st['n_completed']} / {be_st['n_requested']}")
            sm2.metric("Số Thử nghiệm Hợp lệ (Evaluable)", f"{be_st['n_evaluable']} (Loại: {be_st['n_non_evaluable']})")
            sm3.metric("Số Thử nghiệm ĐẠT (PASS)", f"{be_st['n_passing']} thử nghiệm")
            sm4.metric("Số Thử nghiệm KHÔNG ĐẠT (FAIL)", f"{be_st['n_failing']} thử nghiệm")
            sm5.metric(
                "Xác suất P(BE) Tổng hợp",
                f"{p_be:.1f}%",
                f"95% CI: [{be_st['P_BE_ci95_low']:.1f}%, {be_st['P_BE_ci95_high']:.1f}%]",
            )

            target = float(vbe.get('step4_design', {}).get('target_power_pct', 80.))
            st.caption(f"Power mục tiêu đã dùng: {target:.1f}%. P(BE) là xác suất đồng thời các endpoint đạt theo mô hình mô phỏng; GMR/CV lập cỡ mẫu không tự thay đổi đường cong IVIVC.")
            if be_st['P_BE_ci95_low'] >= target:
                st.success(f"Cận dưới CI 95% của P(BE) đạt mục tiêu {target:.1f}%.")
            elif be_st['P_BE_ci95_high'] < target:
                st.warning(f"CI 95% của P(BE) nằm dưới mục tiêu {target:.1f}%; xem lại N và giả định thiết kế.")
            else:
                st.info(f"CI 95% còn chứa mục tiêu {target:.1f}%; cần thêm thử nghiệm mô phỏng để giảm bất định Monte Carlo.")

            st.markdown("**1. Bảng Kết quả Hai Kiểm định Một Phía (TOST — Khoảng tin cậy 90%) Chi tiết (Thử nghiệm #1 & Toàn bộ Chỉ tiêu):**")
            st.dataframe(be_st["trial1_endpoint_df"], width="stretch", hide_index=True)

            # Biểu đồ Forest Plot của GMR & 90% CI qua các thử nghiệm ảo
            ep_df = be_st["endpoint_details_df"]
            if not ep_df.empty:
                fig_be = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        "1. Forest Plot: GMR & 90% CI của Cmax qua các Thử nghiệm",
                        "2. Forest Plot: GMR & 90% CI của AUC0-t qua các Thử nghiệm",
                    ),
                    horizontal_spacing=0.12,
                )
                for c_idx, ep_name in enumerate(["Cmax", "AUC0-t"], start=1):
                    sub_e = ep_df[ep_df["Thông số PK"] == ep_name]
                    if not sub_e.empty:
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
                                name=f"{ep_name} (90% CI)",
                                marker=dict(size=9, color=colors_pt),
                            ),
                            row=1,
                            col=c_idx,
                        )
                        fig_be.add_vline(x=80.0, line_dash="dash", line_color="#dc2626", row=1, col=c_idx)
                        fig_be.add_vline(x=100.0, line_dash="dot", line_color="#64748b", row=1, col=c_idx)
                        fig_be.add_vline(x=125.0, line_dash="dash", line_color="#dc2626", row=1, col=c_idx)
                        fig_be.update_xaxes(title_text=f"GMR & 90% CI — {ep_name} (%)", range=[70, 138], row=1, col=c_idx)

                style_plotly_figure(fig_be, height=390, legend_y=-0.22, bottom_margin=75)
                st.plotly_chart(fig_be, width="stretch")

            st.markdown("**2. Bảng Tổng hợp Kết quả Từng Thử nghiệm Ảo (Trial-Level Summary Table):**")
            st.dataframe(be_st["trial_summary_df"], width="stretch", hide_index=True, height=240)

            # ==================================================================
            # 3. BẢNG PHÂN TÍCH PHƯƠNG SAI ANOVA, CV VÀ LỰC THỐNG KÊ TOST (POWER %)
            # ==================================================================
            with st.expander("📊 3. Bảng Phân tích Phương sai ANOVA, Hệ số Biến thiên (CV_intra, CV_inter) & Lực Thống kê TOST (Power %)", expanded=True):
                st.markdown(
                    "Theo hướng dẫn **EMA (CPMP/EWP/QWP/1401/98 Rev. 1)** và **US FDA Guidance on Bioequivalence Studies**, "
                    "mô hình phân tích phương sai ANOVA cho thiết kế chéo $2 \\times 2$ (hoặc mô hình tuyến tính tổng quát) phân tách các thành phần biến thiên: "
                    "**Sequence** (kiểm định qua biến thiên giữa các cá thể), **Period**, **Treatment** và **Sai số Dư (Residual Error)**. "
                    "Từ phương sai dư thang log, hệ số biến thiên nội cá thể $CV_{intra}$ và liên cá thể $CV_{inter}$ được ước lượng cùng Lực thống kê (Power TOST)."
                )

                sel_anova_ep = st.radio(
                    "Chọn Chỉ tiêu Dược động học để xem Bảng ANOVA & Power TOST:",
                    options=["Cmax", "AUC0-t", "AUC0-inf"],
                    horizontal=True,
                    key="rb_vbe_anova_ep",
                )

                t1_anova_map = be_st.get("trial1_anova", {})
                t1_power_map = be_st.get("trial1_power_tost", {})

                ep_anova = t1_anova_map.get(sel_anova_ep, {})
                ep_power = t1_power_map.get(sel_anova_ep, {})

                ap1, ap2, ap3, ap4 = st.columns(4)
                cv_in_val = ep_anova.get("cv_intra_pct", np.nan)
                cv_bet_val = ep_anova.get("cv_inter_pct", np.nan)
                pow_val = ep_power.get("power_pct", np.nan)
                power_target = float(vbe.get("step4_design", {}).get("target_power_pct", 80.))
                pow_ok = np.isfinite(pow_val) and pow_val >= power_target

                with ap1:
                    st.metric(
                        f"CV Nội cá thể (CV_intra) — {sel_anova_ep}",
                        f"{cv_in_val:.2f}%" if np.isfinite(cv_in_val) else "N/A",
                        help="CV_intra = sqrt(exp(MS_res) - 1) * 100% từ phương sai dư của mô hình ANOVA."
                    )
                with ap2:
                    st.metric(
                        f"CV Liên cá thể (CV_inter) — {sel_anova_ep}",
                        f"{cv_bet_val:.2f}%" if np.isfinite(cv_bet_val) else "N/A",
                        help="CV_inter = sqrt(exp(s_b^2) - 1) * 100% từ thành phần phương sai giữa các cá thể."
                    )
                with ap3:
                    st.metric(
                        f"Lực Thống kê TOST (Power) — {sel_anova_ep}",
                        f"{pow_val:.1f}%" if np.isfinite(pow_val) else "N/A",
                        f"Mục tiêu: ≥ {power_target:.1f}% ({'ĐẠT' if pow_ok else 'CẢNH BÁO'})",
                        help="Lực thống kê tính theo thuật toán tích phân số Phillips (1990) cho Hai kiểm định một phía (TOST)."
                    )
                with ap4:
                    if np.isfinite(pow_val) and pow_val >= power_target:
                        st.success(f"Power ước lượng từ thử nghiệm #1 = {pow_val:.1f}% ≥ mục tiêu {power_target:.1f}%. Đây là chỉ số mô tả sau mô phỏng, không thay power thiết kế.")
                    elif np.isfinite(pow_val):
                        st.warning(f"Power ước lượng từ thử nghiệm #1 = {pow_val:.1f}% < mục tiêu {power_target:.1f}%. Đánh giá thiết kế bằng giả định trước nghiên cứu và P(BE) đa thử nghiệm.")
                    else:
                        st.info("ℹ️ Đang cập nhật lực thống kê...")

                if ep_anova.get("is_valid", False):
                    st.markdown(f"**Bảng Phân tích Phương sai ANOVA (Mô hình Log-Linear Model — {sel_anova_ep}):**")
                    st.dataframe(ep_anova["anova_table"], width="stretch", hide_index=True)
                else:
                    st.info(f"Không có dữ liệu ANOVA hợp lệ cho chỉ tiêu {sel_anova_ep}.")

            # ==================================================================
            # 4. PHÂN TÍCH PHI THAM SỐ CHO TMAX (EMA SECTION 4.1.8 & US FDA)
            # ==================================================================
            with st.expander("⏱️ 4. Phân tích Thống kê Phi tham số cho Tmax (Non-parametric Tmax — EMA / FDA)", expanded=True):
                st.markdown(
                    "📌 **Cơ sở Khoa học & Hướng dẫn Pháp quy (EMA Section 4.1.8 & US FDA):** "
                    "Thời gian đạt nồng độ đỉnh ($T_{max}$) là đại lượng động học rời rạc phụ thuộc vào lịch lấy mẫu, "
                    "không tuân theo phân phối chuẩn và không thích hợp để phân tích bằng ANOVA trên thang log. "
                    "Cơ quan quản lý yêu cầu đánh giá $T_{max}$ qua thống kê phi tham số: **Trung vị**, khoảng giá trị [Min – Max], "
                    "**Kiểm định Dấu xếp hạng Wilcoxon** (Wilcoxon Signed-Rank Test) và **Ước lượng điểm Hodges-Lehmann** kèm **Khoảng tin cậy phi tham số 90%**."
                )
                tmax_st = be_st.get("trial1_tmax_nonpar", {})
                if tmax_st.get("is_valid", False):
                    st.dataframe(tmax_st["summary_df"], width="stretch", hide_index=True)
                    hl_val = tmax_st.get("hl_est", np.nan)
                    ci90_v = tmax_st.get("ci90", (np.nan, np.nan))
                    p_val = tmax_st.get("p_val", np.nan)
                    if np.isfinite(p_val) and p_val >= 0.05:
                        st.success(
                            f"✅ **Đánh giá Tmax:** Không có sự khác biệt có ý nghĩa thống kê về thời gian đạt nồng độ đỉnh giữa Chế phẩm Thử và Chế phẩm Đối chiếu "
                            f"(Kiểm định Wilcoxon: $p = {p_val:.4f} \\ge 0.05$; Ước lượng điểm Hodges-Lehmann: $\\hat{{\\Delta}}_{{HL}} = {hl_val:+.2f}$ h, "
                            f"90% CI: $[{ci90_v[0]:+.2f}, {ci90_v[1]:+.2f}]$ h)."
                        )
                    elif np.isfinite(p_val):
                        st.warning(
                            f"⚠️ **Cảnh báo Khác biệt Tmax:** Phát hiện sự khác biệt có ý nghĩa thống kê về tốc độ đạt nồng độ đỉnh ($p = {p_val:.4f} < 0.05$). "
                            f"Ước lượng Hodges-Lehmann cho thấy chế phẩm Thử dịch chuyển {hl_val:+.2f} h so với Đối chiếu. "
                            f"Cần biện luận lâm sàng nếu thuốc yêu cầu khởi phát tác dụng nhanh."
                        )
                else:
                    st.info("Chưa có đủ dữ liệu để thực hiện phân tích phi tham số Tmax.")

            # ==================================================================
            # 5. CHẨN ĐOÁN SAI SỐ THÔ & PHÂN TÍCH ĐỘ NHẠY (OUTLIER & SENSITIVITY - EMA SECTION 4.1.10)
            # ==================================================================
            with st.expander("⚠️ 5. Chẩn đoán Sai số Thô & Phân tích Độ nhạy (Outlier Diagnostics & Sensitivity Analysis — EMA / FDA)", expanded=True):
                st.markdown(
                    "📌 **Quy định Nghiêm ngặt của EMA (Section 4.1.10) & FDA về Xử lý Điểm Ngoại lai (Outliers):**\n"
                    "Cơ quan quản lý **nghiêm cấm loại bỏ điểm ngoại lai** khỏi đánh giá tương đương sinh học chính thức trừ khi có nguyên nhân kỹ thuật hoặc lâm sàng được lập tài liệu trước. "
                    "Phương pháp chuẩn tắc được EMA và FDA chấp thuận là: (1) Nhận diện điểm nghi ngờ ngoại lai qua **Phần dư chuẩn hóa ngoại hóa (Studentized Residuals $|r| > 3.0$)** "
                    "và **Khoảng tứ phân vị Tukey ($3.0 \\times IQR$)**, (2) Thực hiện **Phân tích Độ nhạy (Sensitivity Analysis)** so sánh kết quả BE khi có và khi loại bỏ ngoại lai "
                    "để chứng minh kết luận nghiên cứu hoàn toàn vững chắc (robust)."
                )

                sel_out_ep = st.selectbox(
                    "Chọn Chỉ tiêu Dược động học để Kiểm tra Sai số Thô:",
                    options=["Cmax", "AUC0-t", "AUC0-inf"],
                    key="sb_vbe_outlier_ep",
                )
                t1_out_map = be_st.get("trial1_outliers", {})
                ep_out = t1_out_map.get(sel_out_ep, {})

                if ep_out and ep_out.get("diagnostics_df") is not None and not ep_out["diagnostics_df"].empty:
                    has_out = ep_out.get("has_outliers", False)
                    n_out = ep_out.get("n_outliers", 0)
                    out_subjs = ep_out.get("outlier_subjects", [])

                    if has_out:
                        st.warning(
                            f"⚠️ **Phát hiện {n_out} cá thể có giá trị nghi ngờ ngoại lai vi phạm tiêu chuẩn Studentized $|r| > 3.0$ hoặc Tukey $3.0 \\times IQR$:** "
                            f"**{', '.join(out_subjs)}**. Dưới đây là bảng phân tích độ nhạy đối chiếu ảnh hưởng của việc loại trừ cá thể này."
                        )
                    else:
                        st.success(
                            f"✅ **Không phát hiện sai số thô nghiêm trọng:** Toàn bộ quan sát của chỉ tiêu {sel_out_ep} đều nằm trong giới hạn phần dư chuẩn hóa an toàn ($|r| \\le 3.0$)."
                        )

                    # Bảng Phân tích độ nhạy
                    if not ep_out.get("sensitivity_df", pd.DataFrame()).empty:
                        st.markdown(f"**Bảng Phân tích Độ nhạy Đánh giá Tương đương Sinh học (Sensitivity Analysis — {sel_out_ep}):**")
                        st.dataframe(ep_out["sensitivity_df"], width="stretch", hide_index=True)

                    # Bảng chẩn đoán phần dư chi tiết
                    with st.expander(f"📋 Xem Bảng Chẩn đoán Phần dư Chi tiết từng Quan sát ({sel_out_ep})", expanded=False):
                        diag_df = ep_out["diagnostics_df"]
                        only_flagged = st.checkbox(
                            f"Chỉ hiển thị các quan sát có cảnh báo bất thường (|r| > 2.5 hoặc Tukey)",
                            value=has_out,
                            key=f"chk_only_flagged_{sel_out_ep}",
                        )
                        if only_flagged:
                            filtered_diag = diag_df[
                                (diag_df["Cảnh báo Studentized (|r| > 3.0)"] != "Normal")
                                | (diag_df["Cảnh báo Tukey IQR (Hiệu số T-R)"] != "Normal")
                            ]
                            st.dataframe(filtered_diag, width="stretch", hide_index=True)
                        else:
                            st.dataframe(diag_df, width="stretch", hide_index=True)
                else:
                    st.info(f"Chưa có dữ liệu chẩn đoán sai số thô cho chỉ tiêu {sel_out_ep}.")

            # ==================================================================
            # 6. PHÂN TÍCH ĐỘ NHẠY ĐA KỊCH BẢN (MULTI-SCENARIO SENSITIVITY GRID)
            # ==================================================================
            with st.expander("🔬 6. Phân tích Độ nhạy Đa kịch bản (Multi-Scenario: Biến thiên Hòa tan, CV Nội, CV Liên)", expanded=False):
                if st.button("▶️ Chạy Phân tích Độ nhạy Đa kịch bản", key="btn_vbe_sens"):
                    with st.spinner("Đang chạy 6 kịch bản phân tích độ nhạy..."):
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
                        )
                if st.session_state.get("vbe_sensitivity_df") is not None:
                    st.dataframe(st.session_state["vbe_sensitivity_df"], width="stretch", hide_index=True)

            # Xuất dữ liệu kết quả VBE
            dl1, dl2, dl3 = st.columns(3)
            with dl1:
                st.download_button(
                    "⬇️ Tải Bảng Thống kê Chi tiết Chỉ tiêu (.csv)",
                    data=be_st["endpoint_details_df"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_Endpoint_Statistical_Results.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with dl2:
                st.download_button(
                    "⬇️ Tải Bảng Kết quả Từng Thử nghiệm (.csv)",
                    data=be_st["trial_summary_df"].to_csv(index=False).encode("utf-8-sig"),
                    file_name="VBE_Trial_Level_Summary.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with dl3:
                current_version = input_signature('vbe')
                synced = st.session_state.get('_calculation_versions', {}).get('vbe') == current_version
                if st.button('📦 Chuẩn bị Excel VBE', key='prepare_vbe_excel', disabled=not synced, width='stretch'):
                    buf_xlsx = io.BytesIO()
                    with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                        vbe["step1_validation"]["df_clean"].to_excel(writer, sheet_name="1_Dissolution_RT", index=False)
                        vbe["step2_f1f2"]["criteria_df"].to_excel(writer, sheet_name="2_f1_f2_Criteria", index=False)
                        vbe["step3_fitting"]["diagnostics_df"].to_excel(writer, sheet_name="3_Dissolution_Fit_6Models", index=False)
                        vbe["step6_nca_df"].to_excel(writer, sheet_name="6_Subject_NCA", index=False)
                        be_st["endpoint_details_df"].to_excel(writer, sheet_name="7_BE_Statistics", index=False)
                        be_st["trial_summary_df"].to_excel(writer, sheet_name="7_Trial_Summary_PBE", index=False)
                        if be_st.get("trial1_tmax_nonpar", {}).get("is_valid", False):
                            be_st["trial1_tmax_nonpar"]["summary_df"].to_excel(writer, sheet_name="7_Tmax_Nonparametric", index=False)
                    st.session_state['_export_vbe_excel'] = (current_version, buf_xlsx.getvalue())
                prepared = st.session_state.get('_export_vbe_excel')
                if prepared and prepared[0] == current_version and synced:
                    st.download_button(
                        '📊 Tải toàn bộ kết quả VBE (.xlsx)', data=prepared[1],
                        file_name='Bao_Cao_Ket_Qua_VBE_Tab7.xlsx',
                        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        on_click='ignore', width='stretch',
                    )
