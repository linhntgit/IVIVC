"""
Phân hệ 1 (Tab 1): Mô hình hóa Dược động học Tĩnh mạch / Tham chiếu (UIR Modeling).
Xác định thông số dược động học hệ thống (phân bố, thải trừ) và thiết lập hàm đáp ứng xung đơn vị UIR(t) = c_delta(t).
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from components.tab1_help_content import (
    render_tab1_charts_contextual_popover,
    render_tab1_contextual_quick_bar,
    render_tab1_feathering_contextual_guide,
    render_tab1_input_contextual_popover,
    render_tab1_results_contextual_popover,
    render_tab1_uncertainty_contextual_guide,
)
from components.table_glossary import get_column_config, render_table_glossary_popover
from core.pk_models import fit_all_reference_models
from core.state_manager import bump_editor_version
from core.unit_converter import get_unit_conversion_info
from data.sample_datasets import get_demo_iv_dataframe


ROUTE_OPTIONS = [
    "Tiêm tĩnh mạch nhanh (IV Bolus)",
    "Truyền tĩnh mạch (IV Infusion)",
    "Dung dịch uống / Giải phóng ngay (Oral Solution / IR)",
]

WEIGHT_OPTIONS = [
    "Đồng nhất (w = 1)",
    "Tỷ lệ nghịch nồng độ (w = 1/Y_obs)",
    "Bình phương nghịch đảo (w = 1/Y_obs^2)",
]


@calculation('iv', memo=False)
def ensure_tab1_fitted() -> None:
    """Đảm bảo kết quả khớp Tab 1 và mô hình UIR đã khóa luôn sẵn sàng khi khởi chạy."""
    if st.session_state.get("iv_fit_stage") is None:
        df_iv = st.session_state.get("df_iv")
        if df_iv is None or len(df_iv) < 3:
            return
        try:
            arr = df_iv.iloc[:, :2].to_numpy(dtype=float)
            if not np.isfinite(arr).all():
                return
        except Exception:
            return
        unit_info = get_unit_conversion_info(
            st.session_state.get("dose_unit", "mg"),
            st.session_state.get("conc_unit", "mg/L"),
            st.session_state.get("time_unit", "h"),
        )
        df_std = st.session_state["df_iv"].copy()
        df_std.iloc[:, 0] = df_std.iloc[:, 0] * unit_info["f_time_to_h"]
        df_std.iloc[:, 1] = df_std.iloc[:, 1] * unit_info["f_conc_to_mg_L"]
        dose_std = float(st.session_state.get("iv_dose", 100.0)) * unit_info["f_dose_to_mg"]

        res = fit_all_reference_models(
            df_iv=df_std,
            dose=dose_std,
            route=st.session_state.get("iv_route", ROUTE_OPTIONS[0]),
            t_inf=float(st.session_state.get("iv_t_inf", 1.0)),
            weighting=st.session_state.get("iv_weighting", WEIGHT_OPTIONS[0]),
            use_tlag=bool(st.session_state.get("iv_use_tlag", False)),
        )
        st.session_state["iv_fit_stage"] = res
        best_c = res["best_n_comp"]
        st.session_state["selected_uir_comp"] = best_c
        if st.session_state.get("locked_uir_model") is None:
            st.session_state["locked_uir_model"] = res["models"][best_c]


def render_tab1() -> None:
    # Column labels travel with the saved input table and exported reports.
    st.session_state['df_iv'].columns = [
        f"Thời gian ({st.session_state.get('time_unit', 'h')})",
        f"Nồng độ ({st.session_state.get('conc_unit', 'mg/L')})",
    ]
    ensure_tab1_fitted()

    st.markdown("## 💉 Phân hệ 1: Dược động học Tĩnh mạch / Tham chiếu & Thiết lập Hàm UIR(t)")
    st.caption(
        "Khớp đồng thời mô hình 1 ngăn, 2 ngăn và 3 ngăn để xác định thông số phân bố/thải trừ hệ thống "
        "và khóa hàm đáp ứng xung đơn vị $c_{\\delta}(t)$ làm cơ sở cho Giải chập (Tab 2) và Tích chập (Tab 5, 6, 7)."
    )

    render_tab1_contextual_quick_bar()

    # Hàng cấu hình đường dùng, liều và trọng số
    c1, c2, c3, c4 = st.columns([1.35, 0.9, 0.9, 1.25], vertical_alignment="bottom")
    with c1:
        cur_route = st.session_state.get("iv_route", ROUTE_OPTIONS[0])
        route_idx = ROUTE_OPTIONS.index(cur_route) if cur_route in ROUTE_OPTIONS else 0
        sel_route = st.selectbox(
            "Đường dùng tham chiếu:",
            options=ROUTE_OPTIONS,
            index=route_idx,
            key="ui_tab1_route",
            help="Đường dùng của dữ liệu tham chiếu để thiết lập hàm đáp ứng xung đơn vị UIR(t): Tiêm tĩnh mạch nhanh (IV Bolus), Truyền tĩnh mạch (IV Infusion) hoặc Dung dịch uống hấp thu tức thì (Oral Solution/IR).",
        )
        st.session_state["iv_route"] = sel_route

    with c2:
        dose_val = st.number_input(
            rf"Liều tham chiếu $D_{{\text{{ref}}}}$ ({st.session_state.get('dose_unit', 'mg')}):",
            min_value=0.01,
            value=float(st.session_state.get("iv_dose", 100.0)),
            step=10.0,
            key="ui_tab1_dose",
            help=r"Liều dùng của thuốc tham chiếu $D_{\text{ref}}$. Dùng để chuẩn hóa nồng độ về hàm đáp ứng xung đơn vị $c_\delta(t) = C(t)/\text{Dose}$ theo đơn vị liều đã chọn ở Sidebar.",
        )
        st.session_state["iv_dose"] = float(dose_val)

    with c3:
        if "Infusion" in sel_route or "Truyền" in sel_route:
            t_inf_val = st.number_input(
                r"Thời gian truyền $T_{\text{inf}}$ (h):",
                min_value=0.05,
                value=float(st.session_state.get("iv_t_inf", 1.0)),
                step=0.25,
                key="ui_tab1_tinf",
                help=r"Thời gian truyền tĩnh mạch $T_{\text{inf}}$ (h). Dùng để giải tích chập khử thời gian truyền, quy đổi về xung Dirac tức thời.",
            )
            st.session_state["iv_t_inf"] = float(t_inf_val)
        elif "Oral" in sel_route or "Dung dịch" in sel_route:
            use_tlag_val = st.toggle(
                r"Có thời gian trễ $T_{\text{lag}}$",
                value=bool(st.session_state.get("iv_use_tlag", False)),
                key="ui_tab1_use_tlag",
                help=r"Bật tùy chọn này để ước lượng thêm tham số thời gian trễ hấp thu $T_{\text{lag}}$ (h) cho Dung dịch uống / Viên giải phóng ngay (IR) tham chiếu.",
            )
            st.session_state["iv_use_tlag"] = bool(use_tlag_val)
        else:
            st.metric(r"Thời gian truyền $T_{\text{inf}}$", "0 h (Bolus)", help="Tiêm tĩnh mạch nhanh (IV Bolus) coi như thời gian truyền bằng 0.")

    with c4:
        cur_w = st.session_state.get("iv_weighting", WEIGHT_OPTIONS[0])
        w_idx = WEIGHT_OPTIONS.index(cur_w) if cur_w in WEIGHT_OPTIONS else 0
        sel_w = st.selectbox(
            r"Trọng số hồi quy phi tuyến ($w_i$):",
            options=WEIGHT_OPTIONS,
            index=w_idx,
            format_func=lambda s: s.replace("^2", "²"),
            key="ui_tab1_weight",
            help=r"Trọng số hồi quy phi tuyến: $w=1$ (Đồng nhất/OLS khi khoảng nồng độ hẹp), $w=1/Y_{\text{obs}}$ hoặc $w=1/Y_{\text{obs}}^2$ (Bình phương nghịch đảo - khuyến nghị chuẩn FDA khi nồng độ trải rộng qua 2-3 bậc độ lớn để không bỏ qua pha thải trừ cuối).",
        )
        st.session_state["iv_weighting"] = sel_w

    render_tab1_input_contextual_popover()
    st.divider()

    left_col, right_col = st.columns([0.36, 0.64], gap="medium")

    with left_col:
        st.markdown("#### 📋 Bảng dữ liệu Nồng độ Tham chiếu")
        b_col1, b_col2 = st.columns(2)
        with b_col1:
            if st.button("🔄 Nạp dữ liệu mẫu", key="btn_demo_tab1", width="stretch", help="Nạp dữ liệu nồng độ - thời gian mẫu chuẩn theo đường dùng đang chọn."):
                if "Infusion" in sel_route:
                    st.session_state["df_iv"] = get_demo_iv_dataframe("IV Infusion")
                elif "Oral" in sel_route:
                    st.session_state["df_iv"] = get_demo_iv_dataframe("Oral Solution")
                else:
                    st.session_state["df_iv"] = get_demo_iv_dataframe("IV Bolus")
                bump_editor_version("editor_tab1_iv")
                st.session_state["iv_fit_stage"] = None
                ensure_tab1_fitted()
                st.rerun()

        with b_col2:
            if st.button("🚀 Khớp 1, 2, 3 Ngăn", key="btn_fit_tab1", type="primary", width="stretch", help="Khớp đồng thời mô hình 1, 2 và 3 ngăn, xác định thông số dược động học và tính AIC, BIC để tìm mô hình tối ưu."):
                df_curr = st.session_state.get("df_iv")
                if df_curr is None or len(df_curr) < 3:
                    st.error("Bảng dữ liệu cần tối thiểu 3 điểm thời gian - nồng độ để khớp mô hình.")
                else:
                    st.session_state["iv_fit_stage"] = None
                    ensure_tab1_fitted()
                    if st.session_state.get("iv_fit_stage") is not None:
                        st.toast("Đã khớp xong đồng thời mô hình 1, 2 và 3 ngăn!", icon="✅")

        def _on_iv_commit():
            st.session_state["iv_fit_stage"] = None

        render_persistent_editor(
            state_df_key="df_iv",
            editor_key="editor_tab1_iv",
            column_config={
                f"Thời gian ({st.session_state.get('time_unit', 'h')})": st.column_config.NumberColumn(
                    f"Thời gian ({st.session_state.get('time_unit', 'h')})",
                    help="Thời điểm lấy mẫu máu sau khi dùng thuốc tham chiếu (h).",
                    format="%.2f",
                    min_value=0.0,
                ),
                f"Nồng độ ({st.session_state.get('conc_unit', 'mg/L')})": st.column_config.NumberColumn(
                    f"Nồng độ ({st.session_state.get('conc_unit', 'mg/L')})",
                    help="Nồng độ dược chất đo được trong huyết tương/huyết thanh (mg/L).",
                    format="%.4f",
                    min_value=0.0,
                ),
            },
            height=330,
            enable_upload=True,
            upload_key="upload_tab1_iv",
            apply_upload_key="apply_tab1_upload",
            min_rows=3,
            on_commit=_on_iv_commit,
        )

    iv_stage = st.session_state.get("iv_fit_stage")
    if iv_stage is None:
        with right_col:
            st.markdown("#### 📈 Đồ thị So sánh Mô hình 1, 2, 3 Ngăn & Chẩn đoán Phần dư")
            st.info("ℹ️ Bảng dữ liệu tham chiếu đang trống hoặc chưa đủ điểm (yêu cầu tối thiểu 3 điểm $t - C$). Hãy nhập liệu vào bảng bên trái, nạp tệp CSV/Excel, hoặc nhấn '🔄 Nạp dữ liệu mẫu'.")
        return
    models = iv_stage["models"]
    summary_df = iv_stage["summary_df"]
    best_n_comp = iv_stage["best_n_comp"]

    with right_col:
        ch_hdr1, ch_hdr2 = st.columns([0.58, 0.42], vertical_alignment="bottom")
        with ch_hdr1:
            st.markdown("#### 📈 Đồ thị So sánh Mô hình 1, 2, 3 Ngăn & Chẩn đoán Phần dư")
        with ch_hdr2:
            render_tab1_charts_contextual_popover()
        chart_tab1, chart_tab2 = st.tabs(
            [
                "📊 1. Đường cong Khớp (Thang Tuyến tính & Bán Lôgarit)",
                "🔬 2. Phần dư có Trọng số (WRES) & Hàm Đáp ứng Xung Đơn vị UIR(t)",
            ]
        )

        t_obs = models[2]["t_obs"]
        c_obs = models[2]["c_obs"]
        colors = {1: "#f59e0b", 2: "#2563eb", 3: "#9333ea"}
        dashes = {1: "dot", 2: "solid", 3: "dash"}

        with chart_tab1:
            fig1 = make_subplots(
                rows=1,
                cols=2,
                subplot_titles=("Thang Tuyến tính (Linear)", "Thang Bán Lôgarit (Semi-log)"),
                horizontal_spacing=0.14,
            )
            fig1.add_trace(
                go.Scatter(
                    x=t_obs,
                    y=c_obs,
                    mode="markers",
                    name="Thực nghiệm (C<sub>obs</sub>)",
                    marker=dict(size=8, color="#111827", symbol="circle"),
                ),
                row=1,
                col=1,
            )
            fig1.add_trace(
                go.Scatter(
                    x=t_obs,
                    y=c_obs,
                    mode="markers",
                    name="Thực nghiệm",
                    marker=dict(size=8, color="#111827", symbol="circle"),
                    showlegend=False,
                ),
                row=1,
                col=2,
            )
            for n_c in (1, 2, 3):
                m = models[n_c]
                fig1.add_trace(
                    go.Scatter(
                        x=m["t_smooth"],
                        y=m["c_smooth"],
                        mode="lines",
                        name=f"{n_c} ngăn (AIC={m['gof']['AIC']:.1f})",
                        line=dict(color=colors[n_c], width=2.5 if n_c == best_n_comp else 1.9, dash=dashes[n_c]),
                    ),
                    row=1,
                    col=1,
                )
                fig1.add_trace(
                    go.Scatter(
                        x=m["t_smooth"],
                        y=m["c_smooth"],
                        mode="lines",
                        name=f"{n_c} ngăn",
                        line=dict(color=colors[n_c], width=2.5 if n_c == best_n_comp else 1.9, dash=dashes[n_c]),
                        showlegend=False,
                    ),
                    row=1,
                    col=2,
                )

            fig1.update_yaxes(type="log", row=1, col=2)
            fig1.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
            fig1.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
            fig1.update_yaxes(title_text="Nồng độ (mg/L)", row=1, col=1)
            fig1.update_yaxes(title_text="log<sub>10</sub> Nồng độ (mg/L)", row=1, col=2)
            style_plotly_figure(fig1, height=400, legend_y=-0.22, bottom_margin=72)
            report_plot("Khớp mô hình", "Nồng độ theo thời gian trên thang tuyến tính và bán lôgarit", fig1, width="stretch")

        with chart_tab2:
            fig2 = make_subplots(
                rows=1,
                cols=2,
                subplot_titles=("Phần dư có Trọng số (WRES theo Thời gian)", "Hàm Đáp ứng Xung Đơn vị c<sub>δ</sub>(t) [1 mg]"),
                horizontal_spacing=0.14,
            )
            for n_c in (1, 2, 3):
                m = models[n_c]
                fig2.add_trace(
                    go.Scatter(
                        x=m["t_obs"],
                        y=m["wres"],
                        mode="markers+lines",
                        name=f"WRES ({n_c} ngăn)",
                        line=dict(color=colors[n_c], width=1.6, dash=dashes[n_c]),
                        marker=dict(size=7, color=colors[n_c]),
                    ),
                    row=1,
                    col=1,
                )
            fig2.add_hline(y=0.0, line_dash="dash", line_color="#64748b", row=1, col=1)

            sel_c = int(st.session_state.get("selected_uir_comp", best_n_comp))
            m_sel = models[sel_c]
            uir_curve = m_sel["c_smooth"] / max(float(m_sel["dose"]), 1e-6)
            fig2.add_trace(
                go.Scatter(
                    x=m_sel["t_smooth"],
                    y=uir_curve,
                    mode="lines",
                    name=f"UIR c<sub>δ</sub>(t) ({sel_c} ngăn)",
                    line=dict(color="#059669", width=2.8),
                ),
                row=1,
                col=2,
            )
            fig2.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
            fig2.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
            fig2.update_yaxes(title_text="Phần dư WRES", row=1, col=1)
            fig2.update_yaxes(title_text="c<sub>δ</sub>(t) [(mg/L)/mg]", row=1, col=2)
            style_plotly_figure(fig2, height=400, legend_y=-0.22, bottom_margin=72)
            report_plot("Khớp mô hình", "Phần dư có trọng số và hàm đáp ứng xung đơn vị", fig2, width="stretch")

    # Bảng so sánh 3 ngăn (Tô màu xanh dòng có AIC nhỏ nhất)
    t1_hdr1, t1_hdr2, t1_hdr3 = st.columns([0.46, 0.30, 0.24], vertical_alignment="bottom")
    with t1_hdr1:
        st.markdown("#### 🏆 Bảng Xếp hạng & So sánh Thông số Dược động học giữa 3 Mô hình Ngăn")
    with t1_hdr2:
        render_tab1_results_contextual_popover()
    with t1_hdr3:
        render_table_glossary_popover(
            summary_df.columns,
            title="ℹ️ Chú thích tiêu đề cột & thuật ngữ Bảng So sánh 3 Mô hình Ngăn",
            button_label="ℹ️ Chú thích tiêu đề cột & thuật ngữ",
            key="pop_tab1_summary",
        )
    st.caption(
        f"Dòng tô màu xanh lá biểu thị mô hình tối ưu có **$AIC$ nhỏ nhất** "
        f"(Đề xuất tự động: **Mô hình {best_n_comp} ngăn**, $AIC = {summary_df.loc[summary_df['Số ngăn']==best_n_comp, 'AIC'].values[0]:.2f}$)."
    )

    def _highlight_best_aic(row):
        if int(row["Số ngăn"]) == best_n_comp:
            return ["background-color: #dcfce7; font-weight: 600; color: #14532d"] * len(row)
        return [""] * len(row)

    is_oral_ref = bool(
        models.get(best_n_comp, {}).get("is_relative_f", False)
        or "Oral" in str(sel_route)
        or "Dung dịch" in str(sel_route)
    )
    disp_rename_map = {"R²_adj": "R² hiệu chỉnh"}
    if is_oral_ref:
        disp_rename_map.update(
            {
                "Vc (L)": "Vc/F_sol (L)",
                "Vdss (L)": "Vdss/F_sol (L)",
                "CL (L/h)": "CL/F_sol (L/h)",
            }
        )
    disp_summary_df = summary_df.rename(columns=disp_rename_map)
    styled_summary = disp_summary_df.style.apply(_highlight_best_aic, axis=1).format(
        {
            "WSS": "{:.5f}",
            "R²": "{:.5f}",
            "R² hiệu chỉnh": "{:.5f}",
            "AIC": "{:.2f}",
            "BIC": "{:.2f}",
            "Max %CV tham số": "{:.2f}%",
            "Vc/F_sol (L)" if is_oral_ref else "Vc (L)": "{:.2f}",
            "Vdss/F_sol (L)" if is_oral_ref else "Vdss (L)": "{:.2f}",
            "CL/F_sol (L/h)" if is_oral_ref else "CL (L/h)": "{:.3f}",
            "k10 (h⁻¹)": "{:.4f}",
            "k12 (h⁻¹)": "{:.4f}",
            "k21 (h⁻¹)": "{:.4f}",
            "t1/2,λz (h)": "{:.2f}",
            "AUC_0-∞ (mg·h/L)": "{:.2f}",
            "MRT_IV (h)": "{:.2f}",
        }
    )
    report_dataframe(
        "Khớp mô hình", "So sánh độ phù hợp của mô hình ngăn",
        styled_summary,
        column_config=get_column_config(disp_summary_df.columns),
        width="stretch",
        hide_index=True,
    )

    # Chọn và khóa mô hình UIR truyền sang Tab 2, 5, 6
    lock_col1, lock_col2 = st.columns([0.52, 0.48])
    with lock_col1:
        comp_options = [1, 2, 3]
        cur_sel_comp = int(st.session_state.get("selected_uir_comp", best_n_comp))
        comp_idx = comp_options.index(cur_sel_comp) if cur_sel_comp in comp_options else 1
        chosen_comp = st.radio(
            r"Chọn mô hình để xem sơ đồ & khóa hàm UIR $c_\delta(t)$ cho các bước sau:",
            options=comp_options,
            index=comp_idx,
            format_func=lambda x: f"Mô hình {x} ngăn {'(Tối ưu AIC ★)' if x == best_n_comp else ''}",
            horizontal=True,
            key="ui_tab1_choose_comp",
            help="Chọn mô hình ngăn tối ưu (ưu tiên mô hình có AIC nhỏ nhất) để khóa làm hàm đáp ứng xung UIR(t).",
        )
        st.session_state["selected_uir_comp"] = int(chosen_comp)
        if st.button("🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)", key="btn_lock_uir", type="primary", help=r"Lưu và khóa mô hình này làm hàm đáp ứng xung đơn vị $c_\delta(t)$ truyền sang Phân hệ 2, 5, 6, 7."):
            st.session_state["locked_uir_model"] = models[int(chosen_comp)]
            st.toast(f"Đã khóa Mô hình {chosen_comp} ngăn làm hàm tham chiếu UIR(t)!", icon="🔒")

    with lock_col2:
        locked_m = st.session_state.get("locked_uir_model") or models[best_n_comp]
        st.session_state["locked_uir_model"] = locked_m
        pk_l = locked_m["pk_params"]
        terms_latex = " + ".join(
            [rf"{a_i / locked_m['dose']:.4f} e^{{-{l_i:.4f} t}}" for a_i, l_i in locked_m["macro_pairs"]]
        )
        extra_oral_info = ""
        if "ka_ref" in pk_l:
            tlag_ref_val = float(pk_l.get("tlag_ref", 0.0))
            extra_oral_info = f", $k_a = {pk_l['ka_ref']:.4f}\\text{{ h}}^{{-1}}$"
            if tlag_ref_val > 0:
                extra_oral_info += f", $T_{{lag}} = {tlag_ref_val:.3f}\\text{{ h}}$"
        vc_sym = r"V_c/F_{\text{sol}}" if locked_m.get("is_relative_f") or pk_l.get("is_relative_f") else r"V_c"
        st.success(
            f"**Mô hình UIR đang khóa:** {locked_m['model_name']} | "
            f"${vc_sym} = {pk_l['Vc']:.2f}\\text{{ L}}$, $k_{{10}} = {pk_l['k10']:.4f}\\text{{ h}}^{{-1}}$, "
            f"$k_{{12}} = {pk_l['k12']:.4f}\\text{{ h}}^{{-1}}$, $k_{{21}} = {pk_l['k21']:.4f}\\text{{ h}}^{{-1}}$"
            f"{extra_oral_info}"
        )
        if locked_m.get("is_relative_f") or pk_l.get("is_relative_f"):
            st.info("ℹ️ Đường dùng tham chiếu là **Dung dịch uống (Oral Solution)**: $V_c/F_{\\text{sol}}, V_{\\text{dss}}/F_{\\text{sol}}, CL/F_{\\text{sol}}$ là các thông số biểu kiến; $F$ ở Phân hệ 2 là sinh khả dụng tương đối ($F_{\\text{rel}}$) so với dung dịch tham chiếu.")
        st.latex(rf"c_{{\delta}}(t) = {terms_latex}\ \left(\text{{L}}^{{-1}}\right)")

    # Khuyến nghị 2: Bảng Sai số chuẩn tiệm cận (SE, %CV, 95% CI) & Chẩn đoán Đa cộng tuyến / Khả định danh
    sel_m = models[int(chosen_comp)]
    id_diag = sel_m.get("identifiability_diag", {})
    with st.expander(
        f"📐 Xem bảng Sai số Chuẩn Tiệm cận (SE, %CV, 95% CI) & Chẩn đoán Đa cộng tuyến – Mô hình {chosen_comp} ngăn",
        expanded=False,
    ):
        render_tab1_uncertainty_contextual_guide()
        m_c1, m_c2, m_c3, m_c4 = st.columns(4)
        max_cv_val = float(id_diag.get("max_cv_pct", 0.0))
        max_corr_val = float(id_diag.get("max_abs_corr", 0.0))
        cond_val = float(id_diag.get("condition_number", 1.0))
        status_str = str(id_diag.get("status", "Tốt (CV ≤ 25%)"))
        with m_c1:
            st.metric(
                "Max %CV tham số (%RSE)",
                f"{max_cv_val:.2f}%",
                help="Hệ số biến thiên tiệm cận lớn nhất trong các tham số cấu trúc của mô hình đang chọn (≤ 25%: Tốt; > 50%: Quá khớp/Suy biến).",
            )
        with m_c2:
            st.metric(
                r"Tương quan chéo cực đại $\max |r_{ij}|$",
                f"{max_corr_val:.4f}",
                help=r"Giá trị tuyệt đối lớn nhất của hệ số tương quan ngoài đường chéo giữa các tham số. Khi $|r_{ij}| > 0.98$, hai tham số bị đa cộng tuyến mạnh.",
            )
        with m_c3:
            st.metric(
                r"Số điều kiện $\kappa(R)$",
                f"{cond_val:.2f}",
                help=r"Căn bậc hai tỷ số trị riêng lớn nhất và nhỏ nhất của ma trận tương quan $R$. $\kappa(R) > 100$ báo hiệu ma trận gần suy biến.",
            )
        with m_c4:
            st.metric(
                "Chẩn đoán Khả định danh",
                status_str,
                help="Kết luận tự động về tính khả định danh thực nghiệm (Practical Identifiability) của mô hình đang chọn.",
            )

        if max_cv_val > 50.0 or max_corr_val > 0.99:
            st.warning(
                f"⚠️ **Cảnh báo Suy biến Đa cộng tuyến / Quá khớp (Mô hình {chosen_comp} ngăn):** "
                f"Có tham số đạt $CV = {max_cv_val:.1f}\\% > 50\\%$ và tương quan chéo $\\max |r_{{ij}}| = {max_corr_val:.4f}$. "
                "Điều này chứng tỏ dữ liệu thực nghiệm không đủ thông tin để định danh độc lập thêm ngăn phụ; "
                "hãy ưu tiên chọn mô hình ít ngăn hơn có AIC nhỏ nhất và $CV \\le 25\\%$."
            )
        else:
            st.success(
                f"✅ **Độ chụm tham số đạt yêu cầu (Mô hình {chosen_comp} ngăn):** "
                f"Tất cả các tham số cấu trúc đều có $CV \\le {max_cv_val:.2f}\\%$ và khoảng tin cậy 95% chặt chẽ."
            )

        unc_tab1, unc_tab2 = st.tabs(
            [
                "🎯 1. Độ chụm Thông số Vi mô & Sơ cấp (Phương pháp Delta Đa biến)",
                r"📈 2. Độ chụm Tham số Vĩ mô ($A_i, \lambda_i$) & Ma trận Tương quan $R_{ij}$",
            ]
        )
        with unc_tab1:
            micro_df = sel_m.get("micro_uncertainty_df", pd.DataFrame())
            if not micro_df.empty:
                u1_col1, u1_col2 = st.columns([0.72, 0.28], vertical_alignment="center")
                with u1_col1:
                    st.caption(
                        f"Khoảng tin cậy 95% tính theo phân phối Student-$t$ với bậc tự do "
                        f"$\\text{{df}} = N - p = {id_diag.get('df_dof', 1)}$ ($t_{{0.975, \\text{{df}}}} = {id_diag.get('t_crit', 1.96):.3f}$) "
                        "và ma trận Jacobian sai phân trung tâm $\\text{Cov}(\\mathbf{g}) = \\mathbf{J}_g \\, \\text{pcov} \\, \\mathbf{J}_g^T$:"
                    )
                with u1_col2:
                    render_table_glossary_popover(
                        micro_df.columns,
                        title="ℹ️ Chú thích cột Bảng Sai số Chuẩn Tiệm cận & Khoảng tin cậy 95%",
                        button_label="ℹ️ Chú thích cột",
                        key="pop_tab1_micro_unc",
                    )
                styled_micro = micro_df.style.format(
                    {
                        "Ước lượng (θ̂)": "{:.4f}",
                        "Sai số chuẩn (SE)": "{:.4f}",
                        "%CV (RSE %)": "{:.2f}%",
                        "95% CI Cận dưới": "{:.4f}",
                        "95% CI Cận trên": "{:.4f}",
                    }
                )
                report_dataframe(
                    "Độ bất định", "Thông số vi mô và khoảng tin cậy",
                    styled_micro,
                    column_config=get_column_config(micro_df.columns),
                    width="stretch",
                    hide_index=True,
                )

        with unc_tab2:
            macro_df = sel_m.get("macro_uncertainty_df", pd.DataFrame())
            corr_df = sel_m.get("corr_df", pd.DataFrame())
            if not macro_df.empty:
                st.markdown("**Bảng Sai số Chuẩn Tiệm cận của các Tham số Vĩ mô ($A_i, \\lambda_i$) trực tiếp từ `scipy.optimize.curve_fit` (`pcov`):**")
                styled_macro = macro_df.style.format(
                    {
                        "Ước lượng (θ̂)": "{:.4f}",
                        "Sai số chuẩn (SE)": "{:.4f}",
                        "%CV (RSE %)": "{:.2f}%",
                        "95% CI Cận dưới": "{:.4f}",
                        "95% CI Cận trên": "{:.4f}",
                    }
                )
                report_dataframe(
                    "Độ bất định", "Thông số vĩ mô và khoảng tin cậy",
                    styled_macro,
                    column_config=get_column_config(macro_df.columns),
                    width="stretch",
                    hide_index=True,
                )
            if not corr_df.empty:
                st.markdown("**Ma trận Tương quan Tiệm cận giữa các Tham số ($R_{ij} = \\text{pcov}_{ij} / (\\text{SE}_i \\cdot \\text{SE}_j)$):**")
                report_dataframe(
                    "Độ bất định", "Ma trận tương quan thông số",
                    corr_df.style.format("{:.4f}"),
                    width="stretch",
                )

    # Hộp trắng toán học: Bảng tách phần dư Feathering
    with st.expander("🔍 Xem bảng tính chi tiết từng bước: Tách phần dư (Feathering / Method of Residuals - Hộp trắng Toán học)"):
        render_tab1_feathering_contextual_guide()
        st.markdown(
            "Bảng dưới đây trình bày các bước lấy lôgarit tự nhiên $\\ln(C_{obs})$, ngoại suy pha thải trừ cuối "
            "$C_{\\text{cuối}}(t) = A_z e^{-\\lambda_z t}$ và tính phần dư $R_1(t) = C_{obs}(t) - C_{\\text{cuối}}(t)$ "
            "để tìm bộ thông số khởi tạo:"
        )
        f_df = models[int(chosen_comp)]["feather_df"]
        if not f_df.empty:
            f_col1, f_col2 = st.columns([0.72, 0.28], vertical_alignment="center")
            with f_col2:
                render_table_glossary_popover(
                    f_df.columns,
                    title="ℹ️ Chú thích các cột của Bảng Tách phần dư Feathering",
                    button_label="ℹ️ Chú thích cột",
                    key="pop_tab1_feather",
                )
            report_dataframe(
                "Hàm đáp ứng xung đơn vị", "Giá trị hàm đáp ứng xung đơn vị",
                f_df,
                column_config=get_column_config(f_df.columns),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Cần tối thiểu 3 điểm nồng độ dương để hiển thị bảng tách phần dư.")
