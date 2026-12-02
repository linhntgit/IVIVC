"""Use the tables and figures rendered by the research modules for both reports."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

import pandas as pd
import plotly.io as pio
import streamlit as st

from core.consistency import GROUPS, fingerprint, input_signature


MODULES = (
    ("Dược động học tĩnh mạch và hàm đáp ứng xung đơn vị (UIR)", ("iv",)),
    ("Dược động học đường uống và giải chập", ("oral",)),
    ("Động học và tương đồng hòa tan in vitro", ("diss",)),
    ("Tương quan in vitro - in vivo (IVIVC)", ("ivivc",)),
    ("Thẩm định nội và ngoại", ("validation",)),
    ("Dự đoán nồng độ và biên hòa tan", ("single", "multi", "spec")),
    ("Mô phỏng tương đương sinh học ảo (VBE)", ("vbe",)),
)
REPORT_VIEWS_KEY = "_report_views"
_capture = ContextVar("report_capture", default=None)


@dataclass(frozen=True)
class ReportItem:
    section: str
    title: str
    kind: str
    data: object


def _module_signature(module):
    groups = MODULES[module - 1][1]
    versions = st.session_state.get("_calculation_versions", {})
    signatures = []
    for group in groups:
        primary = GROUPS[group][3][0]
        calculated = st.session_state.get(primary) is not None
        signature = input_signature(group)
        if calculated and versions.get(group) != signature:
            return None
        signatures.append((signature, calculated))
    return fingerprint(signatures)


@contextmanager
def capture_report_views(module):
    """Publish a complete module view only after its render finishes."""
    items = {}
    token = _capture.set(items)
    try:
        yield
        signature = _module_signature(module)
        if signature is not None:
            entries = list(items.values())
            revision = fingerprint(entries)
            views = st.session_state.setdefault(REPORT_VIEWS_KEY, {})
            views[str(module)] = {"signature": signature, "revision": revision, "items": entries}
    finally:
        _capture.reset(token)


def _record(section, title, kind, data):
    items = _capture.get()
    items[section, title, kind] = dict(section=section, title=title, kind=kind, data=data)


def record_table(section, title, data, *, column_config=None, column_order=None, hide_index=True):
    if _capture.get() is None:
        return
    frame = data if isinstance(data, pd.DataFrame) else data.data
    if frame.empty:
        return
    config = column_config or {}
    columns = frame.columns if column_order is None else column_order
    columns = [col for col in columns if col in frame.columns and (col not in config or config[col] is not None)]
    if not columns:
        return
    view = frame.loc[:, columns].copy()
    if hide_index is False or (hide_index is None and not isinstance(view.index, pd.RangeIndex)):
        view = view.reset_index()
    labels = {
        column: settings.get("label") or column if isinstance(settings, dict) else settings
        for column, settings in config.items() if isinstance(settings, (dict, str))
    }
    _record(section, title, "table", view.rename(columns=labels))


def report_dataframe(section, title, data, **kwargs):
    result = st.dataframe(data, **kwargs)
    record_table(section, title, data, column_config=kwargs.get("column_config"),
                 column_order=kwargs.get("column_order"), hide_index=kwargs.get("hide_index"))
    return result


def report_plot(section, title, figure, **kwargs):
    result = st.plotly_chart(figure, **kwargs)
    if _capture.get() is not None:
        _record(section, title, "figure", pio.to_json(figure, remove_uids=True))
    return result


def current_report_views():
    views = st.session_state.get(REPORT_VIEWS_KEY, {})
    return {
        module: views[str(module)]
        for module in range(1, len(MODULES) + 1)
        if str(module) in views and views[str(module)]["signature"] == _module_signature(module)
    }


def restore_report_views(payload):
    """Read optional presentation data from a project without touching calculation state."""
    from core.state_manager import _deserialize_item

    views = {}
    if not isinstance(payload, dict):
        return views
    for module, view in payload.items():
        if module not in {str(i) for i in range(1, len(MODULES) + 1)} or not isinstance(view, dict):
            continue
        try:
            signature = view["signature"]
            items = [_deserialize_item(item) for item in view["items"]]
            if not isinstance(signature, str) or not all(
                isinstance(item["section"], str) and isinstance(item["title"], str)
                and ((item["kind"] == "table" and isinstance(item["data"], pd.DataFrame))
                     or (item["kind"] == "figure" and isinstance(item["data"], str)))
                for item in items
            ):
                continue
            views[module] = dict(signature=signature, revision=fingerprint(items), items=items)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
    return views


_INPUT_TABLES = {
    1: [("df_iv", "Nồng độ tham chiếu")],
    2: [("df_oral_dict", "Nồng độ đường uống")],
    3: [("df_diss_dict", "Hồ sơ hòa tan")],
    5: [("df_ext_diss_dict", "Hòa tan dùng cho thẩm định ngoại"),
        ("df_ext_plasma_dict", "Nồng độ dùng cho thẩm định ngoại")],
    6: [("df_pred_diss", "Hòa tan của công thức thử"), ("df_spec_limits", "Biên hòa tan và giá trị đích")],
    7: [("df_vbe_diss", "Tóm tắt hòa tan R và T"), ("df_vbe_indiv_units", "Hòa tan từng đơn vị R và T")],
}

# Legacy projects have numerical tables but no record of their presentation or display filters.
_SAVED_TABLES = {
    1: [("iv_fit_stage", "summary_df", "So sánh mô hình ngăn")],
    2: [("oral_nca_stage", "summary_df", "Thông số dược động học không ngăn")],
    3: [("calibration_dissolution_stage", "mdt_summary_df", "Thời gian hòa tan trung bình"),
        ("calibration_dissolution_stage", "pair_df", "So sánh hệ số f1 và f2")],
    4: [("ivivc_stage", "level_a.levy_df", "Dữ liệu đồng bộ thời gian Levy"),
        ("ivivc_stage", "level_a.level_a_df", "Dữ liệu tương quan mức A"),
        ("ivivc_stage", "level_a.level_a_models_df", "So sánh các mô hình mức A"),
        ("ivivc_stage", "level_b.models_mrt_df", "So sánh các mô hình mức B"),
        ("ivivc_stage", "level_c.df_single", "Dữ liệu tương quan mức C đơn"),
        ("ivivc_stage", "level_c.single_models_df", "So sánh các mô hình mức C đơn"),
        ("ivivc_stage", "level_c.df_multi_matrix", "Dữ liệu tương quan mức C đa điểm")],
    5: [("validation_internal_stage", "summary_df", "Sai số dự đoán khi thẩm định nội"),
        ("validation_external_stage", "summary_df", "Sai số dự đoán khi thẩm định ngoại")],
    6: [("tab6_single_dose_stage", "pk_summary_df", "Thông số dược động học đơn liều"),
        ("tab6_multi_dose_stage", "ss_table", "Thông số dược động học khoảng liều cuối"),
        ("tab6_safe_space_stage", "spec_summary_df", "Kết quả đánh giá biên hòa tan")],
    7: [("vbe_stage", "step2_f1f2.criteria_df", "Điều kiện áp dụng hệ số f2"),
        ("vbe_stage", "step2_f1f2.comparison_df", "So sánh hòa tan R và T"),
        ("vbe_stage", "step3_fitting.diagnostics_df", "Chẩn đoán mô hình hòa tan"),
        ("vbe_stage", "step6_nca_df", "Thông số dược động học cá thể"),
        ("vbe_stage", "step7_be_stats.trial_summary_df", "Tổng hợp các thử nghiệm ảo"),
        ("vbe_stage", "step7_be_stats.endpoint_details_df", "Chi tiết chỉ tiêu tương đương sinh học"),
        ("vbe_stage", "step7_be_stats.trial1_endpoint_df", "Kết quả thử nghiệm ảo thứ nhất"),
        ("vbe_stage", "step7_be_stats.trial1_tmax_nonpar.summary_df", "Phân tích phi tham số Tmax")],
}


def module_report_items(module, views):
    inputs = []
    for key, title in _INPUT_TABLES.get(module, ()):
        value = st.session_state.get(key)
        frames = value.items() if isinstance(value, dict) else [(None, value)]
        for name, frame in frames:
            if isinstance(frame, pd.DataFrame) and not frame.empty:
                if key == "df_vbe_diss":
                    unit = st.session_state.get("vbe_diss_time_unit")
                    if unit and "Time" in frame.columns:
                        frame = frame.rename(columns={"Time": f"Thời gian ({unit})"})
                inputs.append(ReportItem("Dữ liệu đầu vào", f"{title} ({name})" if name else title, "table", frame))
    if module in views:
        results = [ReportItem(**item) for item in views[module]["items"]]
        return inputs + results + list(_result_context(module))
    for key, path, title in _SAVED_TABLES.get(module, ()):
        data = st.session_state.get(key)
        for part in path.split("."):
            data = data.get(part) if isinstance(data, dict) else None
        if isinstance(data, pd.DataFrame) and not data.empty:
            inputs.append(ReportItem("Kết quả đã lưu", title, "table", data))
    return inputs + list(_result_context(module))


def _result_context(module):
    """Retain model choices and study outcomes shown outside tabular widgets."""
    if module == 1:
        model = st.session_state.get("locked_uir_model") or {}
        if model.get("model_name"):
            yield ReportItem("Hàm đáp ứng xung đơn vị", f"Mô hình đã khóa – {model['model_name']}.", "text", None)
    elif module == 2:
        method = st.session_state.get("selected_deconv_method")
        if method and st.session_state.get("deconv_stage"):
            yield ReportItem("Giải chập", f"Phương pháp đã chọn – {method}.", "text", None)
    elif module == 3:
        models = st.session_state.get("locked_diss_models") or {}
        if models:
            table = pd.DataFrame(
                [(name, model.get("model_name"), model.get("equation_str"), model.get("R2"), model.get("AIC"))
                 for name, model in models.items()],
                columns=["Công thức", "Mô hình", "Phương trình", "R²", "AIC"],
            )
            yield ReportItem("Khớp mô hình hòa tan", "Mô hình hòa tan đã khóa theo công thức", "table", table)
    elif module == 4:
        stage = st.session_state.get("ivivc_stage") or {}
        level_a = stage.get("level_a") or {}
        if level_a.get("is_single_formulation"):
            yield ReportItem("Tương quan mức A",
                             "Mô hình mức A được hiệu chuẩn từ một công thức ở chế độ thăm dò. "
                             "Các mức B, C và D không áp dụng cho dữ liệu này.", "text", None)
    elif module == 5:
        internal = st.session_state.get("validation_internal_stage") or {}
        if "complete" in internal:
            status = ("Chưa đủ dữ liệu" if not internal["complete"]
                      else "Đạt" if internal.get("overall_pass") else "Không đạt")
            yield ReportItem("Thẩm định nội", f"Kết luận của phân hệ – {status}.", "text", None)
        external = st.session_state.get("validation_external_stage") or {}
        if external.get("conclusion_vi"):
            yield ReportItem("Thẩm định ngoại", f"Kết luận của phân hệ – {external['conclusion_vi']}", "text", None)
    elif module == 6:
        stage = st.session_state.get("tab6_safe_space_stage") or {}
        if stage and not stage.get("evaluable"):
            yield ReportItem("Biên hòa tan",
                             "Kết quả tại các biên là dự đoán mô tả. Phân hệ chưa xác nhận điều kiện đánh giá biên.",
                             "text", None)
    elif module == 7:
        stage = st.session_state.get("vbe_stage") or {}
        stats = stage.get("step7_be_stats") or {}
        values = [stats.get(key) for key in ("P_BE_itt_pct", "n_passing", "n_requested",
                                             "P_BE_itt_ci95_low", "P_BE_itt_ci95_high")]
        if all(value is not None for value in values):
            probability, passing, requested, low, high = values
            yield ReportItem("Phân tích tương đương sinh học",
                             f"Xác suất đạt theo mô phỏng P(BE) = {probability:.1f}% "
                             f"({passing}/{requested} thử nghiệm yêu cầu, khoảng tin cậy 95% {low:.1f}%–{high:.1f}%). "
                             "Ước lượng này được tính theo các giả định của mô phỏng.", "text", None)
