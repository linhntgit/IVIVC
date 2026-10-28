"""
Phân hệ 5 (Tab 5): Thẩm định Nội và Ngoại Mô hình IVIVC (Internal & External Validation)
thông qua Phép chập Số học (Numerical Convolution) và Đánh giá Sai số Dự đoán Phần trăm (%PE) theo FDA (1997).
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from core.convolution import run_internal_validation, run_external_validation
from core.state_manager import bump_editor_version
from data.sample_datasets import get_demo_external_validation_data
from tabs.tab4_ivivc_levels import ensure_tab4_calculated


def ensure_tab5_validated() -> None:
    """Đảm bảo kết quả Thẩm định Nội và Thẩm định Ngoại luôn sẵn sàng."""
    ensure_tab4_calculated()
    locked_ivivc = st.session_state["locked_ivivc_model"]
    locked_uir = st.session_state["locked_uir_model"]
    sel_forms = locked_ivivc["selected_formulations"]
    diss_models_by_form = {f: st.session_state["locked_diss_models"][f] for f in sel_forms}

    if st.session_state.get("validation_internal_stage") is None:
        st.session_state["validation_internal_stage"] = run_internal_validation(
            selected_formulations=sel_forms,
            df_oral_dict=st.session_state["df_oral_dict"],
            oral_doses_dict=st.session_state["oral_doses_dict"],
            diss_models_by_form=diss_models_by_form,
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
        )

    # Đảm bảo cấu trúc từ điển đa công thức cho Thẩm định Ngoại luôn tồn tại (kể cả trên phiên đang mở)
    if "df_ext_diss_dict" not in st.session_state or not st.session_state["df_ext_diss_dict"]:
        ext_demo = get_demo_external_validation_data()
        st.session_state["df_ext_diss_dict"] = ext_demo["df_ext_diss_dict"]
        st.session_state["df_ext_plasma_dict"] = ext_demo["df_ext_plasma_dict"]
        st.session_state["ext_val_doses_dict"] = ext_demo["ext_val_doses_dict"]
        st.session_state["ext_selected_formulations"] = list(ext_demo["df_ext_diss_dict"].keys())

    ext_stage = st.session_state.get("validation_external_stage")
    if ext_stage is None or "by_formulation" not in ext_stage:
        st.session_state["validation_external_stage"] = run_external_validation(
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
            df_ext_diss_dict=st.session_state["df_ext_diss_dict"],
            df_ext_plasma_dict=st.session_state["df_ext_plasma_dict"],
            ext_val_doses_dict=st.session_state["ext_val_doses_dict"],
            selected_formulations=st.session_state.get("ext_selected_formulations"),
        )


def render_tab5() -> None:
    ensure_tab5_validated()

    st.markdown("## 🛡️ Phân hệ 5: Thẩm định Nội & Ngoại Mô hình IVIVC qua Phép chập (Convolution)")
    locked_ivivc = st.session_state["locked_ivivc_model"]
    locked_uir = st.session_state["locked_uir_model"]
    levy_txt = locked_ivivc.get("levy_reg", {}).get(
        "formula_text", f"t_vivo = {locked_ivivc['levy_a']:.3f} + {locked_ivivc['levy_b']:.3f}·t_vitro"
    )
    la_txt = locked_ivivc.get("level_a_reg", {}).get(
        "formula_text", f"%F_abs = {locked_ivivc['level_a_slope']:.4f}·%F_diss + {locked_ivivc['level_a_intercept']:.3f}%"
    )
    la_name = locked_ivivc.get("selected_level_a_model", "Tuyến tính (Linear)").split("(")[0].strip()

    st.info(
        f"**Mô hình IVIVC Level A đang thẩm định ({la_name}):** "
        f"`{levy_txt}` | `{la_txt}` | "
        f"$F_{{tb}} = {locked_ivivc['mean_F_bioavail']:.3f}$ | Hàm đáp ứng xung: **{locked_uir['model_name']}**."
    )

    # --- PHẦN 5.1: THẨM ĐỊNH NỘI (INTERNAL PREDICTABILITY) ---
    st.markdown("### 🔬 Phần 5.1: Thẩm định Nội (Internal Predictability - FDA 1997)")
    st.caption(
        "Tiêu chuẩn FDA (1997): **ĐẠT (PASS)** khi sai số dự đoán phần trăm trung bình **$\\text{Mean }\\%PE \\le 10\\%$** "
        "VÀ **không có công thức đơn lẻ nào có $\\%PE > 15\\%$** đối với cả $C_{max}$ và $AUC_{0-t}$."
    )

    int_res = st.session_state["validation_internal_stage"]
    by_form = int_res["by_formulation"]
    form_list = list(by_form.keys())

    ic1, ic2, ic3, ic4 = st.columns(4)
    ic1.metric("Mean %PE (Cmax) [Chuẩn ≤ 10%]", f"{int_res['mean_PE_Cmax']:.2f}%", f"Max đơn lẻ: {int_res['max_PE_Cmax']:.2f}% (≤ 15%)")
    ic2.metric("Mean %PE (AUC_0-t) [Chuẩn ≤ 10%]", f"{int_res['mean_PE_AUC']:.2f}%", f"Max đơn lẻ: {int_res['max_PE_AUC']:.2f}% (≤ 15%)")
    ic3.metric("Đánh giá Cmax (FDA)", "ĐẠT (PASS)" if int_res["pass_Cmax"] else "KHÔNG ĐẠT (FAIL)")
    ic4.metric("Đánh giá AUC_0-t (FDA)", "ĐẠT (PASS)" if int_res["pass_AUC"] else "KHÔNG ĐẠT (FAIL)")

    if int_res["overall_pass"]:
        st.success(
            f"✅ **KẾT LUẬN THẨM ĐỊNH NỘI (FDA 1997): ĐẠT (PASS)** — "
            f"Mean $\\%PE_{{Cmax}} = {int_res['mean_PE_Cmax']:.2f}\\% \\le 10\\%$, "
            f"Mean $\\%PE_{{AUC}} = {int_res['mean_PE_AUC']:.2f}\\% \\le 10\\%$, "
            f"và mọi công thức đơn lẻ đều có $\\%PE \\le 15\\%$."
        )
    else:
        st.error(
            "❌ **KẾT LUẬN THẨM ĐỊNH NỘI (FDA 1997): KHÔNG ĐẠT (FAIL)** — "
            "Sai số dự đoán vượt ngưỡng cho phép của FDA (Mean %PE > 10% hoặc đơn lẻ > 15%)."
        )

    st.dataframe(int_res["summary_df"], use_container_width=True, hide_index=True)

    fig_int = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "1. Chồng lấp C_obs & C_pred (Phép chập Nội)",
            "2. Tốc độ Đầu vào Dự đoán R_in,pred(t) [mg/h]",
        ),
        horizontal_spacing=0.12,
    )
    palette = ["#2563eb", "#059669", "#dc2626", "#9333ea", "#d97706"]
    for i, f_name in enumerate(form_list):
        fr = by_form[f_name]
        col_hex = palette[i % len(palette)]
        fig_int.add_trace(
            go.Scatter(
                x=fr["t_obs"],
                y=fr["c_obs"],
                mode="markers",
                name=f"{f_name} (C_obs)",
                marker=dict(size=8, color=col_hex, symbol="circle"),
            ),
            row=1,
            col=1,
        )
        fig_int.add_trace(
            go.Scatter(
                x=fr["t_grid"],
                y=fr["c_pred_grid"],
                mode="lines",
                name=f"{f_name} (C_pred)",
                line=dict(color=col_hex, width=2.5),
            ),
            row=1,
            col=1,
        )
        fig_int.add_trace(
            go.Scatter(
                x=fr["t_grid"],
                y=fr["R_in_grid"],
                mode="lines",
                name=f"{f_name} (R_in,pred)",
                line=dict(color=col_hex, width=2.1),
                showlegend=False,
            ),
            row=1,
            col=2,
        )

    fig_int.update_xaxes(title_text="Thời gian t_vivo (h)", row=1, col=1)
    fig_int.update_yaxes(title_text="Nồng độ C_plasma (mg/L)", row=1, col=1)
    fig_int.update_xaxes(title_text="Thời gian t_vivo (h)", row=1, col=2)
    fig_int.update_yaxes(title_text="Tốc độ hấp thu R_in,pred (mg/h)", row=1, col=2)
    style_plotly_figure(fig_int, height=410, legend_y=-0.22, bottom_margin=78)
    st.plotly_chart(fig_int, use_container_width=True)

    with st.expander("🔍 Xem bảng tính chi tiết từng bước: Chuỗi Phép chập Dự đoán Ngược (Thẩm định Nội - Hộp trắng Toán học)"):
        sel_wb_int = st.selectbox("Chọn công thức để xem các bước tính phép chập tại từng mốc lấy mẫu:", options=form_list, key="ui_tab5_wb_int")
        st.dataframe(by_form[sel_wb_int]["step_df"], use_container_width=True, hide_index=True)

    st.divider()

    # --- PHẦN 5.2: THẨM ĐỊNH NGOẠI (EXTERNAL PREDICTABILITY - ĐA CÔNG THỨC / ĐA LÔ ĐỘC LẬP) ---
    st.markdown("### 🧪 Phần 5.2: Thẩm định Ngoại (External Predictability - Các Công thức / Lô Kiểm định Độc lập)")
    st.caption(
        "Hỗ trợ nhập và thẩm định đồng thời **một hoặc nhiều công thức / lô thuốc độc lập** không tham gia xây dựng IVIVC. "
        "Tiêu chuẩn FDA (1997): **$\\%PE \\le 10\\%$ (ĐẠT)** | **$10\\% < \\%PE \\le 20\\%$ (KHÔNG KẾT LUẬN ĐƯỢC)** | **$\\%PE > 20\\%$ (KHÔNG ĐẠT)**."
    )

    all_ext_forms = list(st.session_state["df_ext_diss_dict"].keys())

    with st.expander("⚙️ Quản lý Danh sách Công thức / Lô Kiểm định Ngoại (Thêm / Đổi tên / Xóa Công thức)", expanded=False):
        em1, em2, em3 = st.columns([1.4, 1.4, 1.0])
        with em1:
            default_new_ext = f"Lô Ngoại {len(all_ext_forms) + 1} (Thử nghiệm)"
            new_ext_name = st.text_input("Tên công thức / lô kiểm định ngoại mới:", value=default_new_ext, key="ui_tab5_new_ext_name")
            if st.button("➕ Thêm công thức kiểm định ngoại", key="btn_add_ext_form_tab5"):
                clean_name = new_ext_name.strip()
                if clean_name and clean_name not in st.session_state["df_ext_diss_dict"]:
                    first_k = all_ext_forms[0]
                    st.session_state["df_ext_diss_dict"][clean_name] = st.session_state["df_ext_diss_dict"][first_k].copy()
                    st.session_state["df_ext_plasma_dict"][clean_name] = st.session_state["df_ext_plasma_dict"][first_k].copy()
                    st.session_state["ext_val_doses_dict"][clean_name] = 100.0
                    cur_sel = list(st.session_state.get("ext_selected_formulations", all_ext_forms))
                    if clean_name not in cur_sel:
                        cur_sel.append(clean_name)
                    st.session_state["ext_selected_formulations"] = cur_sel
                    st.session_state["validation_external_stage"] = None
                    ensure_tab5_validated()
                    st.rerun()
        with em2:
            del_ext_name = st.selectbox("Chọn công thức kiểm định ngoại cần xóa:", options=all_ext_forms, key="ui_tab5_del_ext_name")
            if st.button("🗑️ Xóa công thức đã chọn", key="btn_del_ext_form_tab5", disabled=(len(all_ext_forms) <= 1)):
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
            st.write("")
            if st.button("🔄 Nạp Demo (2 Lô Ngoại Chuẩn)", key="btn_demo_tab5_ext", use_container_width=True):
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
    if not cur_sel_ext:
        cur_sel_ext = list(all_ext_forms)

    ex_cfg1, ex_cfg2 = st.columns([2.6, 1.0])
    with ex_cfg1:
        chosen_ext_forms = st.multiselect(
            "Các công thức / lô kiểm định ngoại đưa vào đánh giá (%PE):",
            options=all_ext_forms,
            default=cur_sel_ext,
            key="ui_tab5_multiselect_ext",
        )
        if not chosen_ext_forms:
            chosen_ext_forms = list(all_ext_forms)
        if chosen_ext_forms != st.session_state.get("ext_selected_formulations"):
            st.session_state["ext_selected_formulations"] = chosen_ext_forms
            st.session_state["validation_external_stage"] = None
            ensure_tab5_validated()
    with ex_cfg2:
        st.write("")
        if st.button("🚀 Chạy Thẩm định Ngoại", key="btn_run_tab5_ext", type="primary", use_container_width=True):
            st.session_state["validation_external_stage"] = None
            ensure_tab5_validated()
            st.toast("Đã chạy xong phép chập thẩm định ngoại cho các công thức!", icon="✅")

    ext_left, ext_right = st.columns([0.48, 0.52], gap="medium")

    with ext_left:
        st.markdown("#### 📋 Bảng dữ liệu Hòa tan & C_plasma theo từng Công thức Ngoại")
        ext_tabs = st.tabs(all_ext_forms)
        for idx_e, ext_name in enumerate(all_ext_forms):
            with ext_tabs[idx_e]:
                cur_d = float(st.session_state["ext_val_doses_dict"].get(ext_name, 100.0))
                new_d = st.number_input(
                    f"Liều uống ({st.session_state.get('dose_unit', 'mg')}) — {ext_name}:",
                    min_value=0.1,
                    value=cur_d,
                    step=10.0,
                    key=f"ui_tab5_ext_dose_{idx_e}",
                )
                st.session_state["ext_val_doses_dict"][ext_name] = float(new_d)

                in_tab_diss, in_tab_plasma = st.tabs(
                    [
                        "🧪 1. Bảng Hòa tan In Vitro (%)",
                        "🩸 2. Bảng C_plasma Thực nghiệm (mg/L)",
                    ]
                )
                with in_tab_diss:
                    render_persistent_editor(
                        state_df_key="df_ext_diss_dict",
                        dict_subkey=ext_name,
                        editor_key=f"editor_tab5_ext_diss_{idx_e}",
                        column_config={
                            "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                            "% Hòa tan": st.column_config.NumberColumn("% Hòa tan (%)", format="%.2f", min_value=0.0, max_value=110.0),
                        },
                        height=280,
                    )
                with in_tab_plasma:
                    render_persistent_editor(
                        state_df_key="df_ext_plasma_dict",
                        dict_subkey=ext_name,
                        editor_key=f"editor_tab5_ext_plasma_{idx_e}",
                        column_config={
                            "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                            "Nồng độ (mg/L)": st.column_config.NumberColumn("Nồng độ (mg/L)", format="%.4f", min_value=0.0),
                        },
                        height=280,
                    )

    # Luôn cập nhật kết quả phép chập thẩm định ngoại theo bảng dữ liệu hiện hành
    st.session_state["validation_external_stage"] = run_external_validation(
        locked_ivivc=locked_ivivc,
        locked_uir_model=locked_uir,
        df_ext_diss_dict=st.session_state["df_ext_diss_dict"],
        df_ext_plasma_dict=st.session_state["df_ext_plasma_dict"],
        ext_val_doses_dict=st.session_state["ext_val_doses_dict"],
        selected_formulations=st.session_state.get("ext_selected_formulations", all_ext_forms),
    )
    ext_res = st.session_state["validation_external_stage"]
    ext_by_form = ext_res["by_formulation"]
    ext_form_list = list(ext_by_form.keys())

    with ext_right:
        st.markdown("#### 📈 Đồ thị Dự đoán Ngoại qua Phép chập (So sánh Đa Công thức)")
        ext_plot_tab1, ext_plot_tab2 = st.tabs(
            [
                "📈 1. Chồng lấp C_obs & C_pred (Các Công thức Ngoại)",
                "🧪 2. Hòa tan In Vitro & Tốc độ Hấp thu R_in,pred(t)",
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
                        name=f"{f_ext} (C_obs)",
                        marker=dict(size=8, color=col_hex, symbol="circle"),
                    )
                )
                fig_ext1.add_trace(
                    go.Scatter(
                        x=er["t_grid"],
                        y=er["c_pred_grid"],
                        mode="lines",
                        name=f"{f_ext} (C_pred)",
                        line=dict(color=col_hex, width=2.5),
                    )
                )
            fig_ext1.update_xaxes(title_text="Thời gian t_vivo (h)")
            fig_ext1.update_yaxes(title_text="Nồng độ C_plasma (mg/L)")
            style_plotly_figure(fig_ext1, height=380, legend_y=-0.22, bottom_margin=78)
            st.plotly_chart(fig_ext1, use_container_width=True)

        with ext_plot_tab2:
            fig_ext2 = make_subplots(
                rows=1,
                cols=2,
                subplot_titles=(
                    "1. Hòa tan In Vitro (%F_diss)",
                    "2. Tốc độ Hấp thu Dự đoán R_in,pred (mg/h)",
                ),
                horizontal_spacing=0.16,
            )
            for i_e, f_ext in enumerate(ext_form_list):
                er = ext_by_form[f_ext]
                col_hex = ext_palette[i_e % len(ext_palette)]
                fig_ext2.add_trace(
                    go.Scatter(
                        x=er["t_vit"],
                        y=er["f_vit"],
                        mode="lines+markers",
                        name=f"{f_ext} (%F_diss)",
                        line=dict(color=col_hex, width=2.2),
                        marker=dict(size=6, color=col_hex),
                    ),
                    row=1,
                    col=1,
                )
                fig_ext2.add_trace(
                    go.Scatter(
                        x=er["t_grid"],
                        y=er["R_in_grid"],
                        mode="lines",
                        name=f"{f_ext} (R_in,pred)",
                        line=dict(color=col_hex, width=2.3),
                        showlegend=False,
                    ),
                    row=1,
                    col=2,
                )
            fig_ext2.update_xaxes(title_text="Thời gian t_vitro (h)", row=1, col=1)
            fig_ext2.update_yaxes(title_text="% Hòa tan (%)", range=[0, 105], row=1, col=1)
            fig_ext2.update_xaxes(title_text="Thời gian t_vivo (h)", row=1, col=2)
            fig_ext2.update_yaxes(title_text="R_in,pred (mg/h)", row=1, col=2)
            style_plotly_figure(fig_ext2, height=380, legend_y=-0.22, bottom_margin=78)
            st.plotly_chart(fig_ext2, use_container_width=True)

    ec1, ec2, ec3, ec4 = st.columns(4)
    ec1.metric("Mean %PE (Cmax) Ngoại [≤ 10%]", f"{ext_res['mean_PE_Cmax']:.2f}%", f"Max đơn lẻ: {ext_res['max_PE_Cmax']:.2f}%")
    ec2.metric("Mean %PE (AUC_0-t) Ngoại [≤ 10%]", f"{ext_res['mean_PE_AUC']:.2f}%", f"Max đơn lẻ: {ext_res['max_PE_AUC']:.2f}%")
    ec3.metric("Số công thức kiểm định ngoại", f"{len(ext_form_list)} công thức", f"Max %PE chung: {ext_res['overall_max_PE']:.2f}%")
    ec4.metric(
        "Kết luận Thẩm định Ngoại (FDA)",
        "ĐẠT (PASS)" if ext_res["status_code"] == "PASS" else ("NGHI NGỜ (10-20%)" if ext_res["status_code"] == "INCONCLUSIVE" else "KHÔNG ĐẠT (FAIL)"),
    )

    if ext_res["status_code"] == "PASS":
        st.success(f"✅ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {ext_res['conclusion_vi']}")
    elif ext_res["status_code"] == "INCONCLUSIVE":
        st.warning(f"⚠️ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {ext_res['conclusion_vi']}")
    else:
        st.error(f"❌ **KẾT LUẬN THẨM ĐỊNH NGOẠI (FDA 1997):** {ext_res['conclusion_vi']}")

    st.dataframe(ext_res["summary_df"], use_container_width=True, hide_index=True)

    with st.expander("🔍 Xem bảng tính chi tiết từng bước: Chuỗi Phép chập Dự đoán Công thức Kiểm định Ngoại (Hộp trắng Toán học)"):
        sel_wb_ext = st.selectbox(
            "Chọn công thức kiểm định ngoại để xem các bước tính phép chập tại từng mốc lấy mẫu:",
            options=ext_form_list,
            key="ui_tab5_wb_ext",
        )
        st.dataframe(ext_by_form[sel_wb_ext]["step_df"], use_container_width=True, hide_index=True)
