"""
Phân hệ 3 (Tab 3): Mô hình hóa Động học Hòa tan In Vitro (Dissolution Modeling) & Ma trận Tương đồng f2.
Tính ma trận f1/f2 theo tiêu chuẩn FDA, thời gian hòa tan trung bình MDT_vitro bằng phương pháp ABC,
khớp đồng thời 6 phương trình động học hòa tan (Weibull, Hill, Wagner, Korsmeyer-Peppas, Higuchi, Makoid-Banakar)
và cho phép chọn hàm đại diện truyền sang Tab 4.
"""

from typing import Dict, Any
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from components.tab3_help_content import (
    render_tab3_contextual_quick_bar,
    render_tab3_f1f2_contextual_popover,
    render_tab3_input_contextual_popover,
    render_tab3_mdt_contextual_popover,
    render_tab3_models_contextual_popover,
    render_tab3_whitebox_mdt_guide,
)
from components.table_glossary import get_column_config, render_table_glossary_popover
from core.dissolution import compute_f1_f2_matrix, fit_all_dissolution_models
from core.state_manager import bump_editor_version
from data.sample_datasets import get_demo_dissolution_dict


DISS_MODEL_CHOICES = [
    "Weibull",
    "Hill (Sigmoid Emax)",
    "Wagner (Bậc 1)",
    "Makoid-Banakar",
    "Korsmeyer-Peppas",
    "Higuchi",
    "Nội suy đơn điệu PCHIP",
]


@calculation('diss', memo=False)
def ensure_tab3_fitted() -> None:
    """Đảm bảo ma trận f1/f2 và 6 mô hình động học hòa tan đã được khớp sẵn."""
    if st.session_state.get("calibration_dissolution_stage") is None:
        df_diss_dict: Dict[str, pd.DataFrame] = st.session_state.get("df_diss_dict", {})
        if not df_diss_dict:
            st.session_state["calibration_dissolution_stage"] = None
            return

        valid_diss_dict: Dict[str, pd.DataFrame] = {}
        for form_name, df_d in df_diss_dict.items():
            if df_d is None:
                continue
            try:
                df_clean = df_d.dropna().astype(float)
            except Exception:
                continue
            if df_clean.shape[1] < 2 or len(df_clean) < 3:
                continue
            t = df_clean.iloc[:, 0].to_numpy(dtype=float)
            f = df_clean.iloc[:, 1].to_numpy(dtype=float)
            if (
                not np.all(np.isfinite(t))
                or not np.all(np.isfinite(f))
                or np.any(t < 0)
                or len(np.unique(t)) != len(t)
            ):
                continue
            valid_diss_dict[form_name] = df_clean

        if not valid_diss_dict:
            st.session_state["calibration_dissolution_stage"] = None
            return

        locked_diss = st.session_state.setdefault("locked_diss_models", {})
        for old_k in list(locked_diss.keys()):
            if old_k not in valid_diss_dict:
                locked_diss.pop(old_k, None)

        f2_mat, f1_mat, pair_df = compute_f1_f2_matrix(valid_diss_dict)

        by_form: Dict[str, Dict[str, Any]] = {}
        mdt_rows = []

        for form_name, df_d in valid_diss_dict.items():
            res = fit_all_dissolution_models(df_d)
            by_form[form_name] = res
            best_m = res["best_model_name"]
            if form_name not in locked_diss:
                locked_diss[form_name] = res["models"][best_m]
            else:
                cur_m_name = locked_diss[form_name].get("model_name", best_m)
                locked_diss[form_name] = res["models"].get(cur_m_name, res["models"][best_m])

            mdt_info = res["mdt_info"]
            mdt_rows.append(
                {
                    "Công thức": form_name,
                    "Độ hòa tan tại mẫu cuối (%)": round(mdt_info["F_inf"], 2),
                    "Diện tích phần bù ABC (%·h)": round(mdt_info["ABC"], 2),
                    "Thời gian hòa tan trung bình MDT_vitro (h)": round(mdt_info["MDT_vitro"], 3),
                    "Mô hình tối ưu (AIC nhỏ nhất)": best_m,
                }
            )

        st.session_state["calibration_dissolution_stage"] = {
            "f2_mat": f2_mat,
            "f1_mat": f1_mat,
            "pair_df": pair_df,
            "by_formulation": by_form,
            "mdt_summary_df": pd.DataFrame(mdt_rows),
        }


def render_tab3() -> None:
    ensure_tab3_fitted()

    st.markdown("## 🧪 Phân hệ 3: Mô hình hóa Động học Hòa tan In Vitro")
    st.caption(
        "Phân tích dữ liệu hòa tan *in vitro* của các công thức thuốc, "
        r"tính thời gian hòa tan trung bình $MDT_{\text{vitro}}$, khớp và lựa chọn mô hình động học hòa tan cho IVIVC."
    )
    render_tab3_contextual_quick_bar()

    form_names = list(st.session_state["df_diss_dict"].keys())
    left_col, right_col = st.columns([0.42, 0.58], gap="medium")

    with left_col:
        st.markdown("#### 📋 Bảng dữ liệu Hòa tan In Vitro (% Hòa tan)")
        render_tab3_input_contextual_popover()
        btn_c1, btn_c2 = st.columns(2)
        with btn_c1:
            if st.button("🔄 Nạp dữ liệu mẫu hòa tan", key="btn_demo_tab3", width="stretch", help="Nạp dữ liệu thử nghiệm độ hòa tan in vitro mẫu chuẩn cho các công thức."):
                st.session_state["df_diss_dict"] = get_demo_dissolution_dict()
                for fk in st.session_state["df_diss_dict"]:
                    bump_editor_version(f"editor_tab3_diss_{fk}")
                st.session_state["calibration_dissolution_stage"] = None
                st.session_state["locked_diss_models"] = {}
                ensure_tab3_fitted()
                st.rerun()
        with btn_c2:
            if st.button("🚀 Tính MDT & Khớp Mô hình", key="btn_fit_tab3", type="primary", width="stretch", help=r"Tính toán thời gian hòa tan trung bình $MDT_{\text{vitro}}$ theo diện tích phần bù ABC và khớp đồng thời 6 phương trình động học hòa tan."):
                st.session_state["calibration_dissolution_stage"] = None
                ensure_tab3_fitted()
                st.toast("Đã tính thời gian hòa tan trung bình (MDT) và khớp các mô hình hòa tan!", icon="✅")

        def _on_diss_commit():
            st.session_state["calibration_dissolution_stage"] = None
            st.session_state["locked_diss_models"] = {}

        diss_tabs = st.tabs(form_names)
        for idx, f_name in enumerate(form_names):
            with diss_tabs[idx]:
                render_persistent_editor(
                    state_df_key="df_diss_dict",
                    dict_subkey=f_name,
                    editor_key=f"editor_tab3_diss_{f_name}",
                    column_config={
                        "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", help="Thời điểm lấy mẫu hòa tan in vitro (h).", format="%.2f", min_value=0.0),
                        "% Hòa tan": st.column_config.NumberColumn("% Hòa tan (%)", help="Phần trăm dược chất hòa tan vào môi trường thử nghiệm so với hàm lượng nhãn (%).", format="%.2f", min_value=0.0, max_value=110.0),
                    },
                    height=300,
                    enable_upload=True,
                    upload_key=f"upload_tab3_diss_{f_name}",
                    apply_upload_key=f"apply_tab3_diss_{f_name}",
                    upload_help=f"Tệp tải lên cho {f_name} gồm 2 cột: Thời gian (h) và % Hòa tan (%)",
                    min_rows=3,
                    on_commit=_on_diss_commit,
                )

    diss_stage = st.session_state.get("calibration_dissolution_stage")
    if diss_stage is None:
        with right_col:
            st.info("ℹ️ Bảng hòa tan đang trống hoặc chưa được khớp mô hình. Hãy nhập dữ liệu ở bảng bên trái hoặc nhấn 'Nạp dữ liệu mẫu hòa tan'.")
        return
    by_form = diss_stage["by_formulation"]
    locked_diss = st.session_state.get("locked_diss_models", {})
    fitted_forms = [f for f in form_names if f in by_form and f in locked_diss]
    if not fitted_forms:
        with right_col:
            st.info("ℹ️ Chưa có công thức nào đủ tối thiểu 3 điểm hòa tan hợp lệ để khớp mô hình.")
        return
    skipped_forms = [f for f in form_names if f not in fitted_forms]

    with right_col:
        st.markdown("#### 📈 Đồ thị Đường cong Hòa tan In Vitro & Đường khớp Mô hình")
        fig_diss = go.Figure()
        palette = ["#2563eb", "#059669", "#dc2626", "#9333ea", "#d97706"]

        for i, f_name in enumerate(fitted_forms):
            col_hex = palette[i % len(palette)]
            df_d = st.session_state["df_diss_dict"][f_name].dropna()
            locked_m = st.session_state["locked_diss_models"][f_name]

            fig_diss.add_trace(
                go.Scatter(
                    x=df_d.iloc[:, 0],
                    y=df_d.iloc[:, 1],
                    mode="markers",
                    name=f"{f_name} (Thực nghiệm)",
                    marker=dict(size=8, color=col_hex, symbol="circle"),
                )
            )
            fig_diss.add_trace(
                go.Scatter(
                    x=locked_m["t_smooth"],
                    y=locked_m["f_smooth"],
                    mode="lines",
                    name=f"{f_name} ({locked_m['model_name']})",
                    line=dict(color=col_hex, width=2.5),
                )
            )

        fig_diss.update_xaxes(title_text="Thời gian t<sub>vitro</sub> (h)")
        fig_diss.update_yaxes(title_text="Phần trăm hòa tan %F<sub>diss</sub> (%)", range=[0, 105])
        style_plotly_figure(fig_diss, height=400, legend_y=-0.22, bottom_margin=75)
        report_plot("Hồ sơ và thời gian hòa tan", "Đường cong hòa tan quan sát", fig_diss, width="stretch")
        if skipped_forms:
            st.info(
                f"ℹ️ Các công thức chưa đủ tối thiểu 3 mốc hòa tan hợp lệ đã được tạm bỏ qua khi khớp mô hình: "
                f"{', '.join(skipped_forms)}."
            )

    st.divider()

    t3_hdr1, t3_hdr2, t3_hdr3 = st.columns([0.54, 0.24, 0.22], vertical_alignment="bottom")
    with t3_hdr1:
        st.markdown(r"#### ⏱️ 1. Thời gian Hòa tan Trung bình ($MDT_{\mathrm{vitro}}$ – Phương pháp Diện tích ABC)")
    with t3_hdr2:
        render_table_glossary_popover(
            diss_stage["mdt_summary_df"].columns,
            title="ℹ️ Chú thích tiêu đề cột & thuật ngữ Bảng MDT In Vitro",
            button_label="ℹ️ Chú thích tiêu đề cột & thuật ngữ",
            key="pop_tab3_mdt",
        )
    with t3_hdr3:
        render_tab3_mdt_contextual_popover()
    st.caption(r"Giá trị $MDT_{\text{vitro}}$ được tự động truyền sang **Phân hệ 4 (Mức B — Level B Correlation)**.")
    report_dataframe(
        "Hồ sơ và thời gian hòa tan", "Thời gian hòa tan trung bình",
        diss_stage["mdt_summary_df"],
        column_config=get_column_config(diss_stage["mdt_summary_df"].columns),
        width="stretch",
        hide_index=True,
    )

    st.divider()

    m_hdr1, m_hdr2 = st.columns([0.65, 0.35], vertical_alignment="bottom")
    with m_hdr1:
        st.markdown("#### 🏆 2. Bảng Xếp hạng Mô hình Động học Hòa tan & Chọn Hàm Đại diện cho Phân hệ 4")
    with m_hdr2:
        render_tab3_models_contextual_popover()
    sel_col1, sel_col2 = st.columns([0.36, 0.64], gap="medium")

    with sel_col1:
        if st.session_state.get("ui_tab3_inspect_form") not in fitted_forms:
            st.session_state.pop("ui_tab3_inspect_form", None)
            ui_saved_t3 = st.session_state.get("_ui_values")
            if isinstance(ui_saved_t3, dict):
                ui_saved_t3.pop("ui_tab3_inspect_form", None)
        inspect_form = st.selectbox(
            "Chọn công thức để xem bảng xếp hạng 6 mô hình:",
            options=fitted_forms,
            key="ui_tab3_inspect_form",
            help="Chọn công thức để xem bảng xếp hạng chi tiết 6 mô hình hòa tan.",
        )
        st.markdown("**Chọn Mô hình Đại diện truyền sang Phân hệ 4 (IVIVC):**")
        for f_name in fitted_forms:
            best_m = by_form[f_name]["best_model_name"]
            cur_locked = st.session_state["locked_diss_models"].get(f_name, {}).get("model_name", best_m)
            idx_m = DISS_MODEL_CHOICES.index(cur_locked) if cur_locked in DISS_MODEL_CHOICES else 0
            chosen_m = st.selectbox(
                f"Mô hình cho [{f_name}] (Tối ưu AIC: {best_m}):",
                options=DISS_MODEL_CHOICES,
                index=idx_m,
                key=f"ui_tab3_lock_model_{f_name}",
                help=f"Chọn mô hình động học hòa tan đại diện cho [{f_name}] để truyền sang Phân hệ 4 xây dựng IVIVC (ưu tiên mô hình có AIC nhỏ nhất: {best_m}).",
            )
            st.session_state["locked_diss_models"][f_name] = by_form[f_name]["models"][chosen_m]

    with sel_col2:
        form_res = by_form[inspect_form]
        rk_df = form_res["ranking_df"]
        best_m_inspect = form_res["best_model_name"]

        def _highlight_best_diss(row):
            if str(row["Mô hình Hòa tan"]) == best_m_inspect:
                return ["background-color: #dcfce7; font-weight: 600; color: #14532d"] * len(row)
            return [""] * len(row)

        rk_hdr1, rk_hdr2 = st.columns([0.65, 0.35], vertical_alignment="bottom")
        with rk_hdr1:
            st.markdown(f"**Bảng so sánh 6 mô hình động học trên [{inspect_form}]:**")
        with rk_hdr2:
            render_table_glossary_popover(
                rk_df.columns,
                title="ℹ️ Chú thích các chỉ số Đánh giá Mô hình Hòa tan",
                button_label="ℹ️ Chú thích chỉ số",
                key=f"pop_tab3_rk_{inspect_form}",
            )
        report_dataframe(
            "Khớp mô hình hòa tan", f"Xếp hạng các mô hình động học hòa tan ({inspect_form})",
            rk_df.rename(columns={"R²_adj": "R² hiệu chỉnh"}).style.apply(_highlight_best_diss, axis=1).format(
                {
                    "WSS (SSR)": "{:.4f}",
                    "R²": "{:.5f}",
                    "R² hiệu chỉnh": "{:.5f}",
                    "AIC": "{:.2f}",
                    "BIC": "{:.2f}",
                }
            ),
            column_config=get_column_config(rk_df.columns),
            width="stretch",
            hide_index=True,
        )
        st.warning(
            r"⚠️ **Cảnh báo lý thuyết cho mô hình Korsmeyer-Peppas ($F_{\text{diss}} = k_{\text{KP}} \cdot t^n$):** "
            r"Giả thiết khuếch tán một chiều từ viên nén chỉ nghiệm đúng về mặt cơ chế trong giai đoạn đầu khi **$F_{\text{diss}}(t) \le 60\%$**."
        )

        fig_6m = go.Figure()
        fig_6m.add_trace(
            go.Scatter(
                x=form_res["models"]["Weibull"]["t_obs"],
                y=form_res["models"]["Weibull"]["f_obs"],
                mode="markers",
                name="Thực nghiệm",
                marker=dict(size=8, color="#111827"),
            )
        )
        for m_name in DISS_MODEL_CHOICES:
            m_info = form_res["models"][m_name]
            fig_6m.add_trace(
                go.Scatter(
                    x=m_info["t_smooth"],
                    y=m_info["f_smooth"],
                    mode="lines",
                    name=m_name,
                    line=dict(width=2.5 if m_name == best_m_inspect else 1.6),
                )
            )
        fig_6m.update_xaxes(title_text="Thời gian (h)")
        fig_6m.update_yaxes(title_text="% Hòa tan (%)", range=[0, 108])
        style_plotly_figure(fig_6m, height=340, legend_y=-0.24, bottom_margin=78)
        report_plot("Khớp mô hình hòa tan", "So sánh các đường cong khớp mô hình hòa tan", fig_6m, width="stretch")

    with st.expander(rf"🔍 Xem bảng tính chi tiết từng bước: Thời gian Hòa tan Trung bình $MDT_{{\text{{vitro}}}}$ ({inspect_form} - Hộp trắng Toán học)"):
        render_tab3_whitebox_mdt_guide()
        mdt_info = form_res["mdt_info"]
        st.caption("MDT trong thời gian quan sát. MDT không xác định khi chưa hòa tan hoặc đường tích lũy giảm.")
        if np.isfinite(mdt_info["MDT_vitro"]):
            st.markdown(
                rf"$\text{{ABC}} = {mdt_info['ABC']:.3f}\ \%\cdot\text{{h}}$, $F_{{\text{{cuối}}}} = {mdt_info['F_inf']:.2f}\%$. "
                rf"$MDT = \text{{ABC}} / F_{{\text{{cuối}}}} = {mdt_info['MDT_vitro']:.3f}\text{{ h}}$."
            )
        else:
            st.warning("Loại khỏi hồi quy Level B do MDT không xác định.")
        report_dataframe(
            "Tính thời gian hòa tan trung bình", "Tính thời gian hòa tan trung bình theo từng mốc",
            mdt_info["step_df"],
            column_config=get_column_config(mdt_info["step_df"].columns),
            width="stretch",
            hide_index=True,
        )

    with st.expander(r"📊 3. Ma trận Tương đồng Hòa tan $f_1 / f_2$ (So sánh từng cặp công thức theo US FDA & EMA)", expanded=False):
        pair_df = diss_stage.get("pair_df")
        if pair_df is not None and not pair_df.empty:
            f_hdr1, f_hdr2, f_hdr3 = st.columns([0.52, 0.24, 0.24], vertical_alignment="center")
            with f_hdr1:
                st.caption(r"Tiêu chuẩn tương đồng FDA/EMA: $f_2 \ge 50$ ($50 - 100$) VÀ $f_1 \le 15\%$ ($0 - 15\%$).")
            with f_hdr2:
                render_table_glossary_popover(
                    pair_df.columns,
                    title=r"ℹ️ Chú thích Tiêu chí Đánh giá Tương đồng $f_1 / f_2$",
                    button_label=r"ℹ️ Chú thích tiêu chí $f_1/f_2$",
                    key="pop_tab3_f1f2",
                )
            with f_hdr3:
                render_tab3_f1f2_contextual_popover()
            report_dataframe(
                "So sánh hồ sơ hòa tan", "Hệ số f1 và f2 theo từng cặp công thức",
                pair_df,
                column_config=get_column_config(pair_df.columns),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info(r"Cần tối thiểu 2 công thức hòa tan để tính ma trận $f_1/f_2$.")
