"""
Phân hệ 4 (Tab 4): Thiết lập và Phân tích Toàn diện 4 Mức Tương quan In Vitro - In Vivo (IVIVC):
- Mức A (Level A): Đồ thị Levy (Levy Plot) + Tương quan Điểm - Điểm (Point-to-Point)
  hỗ trợ cả Hồi quy Tuyến tính (Linear) và 6 Phương trình Phi tuyến (Đa thức Bậc 2/3, Lũy thừa Power,
  Bão hòa Michaelis-Menten, Tiệm cận Mũ, Sigmoid / Hill - Polli 1996).
- Mức B (Level B): Tương quan Thời gian Thống kê Trung bình (MRT_oral & MAT_vivo theo MDT_vitro)
  với 6 dạng phương trình Tuyến tính và Phi tuyến.
- Mức C Đơn điểm & Đa điểm (Single & Multiple Level C): Tương quan Thông số PK (C_max, AUC) với % Hòa tan
  với 6 dạng phương trình Tuyến tính và Phi tuyến.
- Mức D (Level D): Tương quan Thứ bậc (Spearman & Kendall Rank-Order Correlation).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.math_display import (
    format_canvas_column_label,
    format_html_math_symbols,
    format_katex_math_symbols,
)
from components.plot_utils import style_plotly_figure
from components.tab4_help_content import (
    render_tab4_config_contextual_popover,
    render_tab4_contextual_quick_bar,
    render_tab4_level_a_contextual_popover,
    render_tab4_level_bcd_contextual_popover,
)
from components.table_glossary import get_column_config, render_table_glossary_popover
from core.ivivc import (
    IVIVC_RESPONSE_MODES,
    LEVEL_A_MODEL_NAMES,
    LEVY_MODEL_NAMES,
    LEVEL_BC_MODEL_NAMES,
    build_levy_plot_and_level_a,
    build_level_b_correlation,
    build_level_c_correlations,
    build_level_d_correlation,
    describe_effective_level_a_mapping,
    normalize_ivivc_response_mode,
)
from tabs.tab2_oral_deconv import ensure_tab2_calculated, DECONV_METHODS
from tabs.tab3_dissolution import ensure_tab3_fitted


@calculation('ivivc', memo=False)
def compute_all_ivivc_levels() -> None:
    """Tính toán đồng thời cả 4 mức IVIVC (A, B, C, D) và cập nhật mô hình Level A đã khóa."""
    ensure_tab2_calculated()
    ensure_tab3_fitted()
    if st.session_state.get("deconv_stage") is None or st.session_state.get("calibration_dissolution_stage") is None:
        return

    df_oral_dict = st.session_state.get("df_oral_dict", {})
    df_diss_dict = st.session_state.get("df_diss_dict", {})
    all_oral = list(df_oral_dict.keys())
    locked_diss = st.session_state.get("locked_diss_models", {})
    deconv_src = st.session_state.get("ivivc_deconv_source", DECONV_METHODS[0])
    deconv_stage = st.session_state.get("deconv_stage")
    if deconv_stage is None:
        return

    requested_forms = [
        f for f in st.session_state.get("ivivc_selected_formulations", all_oral)
        if f in all_oral
    ]
    if not requested_forms:
        requested_forms = list(all_oral)
    sel_forms = [f for f in requested_forms if f in locked_diss and f in deconv_stage]
    if not sel_forms:
        sel_forms = [f for f in all_oral if f in locked_diss and f in deconv_stage]

    def _has_any_rows(df_dict: dict, form_name: str) -> bool:
        df_x = df_dict.get(form_name)
        return isinstance(df_x, pd.DataFrame) and not df_x.dropna(how="all").empty

    effective_requested_forms = [
        f for f in requested_forms
        if f in sel_forms or _has_any_rows(df_oral_dict, f) or _has_any_rows(df_diss_dict, f)
    ]
    if not effective_requested_forms:
        effective_requested_forms = list(sel_forms)

    deconv_by_form = {
        f: deconv_stage[f].get(deconv_src, list(deconv_stage[f].values())[0])
        for f in sel_forms
        if f in deconv_stage
    }
    diss_models_by_form = {f: locked_diss[f] for f in sel_forms if f in locked_diss}
    if len(diss_models_by_form) < 1 or len(deconv_by_form) < 1:
        st.session_state["ivivc_stage"] = None
        st.session_state["locked_ivivc_model"] = None
        return
    diss_stage_by_form = st.session_state["calibration_dissolution_stage"]["by_formulation"]
    oral_nca_by_form = st.session_state["oral_nca_stage"]["by_formulation"]
    pk_iv_cur = st.session_state["locked_uir_model"]["pk_params"]
    mrt_iv = float(pk_iv_cur.get("MRT", pk_iv_cur.get("MRT_iv", 6.0)))
    use_levy = bool(st.session_state.get("ivivc_use_levy_scaling", True))

    sel_la_model = st.session_state.get("level_a_corr_model", LEVEL_A_MODEL_NAMES[0])
    sel_levy_model = st.session_state.get("levy_scaling_model", LEVY_MODEL_NAMES[0])
    sel_lb_model = st.session_state.get("level_b_corr_model", LEVEL_BC_MODEL_NAMES[0])
    sel_lc_model = st.session_state.get("level_c_corr_model", LEVEL_BC_MODEL_NAMES[0])
    resp_mode = normalize_ivivc_response_mode(st.session_state.get("ivivc_response_mode", "normalized_f_abs"))
    use_tcutoff = bool(st.session_state.get("ivivc_use_tcutoff", False))
    tcutoff_h = float(st.session_state.get("ivivc_tcutoff_h", 12.0))
    auto_tcutoff = bool(st.session_state.get("ivivc_auto_tcutoff", True))

    level_a_res = build_levy_plot_and_level_a(
        selected_formulations=sel_forms,
        deconv_by_form=deconv_by_form,
        diss_models_by_form=diss_models_by_form,
        use_levy_scaling=use_levy,
        selected_level_a_model=sel_la_model,
        selected_levy_model=sel_levy_model,
        response_mode=resp_mode,
        use_tcutoff=use_tcutoff,
        tcutoff_h=tcutoff_h,
        auto_tcutoff=auto_tcutoff,
    )
    if use_tcutoff and auto_tcutoff:
        st.session_state["ivivc_tcutoff_h"] = float(level_a_res.get("tcutoff_h", tcutoff_h))
    level_b_res = build_level_b_correlation(
        selected_formulations=sel_forms,
        diss_stage_by_form=diss_stage_by_form,
        oral_nca_by_form=oral_nca_by_form,
        mrt_iv=mrt_iv,
        selected_level_b_model=sel_lb_model,
    )
    level_c_res = build_level_c_correlations(
        selected_formulations=sel_forms,
        diss_models_by_form=diss_models_by_form,
        oral_nca_by_form=oral_nca_by_form,
        single_time_h=float(st.session_state.get("level_c_single_time", 4.0)),
        single_pk_metric=str(st.session_state.get("level_c_single_pk", "Cmax")),
        multi_times_h=list(st.session_state.get("level_c_multi_times", [2.0, 6.0, 12.0])),
        selected_level_c_model=sel_lc_model,
    )
    level_d_res = build_level_d_correlation(
        selected_formulations=sel_forms,
        diss_stage_by_form=diss_stage_by_form,
        diss_models_by_form=diss_models_by_form,
        oral_nca_by_form=oral_nca_by_form,
        eval_time_h=float(st.session_state.get("level_d_eval_time_h", 4.0)),
    )

    st.session_state["ivivc_stage"] = {
        "level_a": level_a_res,
        "level_b": level_b_res,
        "level_c": level_c_res,
        "level_d": level_d_res,
    }

    calibration = level_a_res["level_a_df"].get("% Hòa tan In Vitro (%F_diss)", pd.Series(dtype=float)).dropna()
    calibration_range = (
        (min(0.0, float(calibration.min())), float(calibration.max()))
        if not calibration.empty
        else (np.nan, np.nan)
    )
    st.session_state["locked_ivivc_model"] = {
        "calibration_range": calibration_range,
        "selected_formulations": effective_requested_forms,
        "calibration_forms": list(deconv_by_form),
        "n_calibration_formulations": len(deconv_by_form),
        "is_single_formulation": bool(len(deconv_by_form) < 2),
        "deconv_source": deconv_src,
        "use_levy_scaling": use_levy,
        "selected_levy_model": level_a_res["selected_levy_model"],
        "levy_reg": level_a_res["levy_reg"],
        "levy_a": level_a_res["levy_a"],
        "levy_b": level_a_res["levy_b"],
        "selected_level_a_model": level_a_res["selected_level_a_model"],
        "level_a_reg": level_a_res["level_a_reg"],
        "level_a_slope": level_a_res["level_a_slope"],
        "level_a_intercept": level_a_res["level_a_intercept"],
        "level_a_R2": level_a_res["level_a_reg"]["R2"],
        "mean_F_bioavail": level_a_res["mean_F_bioavail"],
        "ivivc_response_mode": level_a_res.get("ivivc_response_mode", "normalized_f_abs"),
        "use_tcutoff": level_a_res.get("use_tcutoff", False),
        "tcutoff_h": level_a_res.get("tcutoff_h", 12.0),
        "auto_tcutoff": level_a_res.get("auto_tcutoff", True),
        "estimated_tcutoff_h": level_a_res.get("estimated_tcutoff_h", 12.0),
        "f_bio_by_form": level_a_res.get("f_bio_by_form", {}),
        "f_bio_spread": level_a_res.get("f_bio_spread", 0.0),
    }


@calculation('ivivc', memo=False)
def ensure_tab4_calculated() -> None:
    """Đảm bảo st.session_state['ivivc_stage'] và 'locked_ivivc_model' luôn sẵn sàng."""
    ensure_tab2_calculated()
    ensure_tab3_fitted()
    ivivc_st = st.session_state.get("ivivc_stage")
    if (
        ivivc_st is None
        or st.session_state.get("locked_ivivc_model") is None
        or "level_a_models_df" not in ivivc_st.get("level_a", {})
    ):
        compute_all_ivivc_levels()


def render_tab4() -> None:
    ensure_tab4_calculated()

    st.markdown("## 🔗 Phân hệ 4: Thiết lập và Phân tích Tương quan In Vitro - In Vivo (IVIVC Mức A, B, C, D)")
    if st.session_state.get("ivivc_stage") is None:
        st.warning("⚠️ Chưa có đủ dữ liệu từ Phân hệ 2 (Giải chập) và Phân hệ 3 (Hòa tan) để thiết lập tương quan IVIVC. Vui lòng hoàn thành các phân hệ trước.")
        return
    st.caption(
        "Thiết lập và đối chiếu toàn diện 4 mức tương quan IVIVC theo hướng dẫn của **FDA (1997)** và tài liệu học thuật quốc tế "
        "(**Polli et al. 1996, Dunne et al. 1997**), hỗ trợ cả **Hồi quy Tuyến tính (Linear)** và các **Phương trình Tương quan Phi tuyến (Nonlinear IVIVC)**: "
        "Đa thức Bậc 2/3, Lũy thừa (Power), Lôgarit, Hàm Mũ, Bão hòa Michaelis-Menten và Sigmoid / Hill."
    )
    render_tab4_contextual_quick_bar()

    # Thanh cấu hình chung cho Tab 4
    with st.container():
        cfg_hdr1, cfg_hdr2 = st.columns([0.75, 0.25], vertical_alignment="center")
        with cfg_hdr1:
            st.markdown("**⚙️ Cấu hình Thiết lập IVIVC Đầu vào**")
        with cfg_hdr2:
            render_tab4_config_contextual_popover()
        cfg1, cfg2, cfg3, cfg4 = st.columns([1.5, 1.35, 1.05, 0.9], vertical_alignment="bottom")
        all_forms = list(st.session_state["df_oral_dict"].keys())
        with cfg1:
            for container in (st.session_state, st.session_state.get("_ui_values")):
                if isinstance(container, dict) and isinstance(container.get("ui_tab4_sel_forms"), list):
                    raw_w = container["ui_tab4_sel_forms"]
                    cleaned_w = [f for f in raw_w if f in all_forms]
                    if cleaned_w != raw_w:
                        if cleaned_w:
                            container["ui_tab4_sel_forms"] = cleaned_w
                        else:
                            container.pop("ui_tab4_sel_forms", None)
            cur_sel = [f for f in st.session_state.get("ivivc_selected_formulations", all_forms) if f in all_forms]
            sel_forms = st.multiselect(
                "Các công thức dùng xây dựng IVIVC (≥ 1: Mức A thăm dò; ≥ 2: Mức B/C/D; FDA khuyến nghị ≥ 3):",
                options=all_forms,
                default=cur_sel if len(cur_sel) >= 1 else all_forms,
                key="ui_tab4_sel_forms",
                help="Chọn các công thức thuốc dùng xây dựng tương quan IVIVC. Cho phép tối thiểu 1 công thức để thiết lập Mức A thăm dò; Mức B/C/D cần ≥ 2 công thức; hướng dẫn FDA khuyến nghị ≥ 3 công thức có tốc độ giải phóng khác biệt (Chậm, Trung bình, Nhanh).",
            )
            if len(sel_forms) >= 1:
                st.session_state["ivivc_selected_formulations"] = sel_forms
            else:
                st.warning("⚠️ Vui lòng chọn tối thiểu 1 công thức để thiết lập IVIVC Mức A.")

        with cfg2:
            deconv_opts = list(DECONV_METHODS)
            cur_src = st.session_state.get("ivivc_deconv_source", deconv_opts[0])
            src_idx = deconv_opts.index(cur_src) if cur_src in deconv_opts else 0
            sel_src = st.selectbox(
                r"Nguồn dữ liệu % Hấp thu In Vivo ($\%F_{\text{abs}}$ từ Phân hệ 2):",
                options=deconv_opts,
                index=src_idx,
                key="ui_tab4_deconv_src",
                help=r"Nguồn dữ liệu hấp thu *in vivo* $\%F_{\text{abs}}(t)$ tính từ phương pháp giải chập nào ở Phân hệ 2 (Loo-Riegelman, Volterra-Tikhonov, Wagner-Nelson cổ điển hoặc Wagner-Nelson hiệu chỉnh).",
            )
            st.session_state["ivivc_deconv_source"] = sel_src

        with cfg3:
            use_levy = st.checkbox(
                "Đồng bộ thang thời gian qua Đồ thị Levy",
                value=bool(st.session_state.get("ivivc_use_levy_scaling", True)),
                key="ui_tab4_use_levy",
                help=r"Bật/tắt hàm co giãn thời gian Levy ($t_{\text{vivo}}$ vs $t_{\text{vitro}}$). Đồng bộ độ trễ sinh lý giữa ống tiêu hóa *in vivo* và cốc thử hòa tan *in vitro*.",
            )
            st.session_state["ivivc_use_levy_scaling"] = use_levy

        with cfg4:
            if st.button("🔄 Tính toán & Khóa IVIVC", type="primary", width="stretch", key="btn_run_tab4", help="Thực hiện tính toán cả 4 mức IVIVC (A, B, C, D) và khóa mô hình Mức A truyền sang Phân hệ 5 & 6."):
                compute_all_ivivc_levels()
                st.session_state["validation_internal_stage"] = None
                st.session_state["validation_external_stage"] = None
                st.session_state["tab6_single_dose_stage"] = None
                st.session_state["tab6_multi_dose_stage"] = None
                st.session_state["tab6_safe_space_stage"] = None
                st.toast("Đã cập nhật cả 4 mức IVIVC (Tuyến tính & Phi tuyến) và khóa mô hình Level A cho Phân hệ 5 & Phân hệ 6!", icon="✅")

        la_preview = st.session_state["ivivc_stage"]["level_a"]
        cur_mode = normalize_ivivc_response_mode(st.session_state.get("ivivc_response_mode", "normalized_f_abs"))
        cur_use_tc = bool(st.session_state.get("ivivc_use_tcutoff", False))
        cur_auto_tc = bool(st.session_state.get("ivivc_auto_tcutoff", True))
        cur_tc_h = float(st.session_state.get("ivivc_tcutoff_h", 12.0))
        f_spread_preview = float(la_preview.get("f_bio_spread", 0.0))
        est_tc_preview = float(la_preview.get("estimated_tcutoff_h", 12.0))

        with st.expander(
            "🧭 Tùy chọn Biến đáp ứng In Vivo (%F_abs chuẩn hóa vs. %F(t) theo liều) & Giới hạn hấp thu T_cutoff",
            expanded=(cur_mode == "dose_fraction_tcutoff" or f_spread_preview >= 0.12),
        ):
            mode_opts = ["normalized_f_abs", "dose_fraction_tcutoff"]
            sel_mode = st.radio(
                "Chế độ Biến đáp ứng In Vivo để thiết lập Level A:",
                options=mode_opts,
                index=mode_opts.index(cur_mode) if cur_mode in mode_opts else 0,
                format_func=lambda k: IVIVC_RESPONSE_MODES[k],
                key="ui_tab4_response_mode",
                help=(
                    "Chọn chế độ chuẩn hóa %F_abs(t) (0–100%) + F_tb khi các công thức có sinh khả dụng tương đương nhau, "
                    "hoặc chọn %F(t) (% Liều) + T_cutoff khi F thay đổi có quy luật theo tốc độ giải phóng."
                ),
            )
            mode_changed = sel_mode != cur_mode
            if mode_changed:
                cur_mode = sel_mode
                cur_use_tc = sel_mode == "dose_fraction_tcutoff"
                cur_auto_tc = True if sel_mode == "dose_fraction_tcutoff" else cur_auto_tc
                st.session_state["ivivc_response_mode"] = cur_mode
                st.session_state["ivivc_use_tcutoff"] = cur_use_tc
                st.session_state["ivivc_auto_tcutoff"] = cur_auto_tc
                st.session_state.pop("ui_tab4_use_tcutoff", None)
                st.session_state.pop("ui_tab4_auto_tcutoff", None)
                st.session_state.pop("ui_tab4_tcutoff_h", None)

            tc1, tc2, tc3 = st.columns([1.25, 1.15, 1.1], vertical_alignment="bottom")
            with tc1:
                sel_use_tc = st.checkbox(
                    r"Áp dụng giới hạn thời gian hấp thu tiêu hóa $T_{\text{cutoff}}$",
                    value=cur_use_tc,
                    key="ui_tab4_use_tcutoff",
                    help=r"Sau mốc $T_{\text{cutoff}}$ (giờ), thuốc di chuyển khỏi vùng hấp thu hiệu quả nên lượng hấp thu không tăng thêm ($R_{\text{in,pred}}(t)=0$ với $t > T_{\text{cutoff}}$).",
                )
            with tc2:
                sel_auto_tc = st.checkbox(
                    r"Tự động tối ưu $T_{\text{cutoff}}$ từ dữ liệu hiệu chuẩn",
                    value=cur_auto_tc,
                    disabled=not sel_use_tc,
                    key="ui_tab4_auto_tcutoff",
                    help=r"Quét lưới [3.0 – 24.0 h] tìm $T_{\text{cutoff}}$ làm sai số điểm–điểm Level A thấp nhất.",
                )
            with tc3:
                if sel_auto_tc:
                    st.metric(
                        r"Gợi ý / T_cutoff Tối ưu",
                        f"{est_tc_preview:.2f} h",
                        "Đang áp dụng" if sel_use_tc else "Chưa bật cắt T_cutoff",
                    )
                    if bool(la_preview.get("is_single_formulation", False)):
                        st.caption("ℹ️ Với 1 công thức, hệ thống dùng giá trị mặc định 12.00 h; hãy bỏ chọn tự động để nhập $T_{\\text{cutoff}}$ thủ công nếu cần.")
                    sel_tc_h = cur_tc_h
                else:
                    sel_tc_h = st.number_input(
                        r"Nhập thủ công $T_{\text{cutoff}}$ (h):",
                        min_value=1.0,
                        max_value=36.0,
                        value=cur_tc_h,
                        step=0.25,
                        disabled=not sel_use_tc,
                        key="ui_tab4_tcutoff_h",
                        help="Thời gian chuyển vận / cửa sổ hấp thu hiệu quả trong ống tiêu hóa (giờ).",
                    )

            tc_changed = (not mode_changed) and (
                (bool(sel_use_tc) != cur_use_tc)
                or (bool(sel_auto_tc) != cur_auto_tc)
                or (not sel_auto_tc and abs(float(sel_tc_h) - cur_tc_h) > 1e-6)
            )
            if tc_changed:
                if bool(sel_auto_tc) != cur_auto_tc:
                    st.session_state.pop("ui_tab4_tcutoff_h", None)
                st.session_state["ivivc_use_tcutoff"] = bool(sel_use_tc)
                st.session_state["ivivc_auto_tcutoff"] = bool(sel_auto_tc)
                if not sel_auto_tc:
                    st.session_state["ivivc_tcutoff_h"] = float(sel_tc_h)

            if mode_changed or tc_changed:
                compute_all_ivivc_levels()
                st.session_state["validation_internal_stage"] = None
                st.session_state["validation_external_stage"] = None
                st.session_state["tab6_single_dose_stage"] = None
                st.session_state["tab6_multi_dose_stage"] = None
                st.session_state["tab6_safe_space_stage"] = None
                st.rerun()

    ivivc_stage = st.session_state["ivivc_stage"]
    la_hdr_info = ivivc_stage["level_a"]
    f_bio_map = la_hdr_info.get("f_bio_by_form", {})
    f_spread = float(la_hdr_info.get("f_bio_spread", 0.0))
    active_resp_mode = la_hdr_info.get("ivivc_response_mode", "normalized_f_abs")
    if f_bio_map:
        f_summary_str = " | ".join(f"**{fn}**: $F = {fv:.3f}$" for fn, fv in f_bio_map.items())
        st.caption(
            f"📌 **Sinh khả dụng tuyệt đối ước lượng từng công thức (Phân hệ 2):** {f_summary_str} "
            f"(Biên độ chênh lệch $\\Delta F = {f_spread * 100:.1f}\\%$)."
        )
    is_single_form = bool(la_hdr_info.get("is_single_formulation", len(f_bio_map) < 2))
    if is_single_form:
        st.warning(
            "⚠️ **Chế độ IVIVC Mức A Thăm dò (1 Công thức Đơn lẻ):** "
            "Hệ thống vẫn thiết lập Đồ thị Levy và phương trình tương quan Điểm - Điểm Mức A từ chuỗi thời gian của 1 công thức "
            "phục vụ nghiên cứu thăm dò / giảng dạy. Tuy nhiên: "
            "(1) **Mức B, Mức C và Mức D không khả dụng** vì cần tối thiểu 2 công thức; "
            "(2) Theo **FDA (1997)**, mô hình 1 công thức chưa chứng minh được tính độc lập công thức (dễ bị quá khớp, đặc biệt khi bật đồng bộ thời gian Levy) "
            "nên **không đủ điều kiện pháp quy / biowaiver** và cần kiểm chứng bằng **Thẩm định Ngoại (Phân hệ 5.2)** trên lô/công thức độc lập."
        )
    if f_spread >= 0.12 and active_resp_mode == "normalized_f_abs":
        st.warning(
            f"⚠️ **Cảnh báo Sinh dược học ($\\Delta F = {f_spread * 100:.1f}\\%$ giữa các công thức hiệu chuẩn):** "
            "Sinh khả dụng tuyệt đối $F$ khác biệt rõ rệt theo tốc độ nhả (ví dụ công thức chậm có $F$ thấp hơn đáng kể). "
            "Nếu dùng chế độ mặc định chuẩn hóa `%F_abs(t)` + chung $F_{\\text{tb}}$, mô hình sẽ ước lượng dư hoặc hụt $AUC$ ở Phân hệ 5–7. "
            f"**Khuyến nghị:** mở mục tùy chọn phía trên và chuyển sang chế độ **`Theo % Liều hấp thu %F(t) + T_cutoff`** "
            f"(hệ thống gợi ý tối ưu $T_{{\\text{{cutoff}}}} \\approx {la_hdr_info.get('estimated_tcutoff_h', 12.0):.2f}\\text{{ h}}$)."
        )
    elif active_resp_mode == "dose_fraction_tcutoff":
        tc_txt = (
            f"kèm giới hạn cửa sổ hấp thu $T_{{\\text{{cutoff}}}} = {la_hdr_info.get('tcutoff_h', 12.0):.2f}\\text{{ h}}$"
            if la_hdr_info.get("use_tcutoff", False)
            else "chưa bật cắt $T_{\\text{cutoff}}$"
        )
        st.success(
            f"🧭 **Đang kích hoạt Chế độ `%F(t) (% Liều)`** ({tc_txt}): "
            "phương trình Level A liên hệ trực tiếp `%F(t)` (% Liều hấp thu) theo `%F_diss`, nên Phân hệ 5–7 sẽ dùng trực tiếp "
            "`%F,pred(t)` mà **không** nhân lặp lại hệ số trung bình $F_{\\text{tb}}$."
        )
    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed", "#dc2626", "#0891b2", "#be185d"]

    sub_a, sub_b, sub_c, sub_d = st.tabs(
        [
            "🎯 1. Tương quan Mức A (Level A & Levy Plot)",
            "⏱️ 2. Tương quan Mức B (MRT & MAT vs MDT)",
            "📍 3. Tương quan Mức C (Đơn điểm & Đa điểm)",
            "📊 4. Tương quan Mức D (Xếp hạng Thứ bậc)",
        ]
    )

    # --- SUB-TAB 1: LEVEL A & LEVY PLOT ---
    with sub_a:
        la_top1, la_top2 = st.columns([0.74, 0.26], vertical_alignment="center")
        with la_top1:
            st.markdown("#### 🎯 Tương quan Điểm - Điểm Mức A (Point-to-Point Level A) & Đồ thị Levy (Levy Plot)")
        with la_top2:
            render_tab4_level_a_contextual_popover()
        st.info(
            "💡 **Mở rộng Phương trình Tương quan Level A (FDA 1997 & Polli et al. 1996):** "
            r"Mặc dù **Hồi quy Tuyến tính** ($\%F_{\text{abs}} = \beta_0 + \beta_1 \cdot \%F_{\text{diss}}$) được FDA ưu tiên nhất, "
            "trong thực tế sinh dược học (khi thuốc có cửa sổ hấp thu hẹp, bão hòa chất vận chuyển chủ động hoặc giảm thấm ở đại tràng), "
            "mối tương quan điểm - điểm có thể tuân theo các **phương trình phi tuyến** như **Đa thức Bậc 2/3, Hàm Lũy thừa (Power), "
            "Bão hòa Michaelis-Menten, Tiệm cận Mũ hoặc Hàm Sigmoid / Hill**. Bạn có thể chọn bất kỳ phương trình nào dưới đây để khóa và dự đoán nồng độ máu ở Phân hệ 5 & Phân hệ 6."
        )

        eq_col1, eq_col2, eq_col3 = st.columns([1.65, 1.35, 1.0], vertical_alignment="bottom")
        with eq_col1:
            cur_la_m = st.session_state.get("level_a_corr_model", LEVEL_A_MODEL_NAMES[0])
            la_m_idx = LEVEL_A_MODEL_NAMES.index(cur_la_m) if cur_la_m in LEVEL_A_MODEL_NAMES else 0
            sel_la_model = st.selectbox(
                r"Chọn dạng Phương trình Tương quan Level A ($\%F_{\text{abs}}$ theo $\%F_{\text{diss}}$):",
                options=LEVEL_A_MODEL_NAMES,
                index=la_m_idx,
                key="ui_tab4_la_corr_model",
                help="Phương trình tương quan Level A: Tuyến tính (FDA ưu tiên cho biowaiver) hoặc các hàm phi tuyến (Đa thức, Lũy thừa, Michaelis-Menten, Sigmoid/Hill).",
            )
        with eq_col2:
            cur_levy_m = st.session_state.get("levy_scaling_model", LEVY_MODEL_NAMES[0])
            levy_m_idx = LEVY_MODEL_NAMES.index(cur_levy_m) if cur_levy_m in LEVY_MODEL_NAMES else 0
            sel_levy_model = st.selectbox(
                r"Chọn dạng Hàm Co giãn Thời gian Levy Plot ($t_{\text{vivo}}$ theo $t_{\text{vitro}}$):",
                options=LEVY_MODEL_NAMES,
                index=levy_m_idx,
                key="ui_tab4_levy_model",
                help=r"Dạng hàm co giãn thời gian Levy: Tuyến tính ($t_{\text{vivo}} = a + b \cdot t_{\text{vitro}}$), Lũy thừa, Lôgarit hoặc Đa thức bậc 2.",
            )
        with eq_col3:
            show_all_la_curves = st.checkbox(
                "Hiển thị đối chiếu cả 7 mô hình",
                value=bool(st.session_state.get("tab4_show_all_la_curves", False)),
                key="ui_tab4_show_all_la",
                help="Vẽ đồng thời cả 7 đường cong tương quan Level A trên đồ thị để so sánh trực quan.",
            )
            st.session_state["tab4_show_all_la_curves"] = show_all_la_curves

        if (
            sel_la_model != st.session_state.get("level_a_corr_model")
            or sel_levy_model != st.session_state.get("levy_scaling_model")
        ):
            st.session_state["level_a_corr_model"] = sel_la_model
            st.session_state["levy_scaling_model"] = sel_levy_model
            compute_all_ivivc_levels()
            st.session_state["validation_internal_stage"] = None
            st.session_state["validation_external_stage"] = None
            st.session_state["tab6_single_dose_stage"] = None
            st.session_state["tab6_multi_dose_stage"] = None
            st.session_state["tab6_safe_space_stage"] = None
            ivivc_stage = st.session_state["ivivc_stage"]

        la = ivivc_stage["level_a"]
        levy_df = la["levy_df"]
        levy_reg = la["levy_reg"]
        level_a_df = la["level_a_df"]
        reg_a = la["level_a_reg"]
        la_models = la["level_a_models"]
        la_models_df = la["level_a_models_df"]

        # Thẻ chỉ số tóm tắt Level A
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(
            "Phương trình Levy Plot",
            f"a = {la['levy_raw_a']:.2f}h | b = {la['levy_raw_b']:.2f}",
            f"R² = {levy_reg['R2']:.4f} ({la['selected_levy_model'].split('(')[0].strip()})",
        )
        m2.metric(
            "Mô hình Level A Đang chọn",
            la["selected_level_a_model"].split("(")[0].strip(),
            f"Số tham số p = {reg_a['n_params']}",
        )
        m3.metric(
            r"Độ phù hợp Level A ($R^2$ và $R^2$ hiệu chỉnh)",
            f"R² = {reg_a['R2']:.4f}",
            f"R² hiệu chỉnh = {reg_a['R2_adj']:.4f} | AIC = {reg_a['AIC']:.1f}",
        )
        m4.metric(
            "Mô hình Tối ưu nhất (theo AIC)",
            la["best_level_a_model"].split("(")[0].strip(),
            f"p-value = {reg_a['p_value']:.2e}",
        )

        # Hiển thị công thức toán học của Levy Plot & Level A đang khóa
        f_col1, f_col2 = st.columns(2)
        is_dose_mode = la.get("ivivc_response_mode") == "dose_fraction_tcutoff"
        y_var_tex = r"\%F" if is_dose_mode else r"\%F_{abs}"
        with f_col1:
            st.markdown("**1. Phương trình Đồng bộ Thang thời gian (Levy Plot):**")
            tc_suffix = (
                rf" \quad (T_{{cutoff}} = {la.get('tcutoff_h', 12.0):.2f}\text{{ h}})"
                if la.get("use_tcutoff", False)
                else ""
            )
            st.latex(levy_reg.get("formula_latex", rf"t_{{vivo}} = {la['levy_raw_a']:.3f} + {la['levy_raw_b']:.3f} \cdot t_{{vitro}}") + rf" \quad (R^2 = {levy_reg['R2']:.4f})" + tc_suffix)
        with f_col2:
            mode_badge = "theo % Liều" if is_dose_mode else "chuẩn hóa"
            st.markdown(f"**2. Phương trình Tương quan Level A — {mode_badge} ({la['selected_level_a_model'].split('(')[0].strip()}):**")
            la_latex = reg_a.get("formula_latex", rf"{y_var_tex} = {la['level_a_slope']:.4f} \cdot \%F_{{diss}} + {la['level_a_intercept']:.3f}")
            if is_dose_mode:
                la_latex = la_latex.replace(r"\%F_{abs}", r"\%F")
            st.latex(la_latex + rf" \quad (R^2 = {reg_a['R2']:.4f})")
            eff_map = describe_effective_level_a_mapping(
                level_a_model_info=reg_a,
                slope=la["level_a_slope"],
                intercept=la["level_a_intercept"],
                is_dose_mode=is_dose_mode,
            )
            if eff_map["boundary_correction_applied"]:
                st.caption("Ánh xạ hiệu dụng sau điều kiện biên $F_{\\text{abs}}(0)=0$ khi tích chập:")
                st.latex(eff_map["effective_equation_latex"])

        # Đồ thị đôi: Levy Plot + Level A Correlation + Residual Plot
        fig_a = make_subplots(
            rows=1,
            cols=3,
            subplot_titles=(
                "1. Đồ thị Levy (t<sub>vivo</sub> vs t<sub>vitro</sub>)",
                "2. Tương quan Điểm - Điểm Level A",
                "3. Đồ thị Phần dư (Residuals)",
            ),
            horizontal_spacing=0.11,
        )

        # Subplot 1: Levy Plot
        if not levy_df.empty:
            for i, form_name in enumerate(levy_df["Công thức"].unique()):
                sub_l = levy_df[levy_df["Công thức"] == form_name]
                fig_a.add_trace(
                    go.Scatter(
                        x=sub_l["t_vitro (h)"],
                        y=sub_l["t_vivo (h)"],
                        mode="markers",
                        name=f"Levy - {form_name}",
                        marker=dict(size=8, color=palette[i % len(palette)]),
                        text=sub_l["Mức phần trăm (%)"],
                        hovertemplate="Công thức: %{fullData.name}<br>Mức: %{text}<br>t<sub>vitro</sub>: %{x:.2f} h<br>t<sub>vivo</sub>: %{y:.2f} h<extra></extra>",
                    ),
                    row=1,
                    col=1,
                )
            fig_a.add_trace(
                go.Scatter(
                    x=levy_reg["x_grid"],
                    y=levy_reg["y_grid"],
                    mode="lines",
                    name=f"Levy ({la['selected_levy_model'].split('(')[0].strip()})",
                    line=dict(color="#1e293b", width=2.4, dash="dash"),
                ),
                row=1,
                col=1,
            )
            if la.get("use_tcutoff", False):
                tc_val = float(la.get("tcutoff_h", 12.0))
                fig_a.add_hline(
                    y=tc_val,
                    line_dash="dot",
                    line_color="#ea580c",
                    annotation_text=f"T_cutoff = {tc_val:.2f} h",
                    annotation_position="top left",
                    row=1,
                    col=1,
                )

        # Subplot 2: Level A Point-to-Point + 95% CI + Optional Nonlinear Curves
        if not level_a_df.empty:
            fig_a.add_trace(
                go.Scatter(
                    x=np.concatenate([reg_a["x_grid"], reg_a["x_grid"][::-1]]),
                    y=np.concatenate([reg_a["ci_upper_grid"], reg_a["ci_lower_grid"][::-1]]),
                    fill="toself",
                    fillcolor="rgba(37, 99, 235, 0.13)",
                    line=dict(color="rgba(255,255,255,0)"),
                    hoverinfo="skip",
                    name="Khoảng tin cậy 95% CI",
                ),
                row=1,
                col=2,
            )

            for i, form_name in enumerate(level_a_df["Công thức"].unique()):
                sub_p = level_a_df[level_a_df["Công thức"] == form_name]
                fig_a.add_trace(
                    go.Scatter(
                        x=sub_p["% Hòa tan In Vitro (%F_diss)"],
                        y=sub_p["% Hấp thu In Vivo (%F_abs)"],
                        mode="markers",
                        name=f"Điểm thực nghiệm - {form_name}",
                        marker=dict(size=8, color=palette[i % len(palette)]),
                    ),
                    row=1,
                    col=2,
                )

            if show_all_la_curves:
                dash_styles = ["dot", "dashdot", "longdash", "dash", "dot", "dashdot", "longdash"]
                for m_idx, (m_name, m_obj) in enumerate(la_models.items()):
                    if m_name == la["selected_level_a_model"]:
                        continue
                    short_lbl = m_name.split("(")[0].strip()
                    fig_a.add_trace(
                        go.Scatter(
                            x=m_obj["x_grid"],
                            y=m_obj["y_grid"],
                            mode="lines",
                            name=f"{short_lbl} (R<sup>2</sup>={m_obj['R2']:.4f})",
                            line=dict(color=palette[(m_idx + 2) % len(palette)], width=1.6, dash=dash_styles[m_idx % len(dash_styles)]),
                            opacity=0.75,
                        ),
                        row=1,
                        col=2,
                    )

            fig_a.add_trace(
                go.Scatter(
                    x=reg_a["x_grid"],
                    y=reg_a["y_grid"],
                    mode="lines",
                    name=f"Đang chọn: {la['selected_level_a_model'].split('(')[0].strip()} (R<sup>2</sup>={reg_a['R2']:.4f})",
                    line=dict(color="#1d4ed8", width=3.0),
                ),
                row=1,
                col=2,
            )
            fig_a.add_trace(
                go.Scatter(
                    x=[0, 100],
                    y=[0, 100],
                    mode="lines",
                    name="Đường đồng nhất 1:1 (Y = X)",
                    line=dict(color="#94a3b8", width=1.4, dash="dot"),
                ),
                row=1,
                col=2,
            )

            # Subplot 3: Residuals
            fig_a.add_trace(
                go.Scatter(
                    x=level_a_df["% Hòa tan In Vitro (%F_diss)"],
                    y=level_a_df["Phần dư (Residual %)"],
                    mode="markers",
                    name="Phần dư (%F<sub>abs,obs</sub> - %F<sub>abs,fit</sub>)",
                    marker=dict(size=8, color="#dc2626"),
                ),
                row=1,
                col=3,
            )
            fig_a.add_hline(y=0.0, line_dash="dash", line_color="#475569", row=1, col=3)

        y_title_la = "% Hấp thu theo Liều (%F(t))" if la.get("ivivc_response_mode") == "dose_fraction_tcutoff" else "% Hấp thu (%F<sub>abs</sub>)"
        fig_a.update_xaxes(title_text="t<sub>vitro</sub> (h)", row=1, col=1)
        fig_a.update_yaxes(title_text="t<sub>vivo</sub> (h)", row=1, col=1)
        fig_a.update_xaxes(title_text="% Hòa tan (%F<sub>diss</sub>)", row=1, col=2)
        fig_a.update_yaxes(title_text=y_title_la, row=1, col=2)
        fig_a.update_xaxes(title_text="% Hòa tan (%F<sub>diss</sub>)", row=1, col=3)
        fig_a.update_yaxes(title_text="Phần dư (%)", row=1, col=3)
        fig_h = 500 if show_all_la_curves else 430
        fig_bm = 125 if show_all_la_curves else 85
        style_plotly_figure(fig_a, height=fig_h, legend_y=-0.24, bottom_margin=fig_bm)
        report_plot("Tương quan mức A", "Đồ thị Levy và tương quan điểm - điểm", fig_a, width="stretch")

        la_hdr1, la_hdr2 = st.columns([0.72, 0.28], vertical_alignment="bottom")
        with la_hdr1:
            st.markdown("##### 🏆 Bảng Xếp hạng & So sánh 7 Dạng Phương trình Tương quan Level A (Tuyến tính & Phi tuyến)")
        with la_hdr2:
            render_table_glossary_popover(
                la_models_df.columns,
                title="ℹ️ Chú thích tiêu đề cột Bảng Xếp hạng Mô hình Level A",
                button_label="ℹ️ Chú thích chỉ số Level A",
                key="pop_tab4_la_models",
            )
        report_dataframe(
            "Tương quan mức A", "So sánh các mô hình tương quan mức A",
            la_models_df,
            column_config=get_column_config(la_models_df.columns),
            width="stretch",
            hide_index=True,
        )

        tb1, tb2 = st.columns([0.46, 0.54], gap="medium")
        with tb1:
            tb1_h1, tb1_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
            with tb1_h1:
                st.markdown(r"**Bảng 1: Dữ liệu Đồ thị Levy ($t_{\text{vivo}}$ vs $t_{\text{vitro}}$ tại các phân vị 10% - 90%)**")
            with tb1_h2:
                render_table_glossary_popover(
                    levy_df.columns,
                    title="ℹ️ Chú thích Bảng Đồ thị Levy",
                    button_label="ℹ️ Chú thích cột",
                    key="pop_tab4_levy_df",
                )
            report_dataframe(
                "Tương quan mức A", "Dữ liệu đồng bộ thời gian Levy",
                levy_df,
                column_config=get_column_config(levy_df.columns),
                width="stretch",
                hide_index=True,
                height=250,
            )
        with tb2:
            tb2_h1, tb2_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
            with tb2_h1:
                st.markdown(r"**Bảng 2: Dữ liệu Điểm - Điểm Mức A ($\%F_{\text{diss}}$ quy đổi vs $\%F_{\text{abs}}$ thực nghiệm)**")
            with tb2_h2:
                render_table_glossary_popover(
                    level_a_df.columns,
                    title="ℹ️ Chú thích Bảng Điểm - Điểm Level A",
                    button_label="ℹ️ Chú thích cột",
                    key="pop_tab4_level_a_df",
                )
            report_dataframe(
                "Tương quan mức A", "Dữ liệu tương quan điểm - điểm",
                level_a_df,
                column_config=get_column_config(level_a_df.columns),
                width="stretch",
                hide_index=True,
                height=250,
            )

    # --- SUB-TAB 2: LEVEL B ---
    with sub_b:
        lb_top1, lb_top2 = st.columns([0.76, 0.24], vertical_alignment="center")
        with lb_top1:
            st.markdown("#### ⏱️ Tương quan Mức B (Level B Correlation - Thời gian Thống kê Trung bình)")
        with lb_top2:
            render_tab4_level_bcd_contextual_popover("B")
        st.warning(
            "⚠️ **Lưu ý Pháp quy của FDA (1997) về Mức B:** Tương quan Mức B sử dụng lý thuyết mô-men thống kê để so sánh "
            r"**Thời gian Hòa tan Trung bình ($MDT_{\text{vitro}}$)** với **Thời gian Lưu Trung bình ($MRT_{\text{oral}}$)** hoặc "
            r"**Thời gian Hấp thu Trung bình ($MAT_{\text{vivo}} = MRT_{\text{oral}} - MRT_{\text{IV}}$)**. Do nhiều đường cong nồng độ máu có hình dạng khác nhau "
            "vẫn có thể cho cùng một giá trị $MRT$, tương quan Mức B không xác định duy nhất dạng đường cong nồng độ *in vivo* và không được dùng để xin miễn thử tương đương sinh học (Biowaiver). "
            "Ngoài hồi quy tuyến tính, có thể đánh giá các phương trình **Lũy thừa (Power), Lôgarit, Hàm Mũ, Michaelis-Menten và Đa thức Bậc 2**."
        )

        lb = ivivc_stage["level_b"]
        df_b = lb["df_level_b"]

        if not lb.get("available", len(df_b) >= 2):
            st.warning(
                f"⚠️ **Không thể thiết lập Tương quan Mức B:** "
                f"{lb.get('unavailable_reason', 'Cần tối thiểu 2 công thức bào chế (FDA 1997 khuyến nghị ≥ 3) để thiết lập tương quan Mức B.')}"
            )
            if not df_b.empty:
                b_h1, b_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with b_h1:
                    st.markdown(r"**Bảng Thông số Mô-men Thống kê của Công thức Hiện có ($MDT_{\text{vitro}}, MRT_{\text{oral}}, MAT_{\text{vivo}}$):**")
                with b_h2:
                    render_table_glossary_popover(
                        df_b.columns,
                        title="ℹ️ Chú thích Thông số Mô-men Thống kê Mức B",
                        button_label="ℹ️ Chú thích chỉ số",
                        key="pop_tab4_df_b",
                    )
                report_dataframe(
                    "Tương quan mức B", "Thông số thời gian trung bình",
                    df_b,
                    column_config=get_column_config(df_b.columns),
                    width="stretch",
                    hide_index=True,
                )
        else:
            cur_lb_m = st.session_state.get("level_b_corr_model", LEVEL_BC_MODEL_NAMES[0])
            lb_m_idx = LEVEL_BC_MODEL_NAMES.index(cur_lb_m) if cur_lb_m in LEVEL_BC_MODEL_NAMES else 0
            sel_lb_model = st.selectbox(
                r"Chọn dạng Phương trình Tương quan Mức B ($MRT_{\text{oral}}$ và $MAT_{\text{vivo}}$ theo $MDT_{\text{vitro}}$):",
                options=LEVEL_BC_MODEL_NAMES,
                index=lb_m_idx,
                key="ui_tab4_lb_corr_model",
                help="Dạng phương trình tương quan Mức B: Tuyến tính, Lũy thừa, Lôgarit, Hàm mũ, Michaelis-Menten hoặc Đa thức bậc 2.",
            )
            if sel_lb_model != st.session_state.get("level_b_corr_model"):
                st.session_state["level_b_corr_model"] = sel_lb_model
                compute_all_ivivc_levels()
                ivivc_stage = st.session_state["ivivc_stage"]

            lb = ivivc_stage["level_b"]
            df_b = lb["df_level_b"]
            reg_mrt = lb["reg_mrt"]
            reg_mat = lb["reg_mat"]

            b_left, b_right = st.columns([0.48, 0.52], gap="medium")
            with b_left:
                b_h1, b_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with b_h1:
                    st.markdown(r"**1. Bảng Tổng hợp Thông số Mô-men Thống kê ($MDT_{\text{vitro}}, MRT_{\text{oral}}, MAT_{\text{vivo}}$):**")
                with b_h2:
                    render_table_glossary_popover(
                        df_b.columns,
                        title="ℹ️ Chú thích Thông số Mô-men Thống kê Mức B",
                        button_label="ℹ️ Chú thích chỉ số",
                        key="pop_tab4_df_b",
                    )
                report_dataframe(
                    "Tương quan mức B", "Thông số thời gian trung bình",
                    df_b,
                    column_config=get_column_config(df_b.columns),
                    width="stretch",
                    hide_index=True,
                )
                if lb.get("has_nonpositive_mat", False):
                    bad_forms = ", ".join(lb.get("nonpositive_mat_forms", []))
                    st.warning(
                        f"⚠️ **Cảnh báo $MAT_{{\\text{{vivo}}}} \\le 0$ ở [{bad_forms}]:** "
                        r"$MRT_{\text{oral}} \le MRT_{\text{IV}}$ (thường do `%AUC_extrap > 20%` hoặc sai lệch ước lượng $MRT_{\text{IV}}$). "
                        r"Bảng hiển thị giá trị thực tế không kẹp ngưỡng giả tạo."
                    )
                st.markdown(f"**Phương trình Mức B đang chọn ({lb['selected_level_b_model'].split('(')[0].strip()}):**")
                st.latex(reg_mrt.get("formula_latex", "") + rf" \quad (R^2 = {reg_mrt['R2']:.4f})")
                st.latex(reg_mat.get("formula_latex", "") + rf" \quad (R^2 = {reg_mat['R2']:.4f})")

            with b_right:
                fig_b = go.Figure()
                fig_b.add_trace(
                    go.Scatter(
                        x=df_b["MDT_vitro (h)"],
                        y=df_b["MRT_oral (h)"],
                        mode="markers+text",
                        text=df_b["Công thức"],
                        textposition="top center",
                        name="MRT<sub>oral</sub> thực nghiệm (h)",
                        marker=dict(size=10, color="#2563eb"),
                    )
                )
                fig_b.add_trace(
                    go.Scatter(
                        x=reg_mrt["x_grid"],
                        y=reg_mrt["y_grid"],
                        mode="lines",
                        name=f"MRT<sub>oral</sub> ({lb['selected_level_b_model'].split('(')[0].strip()}, R<sup>2</sup>={reg_mrt['R2']:.4f})",
                        line=dict(color="#2563eb", width=2.5),
                    )
                )
                fig_b.add_trace(
                    go.Scatter(
                        x=df_b["MDT_vitro (h)"],
                        y=df_b["MAT_vivo = MRT_oral - MRT_IV (h)"],
                        mode="markers",
                        name="MAT<sub>vivo</sub> = MRT<sub>oral</sub> - MRT<sub>IV</sub>",
                        marker=dict(size=10, color="#059669", symbol="square"),
                    )
                )
                fig_b.add_trace(
                    go.Scatter(
                        x=reg_mat["x_grid"],
                        y=reg_mat["y_grid"],
                        mode="lines",
                        name=f"MAT<sub>vivo</sub> ({lb['selected_level_b_model'].split('(')[0].strip()}, R<sup>2</sup>={reg_mat['R2']:.4f})",
                        line=dict(color="#059669", width=2.5, dash="dash"),
                    )
                )
                fig_b.update_xaxes(title_text="Thời gian Hòa tan Trung bình MDT<sub>vitro</sub> (h)")
                fig_b.update_yaxes(title_text="Thời gian Lưu / Hấp thu Trung bình In Vivo (h)")
                style_plotly_figure(fig_b, height=390, legend_y=-0.22, bottom_margin=75)
                report_plot("Tương quan mức B", "Đồ thị tương quan thời gian trung bình", fig_b, width="stretch")

            st.markdown(r"##### 🏆 Bảng So sánh các Dạng Phương trình Tương quan Mức B ($MRT_{\text{oral}}$ theo $MDT_{\text{vitro}}$)")
            if not lb["models_mrt_df"].empty:
                report_dataframe("Tương quan mức B", "So sánh các mô hình tương quan mức B", lb["models_mrt_df"], width="stretch", hide_index=True)

    # --- SUB-TAB 3: SINGLE & MULTIPLE LEVEL C ---
    with sub_c:
        lc_top1, lc_top2 = st.columns([0.76, 0.24], vertical_alignment="center")
        with lc_top1:
            st.markdown("#### 📍 Tương quan Mức C Đơn điểm (Single Level C) & Đa điểm (Multiple Level C)")
        with lc_top2:
            render_tab4_level_bcd_contextual_popover("C")
        st.info(
            "📌 **Tiêu chuẩn FDA (1997) & Mở rộng Phi tuyến cho Mức C:** "
            r"Nếu thiết lập được mối tương quan chặt chẽ giữa một hoặc nhiều thông số dược động học ($C_{\max}, AUC$) "
            "với lượng thuốc hòa tan tại **ít nhất 3 thời điểm** (đại diện cho giai đoạn đầu $\\approx 25\\%$, giữa $\\approx 50\\%$ và cuối $\\ge 80\\%$), "
            "Multiple Level C có thể được chấp nhận để thiết lập tiêu chuẩn hòa tan. Bên cạnh hồi quy tuyến tính, hệ thống hỗ trợ đầy đủ "
            "các phương trình **Lũy thừa (Power), Lôgarit, Hàm Mũ, Bão hòa Michaelis-Menten và Đa thức Bậc 2**."
        )

        c_ctl1, c_ctl2, c_ctl3, c_ctl4 = st.columns([0.9, 0.9, 1.35, 1.35], vertical_alignment="bottom")
        with c_ctl1:
            t_single = st.number_input(
                "Mốc hòa tan đơn điểm $t$ (h):",
                min_value=0.5,
                max_value=24.0,
                value=float(st.session_state.get("level_c_single_time", 4.0)),
                step=0.5,
                key="ui_tab4_lc_single_t",
                help="Mốc thời gian hòa tan in vitro (h) dùng cho tương quan Mức C Đơn điểm (ví dụ: 1h, 4h, 8h).",
            )
            st.session_state["level_c_single_time"] = float(t_single)
        with c_ctl2:
            pk_choices = ["Cmax", "AUC_0-t", "AUC_0-∞"]
            cur_pk = str(st.session_state.get("level_c_single_pk", "Cmax"))
            pk_idx = pk_choices.index(cur_pk) if cur_pk in pk_choices else 0
            sel_pk = st.selectbox(
                "Thông số PK (Mức C Đơn điểm):",
                options=pk_choices,
                index=pk_idx,
                format_func=format_canvas_column_label,
                key="ui_tab4_lc_single_pk",
                help=r"Thông số Dược động học *in vivo* dùng cho tương quan Mức C: Nồng độ đỉnh $C_{\max}$ hoặc Diện tích dưới đường cong $AUC$.",
            )
            st.session_state["level_c_single_pk"] = sel_pk
        with c_ctl3:
            cur_lc_m = st.session_state.get("level_c_corr_model", LEVEL_BC_MODEL_NAMES[0])
            lc_m_idx = LEVEL_BC_MODEL_NAMES.index(cur_lc_m) if cur_lc_m in LEVEL_BC_MODEL_NAMES else 0
            sel_lc_model = st.selectbox(
                "Dạng Phương trình Tương quan Mức C:",
                options=LEVEL_BC_MODEL_NAMES,
                index=lc_m_idx,
                key="ui_tab4_lc_corr_model",
                help="Dạng phương trình hồi quy cho tương quan Mức C: Tuyến tính, Lũy thừa, Lôgarit, Hàm mũ, Michaelis-Menten hoặc Đa thức bậc 2.",
            )
            st.session_state["level_c_corr_model"] = sel_lc_model
        with c_ctl4:
            time_candidates = [0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0]
            cur_multi = [t for t in st.session_state.get("level_c_multi_times", [2.0, 6.0, 12.0]) if t in time_candidates]
            sel_multi = st.multiselect(
                "Các mốc hòa tan Mức C Đa điểm (≥ 3 mốc đầu, giữa, cuối):",
                options=time_candidates,
                default=cur_multi if len(cur_multi) >= 3 else [2.0, 6.0, 12.0],
                key="ui_tab4_lc_multi_t",
                help="Các mốc thời gian hòa tan (h) dùng cho Mức C Đa điểm. FDA yêu cầu tối thiểu 3 mốc: giai đoạn đầu (~20-30%), giữa (~50%) và cuối (≥80%).",
            )
            if len(sel_multi) >= 1:
                st.session_state["level_c_multi_times"] = sorted(sel_multi)

        diss_models_all = st.session_state.get("locked_diss_models", {})
        oral_nca_by_form = st.session_state.get("oral_nca_stage", {}).get("by_formulation", {})
        sel_forms_c = [
            f for f in st.session_state.get("ivivc_selected_formulations", [])
            if f in diss_models_all and f in oral_nca_by_form
        ]
        if not sel_forms_c:
            locked_ivivc_cur = st.session_state.get("locked_ivivc_model") or {}
            sel_forms_c = [
                f for f in locked_ivivc_cur.get("calibration_forms", [])
                if f in diss_models_all and f in oral_nca_by_form
            ]
        diss_models_by_form = {f: diss_models_all[f] for f in sel_forms_c}
        lc = build_level_c_correlations(
            selected_formulations=sel_forms_c,
            diss_models_by_form=diss_models_by_form,
            oral_nca_by_form=oral_nca_by_form,
            single_time_h=float(t_single),
            single_pk_metric=sel_pk,
            multi_times_h=st.session_state["level_c_multi_times"],
            selected_level_c_model=sel_lc_model,
        )
        st.session_state["ivivc_stage"]["level_c"] = lc

        if not lc.get("available", len(lc["df_single"]) >= 2):
            st.warning(
                f"⚠️ **Không thể thiết lập Tương quan Mức C:** "
                f"{lc.get('unavailable_reason', 'Cần tối thiểu 2 công thức bào chế (khuyến nghị ≥ 3) để xây dựng tương quan Mức C.')}"
            )
            if not lc["df_single"].empty:
                sc_h1, sc_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with sc_h1:
                    st.markdown(f"**Bảng Giá trị Hòa tan & Thông số PK tại t = {t_single:g} h (1 công thức):**")
                with sc_h2:
                    render_table_glossary_popover(
                        lc["df_single"].columns,
                        title="ℹ️ Chú thích Bảng Mức C Đơn điểm",
                        button_label="ℹ️ Chú thích cột",
                        key="pop_tab4_lc_single",
                    )
                report_dataframe(
                    "Tương quan mức C", "Dữ liệu tương quan mức C đơn",
                    lc["df_single"],
                    column_config=get_column_config(lc["df_single"].columns),
                    width="stretch",
                    hide_index=True,
                )
        else:
            sc_left, sc_right = st.columns([0.44, 0.56], gap="medium")
            with sc_left:
                sc_h1, sc_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with sc_h1:
                    st.markdown(f"**1. Bảng Mức C Đơn điểm tại t = {t_single:g} h:**")
                with sc_h2:
                    render_table_glossary_popover(
                        lc["df_single"].columns,
                        title="ℹ️ Chú thích Bảng Mức C Đơn điểm",
                        button_label="ℹ️ Chú thích cột",
                        key="pop_tab4_lc_single",
                    )
                report_dataframe(
                    "Tương quan mức C", "Dữ liệu tương quan mức C đơn",
                    lc["df_single"],
                    column_config=get_column_config(lc["df_single"].columns),
                    width="stretch",
                    hide_index=True,
                )
                s_reg = lc["single_reg"]
                observations = lc["df_single"][[lc["single_col_x"], lc["single_col_y"]]].dropna()
                n, p = len(observations), s_reg["n_params"]
                st.caption(f"{n} công thức · {p} tham số · {n-p} bậc tự do dư")
                if n <= p:
                    st.info("Chưa đủ dữ liệu đánh giá sai số hồi quy.")
                st.markdown(f"**Phương trình Mức C Đơn điểm ({lc['selected_level_c_model'].split('(')[0].strip()}):**")
                st.latex(s_reg.get("formula_latex", "") + rf" \quad (R^2 = {s_reg['R2']:.4f})")

            with sc_right:
                fig_lc = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        f"Single Level C: {format_html_math_symbols(sel_pk)} vs %F<sub>diss</sub>({t_single:g}h)",
                        f"Multiple Level C ({lc['selected_level_c_model'].split('(')[0].strip()})",
                    ),
                    horizontal_spacing=0.14,
                )
                df_s = lc["df_single"]
                cx = lc["single_col_x"]
                cy = lc["single_col_y"]
                s_reg = lc["single_reg"]

                fig_lc.add_trace(
                    go.Scatter(
                        x=df_s[cx],
                        y=df_s[cy],
                        mode="markers+text",
                        text=df_s["Công thức"],
                        textposition="top center",
                        name=f"Single Level C ({t_single:g}h)",
                        marker=dict(size=9, color="#2563eb"),
                    ),
                    row=1,
                    col=1,
                )
                fig_lc.add_trace(
                    go.Scatter(
                        x=s_reg["x_grid"],
                        y=s_reg["y_grid"],
                        mode="lines",
                        name=f"{lc['selected_level_c_model'].split('(')[0].strip()} (R<sup>2</sup>={s_reg['R2']:.4f})",
                        line=dict(color="#1d4ed8", width=2.4),
                    ),
                    row=1,
                    col=1,
                )

                df_mp = lc["df_multi_points"]
                multi_curves = lc.get("multi_curves_by_time", {})
                for i, t_label in enumerate(df_mp["Thời điểm Hòa tan"].unique()):
                    sub_mp = df_mp[df_mp["Thời điểm Hòa tan"] == t_label]
                    color_i = palette[i % len(palette)]
                    fig_lc.add_trace(
                        go.Scatter(
                            x=sub_mp["% Hòa tan"],
                            y=sub_mp["Cmax (mg/L)"],
                            mode="markers",
                            name=f"Thực nghiệm ({t_label})",
                            marker=dict(size=8, color=color_i),
                        ),
                        row=1,
                        col=2,
                    )
                    if t_label in multi_curves:
                        mc_reg = multi_curves[t_label]
                        fig_lc.add_trace(
                            go.Scatter(
                                x=mc_reg["x_grid"],
                                y=mc_reg["y_grid"],
                                mode="lines",
                                name=f"Khớp {t_label} (R<sup>2</sup>={mc_reg['R2']:.3f})",
                                line=dict(color=color_i, width=2.2),
                            ),
                            row=1,
                            col=2,
                        )

                fig_lc.update_xaxes(title_text=format_html_math_symbols(cx), row=1, col=1)
                fig_lc.update_yaxes(title_text=format_html_math_symbols(cy), row=1, col=1)
                fig_lc.update_xaxes(title_text="% Hòa tan tại từng mốc (%)", row=1, col=2)
                fig_lc.update_yaxes(title_text="C<sub>max</sub> (mg/L)", row=1, col=2)
                style_plotly_figure(fig_lc, height=390, legend_y=-0.24, bottom_margin=82)
                report_plot("Tương quan mức C", "Đồ thị tương quan mức C", fig_lc, width="stretch")

            st.markdown(f"##### 🏆 Bảng So sánh các Dạng Phương trình Tương quan Mức C Đơn điểm ({format_katex_math_symbols(sel_pk)} tại $t = {t_single:g}$ h)")
            report_dataframe(
                "Tương quan mức C", "So sánh các mô hình tương quan mức C đơn",
                lc["single_models_df"],
                column_config=get_column_config(lc["single_models_df"].columns),
                width="stretch",
                hide_index=True,
            )

            st.markdown(f"**2. Ma trận Tương quan Mức C Đa điểm (Multiple Level C Matrix — Dạng phương trình: {lc['selected_level_c_model'].split('(')[0].strip()}):**")
            report_dataframe(
                "Tương quan mức C", "Ma trận dữ liệu tương quan mức C đa điểm",
                lc["df_multi_matrix"],
                column_config=get_column_config(lc["df_multi_matrix"].columns),
                width="stretch",
                hide_index=True,
            )

    # --- SUB-TAB 4: LEVEL D ---
    with sub_d:
        ld = ivivc_stage["level_d"]
        df_d = ld["df_level_d"]

        st.markdown("#### 📊 Tương quan Mức D (Level D Correlation - Tương quan Thứ bậc / Bán định lượng)")
        ld_top1, ld_top2 = st.columns([0.76, 0.24], vertical_alignment="center")
        with ld_top1:
            st.caption(
                "So sánh thứ tự xếp hạng (Rank-Order) giữa tốc độ hòa tan *in vitro* và tốc độ hấp thu *in vivo*. "
                "Lưu ý: Đây là tương quan bán định lượng hỗ trợ sàng lọc bào chế giai đoạn đầu, không dùng cho mục đích pháp quy thay thế BE."
            )
        with ld_top2:
            render_tab4_level_bcd_contextual_popover("D")

        ld_eval_t = st.number_input(
            "Mốc thời gian đánh giá hòa tan In Vitro cho Mức D (h):",
            min_value=0.1,
            value=float(st.session_state.get("level_d_eval_time_h", 4.0)),
            step=0.5,
            key="ui_tab4_ld_eval_time",
            help="Thời điểm t (giờ) trích xuất % hòa tan In Vitro để xếp hạng tương quan thứ bậc với Cmax In Vivo (mặc định 4.0 h).",
        )
        if abs(float(ld_eval_t) - float(st.session_state.get("level_d_eval_time_h", 4.0))) > 1e-6:
            st.session_state["level_d_eval_time_h"] = float(ld_eval_t)
            compute_all_ivivc_levels()
            ivivc_stage = st.session_state["ivivc_stage"]
            ld = ivivc_stage["level_d"]
            df_d = ld["df_level_d"]

        diss_col_d = ld.get("diss_col_name", "% Hòa tan tại 4h (%)")
        t_eval_lbl = f"{float(ld.get('eval_time_h', 4.0)):g}h"

        if not ld.get("available", len(df_d) >= 2):
            st.warning(
                f"⚠️ **Không thể thiết lập Tương quan Thứ bậc Mức D:** "
                f"{ld.get('unavailable_reason', 'Cần tối thiểu 2 công thức bào chế để xếp hạng và tính tương quan thứ bậc Spearman/Kendall.')}"
            )
            if not df_d.empty:
                d1_h1, d1_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with d1_h1:
                    st.markdown("**Bảng Thông số Tốc độ Hòa tan & Hấp thu của Công thức Hiện có:**")
                with d1_h2:
                    render_table_glossary_popover(
                        df_d.columns,
                        title="ℹ️ Chú thích Bảng Thứ bậc Mức D",
                        button_label="ℹ️ Chú thích cột",
                        key="pop_tab4_df_d",
                    )
                report_dataframe(
                    "Tương quan mức D", "Xếp hạng các công thức",
                    df_d,
                    column_config=get_column_config(df_d.columns),
                    width="stretch",
                    hide_index=True,
                )
        else:
            d1, d2 = st.columns([0.52, 0.48], gap="medium")
            with d1:
                d1_h1, d1_h2 = st.columns([0.65, 0.35], vertical_alignment="center")
                with d1_h1:
                    st.markdown("**Bảng Dữ liệu Xếp hạng Thứ bậc Mức D:**")
                with d1_h2:
                    render_table_glossary_popover(
                        df_d.columns,
                        title="ℹ️ Chú thích Bảng Thứ bậc Mức D",
                        button_label="ℹ️ Chú thích cột",
                        key="pop_tab4_df_d",
                    )
                report_dataframe(
                    "Tương quan mức D", "Xếp hạng các công thức",
                    df_d,
                    column_config=get_column_config(df_d.columns),
                    width="stretch",
                    hide_index=True,
                )
                m_s1, m_s2 = st.columns(2)
                m_s1.metric(r"Tương quan hạng Spearman ($\rho_s$)", f"{ld['spearman_rho']:.4f}", f"p-value = {ld['spearman_p']:.4f}")
                m_s2.metric(r"Tương quan hạng Kendall ($\tau_k$)", f"{ld['kendall_tau']:.4f}", f"p-value = {ld['kendall_p']:.4f}")

            with d2:
                fig_d = make_subplots(specs=[[{"secondary_y": True}]], subplot_titles=(f"So sánh Thứ bậc % Hòa tan ({t_eval_lbl}) & C<sub>max</sub> In Vivo",))
                fig_d.add_trace(
                    go.Bar(
                        x=df_d["Công thức"],
                        y=df_d[diss_col_d],
                        name=f"% Hòa tan tại {t_eval_lbl} (In Vitro)",
                        marker_color="#3b82f6",
                        offsetgroup=1,
                    ),
                    secondary_y=False,
                )
                fig_d.add_trace(
                    go.Bar(
                        x=df_d["Công thức"],
                        y=df_d["Cmax In Vivo (mg/L)"],
                        name="C<sub>max</sub> In Vivo (mg/L)",
                        marker_color="#10b981",
                        offsetgroup=2,
                    ),
                    secondary_y=True,
                )
                fig_d.update_layout(barmode="group")
                fig_d.update_yaxes(title_text=f"{diss_col_d}", secondary_y=False)
                fig_d.update_yaxes(title_text="C<sub>max</sub> In Vivo (mg/L)", secondary_y=True)
                style_plotly_figure(fig_d, height=360, legend_y=-0.22, bottom_margin=72)
                report_plot("Tương quan mức D", "Đồ thị xếp hạng các công thức", fig_d, width="stretch")
