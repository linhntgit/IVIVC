"""
Phân hệ 5 (Tab 5): Thẩm định Nội và Ngoại Mô hình IVIVC (Internal & External Validation)
thông qua Tích chập Số học (Numerical Convolution) và Đánh giá Sai số Dự đoán (%PE) theo FDA (1997).
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.math_display import format_katex_math_symbols
from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from components.tab5_help_content import (
    render_tab5_contextual_quick_bar,
    render_tab5_external_contextual_popover,
    render_tab5_internal_contextual_popover,
    render_tab5_whitebox_contextual_guide,
)
from components.table_glossary import get_column_config, render_table_glossary_popover
from core.convolution import run_internal_validation, run_external_validation
from core.ivivc import describe_effective_level_a_mapping
from core.state_manager import bump_editor_version
from data.sample_datasets import get_demo_external_validation_data
from tabs.tab4_ivivc_levels import ensure_tab4_calculated


@calculation('validation', memo=False)
def ensure_tab5_validated() -> None:
    """Đảm bảo kết quả Thẩm định Nội và Thẩm định Ngoại luôn sẵn sàng."""
    ensure_tab4_calculated()
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_ivivc is None or locked_uir is None:
        return
    sel_forms = locked_ivivc["selected_formulations"]
    diss_models_by_form = {name: model for name, model in st.session_state.get("locked_diss_models", {}).items()
                           if name in locked_ivivc.get("calibration_forms", sel_forms)}

    # Saved or cached project stages may contain results computed using the
    # old t=0 derivative rule. Recalculate them on first load after the fix.
    def _needs_new_absorption_calculation(stage):
        return not isinstance(stage, dict) or "complete" not in stage or stage.get("absorption_scheme") != "zero_origin_finite_volume_v1"

    if _needs_new_absorption_calculation(st.session_state.get("validation_internal_stage")):
        st.session_state["validation_internal_stage"] = run_internal_validation(
            selected_formulations=sel_forms,
            df_oral_dict=st.session_state["df_oral_dict"],
            oral_doses_dict=st.session_state["oral_doses_dict"],
            diss_models_by_form=diss_models_by_form,
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
            lloq=st.session_state.get("oral_lloq", 0.0),
        )

    # An empty imported project must keep its own intended validation set.
    diss = st.session_state.setdefault("df_ext_diss_dict", {})
    plasma = st.session_state.setdefault("df_ext_plasma_dict", {})
    st.session_state.setdefault("ext_val_doses_dict", {})
    names = list(dict.fromkeys([*diss, *plasma, *st.session_state.get("ext_selected_formulations", [])]))
    for name in names:
        diss.setdefault(name, pd.DataFrame(columns=["Thời gian (h)", "% Hòa tan"]))
        plasma.setdefault(name, pd.DataFrame(columns=["Thời gian (h)", "Nồng độ (mg/L)"]))

    ext_stage = st.session_state.get("validation_external_stage")
    if _needs_new_absorption_calculation(ext_stage):
        st.session_state["validation_external_stage"] = run_external_validation(
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
            lloq=st.session_state.get("oral_lloq", 0.0),
            df_ext_diss_dict=st.session_state["df_ext_diss_dict"],
            df_ext_plasma_dict=st.session_state["df_ext_plasma_dict"],
            ext_val_doses_dict=st.session_state["ext_val_doses_dict"],
            selected_formulations=st.session_state.get("ext_selected_formulations"),
        )


def render_tab5() -> None:
    ensure_tab5_validated()

    st.markdown("## 🛡️ Phân hệ 5: Thẩm định Nội & Ngoại Mô hình IVIVC qua Tích chập (Convolution)")
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_ivivc is None or locked_uir is None:
        st.warning("⚠️ Chưa có mô hình IVIVC Mức A đã khóa từ Phân hệ 4. Hãy thiết lập và khóa mô hình IVIVC ở Phân hệ 4 trước.")
        return
    levy_txt = locked_ivivc.get("levy_reg", {}).get(
        "formula_text", f"t_vivo = {locked_ivivc['levy_a']:.3f} + {locked_ivivc['levy_b']:.3f}·t_vitro"
    )
    la_txt = locked_ivivc.get("level_a_reg", {}).get(
        "formula_text", f"%F_abs = {locked_ivivc['level_a_slope']:.4f}·%F_diss + {locked_ivivc['level_a_intercept']:.3f}%"
    )
    la_name = locked_ivivc.get("selected_level_a_model", "Tuyến tính (Linear)").split("(")[0].strip()
    resp_mode = locked_ivivc.get("ivivc_response_mode", "normalized_f_abs")
    if resp_mode == "dose_fraction_tcutoff":
        tc_part = (
            f", $T_{{\\text{{cutoff}}}} = {float(locked_ivivc.get('tcutoff_h', 12.0)):.2f}\\text{{ h}}$"
            if locked_ivivc.get("use_tcutoff", False)
            else ""
        )
        bio_summary = f"Chế độ `%F(t) (% Liều)`{tc_part}"
        la_txt_disp = la_txt.replace("%F_abs", "%F")
    else:
        bio_summary = f"$F_{{tb}} = {locked_ivivc['mean_F_bioavail']:.3f}$"
        la_txt_disp = la_txt

    eff_map5 = describe_effective_level_a_mapping(
        level_a_model_info=locked_ivivc.get("level_a_reg"),
        slope=float(locked_ivivc.get("level_a_slope", 1.0)),
        intercept=float(locked_ivivc.get("level_a_intercept", 0.0)),
        is_dose_mode=(resp_mode == "dose_fraction_tcutoff"),
    )
    st.info(
        f"**Mô hình IVIVC Level A đang thẩm định ({la_name}):** "
        f"{format_katex_math_symbols(levy_txt)} | {format_katex_math_symbols(la_txt_disp)} | "
        f"{bio_summary} | Hàm đáp ứng xung: **{locked_uir['model_name']}**."
    )
    if eff_map5["boundary_correction_applied"]:
        st.caption("Ánh xạ hiệu dụng thực thi khi tích chập (sau điều kiện biên $F_{\\text{abs}}(0)=0$):")
        st.latex(eff_map5["effective_equation_latex"])
    st.caption(
        "Điều kiện biên vật lý: phần hấp thu phụ thuộc hòa tan bắt đầu từ 0; "
        "hệ số chặn của hồi quy Level A được loại khỏi lượng hấp thu ban đầu. "
        r"Tốc độ $R_{\text{in}}$ là mức trung bình theo từng khoảng thời gian ($\Delta A/\Delta t$), "
        r"bảo toàn tổng lượng thuốc hấp thu. Kết quả $C_{\max}/AUC$ được tính lại theo điều kiện biên này."
    )
    render_tab5_contextual_quick_bar()

    # --- PHẦN 5.1: THẨM ĐỊNH NỘI (INTERNAL PREDICTABILITY) ---
    h51_l, h51_r = st.columns([0.75, 0.25], vertical_alignment="center")
    with h51_l:
        st.markdown("### 🔬 Phần 5.1: Thẩm định Nội (Internal Predictability - FDA 1997)")
    with h51_r:
        render_tab5_internal_contextual_popover()
    st.caption(
        "Tiêu chuẩn FDA (1997): **ĐẠT (PASS)** khi sai số dự đoán phần trăm tuyệt đối trung bình chung **$\\text{Overall Mean }\\%PE \\le 10\\%$** "
        "(đồng thời $\\text{Mean }\\%PE \\le 10\\%$ cho cả $C_{\\max}$ và $AUC_{0-t}$) VÀ **không có công thức đơn lẻ nào có $\\%PE > 15\\%$**."
    )

    _render_internal_results()

    st.divider()

    # --- PHẦN 5.2: THẨM ĐỊNH NGOẠI (EXTERNAL PREDICTABILITY - ĐA CÔNG THỨC / ĐA LÔ ĐỘC LẬP) ---
    h52_l, h52_r = st.columns([0.75, 0.25], vertical_alignment="center")
    with h52_l:
        st.markdown("### 🧪 Phần 5.2: Thẩm định Ngoại (External Predictability - Các Công thức / Lô Kiểm định Độc lập)")
    with h52_r:
        render_tab5_external_contextual_popover()
    st.caption(
        "Hỗ trợ nhập và thẩm định đồng thời **một hoặc nhiều công thức / lô thuốc độc lập** không tham gia xây dựng IVIVC. "
        r"Đánh giá riêng $PE$ của $C_{\max}$ và $AUC$ cho từng công thức ngoại. "
        r"**$\%PE \le 10\%$ (ĐẠT)** | **$10\% < \%PE \le 20\%$ (CHƯA KẾT LUẬN ĐƯỢC)** | **$\%PE > 20\%$ (KHÔNG ĐẠT)**."
    )

    all_ext_forms = list(st.session_state["df_ext_diss_dict"].keys())

    with st.expander("⚙️ Quản lý Danh sách Công thức / Lô Kiểm định Ngoại (Thêm / Đổi tên / Xóa Công thức)", expanded=False):
        em1, em2, em3 = st.columns([1.4, 1.4, 1.0], vertical_alignment="bottom")
        with em1:
            default_new_ext = f"Lô Ngoại {len(all_ext_forms) + 1} (Thử nghiệm)"
            new_ext_name = st.text_input("Tên công thức / lô kiểm định ngoại mới:", value=default_new_ext, key="ui_tab5_new_ext_name", help="Nhập tên dạng thuốc hoặc số lô thuốc độc lập dùng để thẩm định ngoại.")
            if st.button("➕ Thêm công thức kiểm định ngoại", key="btn_add_ext_form_tab5", help="Thêm công thức kiểm định ngoại mới vào dự án."):
                clean_name = new_ext_name.strip()
                if clean_name and clean_name not in st.session_state["df_ext_diss_dict"]:
                    st.session_state["df_ext_diss_dict"][clean_name] = pd.DataFrame(columns=["Thời gian (h)", "% Hòa tan"])
                    st.session_state["df_ext_plasma_dict"][clean_name] = pd.DataFrame(columns=["Thời gian (h)", "Nồng độ (mg/L)"])
                    st.session_state["ext_val_doses_dict"][clean_name] = 100.0
                    cur_sel = list(st.session_state.get("ext_selected_formulations", all_ext_forms))
                    if clean_name not in cur_sel:
                        cur_sel.append(clean_name)
                    st.session_state["ext_selected_formulations"] = cur_sel
                    st.session_state["validation_external_stage"] = None
                    ensure_tab5_validated()
                    st.rerun()
        with em2:
            del_ext_name = st.selectbox("Chọn công thức kiểm định ngoại cần xóa:", options=all_ext_forms, key="ui_tab5_del_ext_name", help="Chọn công thức kiểm định ngoại cần xóa.")
            if st.button("🗑️ Xóa công thức đã chọn", key="btn_del_ext_form_tab5", disabled=(len(all_ext_forms) <= 1), help="Xóa công thức kiểm định ngoại đã chọn."):
                if len(all_ext_forms) > 1 and del_ext_name in st.session_state["df_ext_diss_dict"]:
                    st.session_state["df_ext_diss_dict"].pop(del_ext_name, None)
                    st.session_state["df_ext_plasma_dict"].pop(del_ext_name, None)
                    st.session_state["ext_val_doses_dict"].pop(del_ext_name, None)
                    cur_sel = [f for f in st.session_state.get("ext_selected_formulations", []) if f != del_ext_name]
                    if not cur_sel:
                        cur_sel = list(st.session_state["df_ext_diss_dict"].keys())
                    st.session_state["ext_selected_formulations"] = cur_sel
                    st.session_state["validation_external_stage"] = None
                    ensure_tab5_validated()
                    st.rerun()
        with em3:
            if st.button("🔄 Nạp Demo (2 Lô Ngoại Chuẩn)", key="btn_demo_tab5_ext", width="stretch", help="Khôi phục lại dữ liệu mẫu 2 lô kiểm định ngoại chuẩn."):
                ext_demo = get_demo_external_validation_data()
                st.session_state["df_ext_diss_dict"] = ext_demo["df_ext_diss_dict"]
                st.session_state["df_ext_plasma_dict"] = ext_demo["df_ext_plasma_dict"]
                st.session_state["ext_val_doses_dict"] = ext_demo["ext_val_doses_dict"]
                st.session_state["ext_selected_formulations"] = list(ext_demo["df_ext_diss_dict"].keys())
                for k in list(st.session_state.keys()):
                    if k.startswith("_ver_editor_tab5_ext_"):
                        st.session_state[k] += 1
                st.session_state["validation_external_stage"] = None
                ensure_tab5_validated()
                st.rerun()

    all_ext_forms = list(st.session_state["df_ext_diss_dict"].keys())
    cur_sel_ext = [f for f in st.session_state.get("ext_selected_formulations", all_ext_forms) if f in all_ext_forms]

    ex_cfg1, ex_cfg2 = st.columns([2.6, 1.0], vertical_alignment="bottom")
    with ex_cfg1:
        chosen_ext_forms = st.multiselect(
            r"Các công thức / lô kiểm định ngoại đưa vào đánh giá ($\%PE$):",
            options=all_ext_forms,
            default=cur_sel_ext,
            key="ui_tab5_multiselect_ext",
            help="Chọn các công thức hoặc lô độc lập (không tham gia xây dựng mô hình) để thẩm định năng lực ngoại suy (External Predictability) theo FDA 1997.",
        )
        if chosen_ext_forms != st.session_state.get("ext_selected_formulations"):
            st.session_state["ext_selected_formulations"] = chosen_ext_forms
            st.session_state["validation_external_stage"] = None
            ensure_tab5_validated()
    with ex_cfg2:
        if st.button("🚀 Chạy Thẩm định Ngoại", key="btn_run_tab5_ext", type="primary", width="stretch", help=r"Kích hoạt thuật toán tích chập số học dự đoán đường cong nồng độ huyết tương và tính $\%PE$ cho các công thức ngoại kiểm."):
            st.session_state["validation_external_stage"] = None
            ensure_tab5_validated()
            st.toast("Đã chạy xong tích chập thẩm định ngoại cho các công thức!", icon="✅")

    ext_left, ext_right = st.columns([0.48, 0.52], gap="medium")

    with ext_left:
        st.markdown(r"#### 📋 Bảng dữ liệu Hòa tan & $C_{\text{plasma}}$ theo từng Công thức Ngoại")
        ext_tabs = st.tabs(all_ext_forms) if all_ext_forms else []
        for idx_e, ext_name in enumerate(all_ext_forms):
            with ext_tabs[idx_e]:
                cur_d = float(st.session_state["ext_val_doses_dict"].get(ext_name, 100.0))
                new_d = st.number_input(
                    f"Liều uống (mg) — {ext_name}:",
                    min_value=0.1,
                    value=cur_d,
                    step=10.0,
                    key=f"ui_tab5_ext_dose_{ext_name}",
                    help=r"Liều dùng đường uống của công thức ngoại kiểm (mg). Dùng để tính toán lượng hấp thu tích lũy và tốc độ phóng thích $R_{\text{in}}$.",
                )
                st.session_state["ext_val_doses_dict"][ext_name] = float(new_d)

                in_tab_diss, in_tab_plasma = st.tabs(
                    [
                        "🧪 1. Bảng Hòa tan In Vitro (%)",
                        r"🩸 2. Bảng $C_{\text{plasma}}$ Thực nghiệm (mg/L)",
                    ]
                )
                def _on_ext_commit():
                    st.session_state["validation_external_stage"] = None

                with in_tab_diss:
                    render_persistent_editor(
                        state_df_key="df_ext_diss_dict",
                        dict_subkey=ext_name,
                        editor_key=f"editor_tab5_ext_diss_{ext_name}",
                        column_config={
                            "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                            "% Hòa tan": st.column_config.NumberColumn("% Hòa tan (%)", format="%.2f", min_value=0.0, max_value=110.0),
                        },
                        height=280,
                        enable_upload=True,
                        upload_key=f"upload_tab5_ext_diss_{ext_name}",
                        apply_upload_key=f"apply_tab5_ext_diss_{ext_name}",
                        upload_help=f"Tệp tải lên cho {ext_name} gồm 2 cột: Thời gian (h) và % Hòa tan (%)",
                        min_rows=3,
                        on_commit=_on_ext_commit,
                    )
                with in_tab_plasma:
                    render_persistent_editor(
                        state_df_key="df_ext_plasma_dict",
                        dict_subkey=ext_name,
                        editor_key=f"editor_tab5_ext_plasma_{ext_name}",
                        column_config={
                            "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                            "Nồng độ (mg/L)": st.column_config.NumberColumn("Nồng độ (mg/L)", format="%.4f", min_value=0.0),
                        },
                        height=280,
                        enable_upload=True,
                        upload_key=f"upload_tab5_ext_plasma_{ext_name}",
                        apply_upload_key=f"apply_tab5_ext_plasma_{ext_name}",
                        upload_help=f"Tệp tải lên cho {ext_name} gồm 2 cột: Thời gian (h) và Nồng độ (mg/L)",
                        min_rows=3,
                        on_commit=_on_ext_commit,
                    )

    ensure_tab5_validated()
    ext_res = st.session_state.get("validation_external_stage")
    if ext_res and ext_res.get("excluded") and not ext_res.get("by_formulation"):
        report_dataframe("Thẩm định ngoại", "Sai số dự đoán khi thẩm định ngoại", ext_res["summary_df"], hide_index=True)
    ext_by_form = ext_res["by_formulation"] if ext_res else {}
    ext_form_list = list(ext_by_form.keys())

    with ext_right:
        st.markdown("#### 📈 Đồ thị Dự đoán Ngoại qua Tích chập (So sánh Đa Công thức)")
        if not ext_form_list:
            st.info("ℹ️ Vui lòng nhập số liệu đo hòa tan và nồng độ huyết tương thực nghiệm (tối thiểu 2 điểm quan sát hữu hạn) ở bảng bên trái để vẽ đồ thị đối chiếu và mô phỏng tốc độ hấp thu.")
        else:
            ext_plot_tab1, ext_plot_tab2 = st.tabs(
                [
                    r"📈 1. Đối chiếu $C_{\text{obs}}$ & $C_{\text{pred}}$ (Các Công thức Ngoại)",
                    r"🧪 2. Hòa tan In Vitro & Tốc độ Hấp thu $R_{\text{in,pred}}(t)$",
                ]
            )
            ext_palette = ["#dc2626", "#2563eb", "#059669", "#9333ea", "#d97706"]

            with ext_plot_tab1:
                fig_ext1 = go.Figure()
                for i_e, f_ext in enumerate(ext_form_list):
                    er = ext_by_form[f_ext]
                    col_hex = ext_palette[i_e % len(ext_palette)]
                    fig_ext1.add_trace(
                        go.Scatter(
                            x=er["t_obs"],
                            y=er["c_obs"],
                            mode="markers",
                            name=f"{f_ext} (C<sub>obs</sub>)",
                            marker=dict(size=8, color=col_hex, symbol="circle"),
                        )
                    )
                    fig_ext1.add_trace(
                        go.Scatter(
                            x=er["t_grid"],
                            y=er["c_pred_grid"],
                            mode="lines",
                            name=f"{f_ext} (C<sub>pred</sub>)",
                            line=dict(color=col_hex, width=2.5),
                        )
                    )
                fig_ext1.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)")
                fig_ext1.update_yaxes(title_text="Nồng độ C<sub>plasma</sub> (mg/L)")
                style_plotly_figure(fig_ext1, height=380, legend_y=-0.22, bottom_margin=78)
                report_plot("Thẩm định ngoại", "Đối chiếu nồng độ quan sát và dự đoán khi thẩm định ngoại", fig_ext1, width="stretch")

            with ext_plot_tab2:
                fig_ext2 = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        "1. Hòa tan In Vitro (%F<sub>diss</sub>)",
                        "2. Động học Tốc độ Hấp thu Dự đoán R<sub>in,pred</sub> (mg/h)",
                    ),
                    horizontal_spacing=0.16,
                )
                max_rin_52 = 10.0
                ext_rgba_palette = [
                    "rgba(220, 38, 38, 0.12)",
                    "rgba(37, 99, 235, 0.12)",
                    "rgba(5, 150, 105, 0.12)",
                    "rgba(147, 51, 234, 0.12)",
                    "rgba(217, 119, 6, 0.12)",
                ]
                for i_e, f_ext in enumerate(ext_form_list):
                    er = ext_by_form[f_ext]
                    col_hex = ext_palette[i_e % len(ext_palette)]
                    col_rgba = ext_rgba_palette[i_e % len(ext_rgba_palette)]
                    cur_max = float(np.max(er["R_in_grid"])) if len(er["R_in_grid"]) > 0 else 0.0
                    if cur_max > max_rin_52:
                        max_rin_52 = cur_max

                    fig_ext2.add_trace(
                        go.Scatter(
                            x=er["t_vit"],
                            y=er["f_vit"],
                            mode="lines+markers",
                            name=f"{f_ext} (%F<sub>diss</sub>)",
                            legendgroup=f_ext,
                            line=dict(color=col_hex, width=2.2),
                            marker=dict(size=6, color=col_hex),
                            hovertemplate="<b>" + f_ext + " (Hòa tan)</b><br>t<sub>vitro</sub>: %{x:.2f} h<br>%Diss: %{y:.1f}%<extra></extra>",
                        ),
                        row=1,
                        col=1,
                    )
                    fig_ext2.add_trace(
                        go.Scatter(
                            x=er["t_grid"],
                            y=er["R_in_grid"],
                            mode="lines",
                            name=f"{f_ext} (R<sub>in</sub>)",
                            legendgroup=f_ext,
                            line=dict(color=col_hex, width=2.3),
                            fill="tozeroy",
                            fillcolor=col_rgba,
                            hovertemplate="<b>" + f_ext + " (R<sub>in,pred</sub>)</b><br>t<sub>vivo</sub>: %{x:.2f} h<br>R<sub>in</sub>: %{y:.2f} mg/h<extra></extra>",
                        ),
                        row=1,
                        col=2,
                    )
                fig_ext2.update_xaxes(title_text="Thời gian t<sub>vitro</sub> (h)", row=1, col=1)
                fig_ext2.update_yaxes(title_text="% Hòa tan (%)", range=[0, 105], row=1, col=1)
                fig_ext2.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)", row=1, col=2)
                fig_ext2.update_yaxes(
                    title_text="R<sub>in,pred</sub> (mg/h)",
                    row=1,
                    col=2,
                    range=[0, max_rin_52 * 1.18],
                )
                style_plotly_figure(fig_ext2, height=390, legend_y=-0.24, bottom_margin=88)
                report_plot("Thẩm định ngoại", "Hồ sơ hòa tan và tốc độ hấp thu dự đoán khi thẩm định ngoại", fig_ext2, width="stretch")

    if ext_res is not None and ext_form_list:
        ext_overall_mean_val = float(ext_res.get("overall_mean_PE", (ext_res["mean_PE_Cmax"] + ext_res["mean_PE_AUC"]) / 2.0))
        ext_bias_val = float(ext_res.get("overall_mean_signed_PE", 0.0))

        ec1, ec2, ec3, ec4, ec5 = st.columns(5)
        ec1.metric(
            r"$\%MAPE$ / Mean $\%PE$ ($C_{\max}$) Ngoại [$\le 10\%$]",
            f"{ext_res['mean_PE_Cmax']:.2f}%",
            f"Max cá biệt: {ext_res['max_PE_Cmax']:.2f}%",
        )
        ec2.metric(
            r"$\%MAPE$ / Mean $\%PE$ ($AUC_{0-t}$) Ngoại [$\le 10\%$]",
            f"{ext_res['mean_PE_AUC']:.2f}%",
            f"Max cá biệt: {ext_res['max_PE_AUC']:.2f}%",
        )
        ec3.metric(
            r"🎯 Sai số TB Chung Ngoại [$\le 10\%$]",
            f"{ext_overall_mean_val:.2f}%",
            f"Bias (MPE): {ext_bias_val:+.2f}%",
        )
        ec4.metric(
            r"Max $\%PE$ Cá biệt Ngoại",
            f"{ext_res['overall_max_PE']:.2f}%",
            f"{len(ext_form_list)} công thức ngoại",
        )
        ec5.metric(
            "Kết luận Thẩm định Ngoại (FDA)",
            "ĐẠT (PASS)"
            if ext_res["status_code"] == "PASS"
            else "CHƯA ĐỦ DỮ LIỆU" if ext_res["status_code"] == "INCOMPLETE" else ("CHƯA KẾT LUẬN (10–20%)" if ext_res["status_code"] == "INCONCLUSIVE" else "KHÔNG ĐẠT (FAIL)"),
        )

        if ext_res["status_code"] == "PASS":
            st.success(f"✅ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {format_katex_math_symbols(ext_res['conclusion_vi'])}")
        elif ext_res["status_code"] in ("INCONCLUSIVE", "INCOMPLETE"):
            st.warning(f"⚠️ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {format_katex_math_symbols(ext_res['conclusion_vi'])}")
        else:
            st.error(f"❌ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {format_katex_math_symbols(ext_res['conclusion_vi'])}")

        render_table_glossary_popover(ext_res["summary_df"].columns, key_prefix="tab5_ext_summary")
        report_dataframe(
            "Thẩm định ngoại", "Sai số dự đoán khi thẩm định ngoại",
            ext_res["summary_df"],
            column_config=get_column_config(ext_res["summary_df"].columns),
            width="stretch",
            hide_index=True,
        )

        with st.expander("🔍 Xem bảng tính chi tiết từng bước: Chuỗi Tích chập Dự đoán Công thức Kiểm định Ngoại (Hộp trắng Toán học)"):
            render_tab5_whitebox_contextual_guide("external")
            sel_wb_ext = st.selectbox(
                "Chọn công thức kiểm định ngoại để xem các bước tính tích chập tại từng thời điểm lấy mẫu:",
                options=ext_form_list,
                key="ui_tab5_wb_ext",
                help="Lựa chọn công thức ngoại kiểm để hiển thị toàn bộ bảng số liệu trung gian của quá trình tích chập số học.",
            )
            if sel_wb_ext and sel_wb_ext in ext_by_form:
                render_table_glossary_popover(ext_by_form[sel_wb_ext]["step_df"].columns, key_prefix="tab5_ext_step")
                report_dataframe(
                    "Thẩm định ngoại", f"Tính tích chập theo từng mốc ({sel_wb_ext})",
                    ext_by_form[sel_wb_ext]["step_df"],
                    column_config=get_column_config(ext_by_form[sel_wb_ext]["step_df"].columns),
                    width="stretch",
                    hide_index=True,
                )
    else:
        ext_msg = ext_res.get("conclusion_vi") if ext_res else "Chưa có dữ liệu công thức kiểm định ngoại."
        st.info("ℹ️ " + format_katex_math_symbols(ext_msg or "Chưa có dữ liệu công thức kiểm định ngoại."))


def _render_internal_results() -> None:
    int_res = st.session_state.get("validation_internal_stage")
    if int_res is None or not int_res.get("by_formulation"):
        if int_res and int_res.get("excluded"):
            report_dataframe("Thẩm định nội", "Sai số dự đoán khi thẩm định nội", int_res["summary_df"], hide_index=True)
        st.info("ℹ️ Chưa có đủ dữ liệu công thức đường uống để thẩm định nội. Vui lòng kiểm tra lại dữ liệu và mô hình ở Phân hệ 2 & 4.")
        return
    by_form = int_res["by_formulation"]
    form_list = list(by_form.keys())
    locked_ivivc = st.session_state.get("locked_ivivc_model") or {}
    is_single_form = bool(locked_ivivc.get("is_single_formulation", len(form_list) < 2))
    if is_single_form:
        st.warning(
            "⚠️ **Lưu ý Thẩm định Nội với IVIVC 1 Công thức (Chế độ Thăm dò):** "
            "Giá trị `%PE` ở đây chỉ phản ánh mức độ tái tạo lại chính đường cong đã dùng để khớp mô hình (back-fit), "
            "dễ bị quá khớp (đặc biệt khi bật đồng bộ thời gian Levy) và **không chứng minh được tính độc lập công thức theo FDA (1997)**. "
            "Cần kiểm chứng bằng **Thẩm định Ngoại (Phần 5.2)** trên lô/công thức độc lập."
        )
    if any(fr.get("initial_dissolution_pct", 0.0) > 1.0 for fr in by_form.values()):
        st.warning(
            "Giá trị hòa tan quy đổi tại t=0 lớn hơn 1% (có thể do hàm Levy ngoại suy về thời gian âm). "
            "Mô hình đã đặt lại gốc hấp thu về 0 để tránh xung số học; cần kiểm tra độ phù hợp Levy gần t=0."
        )

    overall_mean_val = float(int_res.get("overall_mean_PE", (int_res["mean_PE_Cmax"] + int_res["mean_PE_AUC"]) / 2.0))
    overall_bias_val = float(int_res.get("overall_mean_signed_PE", 0.0))
    max_indiv_val = max(int_res["max_PE_Cmax"], int_res["max_PE_AUC"])

    ic1, ic2, ic3, ic4, ic5 = st.columns(5)
    ic1.metric(
        r"$\%MAPE$ / Mean $\%PE$ ($C_{\max}$) [$\le 10\%$]",
        f"{int_res['mean_PE_Cmax']:.2f}%",
        f"Max cá biệt: {int_res['max_PE_Cmax']:.2f}% (≤ 15%)",
    )
    ic2.metric(
        r"$\%MAPE$ / Mean $\%PE$ ($AUC_{0-t}$) [$\le 10\%$]",
        f"{int_res['mean_PE_AUC']:.2f}%",
        f"Max cá biệt: {int_res['max_PE_AUC']:.2f}% (≤ 15%)",
    )
    ic3.metric(
        r"🎯 Sai số TB Chung [$\le 10\%$]",
        f"{overall_mean_val:.2f}%",
        f"Bias (MPE): {overall_bias_val:+.2f}%",
    )
    ic4.metric(
        r"Max $\%PE$ Cá biệt [$\le 15\%$]",
        f"{max_indiv_val:.2f}%",
        "Đạt ngưỡng ≤ 15%" if max_indiv_val <= 15.0 else "Vượt ngưỡng > 15%",
    )
    ic5_status = (
        "CHƯA ĐỦ DỮ LIỆU"
        if not int_res.get("complete", True)
        else ("ĐẠT SỐ HỌC (1 CT – THĂM DÒ)" if (int_res["overall_pass"] and is_single_form) else ("ĐẠT (PASS)" if int_res["overall_pass"] else "KHÔNG ĐẠT (FAIL)"))
    )
    ic5.metric("Kết luận Thẩm định Nội (FDA)", ic5_status)

    if not int_res.get("complete", True):
        st.warning("Chưa đủ dữ liệu để kết luận cho toàn bộ công thức đã chọn.")
    elif int_res["overall_pass"] and is_single_form:
        st.warning(
            f"⚠️ **KẾT QUẢ THẨM ĐỊNH NỘI SỐ HỌC (1 CÔNG THỨC – THĂM DÒ):** "
            f"Overall Mean $\\%PE$ = **{overall_mean_val:.2f}% ≤ 10%** "
            f"(Mean $\\%PE$ $C_{{\\max}}$ = {int_res['mean_PE_Cmax']:.2f}%, Mean $\\%PE$ $AUC$ = {int_res['mean_PE_AUC']:.2f}%, "
            f"Bias = {overall_bias_val:+.2f}%, Max cá biệt = {max_indiv_val:.2f}%). "
            f"Mặc dù đạt ngưỡng số học trên công thức hiệu chuẩn duy nhất, kết quả này **chưa đủ điều kiện pháp quy FDA (1997)**; "
            f"cần thêm công thức khác tốc độ nhả hoặc thẩm định ngoại độc lập."
        )
    elif int_res["overall_pass"]:
        st.success(
            f"✅ **KẾT LUẬN THẨM ĐỊNH NỘI (FDA 1997): ĐẠT (PASS)** — "
            f"Sai số dự đoán tuyệt đối trung bình chung (Overall Mean $\\%PE$) = **{overall_mean_val:.2f}% ≤ 10%** "
            f"(Mean $\\%PE$ $C_{{\\max}}$ = {int_res['mean_PE_Cmax']:.2f}% ≤ 10%, Mean $\\%PE$ $AUC$ = {int_res['mean_PE_AUC']:.2f}% ≤ 10%, "
            f"Độ chệch trung bình Bias = {overall_bias_val:+.2f}%), "
            f"và toàn bộ các công thức đơn lẻ đều có $\\%PE \\le 15\\%$ (Max cá biệt = {max_indiv_val:.2f}%). "
            f"Mô hình IVIVC Mức A thỏa mãn hoàn toàn tiêu chuẩn thẩm định nội của FDA."
        )
    else:
        st.error(
            f"❌ **KẾT LUẬN THẨM ĐỊNH NỘI (FDA 1997): KHÔNG ĐẠT (FAIL)** — "
            f"Sai số dự đoán vượt ngưỡng cho phép của FDA (1997): "
            f"Overall Mean $\\%PE$ = {overall_mean_val:.2f}% (ngưỡng ≤ 10%), "
            f"Mean $\\%PE$ $C_{{\\max}}$ = {int_res['mean_PE_Cmax']:.2f}%, Mean $\\%PE$ $AUC$ = {int_res['mean_PE_AUC']:.2f}%, "
            f"hoặc có công thức cá biệt có $\\%PE$ = {max_indiv_val:.2f}% > 15%."
        )

    t5_int_h1, t5_int_h2 = st.columns([0.72, 0.28], vertical_alignment="bottom")
    with t5_int_h1:
        st.markdown(r"##### 📋 Bảng Tổng hợp Sai số Dự đoán Thẩm định Nội ($\%PE$)")
    with t5_int_h2:
        render_table_glossary_popover(
            int_res["summary_df"].columns,
            title=r"ℹ️ Chú thích Bảng Sai số Thẩm định Nội (Internal $\%PE$)",
            button_label=r"ℹ️ Chú thích tiêu đề cột & $\%PE$",
            key="pop_tab5_int_sum",
        )
    report_dataframe(
        "Thẩm định nội", "Sai số dự đoán khi thẩm định nội",
        int_res["summary_df"],
        column_config=get_column_config(int_res["summary_df"].columns),
        width="stretch",
        hide_index=True,
    )

    fig_int = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "1. Đối chiếu C<sub>obs</sub> & C<sub>pred</sub> (Tích chập - Thẩm định Nội)",
            "2. Động học Tốc độ Hấp thu Dự đoán R<sub>in,pred</sub>(t) [mg/h]",
        ),
        horizontal_spacing=0.12,
    )
    palette = ["#2563eb", "#059669", "#dc2626", "#9333ea", "#d97706"]
    rgba_palette = [
        "rgba(37, 99, 235, 0.12)",
        "rgba(5, 150, 105, 0.12)",
        "rgba(220, 38, 38, 0.12)",
        "rgba(147, 51, 234, 0.12)",
        "rgba(217, 119, 6, 0.12)",
    ]
    max_rin_51 = 10.0
    for i, f_name in enumerate(form_list):
        fr = by_form[f_name]
        col_hex = palette[i % len(palette)]
        col_rgba = rgba_palette[i % len(rgba_palette)]
        cur_max = float(np.max(fr["R_in_grid"])) if len(fr["R_in_grid"]) > 0 else 0.0
        if cur_max > max_rin_51:
            max_rin_51 = cur_max

        fig_int.add_trace(
            go.Scatter(
                x=fr["t_obs"],
                y=fr["c_obs"],
                mode="markers",
                name=f"{f_name} (C<sub>obs</sub>)",
                legendgroup=f_name,
                marker=dict(size=8, color=col_hex, symbol="circle"),
                hovertemplate="<b>" + f_name + " (Obs)</b><br>Thời gian: %{x:.2f} h<br>Nồng độ: %{y:.3f} mg/L<extra></extra>",
            ),
            row=1,
            col=1,
        )
        fig_int.add_trace(
            go.Scatter(
                x=fr["t_grid"],
                y=fr["c_pred_grid"],
                mode="lines",
                name=f"{f_name} (C<sub>pred</sub>)",
                legendgroup=f_name,
                line=dict(color=col_hex, width=2.5),
                hovertemplate="<b>" + f_name + " (Pred)</b><br>Thời gian: %{x:.2f} h<br>Nồng độ: %{y:.3f} mg/L<extra></extra>",
            ),
            row=1,
            col=1,
        )
        fig_int.add_trace(
            go.Scatter(
                x=fr["t_grid"],
                y=fr["R_in_grid"],
                mode="lines",
                name=f"{f_name} (R<sub>in</sub>)",
                legendgroup=f_name,
                line=dict(color=col_hex, width=2.2),
                fill="tozeroy",
                fillcolor=col_rgba,
                hovertemplate="<b>" + f_name + " (R<sub>in,pred</sub>)</b><br>Thời gian: %{x:.2f} h<br>Tốc độ hấp thu: %{y:.2f} mg/h<extra></extra>",
            ),
            row=1,
            col=2,
        )

    fig_int.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)", row=1, col=1)
    fig_int.update_yaxes(title_text="Nồng độ C<sub>plasma</sub> (mg/L)", row=1, col=1, rangemode="tozero")
    fig_int.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)", row=1, col=2)
    fig_int.update_yaxes(
        title_text="Tốc độ hấp thu R<sub>in,pred</sub> (mg/h)",
        row=1,
        col=2,
        range=[0, max_rin_51 * 1.18],
    )
    style_plotly_figure(fig_int, height=430, legend_y=-0.24, bottom_margin=88)
    report_plot("Thẩm định nội", "Hồ sơ quan sát và dự đoán khi thẩm định nội", fig_int, width="stretch")

    with st.expander("🔍 Xem bảng tính chi tiết từng bước: Chuỗi Tích chập Dự đoán Nồng độ In Vivo (Thẩm định Nội - Hộp trắng Toán học)"):
        render_tab5_whitebox_contextual_guide("internal")
        if st.session_state.get("ui_tab5_wb_int") not in form_list:
            st.session_state.pop("ui_tab5_wb_int", None)
            ui_saved_t5 = st.session_state.get("_ui_values")
            if isinstance(ui_saved_t5, dict):
                ui_saved_t5.pop("ui_tab5_wb_int", None)
        sel_wb_int = st.selectbox(
            "Chọn công thức để xem các bước tính tích chập tại từng thời điểm lấy mẫu:",
            options=form_list,
            key="ui_tab5_wb_int",
            help="Chọn công thức nội kiểm để soi bảng tính tích chập từng bước.",
        )
        render_table_glossary_popover(by_form[sel_wb_int]["step_df"].columns, key_prefix="tab5_int_step")
        report_dataframe(
            "Thẩm định nội", f"Tính tích chập theo từng mốc ({sel_wb_int})",
            by_form[sel_wb_int]["step_df"],
            column_config=get_column_config(by_form[sel_wb_int]["step_df"].columns),
            width="stretch",
            hide_index=True,
        )
