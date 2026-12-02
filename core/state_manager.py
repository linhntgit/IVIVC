"""
Quản lý trạng thái tập trung (Centralized State Manager) và Bảo toàn Phiên làm việc (State Persistence).
Tuân thủ nghiêm ngặt quy tắc bảo toàn dữ liệu bảng và kết quả Fit khi chuyển Tab hoặc bật/tắt Bảng Trợ giúp.
Hỗ trợ xuất/nhập toàn bộ dự án ra định dạng JSON (.json).
"""

import io
import json
import zipfile
from typing import Dict, Any
import numpy as np
import pandas as pd
import streamlit as st

from core.input_validation import parse_number, validate_input_frame

from data.sample_datasets import (
    get_demo_iv_dataframe,
    get_demo_oral_dict,
    get_demo_dissolution_dict,
    get_demo_external_validation_data,
    get_demo_tab6_data,
    get_demo_vbe_dissolution_df,
)

TAB_NAMES = [
    "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)",
    "Phân hệ 2: PK Đường uống & Giải chập",
    "Phân hệ 3: Mô hình hóa Động học Hòa tan In Vitro",
    "Phân hệ 4: Thiết lập IVIVC (Mức A, B, C, D)",
    "Phân hệ 5: Thẩm định Nội & Ngoại (%PE)",
    "Phân hệ 6: Dự đoán Nồng độ & Biên Hòa tan",
    "Phân hệ 7: Thử nghiệm Tương đương Sinh học Ảo (VBE)",
]


def preserve_persistent_keys() -> None:
    """
    Sao lưu các khóa điều khiển bắt đầu bằng 'persist_' ở đầu mỗi lần chạy script
    để ngăn Streamlit thu hồi trạng thái widget khi ẩn/hiện hoặc chuyển phân hệ.
    """
    excluded = {'ui_load_project_json', 'ui_vbe_upload_summary', 'ui_vbe_upload_indiv'}
    saved = st.session_state.setdefault('_ui_values', {})
    for key in excluded:
        saved.pop(key, None)
    for key in list(st.session_state.keys()):
        if key.startswith('ui_') and key not in excluded:
            saved[key] = st.session_state[key]
        if key.startswith('persist_'):
            st.session_state[key] = st.session_state[key]
    for key, value in saved.items():
        if key not in st.session_state:
            st.session_state[key] = value


def init_session_state() -> None:
    """
    Khởi tạo tập trung tất cả biến trạng thái và bảng dữ liệu gốc trong st.session_state.
    Tuyệt đối không ghi đè hoặc xóa các kết quả đã tính toán nếu đã tồn tại.
    """
    # Remove only transient upload-widget state left by older persistence code.
    # Committed project data lives in the domain keys and is unaffected.
    if st.session_state.get('_widget_storage_schema') != 2:
        for key in ('ui_load_project_json', 'ui_vbe_upload_summary', 'ui_vbe_upload_indiv'):
            st.session_state.pop(key, None)
        st.session_state['_widget_storage_schema'] = 2
    preserve_persistent_keys()
    if st.session_state.pop('_reset_ui_pending', False):
        st.session_state['_ui_values'] = {}
        for key in list(st.session_state):
            if key.startswith(('ui_', 'upload_', 'editor_', '_editor_', '_export_', '_ver_')):
                st.session_state.pop(key, None)
        st.session_state.pop('_numerical_cache', None)
    if st.session_state.pop('_sync_help_toggle_pending', False):
        st.session_state['ui_top_help_toggle'] = bool(st.session_state.get('show_help_pane', True))
    if st.session_state.get('_state_initialized'):
        return

    for k, v in _session_defaults().items():
        if k not in st.session_state:
            st.session_state[k] = v
    st.session_state['_state_initialized'] = True


def _session_defaults() -> Dict[str, Any]:
    return {
        # Cấu hình giao diện & thông tin đào tạo, người thực hiện
        "show_help_pane": True,
        "active_tab": "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)",
        "institution_name": "Trường Đại học Dược Hà Nội",
        "department_name": "Bào chế và Công nghệ dược phẩm",
        "instructor_name": "Nguyễn Trần Linh",
        "student_name": "Học viên Cao học Dược",
        "student_id": "HV-2026-01",
        "student_class": "CH31",
        "student_course": "Khóa 31 (2024 - 2026)",
        "project_title": "Nghiên cứu Thiết lập & Thẩm định Tương quan IVIVC Viên nén Giải phóng Kéo dài",
        "export_format_project": "Gói dự án ZIP",

        # Hệ thống đơn vị
        "dose_unit": "mg",
        "conc_unit": "mg/L",
        "time_unit": "h",

        # --- TAB 1: Dữ liệu & Cấu hình Tham chiếu IV / UIR ---
        "iv_route": "Tiêm tĩnh mạch nhanh (IV Bolus)",
        "iv_dose": 100.0,
        "iv_t_inf": 1.0,
        "iv_use_tlag": False,
        "iv_weighting": "Đồng nhất (w = 1)",
        "df_iv": get_demo_iv_dataframe("IV Bolus"),
        "iv_fit_stage": None,          # Lưu kết quả khớp đồng thời 1, 2, 3 ngăn
        "locked_uir_model": None,      # Mô hình UIR đã khóa để truyền sang Tab 2, 5, 6
        "selected_uir_comp": 2,        # Ngăn đang xem chi tiết trên Tab 1 & Help Pane

        # --- TAB 2: Dữ liệu Đường uống & Giải chập ---
        "df_oral_dict": get_demo_oral_dict(),
        "oral_doses_dict": {
            "Công thức A (Chậm)": 100.0,
            "Công thức B (Trung bình)": 100.0,
            "Công thức C (Nhanh)": 100.0,
        },
        "oral_nca_stage": None,
        "oral_comp_fit_stage": {},
        "deconv_stage": None,
        "selected_deconv_method": "Loo-Riegelman (2 ngăn - Proost 1985)",
        "oral_lloq": 0.0,
        "deconv_tikhonov_lambda": 0.02,

        # --- TAB 3: Dữ liệu Hòa tan In Vitro & Mô hình Động học ---
        "df_diss_dict": get_demo_dissolution_dict(),
        "calibration_dissolution_stage": None,
        "locked_diss_models": {},      # Tên mô hình đại diện được chọn cho từng công thức
        "selected_diss_model_help": "Weibull",

        # --- TAB 4: Thiết lập Tương quan IVIVC (Level A, B, C, Multiple C, D) ---
        "ivivc_selected_formulations": [
            "Công thức A (Chậm)",
            "Công thức B (Trung bình)",
            "Công thức C (Nhanh)",
        ],
        "ivivc_deconv_source": "Loo-Riegelman (2 ngăn - Proost 1985)",
        "ivivc_use_levy_scaling": True,
        "ivivc_response_mode": "normalized_f_abs",
        "ivivc_use_tcutoff": False,
        "ivivc_tcutoff_h": 12.0,
        "ivivc_auto_tcutoff": True,
        "levy_scaling_model": "Tuyến tính (Linear: t_vivo = a + b·t_vitro)",
        "level_a_corr_model": "Tuyến tính (Linear: Y = β0 + β1·X)",
        "level_b_corr_model": "Tuyến tính (Linear: Y = β0 + β1·X)",
        "level_c_corr_model": "Tuyến tính (Linear: Y = β0 + β1·X)",
        "ivivc_stage": None,
        "locked_ivivc_model": None,
        "level_c_single_time": 4.0,
        "level_c_single_pk": "Cmax",
        "level_c_multi_times": [2.0, 6.0, 12.0],

        # --- TAB 5: Thẩm định Nội & Ngoại (Internal & External Validation) ---
        "df_ext_diss_dict": get_demo_external_validation_data()["df_ext_diss_dict"],
        "df_ext_plasma_dict": get_demo_external_validation_data()["df_ext_plasma_dict"],
        "ext_val_doses_dict": get_demo_external_validation_data()["ext_val_doses_dict"],
        "ext_selected_formulations": list(get_demo_external_validation_data()["df_ext_diss_dict"].keys()),
        "df_ext_diss": get_demo_external_validation_data()["df_ext_diss"],
        "df_ext_plasma": get_demo_external_validation_data()["df_ext_plasma"],
        "ext_val_dose": 100.0,
        "ext_val_name": "Lô Ngoại 1 (Trung bình - Nhanh)",
        "validation_internal_stage": None,
        "validation_external_stage": None,

        # --- TAB 6: Dự đoán Đơn/Đa liều & Biên Tiêu chuẩn Hòa tan ---
        "df_pred_diss": get_demo_tab6_data()["df_pred_diss"],
        "df_spec_limits": get_demo_tab6_data()["df_spec_limits"],
        "tab6_input_mode": "Bảng số liệu Hòa tan thực nghiệm",
        "tab6_weibull_alpha": 8.1,
        "tab6_weibull_beta": 1.19,
        "tab6_weibull_fmax": 99.0,
        "tab6_weibull_tlag": 0.0,
        "tab6_test_dose": 100.0,
        "tab6_ref_formulation": "Công thức B (Trung bình)",
        "tab6_md_maint_dose": 100.0,
        "tab6_md_load_dose": 100.0,
        "tab6_md_tau": 12.0,
        "tab6_md_n_doses": 8,
        "tab6_mec": 1.5,
        "tab6_mtc": 6.5,
        "tab6_spec_delta_pct": 8.0,
        "tab6_single_dose_stage": None,
        "tab6_multi_dose_stage": None,
        "tab6_safe_space_stage": None,

        # --- TAB 7: Thử nghiệm Tương đương Sinh học Ảo (Virtual Bioequivalence - VBE) ---
        "df_vbe_diss": get_demo_vbe_dissolution_df(),
        "df_vbe_indiv_units": None,
        "vbe_diss_time_unit": "Giờ (h)",
        "vbe_error_bar_mode": "±1 SD",
        "vbe_regulatory_mode": "US FDA",
        "vbe_f2_apply_85_rule": True,
        "vbe_selected_model_R": "Tự động theo AICc",
        "vbe_selected_model_T": "Tự động theo AICc",
        "vbe_fit_weighting": "Stabilized SE (1/SE²)",
        "vbe_fit_allow_lag": True,
        "vbe_study_design": "2x2 Crossover (TR / RT)",
        "vbe_n_subjects": 24,
        "vbe_target_power_pct": 80.0,
        "vbe_expected_gmr_pct": 95.0,
        "vbe_planning_cv_pct": 20.0,
        "vbe_planning_cv_t_pct": 20.0,
        "vbe_planning_separate_cv": False,
        "vbe_planning_scenarios": {},
        "vbe_planning_endpoint": "Cmax",
        "vbe_allocation_ratio": "1:1",
        "vbe_random_seed": 202607,
        "vbe_cv_intra_pct": 14.5,
        "vbe_cv_inter_pct": 22.0,
        "vbe_n_trials": 20,
        "vbe_dose_mg": 100.0,
        "vbe_pk_sampling_str": "0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 30, 36",
        "vbe_washout_days": 7.0,
        "vbe_fasted_fed": "Uống lúc đói (Fasted State)",
        "vbe_deduct_diss_var": False,
        "vbe_use_separate_intra_cv": False,
        "vbe_cv_intra_R_pct": 14.5,
        "vbe_cv_intra_T_pct": 14.5,
        "vbe_diss_cv_multiplier": 1.0,
        "vbe_dropout_pct": 0.0,
        "vbe_residual_error_cv": 0.0,
        "vbe_nca_method": "Linear-Up / Log-Down",
        "vbe_lloq": 0.0,
        "vbe_dosage_form_type": "Modified-Release (MR / ER)",
        "vbe_enable_rsabe_hvd": False,
        "vbe_is_nti_drug": False,
        "vbe_be_criteria_mode": "ABE",
        "vbe_ema_nti_cmax": False,
        "vbe_theta_low": 80.0,
        "vbe_theta_high": 125.0,
        "_ver_vbe_nsub": 0,
        "vbe_meta_medium": "Đệm phosphat pH 6.8 (900 mL)",
        "vbe_meta_ph": 6.8,
        "vbe_meta_apparatus": "USP Apparatus II (Cánh khuấy - Paddle)",
        "vbe_meta_rpm": 50,
        "vbe_stage": None,
        "vbe_sensitivity_df": None,
    }


def bump_editor_version(editor_key: str) -> None:
    """Tăng bộ đếm phiên bản của bảng dữ liệu để làm mới st.data_editor an toàn."""
    ver_key = f"_ver_{editor_key}"
    st.session_state[ver_key] = st.session_state.get(ver_key, 0) + 1
    st.session_state.pop(f'_editor_draft_{editor_key}', None)
    st.session_state.pop(f'_editor_invalid_{editor_key}', None)


def reset_all_to_demo() -> None:
    """Khôi phục toàn bộ dữ liệu mẫu Ground-Truth cho cả 7 phân hệ và chạy lại tính toán."""
    st.session_state["institution_name"] = "Trường Đại học Dược Hà Nội"
    st.session_state["department_name"] = "Bào chế và Công nghệ dược phẩm"
    st.session_state["instructor_name"] = "Nguyễn Trần Linh"
    st.session_state["student_name"] = "Học viên Cao học Dược"
    st.session_state["student_id"] = "HV-2026-01"
    st.session_state["student_class"] = "CH31"
    st.session_state["student_course"] = "Khóa 31 (2024 - 2026)"
    st.session_state["project_title"] = "Nghiên cứu Thiết lập & Thẩm định Tương quan IVIVC Viên nén Giải phóng Kéo dài"
    st.session_state["export_format_project"] = "Gói dự án ZIP"

    # Xóa các widget keys đã khởi tạo để tránh StreamlitAPIException; khi rerun các widget sẽ tự lấy lại base state
    st.session_state['_reset_ui_pending'] = True
    st.session_state['_calculation_versions'] = {}
    st.session_state.pop("_report_views", None)
    st.session_state["iv_route"] = "Tiêm tĩnh mạch nhanh (IV Bolus)"
    st.session_state["iv_dose"] = 100.0
    st.session_state["iv_t_inf"] = 1.0
    st.session_state["iv_use_tlag"] = False
    st.session_state["oral_lloq"] = 0.0
    st.session_state["df_iv"] = get_demo_iv_dataframe("IV Bolus")
    st.session_state["df_oral_dict"] = get_demo_oral_dict()
    st.session_state["oral_doses_dict"] = {
        "Công thức A (Chậm)": 100.0,
        "Công thức B (Trung bình)": 100.0,
        "Công thức C (Nhanh)": 100.0,
    }
    st.session_state["df_diss_dict"] = get_demo_dissolution_dict()
    st.session_state["ivivc_selected_formulations"] = [
        "Công thức A (Chậm)",
        "Công thức B (Trung bình)",
        "Công thức C (Nhanh)",
    ]
    st.session_state["ivivc_response_mode"] = "normalized_f_abs"
    st.session_state["ivivc_use_tcutoff"] = False
    st.session_state["ivivc_tcutoff_h"] = 12.0
    st.session_state["ivivc_auto_tcutoff"] = True
    ext_data = get_demo_external_validation_data()
    st.session_state["df_ext_diss_dict"] = ext_data["df_ext_diss_dict"]
    st.session_state["df_ext_plasma_dict"] = ext_data["df_ext_plasma_dict"]
    st.session_state["ext_val_doses_dict"] = ext_data["ext_val_doses_dict"]
    st.session_state["ext_selected_formulations"] = list(ext_data["df_ext_diss_dict"].keys())
    st.session_state["df_ext_diss"] = ext_data["df_ext_diss"]
    st.session_state["df_ext_plasma"] = ext_data["df_ext_plasma"]
    t6_data = get_demo_tab6_data()
    st.session_state["df_pred_diss"] = t6_data["df_pred_diss"]
    st.session_state["df_spec_limits"] = t6_data["df_spec_limits"]
    st.session_state["df_vbe_diss"] = get_demo_vbe_dissolution_df()
    st.session_state["df_vbe_indiv_units"] = None
    st.session_state["vbe_stage"] = None
    st.session_state["vbe_sensitivity_df"] = None

    # Tăng version_counter cho mọi bảng dữ liệu để làm mới giao diện
    for k in list(st.session_state.keys()):
        if k.startswith("_ver_"):
            st.session_state[k] += 1


def clear_all_data() -> None:
    """Xóa rỗng toàn bộ dữ liệu bảng, mô hình và kết quả tính toán để người dùng bắt đầu dự án mới."""
    st.session_state["project_title"] = ""
    st.session_state["student_name"] = ""
    st.session_state["student_id"] = ""
    st.session_state["student_class"] = ""
    st.session_state["student_course"] = ""

    # Dữ liệu bảng trống cho các phân hệ
    st.session_state["oral_lloq"] = 0.0
    st.session_state["df_iv"] = pd.DataFrame({
        "Thời gian (h)": pd.Series(dtype=float),
        "Nồng độ (mg/L)": pd.Series(dtype=float),
    })
    st.session_state["df_oral_dict"] = {
        "Công thức A": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "Nồng độ (mg/L)": pd.Series(dtype=float)}),
        "Công thức B": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "Nồng độ (mg/L)": pd.Series(dtype=float)}),
    }
    st.session_state["oral_doses_dict"] = {
        "Công thức A": 100.0,
        "Công thức B": 100.0,
    }
    st.session_state["df_diss_dict"] = {
        "Công thức A": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan": pd.Series(dtype=float)}),
        "Công thức B": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan": pd.Series(dtype=float)}),
    }
    st.session_state["df_ext_diss_dict"] = {
        "Lô Ngoại 1": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan": pd.Series(dtype=float)}),
    }
    st.session_state["df_ext_plasma_dict"] = {
        "Lô Ngoại 1": pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "Nồng độ (mg/L)": pd.Series(dtype=float)}),
    }
    st.session_state["ext_val_doses_dict"] = {"Lô Ngoại 1": 100.0}
    st.session_state["ext_selected_formulations"] = ["Lô Ngoại 1"]
    st.session_state["df_ext_diss"] = pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan": pd.Series(dtype=float)})
    st.session_state["df_ext_plasma"] = pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "Nồng độ (mg/L)": pd.Series(dtype=float)})

    st.session_state["df_pred_diss"] = pd.DataFrame({"Thời gian (h)": pd.Series(dtype=float), "% Hòa tan (Test)": pd.Series(dtype=float)})
    st.session_state["df_spec_limits"] = pd.DataFrame({
        "Thời gian (h)": pd.Series(dtype=float),
        "Giới hạn Dưới (%)": pd.Series(dtype=float),
        "Hòa tan Đích (%)": pd.Series(dtype=float),
        "Giới hạn Trên (%)": pd.Series(dtype=float),
    })
    st.session_state["df_vbe_diss"] = pd.DataFrame({
        "Thời gian (h)": pd.Series(dtype=float),
        "R_Mean (%)": pd.Series(dtype=float),
        "R_SD (%)": pd.Series(dtype=float),
        "T_Mean (%)": pd.Series(dtype=float),
        "T_SD (%)": pd.Series(dtype=float),
    })
    st.session_state["df_vbe_indiv_units"] = None

    # Xóa sạch toàn bộ kết quả tính toán và mô hình đã khóa
    st.session_state["iv_fit_stage"] = None
    st.session_state["locked_uir_model"] = None
    st.session_state["oral_nca_stage"] = None
    st.session_state["oral_comp_fit_stage"] = {}
    st.session_state["deconv_stage"] = None
    st.session_state["calibration_dissolution_stage"] = None
    st.session_state["locked_diss_models"] = {}
    st.session_state["ivivc_selected_formulations"] = ["Công thức A", "Công thức B"]
    st.session_state["ivivc_stage"] = None
    st.session_state["locked_ivivc_model"] = None
    st.session_state["validation_internal_stage"] = None
    st.session_state["validation_external_stage"] = None
    st.session_state["tab6_single_dose_stage"] = None
    st.session_state["tab6_multi_dose_stage"] = None
    st.session_state["tab6_safe_space_stage"] = None
    st.session_state["vbe_stage"] = None
    st.session_state["vbe_sensitivity_df"] = None

    # Xóa cache và reset UI
    st.session_state["_calculation_versions"] = {}
    st.session_state.pop("_report_views", None)
    st.session_state["_numerical_cache"] = {}
    st.session_state["_reset_ui_pending"] = True

    for k in list(st.session_state.keys()):
        if k.startswith(("_editor_draft_", "_editor_invalid_", "_export_")):
            st.session_state.pop(k, None)
        elif k.startswith("_ver_"):
            st.session_state[k] += 1

    # Điều hướng về Tab 1
    st.session_state["active_tab"] = "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)"
    st.session_state["persist_active_tab_radio"] = "Phân hệ 1: PK Tĩnh mạch / Tham chiếu (UIR)"


def _serialize_item(obj: Any) -> Any:
    """Tuần tự hóa đệ quy DataFrame, ndarray, số thực sang định dạng JSON-safe."""
    if isinstance(obj, pd.DataFrame):
        return {"__type__": "DataFrame", "data": obj.to_dict(orient="split"),
                "orient": "split", "dtypes": {str(k): str(v) for k, v in obj.dtypes.items()}}
    if isinstance(obj, np.ndarray):
        return {"__type__": "ndarray", "data": obj.tolist(), "dtype": str(obj.dtype)}
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.floating, float)):
        if np.isnan(obj) or np.isinf(obj):
            return None
        return float(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, dict):
        return {str(k): _serialize_item(v) for k, v in obj.items() if not callable(v)}
    if isinstance(obj, (list, tuple)):
        return [_serialize_item(x) for x in obj]
    return obj


def _deserialize_item(obj: Any) -> Any:
    """Khôi phục đệ quy cấu trúc dữ liệu từ JSON."""
    if isinstance(obj, dict):
        if obj.get("__type__") == "DataFrame":
            if obj.get("orient") != "split":  # Legacy v2 archives.
                return pd.DataFrame(obj["data"])
            frame = pd.DataFrame(**obj["data"])
            for col, dtype in obj.get("dtypes", {}).items():
                if col in frame and dtype not in ("object", "string"):
                    try:
                        frame[col] = frame[col].astype(dtype)
                    except (TypeError, ValueError):
                        pass  # A legacy nullable/datetime column may not roundtrip.
            return frame
        if obj.get("__type__") == "ndarray":
            return np.array(obj["data"], dtype=obj.get("dtype", "float64"))
        restored = {k: _deserialize_item(v) for k, v in obj.items()}
        # JSON object keys are strings; compartment models are indexed by int.
        models = restored.get('models')
        if isinstance(models, dict) and models and set(models) <= {'1', '2', '3'}:
            restored['models'] = {int(k): v for k, v in models.items()}
        return restored
    if isinstance(obj, list):
        return [_deserialize_item(x) for x in obj]
    return obj


EXPORTABLE_KEYS = [
    "institution_name",
    "department_name",
    "instructor_name",
    "student_name",
    "student_id",
    "student_class",
    "student_course",
    "project_title",
    "dose_unit",
    "conc_unit",
    "time_unit",
    "iv_route",
    "iv_dose",
    "iv_t_inf",
    "iv_use_tlag",
    "iv_weighting",
    "df_iv",
    "selected_uir_comp",
    "df_oral_dict",
    "oral_doses_dict",
    "selected_deconv_method",
    "oral_lloq",
    "deconv_tikhonov_lambda",
    "df_diss_dict",
    "ivivc_selected_formulations",
    "ivivc_deconv_source",
    "ivivc_use_levy_scaling",
    "ivivc_response_mode",
    "ivivc_use_tcutoff",
    "ivivc_tcutoff_h",
    "ivivc_auto_tcutoff",
    "levy_scaling_model",
    "level_a_corr_model",
    "level_b_corr_model",
    "level_c_corr_model",
    "level_c_single_time",
    "level_c_single_pk",
    "level_c_multi_times",
    "df_ext_diss_dict",
    "df_ext_plasma_dict",
    "ext_val_doses_dict",
    "ext_selected_formulations",
    "df_ext_diss",
    "df_ext_plasma",
    "ext_val_dose",
    "ext_val_name",
    "df_pred_diss",
    "df_spec_limits",
    "tab6_input_mode",
    "tab6_weibull_alpha",
    "tab6_weibull_beta",
    "tab6_weibull_fmax",
    "tab6_weibull_tlag",
    "tab6_test_dose",
    "tab6_ref_formulation",
    "tab6_md_maint_dose",
    "tab6_md_load_dose",
    "tab6_md_tau",
    "tab6_md_n_doses",
    "tab6_mec",
    "tab6_mtc",
    "tab6_spec_delta_pct",
    # Tab 7 VBE configuration & data
    "df_vbe_diss",
    "df_vbe_indiv_units",
    "vbe_diss_time_unit",
    "vbe_error_bar_mode",
    "vbe_regulatory_mode",
    "vbe_f2_apply_85_rule",
    "vbe_selected_model_R",
    "vbe_selected_model_T",
    "vbe_fit_weighting",
    "vbe_fit_allow_lag",
    "vbe_study_design",
    "vbe_n_subjects",
    "vbe_target_power_pct",
    "vbe_expected_gmr_pct",
    "vbe_planning_cv_pct",
    "vbe_planning_cv_t_pct",
    "vbe_planning_separate_cv",
    "vbe_planning_scenarios",
    "vbe_planning_endpoint",
    "vbe_allocation_ratio",
    "vbe_random_seed",
    "vbe_cv_intra_pct",
    "vbe_cv_inter_pct",
    "vbe_n_trials",
    "vbe_dose_mg",
    "vbe_pk_sampling_str",
    "vbe_washout_days",
    "vbe_fasted_fed",
    "vbe_deduct_diss_var",
    "vbe_use_separate_intra_cv",
    "vbe_cv_intra_R_pct",
    "vbe_cv_intra_T_pct",
    "vbe_diss_cv_multiplier",
    "vbe_dropout_pct",
    "vbe_residual_error_cv",
    "vbe_nca_method",
    "vbe_lloq",
    "vbe_dosage_form_type",
    "vbe_enable_rsabe_hvd",
    "vbe_is_nti_drug",
    "vbe_be_criteria_mode",
    "vbe_ema_nti_cmax",
    "vbe_theta_low",
    "vbe_theta_high",
    "vbe_meta_medium",
    "vbe_meta_ph",
    "vbe_meta_apparatus",
    "vbe_meta_rpm",
]

CALCULATED_STAGE_KEYS = [
    "iv_fit_stage",
    "locked_uir_model",
    "oral_nca_stage",
    "deconv_stage",
    "calibration_dissolution_stage",
    "locked_diss_models",
    "ivivc_stage",
    "locked_ivivc_model",
    "validation_internal_stage",
    "validation_external_stage",
    "tab6_single_dose_stage",
    "tab6_multi_dose_stage",
    "tab6_safe_space_stage",
    "vbe_stage",
    "vbe_sensitivity_df",
]


def export_project_json() -> str:
    """
    Xuất toàn bộ dữ liệu bảng, cấu hình, thông số mô hình đã khóa và các kết quả đã tính toán
    trong st.session_state ra chuỗi JSON (cho phép xem lại ngay sau khi tải lại mà không bắt buộc fit/mô phỏng lại).
    """
    from components.report_content import current_report_views

    payload = {"app_version": "2.1.0", "state": {}, "stages": {}, "locked_models_summary": {},
               "calculation_versions": dict(st.session_state.get('_calculation_versions', {}))}
    views = current_report_views()
    if views:
        payload["report_views"] = _serialize_item(views)
    for k in EXPORTABLE_KEYS:
        if k in st.session_state:
            payload["state"][k] = _serialize_item(st.session_state[k])

    for sk in CALCULATED_STAGE_KEYS:
        if sk in st.session_state and st.session_state[sk] is not None:
            payload["stages"][sk] = _serialize_item(st.session_state[sk])

    locked_diss = st.session_state.get("locked_diss_models", {})
    payload["locked_models_summary"]["diss_model_names"] = {
        k: v.get("model_name", "Weibull") for k, v in locked_diss.items() if isinstance(v, dict)
    }
    if st.session_state.get("locked_uir_model") is not None:
        payload["locked_models_summary"]["uir_pk_params"] = _serialize_item(
            st.session_state["locked_uir_model"].get("pk_params", {})
        )
    if st.session_state.get("locked_ivivc_model") is not None:
        ivm = st.session_state["locked_ivivc_model"]
        payload["locked_models_summary"]["ivivc_level_a"] = {
            "levy_a": ivm.get("levy_a"),
            "levy_b": ivm.get("levy_b"),
            "level_a_slope": ivm.get("level_a_slope"),
            "level_a_intercept": ivm.get("level_a_intercept"),
            "mean_F_bioavail": ivm.get("mean_F_bioavail"),
            "ivivc_response_mode": ivm.get("ivivc_response_mode", "normalized_f_abs"),
            "use_tcutoff": ivm.get("use_tcutoff", False),
            "tcutoff_h": ivm.get("tcutoff_h", 12.0),
        }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _validate_project_value(value, template):
    if isinstance(template, bool):
        if not isinstance(value, bool):
            raise ValueError('phải dùng giá trị đúng/sai (true hoặc false).')
    elif isinstance(template, (float, int)):
        number = parse_number(value)
        if isinstance(template, int) and not number.is_integer():
            raise ValueError('phải nhập số nguyên.')
        return int(number) if isinstance(template, int) else number
    elif isinstance(template, pd.DataFrame):
        if not isinstance(value, pd.DataFrame):
            raise ValueError('phải là một bảng dữ liệu.')
        if not value.empty:
            cleaned = validate_input_frame(value)
            if not all(pd.api.types.is_numeric_dtype(dtype) for dtype in value.dtypes):
                return cleaned
    elif isinstance(template, dict):
        if not isinstance(value, dict):
            raise ValueError('phải là một nhóm giá trị có tên.')
        if template:
            item_template = next(iter(template.values()))
            restored = {}
            for key, item in value.items():
                try:
                    restored[key] = _validate_project_value(item, item_template)
                except ValueError as exc:
                    raise ValueError(f'Mục "{key}" — {exc}') from exc
            return restored
    elif isinstance(template, list):
        if not isinstance(value, list):
            raise ValueError('phải là một danh sách.')
        if template:
            return [_validate_project_value(item, template[0]) for item in value]
    elif isinstance(template, str) and not isinstance(value, str):
        raise ValueError('phải là văn bản.')
    return value


def import_project_json(json_str: str) -> bool:
    """Validate imported inputs before replacing the current project."""
    from components.report_content import restore_report_views
    from core.be_rules import get_design_sequences, normalize_be_mode
    from core.vbe_engine import validate_vbe_individual_format

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Tệp JSON sai cú pháp tại dòng {exc.lineno}, cột {exc.colno}.') from exc
    if not isinstance(data, dict):
        raise ValueError('Tệp JSON phải chứa dữ liệu dự án ở dạng đối tượng.')
    state_dict = data.get('state', data)
    stages_dict = data.get('stages', {})
    versions = data.get('calculation_versions', {})
    if not all(isinstance(block, dict) for block in (state_dict, stages_dict, versions)):
        raise ValueError('Dữ liệu đầu vào, kết quả và phiên bản tính toán phải ở dạng đối tượng JSON.')

    defaults = _session_defaults()
    prepared = {}
    for key in EXPORTABLE_KEYS:
        if key not in state_dict:
            continue
        try:
            value = _deserialize_item(state_dict[key])
            if key == 'df_vbe_indiv_units' and value is not None:
                if not isinstance(value, pd.DataFrame):
                    raise ValueError('phải là bảng dữ liệu từng viên.')
                if not value.empty:
                    validate_vbe_individual_format(value)
            elif key not in ('vbe_meta_ph', 'vbe_meta_rpm'):
                value = _validate_project_value(value, defaults.get(key))
            # The pH/RPM descriptive fields also occur as numbers in older project files.
            prepared[key] = value
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f'Trường "{key}" trong tệp dự án chưa hợp lệ. {exc}') from exc
    try:
        stages = {key: _deserialize_item(stages_dict[key]) for key in CALCULATED_STAGE_KEYS if key in stages_dict}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError('Dữ liệu kết quả đã lưu trong tệp dự án sai cấu trúc.') from exc

    prepared['vbe_be_criteria_mode'] = normalize_be_mode(
        prepared.get('vbe_be_criteria_mode'), prepared.get('vbe_enable_rsabe_hvd'), prepared.get('vbe_is_nti_drug'),
    )
    if 'vbe_study_design' in prepared and 'vbe_allocation_ratio' not in prepared:
        sequences, _ = get_design_sequences(prepared['vbe_study_design'])
        prepared['vbe_allocation_ratio'] = ':'.join(['1'] * len(sequences))
    for key in EXPORTABLE_KEYS:
        st.session_state.pop(key, None)
    for key, value in prepared.items():
        st.session_state[key] = value
    for key in CALCULATED_STAGE_KEYS:
        st.session_state[key] = stages.get(key, {} if key == 'locked_diss_models' else None)
    st.session_state['oral_comp_fit_stage'] = {}
    st.session_state['_reset_ui_pending'] = True
    st.session_state['_calculation_versions'] = versions
    st.session_state['_report_views'] = restore_report_views(data.get('report_views'))

    for k in list(st.session_state.keys()):
        if k.startswith("_ver_"):
            st.session_state[k] += 1
    st.session_state['_state_initialized'] = False
    init_session_state()
    return True


def export_project_zip_bytes() -> bytes:
    """Xuất gói dự án nén .vbeproject.zip chứa project_state.json và các bảng CSV kết quả VBE."""
    json_str = export_project_json()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project_state.json", json_str.encode("utf-8"))
        if "df_vbe_diss" in st.session_state and isinstance(st.session_state["df_vbe_diss"], pd.DataFrame):
            zf.writestr("vbe_dissolution_RT.csv", st.session_state["df_vbe_diss"].to_csv(index=False).encode("utf-8-sig"))
        vbe_stage = st.session_state.get("vbe_stage")
        if isinstance(vbe_stage, dict):
            nca_df = vbe_stage.get("step6_nca_df")
            if isinstance(nca_df, pd.DataFrame):
                zf.writestr("vbe_individual_nca.csv", nca_df.to_csv(index=False).encode("utf-8-sig"))
            be_stats = vbe_stage.get("step7_be_stats", {})
            if isinstance(be_stats, dict):
                for stage_name, csv_name in (("endpoint_details_df", "vbe_regulatory_be_summary.csv"),
                                             ("trial_summary_df", "vbe_trial_summary.csv")):
                    df = be_stats.get(stage_name)
                    if isinstance(df, pd.DataFrame):
                        zf.writestr(csv_name, df.to_csv(index=False).encode("utf-8-sig"))
    return buf.getvalue()


def import_project_zip_bytes(zip_bytes: bytes) -> bool:
    """Khôi phục dự án từ file .vbeproject.zip hoặc .json."""
    buf = io.BytesIO(zip_bytes)
    if zipfile.is_zipfile(buf):
        buf.seek(0)
        with zipfile.ZipFile(buf, mode="r") as zf:
            if "project_state.json" not in zf.namelist():
                raise ValueError('Gói ZIP thiếu tệp project_state.json.')
            zip_bytes = zf.read("project_state.json")
    try:
        raw_str = zip_bytes.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ValueError('Tệp dự án phải là JSON mã hóa UTF-8 hoặc gói ZIP của ứng dụng.') from exc
    return import_project_json(raw_str)
