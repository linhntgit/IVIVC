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

from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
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
            f"Liều tham chiếu D_ref ({st.session_state.get('dose_unit', 'mg')}):",
            min_value=0.01,
            value=float(st.session_state.get("iv_dose", 100.0)),
            step=10.0,
            key="ui_tab1_dose",
            help="Liều dùng của thuốc tham chiếu D_ref. Dùng để chuẩn hóa nồng độ về hàm đáp ứng xung đơn vị c_delta(t) = C(t)/Dose theo đơn vị liều đã chọn ở Sidebar.",
        )
        st.session_state["iv_dose"] = float(dose_val)

    with c3:
        if "Infusion" in sel_route or "Truyền" in sel_route:
            t_inf_val = st.number_input(
                "Thời gian truyền T_inf (h):",
                min_value=0.05,
                value=float(st.session_state.get("iv_t_inf", 1.0)),
                step=0.25,
                key="ui_tab1_tinf",
                help="Thời gian truyền tĩnh mạch T_inf (h). Dùng để giải tích chập khử thời gian truyền, quy đổi về xung Dirac tức thời.",
            )
            st.session_state["iv_t_inf"] = float(t_inf_val)
        else:
            st.metric("Thời gian truyền T_inf", "0 h (Bolus)", help="Tiêm tĩnh mạch nhanh (IV Bolus) coi như thời gian truyền bằng 0.")

    with c4:
        cur_w = st.session_state.get("iv_weighting", WEIGHT_OPTIONS[0])
        w_idx = WEIGHT_OPTIONS.index(cur_w) if cur_w in WEIGHT_OPTIONS else 0
        sel_w = st.selectbox(
            "Trọng số hồi quy phi tuyến (w_i):",
            options=WEIGHT_OPTIONS,
            index=w_idx,
            key="ui_tab1_weight",
            help="Trọng số hồi quy phi tuyến: w=1 (Đồng nhất/OLS khi khoảng nồng độ hẹp), w=1/Y_obs hoặc w=1/Y_obs² (Bình phương nghịch đảo - khuyến nghị chuẩn FDA khi nồng độ trải rộng qua 2-3 bậc độ lớn để không bỏ qua pha thải trừ cuối).",
        )
        st.session_state["iv_weighting"] = sel_w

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
        st.markdown("#### 📈 Đồ thị So sánh Mô hình 1, 2, 3 Ngăn & Chẩn đoán Phần dư")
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
                    name="Thực nghiệm (C_obs)",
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
            fig1.update_yaxes(title_text="log10 Nồng độ (mg/L)", row=1, col=2)
            style_plotly_figure(fig1, height=400, legend_y=-0.22, bottom_margin=72)
            st.plotly_chart(fig1, width="stretch")

        with chart_tab2:
            fig2 = make_subplots(
                rows=1,
                cols=2,
                subplot_titles=("Phần dư có Trọng số (WRES theo Thời gian)", "Hàm Đáp ứng Xung Đơn vị c_δ(t) [1 mg]"),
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
                    name=f"UIR c_δ(t) ({sel_c} ngăn)",
                    line=dict(color="#059669", width=2.8),
                ),
                row=1,
                col=2,
            )
            fig2.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
            fig2.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
            fig2.update_yaxes(title_text="Phần dư WRES", row=1, col=1)
            fig2.update_yaxes(title_text="c_δ(t) [(mg/L)/mg]", row=1, col=2)
            style_plotly_figure(fig2, height=400, legend_y=-0.22, bottom_margin=72)
            st.plotly_chart(fig2, width="stretch")

    # Bảng so sánh 3 ngăn (Tô màu xanh dòng có AIC nhỏ nhất)
    t1_hdr1, t1_hdr2 = st.columns([0.72, 0.28], vertical_alignment="bottom")
    with t1_hdr1:
        st.markdown("#### 🏆 Bảng Xếp hạng & So sánh Thông số Dược động học giữa 3 Mô hình Ngăn")
    with t1_hdr2:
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

    styled_summary = summary_df.rename(columns={"R²_adj": "R² hiệu chỉnh"}).style.apply(_highlight_best_aic, axis=1).format(
        {
            "WSS": "{:.5f}",
            "R²": "{:.5f}",
            "R² hiệu chỉnh": "{:.5f}",
            "AIC": "{:.2f}",
            "BIC": "{:.2f}",
            "Vc (L)": "{:.2f}",
            "Vdss (L)": "{:.2f}",
            "CL (L/h)": "{:.3f}",
            "k10 (h⁻¹)": "{:.4f}",
            "k12 (h⁻¹)": "{:.4f}",
            "k21 (h⁻¹)": "{:.4f}",
            "t1/2,λz (h)": "{:.2f}",
            "AUC_0-∞ (mg·h/L)": "{:.2f}",
            "MRT_IV (h)": "{:.2f}",
        }
    )
    st.dataframe(
        styled_summary,
        column_config=get_column_config(summary_df.columns),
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
            "Chọn mô hình để xem sơ đồ & khóa hàm UIR c_δ(t) cho các bước sau:",
            options=comp_options,
            index=comp_idx,
            format_func=lambda x: f"Mô hình {x} ngăn {'(Tối ưu AIC ★)' if x == best_n_comp else ''}",
            horizontal=True,
            key="ui_tab1_choose_comp",
            help="Chọn mô hình ngăn tối ưu (ưu tiên mô hình có AIC nhỏ nhất) để khóa làm hàm đáp ứng xung UIR(t).",
        )
        st.session_state["selected_uir_comp"] = int(chosen_comp)
        if st.button("🔒 Khóa Mô hình Đang chọn làm Hàm Tham chiếu UIR(t)", key="btn_lock_uir", type="primary", help="Lưu và khóa mô hình này làm hàm đáp ứng xung đơn vị c_delta(t) truyền sang Phân hệ 2, 5, 6, 7."):
            st.session_state["locked_uir_model"] = models[int(chosen_comp)]
            st.toast(f"Đã khóa Mô hình {chosen_comp} ngăn làm hàm tham chiếu UIR(t)!", icon="🔒")

    with lock_col2:
        locked_m = st.session_state.get("locked_uir_model") or models[best_n_comp]
        st.session_state["locked_uir_model"] = locked_m
        pk_l = locked_m["pk_params"]
        terms_latex = " + ".join(
            [rf"{a_i / locked_m['dose']:.4f} e^{{-{l_i:.4f} t}}" for a_i, l_i in locked_m["macro_pairs"]]
        )
        st.success(
            f"**Mô hình UIR đang khóa:** {locked_m['model_name']} | "
            f"$V_c = {pk_l['Vc']:.2f}\\text{{ L}}$, $k_{{10}} = {pk_l['k10']:.4f}\\text{{ h}}^{{-1}}$, "
            f"$k_{{12}} = {pk_l['k12']:.4f}\\text{{ h}}^{{-1}}$, $k_{{21}} = {pk_l['k21']:.4f}\\text{{ h}}^{{-1}}$"
        )
        st.latex(rf"c_{{\delta}}(t) = {terms_latex}\ \left(\text{{L}}^{{-1}}\right)")

    # Hộp trắng toán học: Bảng tách phần dư Feathering
    with st.expander("🔍 Xem bảng tính chi tiết từng bước: Tách phần dư (Feathering / Method of Residuals - Hộp trắng Toán học)"):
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
            st.dataframe(
                f_df,
                column_config=get_column_config(f_df.columns),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Cần tối thiểu 3 điểm nồng độ dương để hiển thị bảng tách phần dư.")
