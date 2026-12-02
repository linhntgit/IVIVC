"""
Phân hệ 6 (Tab 6): Ứng dụng Mô hình IVIVC Dự đoán Nồng độ Huyết tương Đơn liều,
Mô phỏng Chế độ Đa liều theo Nguyên lý Chồng chất (Principle of Superposition & Steady-State),
và Thiết lập Biên Tiêu chuẩn Kiểm nghiệm Hòa tan (Dissolution Specification Limits).
"""

from typing import Any, Dict

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from core.consistency import calculation

from components.report_content import report_dataframe, report_plot
from components.math_display import format_help_markdown
from components.persistent_data_editor import render_persistent_editor
from components.plot_utils import style_plotly_figure
from components.table_glossary import get_column_config, render_table_glossary_popover
from components.tab6_help_content import (
    render_tab6_contextual_quick_bar,
    render_tab6_sub1_popover,
    render_tab6_sub2_popover,
    render_tab6_sub3_popover,
    render_tab6_whitebox_guide,
)
from core.convolution import (
    predict_plasma_from_dissolution,
    simulate_multiple_dose_superposition,
    evaluate_safe_space_specifications,
)
from core.dissolution import fn_weibull, evaluate_dissolution_model
from core.state_manager import bump_editor_version
from data.sample_datasets import get_demo_tab6_data
from tabs.tab4_ivivc_levels import ensure_tab4_calculated


INPUT_MODES_TAB6 = [
    "Bảng số liệu Hòa tan thực nghiệm",
    "Thanh trượt tham số Weibull trực quan (α, β, T_lag, F_max)",
]


@calculation('single', memo=True)
def _compute_tab6_single_dose() -> None:
    ensure_tab4_calculated()
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_ivivc is None or locked_uir is None:
        st.session_state["tab6_single_dose_stage"] = None
        return

    all_forms = list(st.session_state.get("locked_diss_models", {}).keys())
    if not all_forms:
        st.session_state["tab6_single_dose_stage"] = None
        return

    dose_test = float(st.session_state.get("tab6_test_dose", 100.0))

    mode = st.session_state.get("tab6_input_mode", INPUT_MODES_TAB6[0])
    if mode == INPUT_MODES_TAB6[1]:
        alpha = float(st.session_state.get("tab6_weibull_alpha", 8.1))
        beta = float(st.session_state.get("tab6_weibull_beta", 1.19))
        fmax = float(st.session_state.get("tab6_weibull_fmax", 99.0))
        tlag = float(st.session_state.get("tab6_weibull_tlag", 0.0))
        t_v = np.linspace(0.0, 24.0, 49)
        f_v = fn_weibull(t_v, alpha=alpha, beta=beta, fmax=fmax, tlag=tlag)
        try:
            pred_test = predict_plasma_from_dissolution(
                locked_ivivc=locked_ivivc,
                locked_uir_model=locked_uir,
                dose_oral=dose_test,
                diss_model_info={
                    "model_name": "Weibull",
                    "params": {"alpha": alpha, "beta": beta, "Fmax": fmax, "Tlag": tlag},
                },
            )
        except Exception:
            st.session_state["tab6_single_dose_stage"] = None
            return
        test_diss_curve = (t_v, f_v)
    else:
        df_p = st.session_state.get("df_pred_diss")
        if df_p is None:
            st.session_state["tab6_single_dose_stage"] = None
            return
        try:
            df_p_clean = df_p.dropna().astype(float)
        except Exception:
            st.session_state["tab6_single_dose_stage"] = None
            return
        if len(df_p_clean) < 2:
            st.session_state["tab6_single_dose_stage"] = None
            return

        t_v = df_p_clean.iloc[:, 0].to_numpy(dtype=float)
        f_v = df_p_clean.iloc[:, 1].to_numpy(dtype=float)
        if len(t_v) < 2 or not np.all(np.isfinite(t_v)) or not np.all(np.isfinite(f_v)):
            st.session_state["tab6_single_dose_stage"] = None
            return

        try:
            pred_test = predict_plasma_from_dissolution(
                locked_ivivc=locked_ivivc,
                locked_uir_model=locked_uir,
                dose_oral=dose_test,
                t_vitro_obs=t_v,
                f_diss_obs=f_v,
            )
        except Exception:
            st.session_state["tab6_single_dose_stage"] = None
            return
        test_diss_curve = (t_v, f_v)

    ref_name = st.session_state.get("tab6_ref_formulation", "Công thức B (Trung bình)")
    if ref_name not in all_forms:
        ref_name = all_forms[min(1, len(all_forms) - 1)]
        st.session_state["tab6_ref_formulation"] = ref_name

    ref_diss_model = st.session_state["locked_diss_models"].get(ref_name)
    if ref_diss_model is None:
        st.session_state["tab6_single_dose_stage"] = None
        return

    dose_ref = float(st.session_state.get("oral_doses_dict", {}).get(ref_name, 100.0))
    try:
        pred_ref = predict_plasma_from_dissolution(
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
            dose_oral=dose_ref,
            diss_model_info=ref_diss_model,
        )
    except Exception:
        st.session_state["tab6_single_dose_stage"] = None
        return

    pk_summary_df = pd.DataFrame(
        [
            {
                "Thông số Dược động học Dự đoán": "Nồng độ đỉnh dự đoán Cmax (mg/L)",
                "Công thức Mới (Dự đoán)": round(pred_test["Cmax_pred"], 4),
                f"Công thức Cơ sở ({ref_name})": round(pred_ref["Cmax_pred"], 4),
            },
            {
                "Thông số Dược động học Dự đoán": "Thời gian đạt đỉnh Tmax (h)",
                "Công thức Mới (Dự đoán)": round(pred_test["Tmax_pred"], 2),
                f"Công thức Cơ sở ({ref_name})": round(pred_ref["Tmax_pred"], 2),
            },
            {
                "Thông số Dược động học Dự đoán": "Diện tích dưới đường cong AUC0-t (mg·h/L)",
                "Công thức Mới (Dự đoán)": round(pred_test["AUC_0_t_pred"], 3),
                f"Công thức Cơ sở ({ref_name})": round(pred_ref["AUC_0_t_pred"], 3),
            },
            {
                "Thông số Dược động học Dự đoán": "Diện tích dưới đường cong ngoại suy AUC0-∞ (mg·h/L)",
                "Công thức Mới (Dự đoán)": round(pred_test["AUC_0_inf_pred"], 3),
                f"Công thức Cơ sở ({ref_name})": round(pred_ref["AUC_0_inf_pred"], 3),
            },
        ]
    )

    st.session_state["tab6_single_dose_stage"] = {
        "pred_test": pred_test,
        "pred_ref": pred_ref,
        "dose_ref": float(dose_ref),
        "ref_name": ref_name,
        "test_diss_curve": test_diss_curve,
        "pk_summary_df": pk_summary_df,
    }


@calculation('multi', memo=True)
def _compute_tab6_multi_dose() -> None:
    _compute_tab6_single_dose()
    sd = st.session_state.get("tab6_single_dose_stage")
    if sd is None or "pred_test" not in sd or "pred_ref" not in sd:
        st.session_state["tab6_multi_dose_stage"] = None
        return
    pred_test = sd["pred_test"]
    pred_ref = sd["pred_ref"]

    d_single = float(st.session_state.get("tab6_test_dose", 100.0))
    d_maint = float(st.session_state.get("tab6_md_maint_dose", 100.0))
    d_load = float(st.session_state.get("tab6_md_load_dose", 100.0))
    tau = float(st.session_state.get("tab6_md_tau", 12.0))
    n_doses = int(st.session_state.get("tab6_md_n_doses", 8))

    try:
        md_test = simulate_multiple_dose_superposition(
            t_single=pred_test["t_grid"],
            c_single=pred_test["c_pred_grid"],
            dose_single=d_single,
            dose_maint=d_maint,
            dose_load=d_load,
            tau=tau,
            n_doses=n_doses,
        )
        md_ref = simulate_multiple_dose_superposition(
            t_single=pred_ref["t_grid"],
            c_single=pred_ref["c_pred_grid"],
            dose_single=float(sd.get("dose_ref", d_single)),
            dose_maint=d_maint,
            dose_load=d_load,
            tau=tau,
            n_doses=n_doses,
        )
        md_test["md_ref"] = md_ref
        st.session_state["tab6_multi_dose_stage"] = md_test
    except Exception:
        st.session_state["tab6_multi_dose_stage"] = None


@calculation('spec', memo=True)
def _compute_tab6_safe_space() -> None:
    from tabs.tab5_validation import ensure_tab5_validated
    ensure_tab5_validated()
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_ivivc is None or locked_uir is None:
        st.session_state["tab6_safe_space_stage"] = None
        return
    st.session_state["tab6_spec_error"] = None
    df_sp = st.session_state.get("df_spec_limits")
    if df_sp is None or df_sp.shape[1] < 4:
        st.session_state["tab6_safe_space_stage"] = None
        return
    try:
        df_sp_clean = df_sp.dropna(how="all").astype(float)
    except Exception:
        st.session_state["tab6_safe_space_stage"] = None
        return
    if len(df_sp_clean) < 2:
        st.session_state["tab6_safe_space_stage"] = None
        return

    dose_test = float(st.session_state.get("tab6_test_dose", 100.0))

    try:
        is_single_form = bool(locked_ivivc.get("is_single_formulation", False))
        st.session_state["tab6_safe_space_stage"] = evaluate_safe_space_specifications(
            df_spec_limits=df_sp_clean,
            validated=(bool((st.session_state.get("validation_internal_stage") or {}).get("overall_pass", False)) and not is_single_form),
            dose_oral=dose_test,
            locked_ivivc=locked_ivivc,
            locked_uir_model=locked_uir,
        )
    except (ValueError, TypeError, KeyError) as exc:
        st.session_state["tab6_spec_error"] = str(exc)
        st.session_state["tab6_safe_space_stage"] = None


def build_auto_spec_limits_df(
    ref_model: Dict[str, Any],
    t_values: np.ndarray,
    delta_pct: float,
) -> pd.DataFrame:
    """Tạo bảng biên tiêu chuẩn hòa tan (±Δ%) có chặn [0, 100]% và đơn điệu tích lũy."""
    t_arr = np.asarray([] if t_values is None else t_values, dtype=float).ravel()
    t_v = np.unique(t_arr[np.isfinite(t_arr) & (t_arr >= 0.0)])
    if len(t_v) < 2:
        t_v = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])

    f_targ = np.clip(evaluate_dissolution_model(ref_model, t_v), 0.0, 100.0)
    f_targ[t_v <= 0.0] = 0.0
    f_targ = np.maximum.accumulate(f_targ)

    f_low = np.clip(f_targ - float(delta_pct), 0.0, 100.0)
    f_low[t_v <= 0.0] = 0.0
    f_low = np.minimum(np.maximum.accumulate(f_low), f_targ)

    f_up = np.clip(f_targ + float(delta_pct), 0.0, 100.0)
    f_up[t_v <= 0.0] = 0.0
    f_up = np.maximum(np.maximum.accumulate(f_up), f_targ)

    return pd.DataFrame(
        {
            "Thời gian (h)": np.round(t_v, 2),
            "Giới hạn Dưới (%)": np.round(f_low, 2),
            "Hòa tan Đích (%)": np.round(f_targ, 2),
            "Giới hạn Trên (%)": np.round(f_up, 2),
        }
    )


def render_tab6() -> None:
    ensure_tab4_calculated()
    st.markdown("## 🎯 Phân hệ 6: Dự đoán Nồng độ Huyết tương (Đơn liều, Đa liều) & Biên Tiêu chuẩn Hòa tan")
    locked_ivivc = st.session_state.get("locked_ivivc_model")
    locked_uir = st.session_state.get("locked_uir_model")
    if locked_ivivc is None or locked_uir is None:
        st.warning("⚠️ Cần mô hình IVIVC (Phân hệ 4) và mô hình UIR (Phân hệ 1) đã khóa để thực hiện dự đoán nồng độ và thiết lập biên tiêu chuẩn.")
        return
    all_forms = list(st.session_state.get("locked_diss_models", {}).keys())
    if not all_forms:
        st.warning("⚠️ Cần hoàn tất khớp và khóa mô hình hòa tan ở Phân hệ 3 trước khi thực hiện dự đoán ở Phân hệ 6.")
        return
    st.caption(
        r"Ứng dụng mô hình IVIVC Level A đã thiết lập để dự đoán đường cong nồng độ huyết tương $C_{\text{plasma}}(t)$ đơn liều từ hồ sơ hòa tan *in vitro*, "
        "mô phỏng chế độ đa liều theo Nguyên lý Chồng chất và đánh giá giới hạn tiêu chuẩn kiểm nghiệm hòa tan. "
        "*(Lưu ý: Toàn bộ quy trình Thử nghiệm Tương đương Sinh học Ảo — Virtual Bioequivalence [VBE] được thực hiện chuyên biệt tại **Phân hệ 7**).* "
    )
    if locked_ivivc.get("is_single_formulation", False):
        st.warning(
            "⚠️ **Đang sử dụng Mô hình IVIVC Mức A Thăm dò (1 Công thức):** "
            "Các dự đoán đơn liều, đa liều và biên hòa tan dưới đây chỉ mang tính mô phỏng tham khảo, "
            "chưa đủ điều kiện thiết lập tiêu chuẩn hòa tan pháp quy theo FDA (1997)."
        )
    render_tab6_contextual_quick_bar()

    sub1, sub2, sub3 = st.tabs(
        [
            "🧪 6.1. Dự đoán Nồng độ Huyết tương Đơn liều",
            "🔁 6.2. Mô phỏng Đa liều (Superposition)",
            "🛡️ 6.3. Thiết lập Biên Tiêu chuẩn Hòa tan",
        ]
    )

    all_forms = list(st.session_state["locked_diss_models"].keys())

    # --- CHỨC NĂNG 6.1: DỰ ĐOÁN NỒNG ĐỘ HUYẾT TƯƠNG ĐƠN LIỀU ---
    with sub1:
        c_h61, c_p61 = st.columns([4.0, 1.4])
        with c_h61:
            st.markdown(r"#### 🧪 Chức năng 6.1: Dự đoán Đường cong $C_{\mathrm{plasma}}(t)$ Đơn liều từ Hồ sơ Hòa tan In Vitro")
        with c_p61:
            render_tab6_sub1_popover()
        ctl1, ctl2, ctl3 = st.columns([1.4, 1.1, 0.9], vertical_alignment="bottom")
        with ctl1:
            cur_mode = st.session_state.get("tab6_input_mode", INPUT_MODES_TAB6[0])
            mode_idx = INPUT_MODES_TAB6.index(cur_mode) if cur_mode in INPUT_MODES_TAB6 else 0
            sel_mode = st.radio(
                "Phương thức nhập đường hòa tan của Công thức Mới:",
                options=INPUT_MODES_TAB6,
                index=mode_idx,
                format_func=format_help_markdown,
                key="ui_tab6_input_mode",
                help="Chọn phương thức cung cấp hồ sơ hòa tan: dùng bảng số liệu thực nghiệm (từng cặp thời gian - %) hoặc dùng phương trình Weibull với các thanh trượt trực quan.",
            )
            st.session_state["tab6_input_mode"] = sel_mode

        with ctl2:
            cur_ref = st.session_state.get("tab6_ref_formulation", "Công thức B (Trung bình)")
            if st.session_state.get('ui_tab6_ref_form', cur_ref) not in all_forms:
                st.session_state.pop('ui_tab6_ref_form', None)
            ref_idx = all_forms.index(cur_ref) if cur_ref in all_forms else min(1, len(all_forms) - 1)
            sel_ref = st.selectbox(
                "Chọn Công thức Cơ sở để hiển thị đối chiếu:",
                options=all_forms,
                index=ref_idx,
                key="ui_tab6_ref_form",
                help="Chọn một trong các công thức đường uống đã có để làm đường chuẩn đối chiếu trực quan về mức độ hòa tan và nồng độ huyết tương.",
            )
            st.session_state["tab6_ref_formulation"] = sel_ref

        with ctl3:
            d_test = st.number_input(
                f"Liều dùng Đơn liều (mg):",
                min_value=0.1,
                value=float(st.session_state.get("tab6_test_dose", 100.0)),
                step=10.0,
                key="ui_tab6_test_dose",
                help="Liều dùng đường uống giả định của công thức mới (mg). Dùng để tính toán lượng hấp thu và nồng độ huyết tương.",
            )
            st.session_state["tab6_test_dose"] = float(d_test)

        in_left, plot_right = st.columns([0.38, 0.62], gap="medium")

        with in_left:
            if sel_mode == INPUT_MODES_TAB6[1]:
                st.markdown("**🎛️ Thanh trượt Tham số Hòa tan Weibull (Cập nhật Tức thời):**")
                st.latex(r"F_{\text{diss}}(t) = F_{\max}\left[1 - \exp\left(-\frac{(t - T_{\text{lag}})^\beta}{\alpha}\right)\right]")
                w_a = st.slider(
                    r"Hệ số tỷ lệ thời gian $\alpha$ ($\alpha$ càng lớn giải phóng càng chậm):",
                    min_value=1.5,
                    max_value=25.0,
                    value=float(st.session_state.get("tab6_weibull_alpha", 8.1)),
                    step=0.2,
                    key="ui_tab6_w_alpha",
                    help=r"Tham số tỷ lệ thời gian $\alpha$ ($\text{h}^\beta$). Giá trị $\alpha$ càng lớn biểu thị tốc độ hòa tan và phóng thích thuốc càng chậm.",
                )
                w_b = st.slider(
                    r"Hệ số hình dạng $\beta$ (Shape parameter):",
                    min_value=0.5,
                    max_value=2.5,
                    value=float(st.session_state.get("tab6_weibull_beta", 1.19)),
                    step=0.02,
                    key="ui_tab6_w_beta",
                    help=r"Tham số hình dạng $\beta$. $\beta = 1$: hàm mũ bậc 1; $\beta < 1$: dạng parabol dốc ban đầu; $\beta > 1$: đường cong chữ S (sigmoidal).",
                )
                w_fmax = st.slider(
                    r"Độ hòa tan cực đại $F_{\max}$ (%):",
                    min_value=60.0,
                    max_value=100.0,
                    value=float(st.session_state.get("tab6_weibull_fmax", 99.0)),
                    step=0.5,
                    key="ui_tab6_w_fmax",
                    help=r"Độ hòa tan cực đại $F_{\max}$ (%). Mức phần trăm dược chất giải phóng tối đa đạt được khi thời gian tiến đến vô cùng.",
                )
                w_tlag = st.slider(
                    r"Thời gian trễ hòa tan $T_{\text{lag}}$ (h):",
                    min_value=0.0,
                    max_value=2.0,
                    value=float(st.session_state.get("tab6_weibull_tlag", 0.0)),
                    step=0.05,
                    key="ui_tab6_w_tlag",
                    help=r"Thời gian trễ $T_{\text{lag}}$ (h) trước khi viên thuốc bắt đầu giải phóng dược chất vào môi trường hòa tan.",
                )
                st.session_state["tab6_weibull_alpha"] = float(w_a)
                st.session_state["tab6_weibull_beta"] = float(w_b)
                st.session_state["tab6_weibull_fmax"] = float(w_fmax)
                st.session_state["tab6_weibull_tlag"] = float(w_tlag)
            else:
                st.markdown("**📋 Bảng số liệu Hòa tan In Vitro của Công thức Mới:**")
                st.markdown(
                    """
                    <style>
                    div.st-key-btn_demo_tab6_test button,
                    div.st-key-btn_run_tab6_pred button {
                        white-space: nowrap !important;
                        min-height: 40px !important;
                        height: 40px !important;
                        display: flex !important;
                        align-items: center !important;
                        justify-content: center !important;
                    }
                    </style>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns([0.8, 1.2], vertical_alignment="center")
                with b1:
                    if st.button("🔄 Nạp Demo", key="btn_demo_tab6_test", width="stretch", help="Nạp hồ sơ hòa tan mẫu của một công thức mới để thử nghiệm tính toán nhanh."):
                        st.session_state["df_pred_diss"] = get_demo_tab6_data()["df_pred_diss"]
                        bump_editor_version("editor_tab6_pred_diss")
                        st.rerun()
                with b2:
                    st.button("🚀 Chạy Tích chập Dự đoán", key="btn_run_tab6_pred", type="primary", width="stretch", help=r"Thực hiện tích chập số học dự đoán đường cong nồng độ huyết tương $C_{\text{plasma}}(t)$ từ dữ liệu hòa tan đã nhập.")

                def _on_pred_diss_commit():
                    st.session_state["tab6_single_dose_stage"] = None
                    st.session_state["tab6_multi_dose_stage"] = None

                render_persistent_editor(
                    state_df_key="df_pred_diss",
                    editor_key="editor_tab6_pred_diss",
                    column_config={
                        "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                        "% Hòa tan (Test)": st.column_config.NumberColumn("% Hòa tan (%)", format="%.2f", min_value=0.0, max_value=110.0),
                    },
                    height=300,
                    enable_upload=True,
                    upload_key="upload_tab6_pred_diss",
                    apply_upload_key="apply_tab6_pred_diss",
                    upload_help="Tệp tải lên hòa tan Test gồm 2 cột: Thời gian (h) và % Hòa tan (Test)",
                    min_rows=3,
                    on_commit=_on_pred_diss_commit,
                )

        _compute_tab6_single_dose()
        _compute_tab6_multi_dose()
        sd = st.session_state.get("tab6_single_dose_stage")
        if sd is None:
            with plot_right:
                st.info(
                    "ℹ️ Bảng số liệu hòa tan của Công thức Mới đang trống hoặc chưa đủ tối thiểu 2 điểm lấy mẫu hợp lệ. "
                    "Vui lòng nhập liệu ở bảng bên trái (hoặc nhấn '🔄 Nạp Demo' / chuyển sang chế độ 'Thanh trượt tham số Weibull') rồi nhấn '🚀 Chạy Tích chập Dự đoán'."
                )
        else:
            pred_t = sd["pred_test"]
            pred_r = sd["pred_ref"]
            t_vit_test, f_vit_test = sd["test_diss_curve"]
            ref_diss_m = st.session_state["locked_diss_models"].get(sd["ref_name"])

            with plot_right:
                fig_sd = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        "1. Hòa tan In Vitro (%)",
                        "2. C<sub>plasma</sub> Dự đoán qua Tích chập (mg/L)",
                    ),
                    horizontal_spacing=0.18,
                )
                if ref_diss_m is not None:
                    fig_sd.add_trace(
                        go.Scatter(
                            x=ref_diss_m["t_smooth"],
                            y=ref_diss_m["f_smooth"],
                            mode="lines",
                            name=f"Cơ sở: {sd['ref_name']} (In Vitro)",
                            line=dict(color="#2563eb", width=2.4, dash="dash"),
                        ),
                        row=1,
                        col=1,
                    )
                fig_sd.add_trace(
                    go.Scatter(
                        x=t_vit_test,
                        y=f_vit_test,
                        mode="lines+markers" if len(t_vit_test) <= 20 else "lines",
                        name="Công thức Mới (In Vitro)",
                        line=dict(color="#059669", width=2.5),
                    ),
                    row=1,
                    col=1,
                )

                fig_sd.add_trace(
                    go.Scatter(
                        x=pred_r["t_grid"],
                        y=pred_r["c_pred_grid"],
                        mode="lines",
                        name=f"Cơ sở: C<sub>pred</sub> ({sd['ref_name']})",
                        line=dict(color="#2563eb", width=2.5, dash="dash"),
                    ),
                    row=1,
                    col=2,
                )
                fig_sd.add_trace(
                    go.Scatter(
                        x=pred_t["t_grid"],
                        y=pred_t["c_pred_grid"],
                        mode="lines",
                        name="Công thức Mới: C<sub>pred</sub>(t)",
                        line=dict(color="#059669", width=2.6),
                    ),
                    row=1,
                    col=2,
                )

                fig_sd.update_xaxes(title_text="Thời gian t<sub>vitro</sub> (h)", row=1, col=1)
                fig_sd.update_yaxes(title_text="% Hòa tan (%)", range=[0, 105], row=1, col=1)
                fig_sd.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)", row=1, col=2)
                fig_sd.update_yaxes(title_text="C<sub>plasma</sub> dự đoán (mg/L)", row=1, col=2)
                style_plotly_figure(fig_sd, height=400, legend_y=-0.22, bottom_margin=78)
                report_plot("Dự đoán đơn liều", "Nồng độ dự đoán sau một liều", fig_sd, width="stretch")

            st.markdown("**📊 Bảng Tổng hợp Thông số Dược động học Dự đoán Đơn liều:**")
            render_table_glossary_popover(sd["pk_summary_df"].columns, key_prefix="tab6_sd_summary")
            report_dataframe(
                "Dự đoán đơn liều", "Thông số dược động học đơn liều",
                sd["pk_summary_df"],
                column_config=get_column_config(sd["pk_summary_df"].columns),
                width="stretch",
                hide_index=True,
            )

            with st.expander("🔍 Xem Bảng Chi tiết Từng Thời điểm Tích chập Dự đoán (White-Box Convolution Table)", expanded=False):
                render_table_glossary_popover(pred_t["step_df"].columns, key_prefix="tab6_sd_step")
                render_tab6_whitebox_guide()
                report_dataframe(
                    "Dự đoán đơn liều", "Tính tích chập đơn liều theo từng mốc",
                    pred_t["step_df"],
                    column_config=get_column_config(pred_t["step_df"].columns),
                    width="stretch",
                    hide_index=True,
                )

    # --- CHỨC NĂNG 6.2: MÔ PHỎNG ĐA LIỀU (SUPERPOSITION) ---
    with sub2:
        c_h62, c_p62 = st.columns([4.0, 1.5])
        with c_h62:
            st.markdown("#### 🔁 Chức năng 6.2: Mô phỏng Chế độ Đa liều theo Nguyên lý Chồng chất (Principle of Superposition)")
        with c_p62:
            render_tab6_sub2_popover()
        m_c1, m_c2, m_c3, m_c4, m_c5, m_c6 = st.columns(6)
        with m_c1:
            dm_val = st.number_input(
                "Liều duy trì $D_m$ (mg):",
                min_value=1.0,
                value=float(st.session_state.get("tab6_md_maint_dose", 100.0)),
                step=10.0,
                key="ui_tab6_dm",
                help=r"Liều duy trì (Maintenance Dose - $D_m$, mg) dùng định kỳ sau mỗi khoảng thời gian $\tau$.",
            )
            st.session_state["tab6_md_maint_dose"] = float(dm_val)
        with m_c2:
            dl_val = st.number_input(
                r"Liều nạp $D_{\text{load}}$ (mg):",
                min_value=1.0,
                value=float(st.session_state.get("tab6_md_load_dose", 100.0)),
                step=10.0,
                key="ui_tab6_dl",
                help=r"Liều nạp ban đầu (Loading Dose - $D_{\text{load}}$, mg) nhằm nhanh chóng đưa nồng độ máu vào cửa sổ điều trị.",
            )
            st.session_state["tab6_md_load_dose"] = float(dl_val)
        with m_c3:
            tau_val = st.number_input(
                r"Khoảng cách liều $\tau$ (h):",
                min_value=2.0,
                max_value=48.0,
                value=float(st.session_state.get("tab6_md_tau", 12.0)),
                step=2.0,
                key="ui_tab6_tau",
                help=r"Khoảng cách giữa 2 lần đưa thuốc liên tiếp ($\tau$, h). Ví dụ: 12h (ngày 2 lần), 24h (ngày 1 lần).",
            )
            st.session_state["tab6_md_tau"] = float(tau_val)
        with m_c4:
            nd_val = st.number_input(
                r"Số liều dùng $N_{\text{doses}}$:",
                min_value=2,
                max_value=20,
                value=int(st.session_state.get("tab6_md_n_doses", 8)),
                step=1,
                key="ui_tab6_ndoses",
                help="Tổng số liều liên tiếp được mô phỏng tích lũy theo nguyên lý chồng chất (Superposition).",
            )
            st.session_state["tab6_md_n_doses"] = int(nd_val)
        with m_c5:
            mec_val = st.number_input(
                "Ngưỡng hiệu quả MEC (mg/L):",
                min_value=0.0,
                value=float(st.session_state.get("tab6_mec", 1.5)),
                step=0.2,
                key="ui_tab6_mec",
                help=r"Nồng độ hiệu quả tối thiểu (Minimum Effective Concentration - MEC, mg/L). Cần duy trì $C_{\min} > \text{MEC}$.",
            )
            st.session_state["tab6_mec"] = float(mec_val)
        with m_c6:
            mtc_val = st.number_input(
                "Ngưỡng gây độc MTC (mg/L):",
                min_value=0.5,
                value=float(st.session_state.get("tab6_mtc", 6.5)),
                step=0.5,
                key="ui_tab6_mtc",
                help=r"Nồng độ gây độc tối thiểu (Minimum Toxic Concentration - MTC, mg/L). Cần đảm bảo $C_{\max} < \text{MTC}$.",
            )
            st.session_state["tab6_mtc"] = float(mtc_val)

        _compute_tab6_multi_dose()
        md = st.session_state.get("tab6_multi_dose_stage")
        if md is None or sd is None:
            st.info("ℹ️ Cần hoàn tất dự đoán đơn liều ở mục 6.1 (nhập bảng số liệu hòa tan hoặc nạp demo) trước khi mô phỏng chế độ đa liều.")
        else:
            md_ref = md["md_ref"]
            md_left, md_right = st.columns([0.42, 0.58], gap="medium")
            with md_left:
                st.markdown("**📊 Thông số khoảng liều cuối**")
                st.caption(md.get("interval_status", "Chưa xác nhận hội tụ"))
                render_table_glossary_popover(md["ss_table"].columns, key_prefix="tab6_md_ss")
                report_dataframe(
                    "Dự đoán đa liều", "Thông số dược động học khoảng liều cuối",
                    md["ss_table"],
                    column_config=get_column_config(md["ss_table"].columns),
                    width="stretch",
                    hide_index=True,
                )
                st.latex(rf"C_{{\text{{avg}},N}} = \frac{{AUC_{{0-\tau,N}}}}{{\tau}} = {md['Cavg_last']:.3f}\text{{ mg/L}}")
                st.latex(rf"\%\text{{Fluctuation}} = \frac{{C_{{\max,N}} - C_{{\min,N}}}}{{C_{{\text{{avg}},N}}}} \times 100\% = {md['Fluctuation_pct']:.1f}\%")

            with md_right:
                fig_md = go.Figure()
                fig_md.add_hrect(
                    y0=float(mec_val),
                    y1=float(mtc_val),
                    fillcolor="rgba(16, 185, 129, 0.10)",
                    line_width=0,
                    annotation_text="Cửa sổ Trị liệu (Therapeutic Window)",
                    annotation_position="top left",
                )
                fig_md.add_hline(y=float(mtc_val), line_dash="dash", line_color="#dc2626", annotation_text=f"MTC = {mtc_val:.2f} mg/L")
                fig_md.add_hline(y=float(mec_val), line_dash="dot", line_color="#d97706", annotation_text=f"MEC = {mec_val:.2f} mg/L")

                fig_md.add_trace(
                    go.Scatter(
                        x=md_ref["t_multi"],
                        y=md_ref["c_multi"],
                        mode="lines",
                        name=f"Đa liều Cơ sở ({sd['ref_name']})",
                        line=dict(color="#2563eb", width=2.2, dash="dash"),
                    )
                )
                fig_md.add_trace(
                    go.Scatter(
                        x=md["t_multi"],
                        y=md["c_multi"],
                        mode="lines",
                        name="Đa liều Công thức Mới",
                        line=dict(color="#059669", width=2.6),
                    )
                )
                fig_md.update_xaxes(title_text="Thời gian điều trị đa liều (h)")
                fig_md.update_yaxes(title_text="Nồng độ huyết tương C<sub>multi</sub>(t) (mg/L)")
                style_plotly_figure(fig_md, height=390, legend_y=-0.22, bottom_margin=72)
                report_plot("Dự đoán đa liều", "Nồng độ dự đoán sau nhiều liều", fig_md, width="stretch")

    # --- CHỨC NĂNG 6.3: THIẾT LẬP BIÊN TIÊU CHUẨN HÒA TAN ---
    with sub3:
        c_h63, c_p63 = st.columns([4.0, 1.5])
        with c_h63:
            st.markdown("#### 🛡️ Chức năng 6.3: Thiết lập Biên Tiêu chuẩn Kiểm nghiệm Hòa tan (Dissolution Specification Limits)")
        with c_p63:
            render_tab6_sub3_popover()
        st.caption(
            "Quy định của FDA (1997) về thiết lập tiêu chuẩn kiểm nghiệm hòa tan từ mô hình IVIVC Level A: "
            r"**Chênh lệch $C_{\max}$ và $AUC$ dự đoán giữa Biên trên (Upper Limit) và Biên dưới (Lower Limit) không vượt quá $20\%$** so với công thức đích."
        )

        st.markdown(
            """
            <style>
            div.st-key-btn_gen_spec_limits button,
            div.st-key-btn_demo_spec_limits button,
            div.st-key-btn_eval_safe_space button {
                white-space: nowrap !important;
                min-height: 42px !important;
                height: 42px !important;
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        sp_cfg1, sp_cfg2 = st.columns([1.3, 1.0], vertical_alignment="center")
        with sp_cfg1:
            delta_pct = st.slider(
                "Biên độ dung sai hòa tan tự động ±Δ% xung quanh công thức đích:",
                min_value=3.0,
                max_value=20.0,
                value=float(st.session_state.get("tab6_spec_delta_pct", 8.0)),
                step=1.0,
                key="ui_tab6_spec_delta",
                help="Biên độ dao động dung sai (±Δ%) quanh đường cong hòa tan đích để tự động tạo ra biên trên và biên dưới kiểm nghiệm.",
            )
            st.session_state["tab6_spec_delta_pct"] = float(delta_pct)
        with sp_cfg2:
            target_ref = st.session_state.get("tab6_ref_formulation") or (all_forms[0] if all_forms else "Công thức Cơ sở")
            st.info(f"🎯 **Công thức đích:** {target_ref} &nbsp;|&nbsp; 📏 **Dải biên độ:** Target ±{delta_pct:.0f}%")

        sp_btn1, sp_btn2, sp_btn3 = st.columns([1.15, 0.85, 1.3], vertical_alignment="center")
        with sp_btn1:
            if st.button(f"⚡ Tạo Biên Tự động (±{delta_pct:.0f}%)", key="btn_gen_spec_limits", width="stretch", help="Tự động tính dải trên/dưới quanh công thức đích"):
                target_ref = st.session_state.get("tab6_ref_formulation") or all_forms[0]
                ref_m = st.session_state["locked_diss_models"].get(target_ref)
                if ref_m is not None:
                    df_sp_curr = st.session_state.get("df_spec_limits")
                    if df_sp_curr is not None and len(df_sp_curr.dropna()) >= 2:
                        t_v = df_sp_curr.dropna().iloc[:, 0].to_numpy(dtype=float)
                    else:
                        t_v = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, 24.0])
                    st.session_state["df_spec_limits"] = build_auto_spec_limits_df(ref_m, t_v, delta_pct)
                    bump_editor_version("editor_tab6_spec_limits")
                    _compute_tab6_safe_space()
                    st.rerun()
        with sp_btn2:
            if st.button("🔄 Nạp Demo", key="btn_demo_spec_limits", width="stretch", help="Nạp lại bộ dữ liệu biên tiêu chuẩn mẫu chuẩn"):
                st.session_state["df_spec_limits"] = get_demo_tab6_data()["df_spec_limits"]
                bump_editor_version("editor_tab6_spec_limits")
                _compute_tab6_safe_space()
                st.rerun()
        with sp_btn3:
            if st.button("🚀 Đánh giá Biên Tiêu chuẩn", key="btn_eval_safe_space", type="primary", width="stretch", help="Chạy tích chập và đánh giá tiêu chí FDA 20%"):
                _compute_tab6_safe_space()
                st.toast("Đã chạy tích chập đánh giá giới hạn tiêu chuẩn hòa tan!", icon="🛡️")

        sp_left, sp_right = st.columns([0.40, 0.60], gap="medium")
        with sp_left:
            st.markdown("**📋 Bảng Biên Tiêu chuẩn Hòa tan (Dưới - Đích - Trên):**")
            def _on_spec_limits_commit():
                st.session_state["tab6_safe_space_stage"] = None

            render_persistent_editor(
                state_df_key="df_spec_limits",
                editor_key="editor_tab6_spec_limits",
                column_config={
                    "Thời gian (h)": st.column_config.NumberColumn("Thời gian (h)", format="%.2f", min_value=0.0),
                    "Giới hạn Dưới (%)": st.column_config.NumberColumn("Biên Dưới (%)", format="%.1f", min_value=0.0, max_value=100.0),
                    "Hòa tan Đích (%)": st.column_config.NumberColumn("Đích (%)", format="%.1f", min_value=0.0, max_value=100.0),
                    "Giới hạn Trên (%)": st.column_config.NumberColumn("Biên Trên (%)", format="%.1f", min_value=0.0, max_value=100.0),
                },
                height=310,
                enable_upload=True,
                upload_key="upload_tab6_spec_limits",
                apply_upload_key="apply_tab6_spec_limits",
                upload_help="Tệp tải lên biên tiêu chuẩn gồm 4 cột: Thời gian (h), Giới hạn Dưới (%), Hòa tan Đích (%), Giới hạn Trên (%)",
                min_rows=2,
                on_commit=_on_spec_limits_commit,
            )

        _compute_tab6_safe_space()
        ss_res = st.session_state.get("tab6_safe_space_stage")
        if ss_res is None:
            with sp_right:
                st.info(
                    st.session_state.get("tab6_spec_error") or "ℹ️ Bảng biên tiêu chuẩn hòa tan đang trống hoặc chưa đủ tối thiểu 2 điểm kiểm nghiệm hợp lệ. "
                    "Vui lòng nhập liệu ở bảng bên trái (hoặc nhấn '⚡ Tạo Biên Tự động' / '🔄 Nạp Demo') rồi nhấn '🚀 Đánh giá Biên Tiêu chuẩn'."
                )
        else:
            p_low = ss_res["pred_lower"]
            p_targ = ss_res["pred_target"]
            p_up = ss_res["pred_upper"]
            df_sp = st.session_state["df_spec_limits"]

            with sp_right:
                fig_ss = make_subplots(
                    rows=1,
                    cols=2,
                    subplot_titles=(
                        "1. Dải Tiêu chuẩn Hòa tan (%)",
                        "2. Dải C<sub>plasma</sub> Dự đoán (mg/L)",
                    ),
                    horizontal_spacing=0.18,
                )
                t_sp = df_sp["Thời gian (h)"].to_numpy(dtype=float)
                f_l = df_sp["Giới hạn Dưới (%)"].to_numpy(dtype=float)
                f_t = df_sp["Hòa tan Đích (%)"].to_numpy(dtype=float)
                f_u = df_sp["Giới hạn Trên (%)"].to_numpy(dtype=float)

                fig_ss.add_trace(
                    go.Scatter(
                        x=np.concatenate([t_sp, t_sp[::-1]]),
                        y=np.concatenate([f_u, f_l[::-1]]),
                        fill="toself",
                        fillcolor="rgba(59, 130, 246, 0.18)",
                        line=dict(color="rgba(255,255,255,0)"),
                        name="Dải Hòa tan Cho phép",
                    ),
                    row=1,
                    col=1,
                )
                fig_ss.add_trace(go.Scatter(x=t_sp, y=f_u, mode="lines", name="Biên Trên (Upper)", line=dict(color="#dc2626", dash="dash")), row=1, col=1)
                fig_ss.add_trace(go.Scatter(x=t_sp, y=f_t, mode="lines", name="Hòa tan Đích (Target)", line=dict(color="#1d4ed8", width=2.4)), row=1, col=1)
                fig_ss.add_trace(go.Scatter(x=t_sp, y=f_l, mode="lines", name="Biên Dưới (Lower)", line=dict(color="#059669", dash="dash")), row=1, col=1)

                tg = p_targ["t_grid"]
                cu = p_up["c_pred_grid"]
                cl = p_low["c_pred_grid"]
                ct = p_targ["c_pred_grid"]

                fig_ss.add_trace(
                    go.Scatter(
                        x=np.concatenate([tg, tg[::-1]]),
                        y=np.concatenate([cu, cl[::-1]]),
                        fill="toself",
                        fillcolor="rgba(16, 185, 129, 0.20)",
                        line=dict(color="rgba(255,255,255,0)"),
                        name="Dải C<sub>plasma</sub> Dự đoán",
                    ),
                    row=1,
                    col=2,
                )
                fig_ss.add_trace(go.Scatter(x=tg, y=cu, mode="lines", name="C<sub>pred</sub> Biên Trên", line=dict(color="#dc2626", dash="dash"), showlegend=False), row=1, col=2)
                fig_ss.add_trace(go.Scatter(x=tg, y=ct, mode="lines", name="C<sub>pred</sub> Đích", line=dict(color="#1d4ed8", width=2.5), showlegend=False), row=1, col=2)
                fig_ss.add_trace(go.Scatter(x=tg, y=cl, mode="lines", name="C<sub>pred</sub> Biên Dưới", line=dict(color="#059669", dash="dash"), showlegend=False), row=1, col=2)

                fig_ss.update_xaxes(title_text="Thời gian t<sub>vitro</sub> (h)", row=1, col=1)
                fig_ss.update_yaxes(title_text="% Hòa tan (%)", range=[0, 105], row=1, col=1)
                fig_ss.update_xaxes(title_text="Thời gian t<sub>vivo</sub> (h)", row=1, col=2)
                fig_ss.update_yaxes(title_text="C<sub>plasma</sub> dự đoán (mg/L)", row=1, col=2)
                style_plotly_figure(fig_ss, height=390, legend_y=-0.22, bottom_margin=78)
                report_plot("Biên hòa tan", "Biên hòa tan và nồng độ dự đoán tương ứng", fig_ss, width="stretch")

            st.caption("Chênh lệch (%) = 100 × |biên trên − biên dưới| / giá trị đích. "
                       "Mẫu số là quy ước của ứng dụng. [FDA IVIVC, mục V.B.2.a]"
                       "(https://www.fda.gov/media/70939/download)")
            if not ss_res["evaluable"]:
                if locked_ivivc.get("is_single_formulation", False):
                    st.warning(
                        "⚠️ **Chỉ mô tả dự đoán thăm dò:** Mô hình IVIVC Mức A hiện được xây dựng từ **1 công thức đơn lẻ**, "
                        "chưa đáp ứng điều kiện tối thiểu 2–3 công thức của FDA (1997) để thiết lập biên tiêu chuẩn hòa tan pháp quy."
                    )
                else:
                    st.warning("Chỉ mô tả dự đoán. Cần thẩm định nội đạt và các biên nằm trong miền hiệu chuẩn Level A.")
            elif ss_res["fda_pass"]:
                st.success(
                    rf"✅ **ĐẠT NGƯỠNG MÔ PHỎNG SO VỚI ĐÍCH (≤ 20%):** "
                    rf"Chênh lệch $C_{{\max}}$ giữa Biên trên và Biên dưới = **{ss_res['diff_Cmax_pct']:.2f}%** ($\le 20\%$) | "
                    rf"Chênh lệch $AUC_{{0-t}}$ giữa Biên trên và Biên dưới = **{ss_res['diff_AUC_pct']:.2f}%** ($\le 20\%$). "
                )
            else:
                st.error(
                    f"❌ **VƯỢT NGƯỠNG MÔ PHỎNG 20% SO VỚI ĐÍCH:** "
                    f"Chênh lệch $C_{{\\max}}$ = **{ss_res['diff_Cmax_pct']:.2f}%** | "
                    f"Chênh lệch $AUC_{{0-t}}$ = **{ss_res['diff_AUC_pct']:.2f}%** (> 20%). Cần thu hẹp biên độ tiêu chuẩn hòa tan!"
                )

            render_table_glossary_popover(ss_res["spec_summary_df"].columns, key_prefix="tab6_ss_summary")
            report_dataframe(
                "Biên hòa tan", "Thông số dược động học và sai khác tại các biên hòa tan",
                ss_res["spec_summary_df"],
                column_config=get_column_config(ss_res["spec_summary_df"].columns),
                width="stretch",
                hide_index=True,
            )
