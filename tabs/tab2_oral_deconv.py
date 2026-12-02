"""
Phân hệ 2 (Tab 2): Dược động học Đường uống (NCA & Mô hình Ngăn) và Giải chập (Deconvolution).
Hỗ trợ quản lý nhiều công thức giải phóng khác nhau (Chậm, Trung bình, Nhanh),
tính thông số NCA, sinh khả dụng tuyệt đối F, khớp mô hình ngăn đường uống và chạy đồng thời
3 phương pháp giải chập: Wagner-Nelson, Loo-Riegelman (Proost 1985) và Giải chập Số học Volterra.
"""

from typing import Dict, Any
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from components.tab2_help_content import (
    render_tab2_contextual_quick_bar,
    render_tab2_deconv_contextual_popover,
    render_tab2_input_contextual_popover,
    render_tab2_nca_contextual_popover,
    render_tab2_whitebox_contextual_guide,
)
from components.table_glossary import get_column_config, render_table_glossary_popover
from core.deconvolution import run_all_deconvolutions_for_formulation
from core.metrics import compute_nca_parameters
from core.pk_models import fit_oral_compartmental_model
from core.state_manager import bump_editor_version
from data.sample_datasets import get_demo_oral_dict, get_demo_dissolution_dict
from tabs.tab1_iv_reference import ensure_tab1_fitted


DECONV_METHODS = [
    "Loo-Riegelman (2 ngăn - Proost 1985)",
    "Giải chập Số học (Volterra - Tikhonov)",
    "Wagner-Nelson (1 ngăn)",
    "Wagner-Nelson hiệu chỉnh (Modified W-N)",
]


@calculation('oral', memo=False)
def ensure_tab2_calculated() -> None:
    """Đảm bảo kết quả NCA và Giải chập cho tất cả công thức đường uống đã được tính toán."""
    ensure_tab1_fitted()
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_uir is None:
        return
    df_oral_dict = st.session_state.get("df_oral_dict", {})
    if not df_oral_dict:
        return

    valid_forms = []
    for f_name, df_o in df_oral_dict.items():
        if df_o is None:
            continue
        try:
            df_clean = df_o.dropna().astype(float)
            if len(df_clean) >= 3:
                valid_forms.append(f_name)
        except Exception:
            pass
    if not valid_forms:
        st.session_state["oral_nca_stage"] = None
        st.session_state["deconv_stage"] = None
        return

    pk_iv = locked_uir["pk_params"]
    auc_inf_iv = float(pk_iv["AUC_0_inf"])
    dose_iv = float(locked_uir["dose"])

    if st.session_state.get("oral_nca_stage") is None or st.session_state.get("deconv_stage") is None:
        doses_dict: Dict[str, float] = st.session_state.get("oral_doses_dict", {})
        tik_lam = float(st.session_state.get("deconv_tikhonov_lambda", 0.02))
        mod_wn_mode = str(st.session_state.get("mod_wn_mode", "plateau_fat"))
        mod_wn_vmax = st.session_state.get("mod_wn_vmax")
        mod_wn_km = st.session_state.get("mod_wn_km")

        nca_by_form: Dict[str, Dict[str, Any]] = {}
        deconv_by_form: Dict[str, Dict[str, Dict[str, Any]]] = {}
        nca_rows = []

        for form_name in valid_forms:
            df_o = df_oral_dict[form_name]
            d_oral = float(doses_dict.get(form_name, 100.0))
            df_clean = df_o.dropna().astype(float)
            t = df_clean.iloc[:, 0].to_numpy(dtype=float)
            c = df_clean.iloc[:, 1].to_numpy(dtype=float)
            if (len(t) < 3 or not np.all(np.isfinite(t)) or not np.all(np.isfinite(c)) or
                    np.any(t < 0) or np.any(c < 0) or len(np.unique(t)) != len(t)):
                continue

            try:
                nca_res = compute_nca_parameters(
                    t=t,
                    c=c,
                    dose=d_oral,
                    lloq=st.session_state.get("oral_lloq", 0.0),
                    auc_inf_iv=auc_inf_iv,
                    dose_iv=dose_iv,
                )
            except Exception:
                continue

            nca_by_form[form_name] = nca_res

            nca_rows.append(
                {
                    "Công thức Đường uống": form_name,
                    "Liều D_oral (mg)": d_oral,
                    "Cmax (mg/L)": nca_res["Cmax"],
                    "Tmax (h)": nca_res["Tmax"],
                    "λz (h⁻¹)": nca_res["lambda_z"],
                    "t1/2 (h)": nca_res["t_half"],
                    "AUC_0-t (mg·h/L)": nca_res["AUC_0_t"],
                    "AUC_0-∞ (mg·h/L)": nca_res["AUC_0_inf"],
                    "%AUC ngoại suy (%)": nca_res["pct_AUC_extrap"],
                    "AUMC_0-∞ (mg·h²/L)": nca_res["AUMC_0_inf"],
                    "MRT_oral (h)": nca_res["MRT"],
                    "Sinh khả dụng tuyệt đối F": nca_res["F"],
                    "F (%)": nca_res["F"] * 100.0,
                }
            )

            try:
                deconv_by_form[form_name] = run_all_deconvolutions_for_formulation(
                    df_oral=pd.DataFrame(dict(t=nca_res["t_calc"], c=nca_res["c_calc"])),
                    dose_oral=d_oral,
                    locked_uir_model=locked_uir,
                    nca_res=nca_res,
                    tikhonov_lambda=tik_lam,
                    mod_wn_mode=mod_wn_mode,
                    mod_wn_vmax=mod_wn_vmax,
                    mod_wn_km=mod_wn_km,
                )
            except Exception:
                pass

        if nca_rows:
            st.session_state["oral_nca_stage"] = {
                "by_formulation": nca_by_form,
                "summary_df": pd.DataFrame(nca_rows),
            }
            st.session_state["deconv_stage"] = deconv_by_form
        else:
            st.session_state["oral_nca_stage"] = None
            st.session_state["deconv_stage"] = None


def render_tab2() -> None:
    st.session_state["oral_lloq"] = st.number_input(
        "LLOQ huyết tương cho NCA và thẩm định (mg/L)", min_value=0.0,
        value=float(st.session_state.get("oral_lloq", 0.0)), format="%.6f",
        help="Mẫu trước liều và mẫu dưới LLOQ giữa hồ sơ được tính bằng 0. AUC kết thúc tại mẫu dương cuối cùng đạt LLOQ.",
    )
    ensure_tab2_calculated()

    st.markdown("## 💊 Phân hệ 2: Dược động học Đường uống (NCA, Mô hình Ngăn) & Giải chập (Deconvolution)")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_uir is None:
        st.warning("⚠️ Chưa có mô hình tham chiếu UIR từ Phân hệ 1. Hãy nhập liệu và hoàn tất phân tích ở Phân hệ 1 trước khi thực hiện Giải chập.")
        return
    pk_iv = locked_uir["pk_params"]
    st.info(
        f"**Tham chiếu Hệ thống từ Phân hệ 1 đang áp dụng:** {locked_uir['model_name']} | "
        f"$V_c = {pk_iv['Vc']:.2f}\\text{{ L}}$, $k_{{10}} = {pk_iv['k10']:.4f}\\text{{ h}}^{{-1}}$, "
        f"$k_{{12}} = {pk_iv['k12']:.4f}\\text{{ h}}^{{-1}}$, $k_{{21}} = {pk_iv['k21']:.4f}\\text{{ h}}^{{-1}}$, "
        f"$AUC_{{0-\\infty,IV}} = {pk_iv['AUC_0_inf']:.2f}\\text{{ mg}}\\cdot\\text{{h/L}}$."
    )
    render_tab2_contextual_quick_bar()

    with st.expander("⚙️ Quản lý Danh sách Công thức Thuốc (Thêm / Xóa Công thức)", expanded=False):
        m_col1, m_col2, m_col3 = st.columns([1.4, 1.4, 1.0], vertical_alignment="bottom")
        with m_col1:
            new_form_name = st.text_input("Tên công thức mới cần thêm:", value="Công thức D (Thử nghiệm)", key="ui_tab2_new_name", help="Nhập tên dạng thuốc hoặc công thức đường uống mới (ví dụ: Công thức D, Lô Nghiên cứu...).")
            if st.button("➕ Thêm công thức mới", key="btn_add_form_tab2", help="Thêm công thức mới vào danh mục quản lý đồng bộ cả đường uống và hòa tan."):
                if new_form_name and new_form_name not in st.session_state["df_oral_dict"]:
                    base_oral = list(st.session_state["df_oral_dict"].values())[0].copy()
                    st.session_state["df_oral_dict"][new_form_name] = base_oral
                    st.session_state["oral_doses_dict"][new_form_name] = 100.0
                    if new_form_name not in st.session_state["df_diss_dict"]:
                        base_diss = list(st.session_state["df_diss_dict"].values())[0].copy()
                        st.session_state["df_diss_dict"][new_form_name] = base_diss
                    st.session_state["oral_nca_stage"] = None
                    st.session_state["deconv_stage"] = None
                    st.session_state["calibration_dissolution_stage"] = None
                    ensure_tab2_calculated()
                    st.rerun()
        with m_col2:
            existing_forms = list(st.session_state["df_oral_dict"].keys())
            del_form_name = st.selectbox(
                "Chọn công thức cần xóa:",
                options=existing_forms,
                key="ui_tab2_del_name",
                help="Chọn công thức cần xóa khỏi dự án (duy trì tối thiểu 1 công thức; lưu ý 1 công thức chỉ xây dựng được IVIVC Mức A thăm dò, Mức B/C/D cần ≥ 2 công thức).",
            )
            if st.button("🗑️ Xóa công thức đã chọn", key="btn_del_form_tab2", disabled=(len(existing_forms) <= 1), help="Xóa công thức đã chọn khỏi toàn bộ các phân hệ."):
                if len(existing_forms) > 1 and del_form_name in st.session_state["df_oral_dict"]:
                    st.session_state["df_oral_dict"].pop(del_form_name, None)
                    st.session_state["oral_doses_dict"].pop(del_form_name, None)
                    st.session_state["df_diss_dict"].pop(del_form_name, None)
                    if isinstance(st.session_state.get("locked_diss_models"), dict):
                        st.session_state["locked_diss_models"].pop(del_form_name, None)
                    rem_forms = [
                        f for f in st.session_state.get("ivivc_selected_formulations", [])
                        if f != del_form_name and f in st.session_state["df_oral_dict"]
                    ]
                    if not rem_forms:
                        rem_forms = list(st.session_state["df_oral_dict"].keys())
                    st.session_state["ivivc_selected_formulations"] = rem_forms

                    ui_saved = st.session_state.get("_ui_values", {})
                    for wk in (
                        "ui_tab2_del_name",
                        "ui_tab2_comp_form",
                        "ui_tab2_compare_form",
                        "ui_tab2_wb_form",
                        "ui_tab3_inspect_form",
                        "ui_tab4_sel_forms",
                        "ui_tab5_wb_int",
                        "ui_tab6_ref_form",
                    ):
                        st.session_state.pop(wk, None)
                        if isinstance(ui_saved, dict):
                            ui_saved.pop(wk, None)

                    for stg_k in (
                        "oral_nca_stage",
                        "deconv_stage",
                        "calibration_dissolution_stage",
                        "ivivc_stage",
                        "locked_ivivc_model",
                        "validation_internal_stage",
                        "validation_external_stage",
                        "tab6_single_dose_stage",
                        "tab6_multi_dose_stage",
                        "tab6_safe_space_stage",
                    ):
                        st.session_state[stg_k] = None
                    ensure_tab2_calculated()
                    st.rerun()
        with m_col3:
            if st.button("🔄 Nạp lại 3 công thức mẫu", key="btn_reset_tab2", width="stretch", help="Nạp lại 3 công thức mẫu chuẩn: Chậm (Slow), Trung bình (Medium), Nhanh (Fast)."):
                st.session_state["df_oral_dict"] = get_demo_oral_dict()
                st.session_state["df_diss_dict"] = get_demo_dissolution_dict()
                st.session_state["oral_doses_dict"] = {k: 100.0 for k in st.session_state["df_oral_dict"]}
                for fk in st.session_state["df_oral_dict"]:
                    bump_editor_version(f"editor_tab2_oral_{fk}")
                st.session_state["oral_nca_stage"] = None
                st.session_state["deconv_stage"] = None
                ensure_tab2_calculated()
                st.rerun()

    form_names = list(st.session_state["df_oral_dict"].keys())
    in_col, plot_col = st.columns([0.42, 0.58], gap="medium")

    with in_col:
        st.markdown(r"#### 📋 Bảng dữ liệu $C_{\mathrm{plasma}}(t)$ theo từng Công thức")
        render_tab2_input_contextual_popover()
        form_tabs = st.tabs(form_names)
        for idx, f_name in enumerate(form_names):
            with form_tabs[idx]:
                d_val = st.number_input(
                    rf"Liều uống $D_{{\text{{oral}}}}$ (mg) - {f_name}:",
                    min_value=0.1,
                    value=float(st.session_state["oral_doses_dict"].get(f_name, 100.0)),
                    step=10.0,
                    key=f"ui_tab2_dose_{f_name}",
                    help=rf"Liều dùng đường uống $D_{{\text{{oral}}}}$ của [{f_name}] (mg). Dùng để tính sinh khả dụng tuyệt đối $F$ và chuẩn hóa % lượng thuốc hấp thu *in vivo*.",
                )
                st.session_state["oral_doses_dict"][f_name] = float(d_val)

                def _on_oral_commit():
                    st.session_state["oral_nca_stage"] = None
                    st.session_state["deconv_stage"] = None
                    st.session_state["oral_comp_fit_stage"] = None

                render_persistent_editor(
                    state_df_key="df_oral_dict",
                    dict_subkey=f_name,
                    editor_key=f"editor_tab2_oral_{f_name}",
                    column_config={
                        "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", help="Thời điểm lấy mẫu máu sau khi uống thuốc (h).", format="%.2f", min_value=0.0),
                        "Nồng độ (mg/L)": st.column_config.NumberColumn("Nồng độ (mg/L)", help="Nồng độ dược chất trong huyết tương (mg/L).", format="%.4f", min_value=0.0),
                    },
                    height=275,
                    enable_upload=True,
                    upload_key=f"upload_tab2_oral_{f_name}",
                    apply_upload_key=f"apply_tab2_oral_{f_name}",
                    upload_help=f"Tệp tải lên cho {f_name} gồm 2 cột: Thời gian (h) và Nồng độ (mg/L)",
                    min_rows=3,
                    on_commit=_on_oral_commit,
                )

        if st.button("🚀 Cập nhật NCA & Giải chập", key="btn_calc_tab2", type="primary", width="stretch", help="Thực hiện tính toán lại toàn bộ thông số Dược động học không ngăn (NCA) và chạy đồng thời 3 phương pháp giải chập cho tất cả công thức."):
            st.session_state["oral_nca_stage"] = None
            st.session_state["deconv_stage"] = None
            ensure_tab2_calculated()
            st.toast("Đã cập nhật kết quả NCA và Giải chập cho tất cả công thức!", icon="✅")

    with plot_col:
        st.markdown(r"#### 📈 Đồ thị Nồng độ Huyết tương Đường uống $C_{\mathrm{oral}}(t)$")
        has_any_data = any(len(st.session_state["df_oral_dict"][f].dropna()) > 0 for f in form_names if f in st.session_state["df_oral_dict"])
        if not has_any_data:
            st.info("ℹ️ Nhập số liệu nồng độ - thời gian ở bảng bên trái để hiển thị đồ thị $C_{\\mathrm{oral}}(t)$.")
        else:
            fig_oral = make_subplots(
                rows=1,
                cols=2,
                subplot_titles=("Thang Tuyến tính (Linear)", "Thang Bán Lôgarit (Semi-log)"),
                horizontal_spacing=0.14,
            )
            palette = ["#2563eb", "#059669", "#dc2626", "#9333ea", "#d97706"]
            for i, f_name in enumerate(form_names):
                df_o = st.session_state["df_oral_dict"][f_name].dropna()
                if len(df_o) == 0:
                    continue
                t_v = df_o.iloc[:, 0].to_numpy(dtype=float)
                c_v = df_o.iloc[:, 1].to_numpy(dtype=float)
                col_hex = palette[i % len(palette)]
                fig_oral.add_trace(
                    go.Scatter(x=t_v, y=c_v, mode="lines+markers", name=f_name, line=dict(color=col_hex, width=2.4), marker=dict(size=6)),
                    row=1,
                    col=1,
                )
                mask_pos = c_v > 0
                if np.any(mask_pos):
                    fig_oral.add_trace(
                        go.Scatter(
                            x=t_v[mask_pos],
                            y=c_v[mask_pos],
                            mode="lines+markers",
                            name=f_name,
                            line=dict(color=col_hex, width=2.4),
                            marker=dict(size=6),
                            showlegend=False,
                        ),
                        row=1,
                        col=2,
                    )

            fig_oral.update_yaxes(type="log", row=1, col=2)
            fig_oral.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
            fig_oral.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
            fig_oral.update_yaxes(title_text="C<sub>plasma</sub> (mg/L)", row=1, col=1)
            fig_oral.update_yaxes(title_text="log<sub>10</sub> C<sub>plasma</sub> (mg/L)", row=1, col=2)
            style_plotly_figure(fig_oral, height=400, legend_y=-0.22, bottom_margin=72)
            report_plot("Phân tích dược động học", "Hồ sơ nồng độ đường uống", fig_oral, width="stretch")

    st.divider()

    nca_stage = st.session_state.get("oral_nca_stage")
    deconv_stage = st.session_state.get("deconv_stage")

    if nca_stage is None or deconv_stage is None or not nca_stage.get("by_formulation"):
        st.info(
            "ℹ️ Bảng dữ liệu nồng độ đường uống đang trống hoặc chưa đủ tối thiểu 3 điểm lấy mẫu hợp lệ. "
            "Vui lòng nhập liệu ở bảng bên trái (hoặc nhấn '🔄 Nạp lại 3 công thức mẫu') rồi nhấn '🚀 Cập nhật NCA & Giải chập'."
        )
        return

    # --- PHẦN 2.1: PHÂN TÍCH KHÔNG NGĂN (NCA) & MÔ HÌNH HÓA NGĂN ĐƯỜNG UỐNG ---
    nca_summary_df = nca_stage["summary_df"]
    nca_hdr1, nca_hdr2, nca_hdr3 = st.columns([0.56, 0.24, 0.20], vertical_alignment="bottom")
    with nca_hdr1:
        st.markdown("### 📊 Phần 2.1: Phân tích Dược động học Không ngăn (NCA) & Mô hình Ngăn Đường uống")
    with nca_hdr2:
        render_table_glossary_popover(
            nca_summary_df.columns,
            title="ℹ️ Chú thích tiêu đề cột & thuật ngữ Bảng Tổng hợp NCA",
            button_label="ℹ️ Chú thích tiêu đề cột & thuật ngữ",
            key="pop_tab2_nca",
        )
    with nca_hdr3:
        render_tab2_nca_contextual_popover()

    locked_uir_cur = st.session_state.get("locked_uir_model", {})
    is_rel_ref = bool(
        locked_uir_cur.get("is_relative_f", False)
        or locked_uir_cur.get("pk_params", {}).get("is_relative_f", False)
        or "Oral" in str(locked_uir_cur.get("route", ""))
        or "Dung dịch" in str(locked_uir_cur.get("route", ""))
    )
    disp_nca_df = nca_summary_df.rename(
        columns=(
            {
                "Sinh khả dụng tuyệt đối F": "Sinh khả dụng tương đối F_rel",
                "F (%)": "F_rel (%)",
            }
            if is_rel_ref
            else {}
        )
    )
    f_col_disp = "Sinh khả dụng tương đối F_rel" if is_rel_ref else "Sinh khả dụng tuyệt đối F"
    f_pct_col_disp = "F_rel (%)" if is_rel_ref else "F (%)"
    if is_rel_ref:
        st.info("ℹ️ Dữ liệu tham chiếu ở Phân hệ 1 là **Dung dịch uống**: các giá trị sinh khả dụng bên dưới là **Sinh khả dụng tương đối ($F_{\\text{rel}}$)** so với dung dịch tham chiếu.")
    report_dataframe(
        "Phân tích dược động học", "Thông số dược động học không ngăn",
        disp_nca_df.style.format(
            {
                "Liều D_oral (mg)": "{:.1f}",
                "Cmax (mg/L)": "{:.4f}",
                "Tmax (h)": "{:.2f}",
                "λz (h⁻¹)": "{:.4f}",
                "t1/2 (h)": "{:.2f}",
                "AUC_0-t (mg·h/L)": "{:.3f}",
                "AUC_0-∞ (mg·h/L)": "{:.3f}",
                "%AUC ngoại suy (%)": "{:.2f}%",
                "AUMC_0-∞ (mg·h²/L)": "{:.2f}",
                "MRT_oral (h)": "{:.2f}",
                f_col_disp: "{:.4f}",
                f_pct_col_disp: "{:.2f}%",
            }
        ),
        column_config=get_column_config(disp_nca_df.columns),
        width="stretch",
        hide_index=True,
    )

    with st.expander(r"🧪 Khớp Mô hình Dược động học Ngăn Đường uống (1, 2, 3 ngăn Hấp thu Bậc 1 $\pm\ T_{\text{lag}}$)", expanded=False):
        oc1, oc2, oc3, oc4 = st.columns([1.3, 1.1, 0.9, 1.0], vertical_alignment="bottom")
        with oc1:
            sel_form_comp = st.selectbox("Chọn công thức:", options=form_names, key="ui_tab2_comp_form", help="Chọn công thức cần khớp mô hình ngăn đường uống.")
        with oc2:
            sel_n_comp_oral = st.selectbox("Số ngăn phân bố:", options=[1, 2, 3], index=1, format_func=lambda x: f"Mô hình {x} ngăn hấp thu bậc 1", key="ui_tab2_oral_ncomp", help="Số ngăn phân bố cho mô hình đường uống (1, 2 hoặc 3 ngăn có hấp thu bậc 1).")
        with oc3:
            use_tlag_oral = st.checkbox(r"Có thời gian trễ hấp thu ($T_{\text{lag}}$)", value=True, key="ui_tab2_oral_tlag", help=r"Thời gian trễ hấp thu $T_{\text{lag}}$ (h). Khoảng thời gian từ lúc uống đến khi thuốc bắt đầu xuất hiện trong máu.")
        with oc4:
            run_oral_fit = st.button("Khớp Mô hình Ngăn", key="btn_fit_oral_comp", type="secondary", width="stretch", help=r"Khớp mô hình ngăn đường uống để ước lượng hằng số tốc độ hấp thu $k_a$ và thời gian trễ $T_{\text{lag}}$.")

        df_target = st.session_state["df_oral_dict"].get(sel_form_comp)
        if df_target is None or len(df_target.dropna()) < 4:
            st.warning(f"⚠️ Công thức {sel_form_comp} cần tối thiểu 4 điểm dữ liệu hợp lệ để khớp mô hình ngăn.")
        else:
            fit_key = f"{sel_form_comp}_{sel_n_comp_oral}_{use_tlag_oral}"
            if run_oral_fit or fit_key not in st.session_state["oral_comp_fit_stage"]:
                df_clean = df_target.dropna().astype(float)
                st.session_state["oral_comp_fit_stage"][fit_key] = fit_oral_compartmental_model(
                    df_clean.iloc[:, 0].to_numpy(dtype=float),
                    df_clean.iloc[:, 1].to_numpy(dtype=float),
                    n_comp=int(sel_n_comp_oral),
                    use_tlag=bool(use_tlag_oral),
                )

            o_fit = st.session_state["oral_comp_fit_stage"].get(fit_key)
            if o_fit:
                og = o_fit["gof"]
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Hằng số hấp thu $k_a$", f"{o_fit['ka']:.4f} h⁻¹")
                m2.metric(r"Thời gian trễ hấp thu $T_{\text{lag}}$", f"{o_fit['Tlag']:.3f} h")
                m3.metric("Hệ số xác định $R^2$", f"{og['R2']:.4f}")
                m4.metric(r"$R^2$ hiệu chỉnh", f"{og['R2_adj']:.4f}")
                m5.metric("Tiêu chuẩn AIC", f"{og['AIC']:.2f}")

                fig_ofit = go.Figure()
                fig_ofit.add_trace(go.Scatter(x=o_fit["t_obs"], y=o_fit["c_obs"], mode="markers", name="Thực nghiệm", marker=dict(size=8, color="#111827")))
                fig_ofit.add_trace(go.Scatter(x=o_fit["t_smooth"], y=o_fit["c_smooth"], mode="lines", name=f"Đường khớp {sel_n_comp_oral} ngăn", line=dict(color="#2563eb", width=2.5)))
                fig_ofit.update_xaxes(title_text="Thời gian (h)")
                fig_ofit.update_yaxes(title_text="Nồng độ (mg/L)")
                style_plotly_figure(fig_ofit, height=320, legend_y=-0.22, bottom_margin=65)
                report_plot("Phân tích dược động học", "Nồng độ quan sát và nồng độ khớp mô hình đường uống", fig_ofit, width="stretch")

    st.divider()

    # --- PHẦN 2.2: GIẢI CHẬP (DECONVOLUTION) XÁC ĐỊNH ĐỘNG HỌC HẤP THU IN VIVO ---
    d_hdr1, d_hdr2 = st.columns([0.65, 0.35], vertical_alignment="bottom")
    with d_hdr1:
        st.markdown("### 🔄 Phần 2.2: Giải chập (Deconvolution) Xác định Động học Hấp thu In Vivo")
    with d_hdr2:
        render_tab2_deconv_contextual_popover()
    st.caption(
        "So sánh đồng thời 4 phương pháp: **Wagner-Nelson** (1 ngăn), **Wagner-Nelson hiệu chỉnh** (Modified W-N), "
        "**Loo-Riegelman** (2 ngăn - công thức hình thang chính xác Proost 1985), "
        "và **Giải chập Số học** (Phương trình tích phân Volterra bậc thang có điều chuẩn Tikhonov)."
    )

    dc1, dc2, dc3 = st.columns([1.35, 1.1, 1.2], vertical_alignment="bottom")
    with dc1:
        cur_dm = st.session_state.get("selected_deconv_method", DECONV_METHODS[0])
        dm_idx = DECONV_METHODS.index(cur_dm) if cur_dm in DECONV_METHODS else 0
        sel_dm = st.selectbox(
            "Phương pháp Giải chập chính thức truyền sang Phân hệ 4 (IVIVC):",
            options=DECONV_METHODS,
            index=dm_idx,
            key="ui_tab2_deconv_method",
            help=r"Phương pháp giải chập chính thức để suy ra phân số hấp thu *in vivo* $\%F_{\text{abs}}(t)$ truyền sang xây dựng IVIVC ở Phân hệ 4: Loo-Riegelman (2 ngăn), Volterra-Tikhonov (giải chập số học), Wagner-Nelson (1 ngăn), hoặc Wagner-Nelson hiệu chỉnh (Modified W-N).",
        )
        st.session_state["selected_deconv_method"] = sel_dm
        st.session_state["ivivc_deconv_source"] = sel_dm

    with dc2:
        tik_val = st.slider(
            r"Hệ số làm mượt Tikhonov ($\lambda$ - Giải chập số học):",
            min_value=0.0,
            max_value=0.20,
            value=float(st.session_state.get("deconv_tikhonov_lambda", 0.02)),
            step=0.01,
            key="ui_tab2_tikhonov",
            help=r"Hệ số làm mượt Tikhonov $\lambda$ cho giải chập số học Volterra. Giúp triệt tiêu dao động giả tạo và chống tốc độ hấp thu âm do nhiễu số học.",
        )
        if abs(tik_val - float(st.session_state.get("deconv_tikhonov_lambda", 0.02))) > 1e-6:
            st.session_state["deconv_tikhonov_lambda"] = float(tik_val)
            st.session_state["deconv_stage"] = None
            ensure_tab2_calculated()

    active_deconv_forms = [f for f in form_names if f in deconv_stage]
    with dc3:
        comp_idx = active_deconv_forms.index(compare_form) if 'compare_form' in locals() and compare_form in active_deconv_forms else 0
        compare_form = st.selectbox(
            "Chọn công thức để so sánh các phương pháp:",
            options=active_deconv_forms,
            index=comp_idx,
            key="ui_tab2_compare_form",
            help="Chọn công thức cụ thể để soi đồ thị đối chiếu trực tiếp giữa các phương pháp giải chập.",
        )

    with st.expander("⚙️ Cấu hình Tham số cho Phương pháp Wagner-Nelson Hiệu chỉnh", expanded=(sel_dm == "Wagner-Nelson hiệu chỉnh (Modified W-N)")):
        wnc1, wnc2, wnc3 = st.columns([1.5, 1.0, 1.0])
        with wnc1:
            mode_opts = {
                "plateau_fat": "1. Ổn định bình nguyên & Thời gian hấp thu hữu hạn (F.A.T. - Khuyến nghị)",
                "two_compartment_feathering": "2. Cân bằng khối lượng 2 ngăn (Wagner 1974 - Bổ sung mô sâu Xp)",
                "michaelis_menten": "3. Thải trừ phi tuyến bão hòa Michaelis-Menten (Hayashi 2001)",
            }
            cur_mode = st.session_state.get("mod_wn_mode", "plateau_fat")
            sel_mode_idx = list(mode_opts.keys()).index(cur_mode) if cur_mode in mode_opts else 0
            sel_mode = st.selectbox(
                "Cơ chế hiệu chỉnh Wagner-Nelson:",
                options=list(mode_opts.keys()),
                index=sel_mode_idx,
                format_func=lambda k: mode_opts[k],
                key="ui_mod_wn_mode",
                help=r"Chọn cơ chế hiệu chỉnh cho Wagner-Nelson: Ổn định bình nguyên F.A.T. (chống drift và khử ngoại suy đuôi), 2 ngăn vi mô (bổ sung $X_p$ không cần IV), hoặc Thải trừ bão hòa Michaelis-Menten.",
            )
            if sel_mode != cur_mode:
                st.session_state["mod_wn_mode"] = sel_mode
                st.session_state["deconv_stage"] = None
                ensure_tab2_calculated()

        with wnc2:
            if sel_mode == "michaelis_menten":
                cur_vmax = float(st.session_state.get("mod_wn_vmax", 15.0))
                val_vmax = st.number_input(
                    r"Tốc độ tối đa $V_{\max}$ (mg/h):",
                    min_value=0.1,
                    value=cur_vmax,
                    step=1.0,
                    key="ui_mod_wn_vmax",
                    help=r"Tốc độ thải trừ tối đa của enzym/chuyển hóa $V_{\max}$ (mg/h).",
                )
                if abs(val_vmax - cur_vmax) > 1e-4:
                    st.session_state["mod_wn_vmax"] = float(val_vmax)
                    st.session_state["deconv_stage"] = None
                    ensure_tab2_calculated()
            else:
                st.info("ℹ️ Chế độ này tự động tính toán dựa trên thông số dược động học và nồng độ quan sát.")

        with wnc3:
            if sel_mode == "michaelis_menten":
                cur_km = float(st.session_state.get("mod_wn_km", 2.0))
                val_km = st.number_input(
                    "Hằng số Michaelis $K_m$ (mg/L):",
                    min_value=0.01,
                    value=cur_km,
                    step=0.1,
                    key="ui_mod_wn_km",
                    help=r"Nồng độ tại đó tốc độ thải trừ đạt $1/2\,V_{\max}$ (mg/L).",
                )
                if abs(val_km - cur_km) > 1e-4:
                    st.session_state["mod_wn_km"] = float(val_km)
                    st.session_state["deconv_stage"] = None
                    ensure_tab2_calculated()
            elif sel_mode == "plateau_fat":
                st.caption("🛡️ **Bộ lọc F.A.T.:** Tự động xác định thời điểm kết thúc hấp thu trong ống tiêu hóa và khóa bình nguyên tiệm cận 100%, khử hoàn toàn sai số ngoại suy đuôi.")
            elif sel_mode == "two_compartment_feathering":
                st.caption("📐 **Bổ sung Mô sâu $X_p$:** Khôi phục lượng thuốc phân bố sang mô ngoại vi, loại bỏ hiện tượng đánh giá thấp hấp thu giai đoạn đầu.")

    sel_deconv_results = [
        deconv_stage[f][sel_dm]
        for f in active_deconv_forms
        if f in deconv_stage and sel_dm in deconv_stage[f]
    ]
    if sel_dm == "Wagner-Nelson (1 ngăn)" and any(r.get("wn_multicomp_warning") for r in sel_deconv_results):
        st.warning(
            r"⚠️ **Lưu ý giả định 1 ngăn (Wagner-Nelson):** Mô hình tham chiếu là đa ngăn; "
            r"Wagner-Nelson đang dùng $k_e = \lambda_z$ và $V_z = CL/\lambda_z$ (xấp xỉ 1 ngăn). "
            r"Khuyến nghị ưu tiên **Loo-Riegelman (2 ngăn)** hoặc **Giải chập Số học** để mô tả chính xác pha phân bố."
        )
    if any(r.get("incomplete_absorption_warning") for r in sel_deconv_results):
        st.warning(
            "⚠️ **Cảnh báo hấp thu chưa đạt bình nguyên:** Lượng thuốc hấp thu tích lũy ở 2 khoảng lấy mẫu cuối vẫn tăng >2%; "
            "`%F_abs` chuẩn hóa và `F_estimated` có thể chưa hội tụ hoàn toàn."
        )
    if sel_dm == "Wagner-Nelson hiệu chỉnh (Modified W-N)" and any(r.get("km_is_heuristic_default") for r in sel_deconv_results):
        st.info(
            r"ℹ️ **Tham số Michaelis-Menten mặc định:** Giá trị $V_{\max}$ và $K_m$ đang ước lượng heuristic từ dữ liệu; "
            r"hãy nhập giá trị thực nghiệm nếu có."
        )

    fig_dec_all = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=(
            "1. %F(t) theo Liều (Tiệm cận F×100%)",
            "2. %F<sub>abs</sub>(t) Chuẩn hóa (Tiệm cận 100%)",
            "3. Tốc độ Hấp thu R<sub>in</sub>(t) [mg/h]",
        ),
        horizontal_spacing=0.09,
    )
    for i, f_name in enumerate(active_deconv_forms):
        d_res = deconv_stage[f_name][sel_dm]
        col_hex = palette[i % len(palette)]
        fig_dec_all.add_trace(
            go.Scatter(x=d_res["t"], y=d_res["pct_F"], mode="lines+markers", name=f_name, line=dict(color=col_hex, width=2.3), marker=dict(size=6)),
            row=1,
            col=1,
        )
        fig_dec_all.add_trace(
            go.Scatter(
                x=d_res["t"],
                y=d_res["pct_F_abs"],
                mode="lines+markers",
                name=f_name,
                line=dict(color=col_hex, width=2.3),
                marker=dict(size=6),
                showlegend=False,
            ),
            row=1,
            col=2,
        )
        fig_dec_all.add_trace(
            go.Scatter(
                x=d_res["t"],
                y=d_res["R_in"],
                mode="lines+markers",
                name=f_name,
                line=dict(color=col_hex, width=2.1),
                marker=dict(size=6),
                showlegend=False,
            ),
            row=1,
            col=3,
        )

    fig_dec_all.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
    fig_dec_all.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
    fig_dec_all.update_xaxes(title_text="Thời gian (h)", row=1, col=3)
    fig_dec_all.update_yaxes(title_text="%F(t) (% Liều uống)", row=1, col=1)
    fig_dec_all.update_yaxes(title_text="%F<sub>abs</sub>(t) (%)", row=1, col=2)
    fig_dec_all.update_yaxes(title_text="R<sub>in</sub>(t) (mg/h)", row=1, col=3)
    style_plotly_figure(fig_dec_all, height=390, legend_y=-0.22, bottom_margin=72)
    report_plot("Giải chập", f"Phân số và tốc độ hấp thu ({sel_dm})", fig_dec_all, width="stretch")

    with st.expander(f"🔬 So sánh trực tiếp các Phương pháp Giải chập trên [{compare_form}]", expanded=True):
        fig_cmp = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=(
                f"So sánh %F<sub>abs</sub>(t) ({compare_form})",
                f"So sánh Tốc độ Hấp thu R<sub>in</sub>(t) ({compare_form})",
            ),
            horizontal_spacing=0.12,
        )
        m_colors = {
            "Wagner-Nelson (1 ngăn)": "#f59e0b",
            "Wagner-Nelson hiệu chỉnh (Modified W-N)": "#ec4899",
            "Loo-Riegelman (2 ngăn - Proost 1985)": "#2563eb",
            "Giải chập Số học (Volterra - Tikhonov)": "#059669",
        }
        m_dashes = {
            "Wagner-Nelson (1 ngăn)": "dot",
            "Wagner-Nelson hiệu chỉnh (Modified W-N)": "dashdot",
            "Loo-Riegelman (2 ngăn - Proost 1985)": "solid",
            "Giải chập Số học (Volterra - Tikhonov)": "dash",
        }
        for m_label in DECONV_METHODS:
            mr = deconv_stage[compare_form][m_label]
            fig_cmp.add_trace(
                go.Scatter(
                    x=mr["t"],
                    y=mr["pct_F_abs"],
                    mode="lines+markers",
                    name=m_label,
                    line=dict(color=m_colors[m_label], width=2.4, dash=m_dashes[m_label]),
                    marker=dict(size=6),
                ),
                row=1,
                col=1,
            )
            fig_cmp.add_trace(
                go.Scatter(
                    x=mr["t"],
                    y=mr["R_in"],
                    mode="lines+markers",
                    name=m_label,
                    line=dict(color=m_colors[m_label], width=2.2, dash=m_dashes[m_label]),
                    marker=dict(size=6),
                    showlegend=False,
                ),
                row=1,
                col=2,
            )
        fig_cmp.update_xaxes(title_text="Thời gian (h)", row=1, col=1)
        fig_cmp.update_xaxes(title_text="Thời gian (h)", row=1, col=2)
        fig_cmp.update_yaxes(title_text="%F<sub>abs</sub>(t) (%)", row=1, col=1)
        fig_cmp.update_yaxes(title_text="R<sub>in</sub>(t) (mg/h)", row=1, col=2)
        style_plotly_figure(fig_cmp, height=360, legend_y=-0.22, bottom_margin=72)
        report_plot("Giải chập", "So sánh các phương pháp giải chập", fig_cmp, width="stretch")

    with st.expander("🔍 Xem chi tiết các bước tính trung gian (Hộp trắng Toán học - Đối chiếu tính tay)"):
        render_tab2_whitebox_contextual_guide()
        wb_col1, wb_col2 = st.columns(2)
        with wb_col1:
            wb_form = st.selectbox("Chọn công thức cần xem bảng trung gian:", options=active_deconv_forms, key="ui_tab2_wb_form", help="Chọn công thức để soi bảng tính chi tiết từng bước.")
        with wb_col2:
            wb_table_type = st.selectbox(
                "Chọn bảng tính chi tiết:",
                options=[
                    "Bảng Giải chập Loo-Riegelman (ΔAUC, k10·AUC, Xp/Vc, %F_abs)",
                    "Bảng Giải chập Wagner-Nelson hiệu chỉnh (ΔAUC, Hiệu chỉnh, %F_abs)",
                    "Bảng Giải chập Wagner-Nelson (ΔAUC, k10·AUC, %F_abs)",
                    "Bảng Giải chập Số học Volterra (C_tái tạo, R_in bậc thang, ΔA)",
                    "Bảng Diện tích Hình thang NCA (ΔAUC, ΔAUMC từng phân đoạn)",
                ],
                format_func=lambda s: s.replace("k10", "k₁₀"),
                key="ui_tab2_wb_type",
                help="Chọn bảng thuật toán giải chập hoặc bảng tích phân hình thang NCA cần tra cứu đối chiếu.",
            )

        if "Loo-Riegelman" in wb_table_type:
            curr_step_df = deconv_stage[wb_form]["Loo-Riegelman (2 ngăn - Proost 1985)"]["step_df"]
        elif "Wagner-Nelson hiệu chỉnh" in wb_table_type:
            curr_step_df = deconv_stage[wb_form]["Wagner-Nelson hiệu chỉnh (Modified W-N)"]["step_df"]
        elif "Wagner-Nelson" in wb_table_type:
            curr_step_df = deconv_stage[wb_form]["Wagner-Nelson (1 ngăn)"]["step_df"]
        elif "Volterra" in wb_table_type:
            curr_step_df = deconv_stage[wb_form]["Giải chập Số học (Volterra - Tikhonov)"]["step_df"]
        else:
            curr_step_df = nca_stage["by_formulation"][wb_form]["step_table"]

        s_col1, s_col2 = st.columns([0.72, 0.28], vertical_alignment="center")
        with s_col2:
            render_table_glossary_popover(
                curr_step_df.columns,
                title="ℹ️ Chú thích các cột của bảng tính trung gian",
                button_label="ℹ️ Chú thích cột",
                key=f"pop_tab2_step_{wb_form}",
            )
        report_dataframe(
            "Giải chập", f"{wb_table_type.removeprefix('Bảng ')} ({wb_form})",
            curr_step_df,
            column_config=get_column_config(curr_step_df.columns),
            width="stretch",
            hide_index=True,
        )
