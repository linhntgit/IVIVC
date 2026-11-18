import re
import unittest
from components.math_display import format_canvas_column_label
from components.table_glossary import (
    GLOSSARY_REGISTRY,
    find_glossary_entry,
    _format_markdown_inline,
    get_column_config,
)


def test_vbe_columns_resolved_in_glossary():
    """Kiểm tra toàn bộ các cột của bảng hòa tan VBE và bảng tiêu chuẩn pháp quy đều có định nghĩa chuẩn."""
    cols = [
        "Time",
        "Time_h",
        "R Mean (%)",
        "R CV (%)",
        "R n",
        "T Mean (%)",
        "T CV (%)",
        "T n",
        "R SD (%)",
        "T SD (%)",
        "R SE (%)",
        "T SE (%)",
        "|Rt - Tt| (%)",
        "(Rt - Tt)²",
        "Được chọn tính f1/f2",
        "Tiêu chí Pháp quy",
        "Giá trị Thực tế",
        "Trạng thái",
        "Nguồn biến thiên",
        "Bậc tự do (DF)",
        "Tổng bình phương (SS)",
        "Trung bình bình phương (MS)",
        "Giá trị F",
        "p-value",
    ]
    for col in cols:
        entry = find_glossary_entry(col)
        assert entry is not None, f"Cột '{col}' không tìm thấy trong từ điển thuật ngữ!"
        assert entry.get("meaning") != "Thông số tính toán hoặc dữ liệu đo lường trong bảng.", (
            f"Cột '{col}' bị rơi vào fallback mặc định!"
        )
        assert "guidance" in entry and len(entry["guidance"]) > 0


def test_markdown_inline_formatting():
    """Kiểm tra helper _format_markdown_inline chuyển đổi triệt để các ký hiệu plain text sang thẻ HTML."""
    raw_text = "Thời gian `h` và nồng độ **Cmax** đạt mức *tối đa*."
    res = _format_markdown_inline(raw_text)
    assert "**" not in res, "Còn sót ký tự **"
    assert "`" not in res, "Còn sót ký tự `"
    assert "<code" in res and "</code>" in res, "Thẻ <code> chưa được sinh ra!"
    assert "<strong" in res and "</strong>" in res, "Thẻ <strong> chưa được sinh ra!"
    assert "<em" in res and "</em>" in res, "Thẻ <em> chưa được sinh ra!"


def test_get_column_config_vbe():
    """Kiểm tra hàm get_column_config tự động gắn tooltip cho các cột bảng VBE."""
    cols = ["Time", "R Mean (%)", "R CV (%)", "R n", "Trạng thái"]
    config = get_column_config(cols)
    assert len(config) == len(cols)
    for c in cols:
        assert c in config
        cfg = config[c]
        help_val = cfg.get("help") if isinstance(cfg, dict) else getattr(cfg, "help", None)
        assert help_val is not None
        assert help_val != f"Thông số: {c}"


def test_tab1_columns_resolved_in_glossary():
    """Kiểm tra toàn bộ 24 cột của Phân hệ 1 (bảng nhập liệu, bảng so sánh 3 ngăn và bảng tách phần dư Feathering) đều có định nghĩa chuẩn."""
    tab1_cols = [
        "Thời gian (h)",
        "Nồng độ (mg/L)",
        "Mô hình",
        "Số ngăn",
        "Số tham số (p)",
        "WSS",
        "R²",
        "R² hiệu chỉnh",
        "AIC",
        "BIC",
        "Max %CV tham số",
        "Chẩn đoán Khả định danh",
        "Vc (L)",
        "Vdss (L)",
        "CL (L/h)",
        "k10 (h⁻¹)",
        "k12 (h⁻¹)",
        "k21 (h⁻¹)",
        "t1/2,λz (h)",
        "AUC_0-∞ (mg·h/L)",
        "MRT_IV (h)",
        "Tham số",
        "Ý nghĩa",
        "Đơn vị",
        "Ước lượng (θ̂)",
        "Sai số chuẩn (SE)",
        "%CV (RSE %)",
        "95% CI Cận dưới",
        "95% CI Cận trên",
        "Đánh giá độ chụm",
        "Thời gian t (h)",
        "C_obs (mg/L)",
        "ln(C_obs)",
        "C_ngoại suy pha cuối",
        "Phần dư bậc 1 (R1 = C_obs - C_cuối)",
        "R1_ngoại suy pha phân bố",
        "Phần dư bậc 2 (R2)",
    ]
    for col in tab1_cols:
        entry = find_glossary_entry(col)
        assert entry is not None, f"Cột Phân hệ 1 '{col}' không tìm thấy trong từ điển thuật ngữ!"
        assert entry.get("meaning") != "Thông số tính toán hoặc dữ liệu đo lường trong bảng."
        assert "guidance" in entry and len(entry["guidance"]) > 0
    # Đảm bảo không nhầm Số tham số (p) với p-value hoặc Phần dư bậc 2 (R2) với R²
    assert find_glossary_entry("Số tham số (p)")["label"] == "Số tham số (p)"
    assert find_glossary_entry("Phần dư bậc 2 (R2)")["label"] == "Phần dư bậc 2 (R2)"


def _col_type(cfg_item):
    if isinstance(cfg_item, dict):
        return cfg_item.get("type_config", {}).get("type")
    return getattr(cfg_item, "type_config", {}).get("type")


def _col_help(cfg_item):
    if isinstance(cfg_item, dict):
        return cfg_item.get("help")
    return getattr(cfg_item, "help", None)


def _col_format(cfg_item):
    if isinstance(cfg_item, dict):
        return cfg_item.get("type_config", {}).get("format")
    return getattr(cfg_item, "type_config", {}).get("format")


def test_tab2_deconv_columns_resolved_in_glossary():
    """Kiểm tra toàn bộ cột bảng Hộp trắng & NCA ở Phân hệ 2 giải mã chính xác và không nhầm %F_abs với F."""
    tab2_cols = [
        "Thời gian t (h)",
        "C(t) (mg/L)",
        "C_obs(t) (mg/L)",
        "ΔAUC (mg·h/L)",
        "k10 · AUC_0-t (mg/L)",
        "C(t) + k10·AUC_0-t",
        "Xp(t) / Vc (mg/L)",
        "C + Xp/Vc + k10·AUC",
        "A_abs ban đầu (mg)",
        "Điều chỉnh đơn điệu (mg)",
        "Hiệu chỉnh bình nguyên (mg)",
        "Hiệu chỉnh phân bố Xp (mg)",
        "Tốc độ thải trừ v_elim (mg/h)",
        "Lượng thải trừ tích lũy (mg)",
        "A_abs(t) (mg)",
        "A_abs(t) tích lũy (mg)",
        "A_abs(t) hiệu chỉnh (mg)",
        "%F(t) (% Liều)",
        "%F_abs(t) (Chuẩn hóa %)",
        "Khoảng Δt (h)",
        "C_tái tạo(t) (mg/L)",
        "Tốc độ bậc thang R_in (mg/h)",
        "Lượng hấp thu ΔA (mg)",
        "R_in(t) (mg/h)",
        "Công thức Đường uống",
        "Liều D_oral (mg)",
        "Cmax (mg/L)",
        "Tmax (h)",
        "λz (h⁻¹)",
        "t1/2 (h)",
        "AUC_0-t (mg·h/L)",
        "AUC_0-∞ (mg·h/L)",
        "%AUC ngoại suy (%)",
        "AUMC_0-∞ (mg·h²/L)",
        "MRT_oral (h)",
        "F (%)",
        "Sinh khả dụng tuyệt đối F",
    ]
    for col in tab2_cols:
        entry = find_glossary_entry(col)
        assert entry is not None, f"Cột Phân hệ 2 '{col}' không tìm thấy!"
        assert entry.get("meaning") != "Thông số tính toán hoặc dữ liệu đo lường trong bảng."
    assert find_glossary_entry("%F_abs(t) (Chuẩn hóa %)")["label"] == "%F_abs(t) (Chuẩn hóa %)"
    assert find_glossary_entry("%F(t) (% Liều)")["label"] == "%F(t) (% Liều)"
    assert find_glossary_entry("F (%)")["label"] == "Sinh khả dụng tuyệt đối F"
    cfg = get_column_config(tab2_cols)
    assert _col_type(cfg["%F_abs(t) (Chuẩn hóa %)"]) == "number"
    assert _col_format(cfg["%F_abs(t) (Chuẩn hóa %)"]) == "%.4f"
    assert _col_type(cfg["Công thức Đường uống"]) == "text"


def test_tab4_ivivc_columns_resolved_in_glossary():
    """Kiểm tra các cột Đồ thị Levy, Level A và các trường chữ F không bị nhầm lẫn tại Phân hệ 4."""
    tab4_cols = [
        "Mức phần trăm (%)",
        "Phần trăm số (%)",
        "t_vitro (h)",
        "t_vivo (h)",
        "Tỷ số t_vivo / t_vitro",
        "Ngoại suy thời gian in vitro",
        "% Hòa tan In Vitro (%F_diss)",
        "% Hấp thu In Vivo (%F_abs)",
        "F_inf",
        "F-thống kê",
    ]
    for col in tab4_cols:
        entry = find_glossary_entry(col)
        assert entry is not None, f"Cột Phân hệ 4 '{col}' không tìm thấy!"
        assert entry.get("meaning") != "Thông số tính toán hoặc dữ liệu đo lường trong bảng."
    assert find_glossary_entry("% Hấp thu In Vivo (%F_abs)")["label"] == "%F_abs(t) (Chuẩn hóa %)"
    assert find_glossary_entry("% Hòa tan In Vitro (%F_diss)")["label"] == "% Hòa tan (%)"
    assert find_glossary_entry("F_inf")["label"] == "Độ hòa tan cực đại F_∞ (%)"
    assert find_glossary_entry("F-thống kê")["label"] == "Giá trị F"
    cfg = get_column_config(tab4_cols)
    assert _col_type(cfg["Ngoại suy thời gian in vitro"]) == "text"
    assert _col_type(cfg["Tỷ số t_vivo / t_vitro"]) == "number"


def test_tab5_tab6_validation_and_whitebox_columns():
    """Kiểm tra cột Thẩm định (Phân hệ 5) & Hộp trắng Tích chập (Phân hệ 5/6) giải mã đúng A_abs,pred và kiểu cột FDA."""
    cols = [
        "t_vivo lấy mẫu (h)",
        "t_vitro quy đổi (h)",
        "%F_diss(t_vitro) (%)",
        "%F_abs,pred(t_vivo) (%)",
        "A_abs,pred(t) (mg)",
        "R_in,pred(t) (mg/h)",
        "C_pred(t) (mg/L)",
        "Công thức",
        "Công thức Kiểm định Ngoại",
        "Liều (mg)",
        "Cmax Quan sát (mg/L)",
        "Cmax Dự đoán (mg/L)",
        "%PE (Cmax) [≤15%]",
        "%PE (Cmax) [≤10%]",
        "AUC_0-t Quan sát (mg·h/L)",
        "AUC_0-t Dự đoán (mg·h/L)",
        "%PE (AUC_0-t) [≤15%]",
        "%PE (AUC_0-t) [≤10%]",
        "Sai số TB Công thức (%)",
        "Tiêu chuẩn Đơn lẻ (≤15%)",
        "Kết luận FDA (≤10%)",
    ]
    for col in cols:
        entry = find_glossary_entry(col)
        assert entry is not None, f"Cột Phân hệ 5/6 '{col}' không tìm thấy!"
        assert entry.get("meaning") != "Thông số tính toán hoặc dữ liệu đo lường trong bảng."
    assert find_glossary_entry("%F_abs,pred(t_vivo) (%)")["label"] == "%F_abs,pred(t_vivo) (%)"
    assert find_glossary_entry("%F_diss(t_vitro) (%)")["label"] == "%F_diss(t_vitro) (%)"
    a_abs_entry = find_glossary_entry("A_abs,pred(t) (mg)")
    assert a_abs_entry["label"] == "A_abs,pred(t) (mg)"
    assert "F_tb" in a_abs_entry["short_help"]
    assert find_glossary_entry("AUC_0-t Quan sát (mg·h/L)")["label"] == "AUC0-t thực nghiệm (mg·h/L)"
    assert find_glossary_entry("Cmax Quan sát (mg/L)")["label"] == "Cmax thực nghiệm (mg/L)"
    cfg = get_column_config(cols)
    assert _col_type(cfg["Sai số TB Công thức (%)"]) == "number"
    assert _col_type(cfg["Tiêu chuẩn Đơn lẻ (≤15%)"]) == "text"
    assert _col_type(cfg["Kết luận FDA (≤10%)"]) == "text"
    assert _col_format(cfg["%F_abs,pred(t_vivo) (%)"]) == "%.4f"
    assert _col_format(cfg["R_in,pred(t) (mg/h)"]) == "%.4f"
    assert _col_help(cfg["%F_abs,pred(t_vivo) (%)"]) != f"Thông số: %F_abs,pred(t_vivo) (%)"


def test_canvas_labels_no_misaligned_subscripts():
    """Đảm bảo nhãn hiển thị thuần văn bản (selectbox / dataframe) không chứa ký tự subscript Unicode lệch hàng."""
    forbidden_chars = set("ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
    sample_inputs = [
        "Cmax",
        "Tmax",
        "AUC_0-t",
        "AUC_0-∞",
        "AUC0-t",
        "AUC0-inf",
        "AUMC_0-t",
        "AUMC_0-∞ (mg·h²/L)",
        "AUC_0-∞/D",
        "t1/2",
        "t1/2,λz",
        "MRT_IV (h)",
        "MRT_oral (h)",
        "MAT_vivo (h)",
        "MDT_vitro (h)",
        "t_vitro (h)",
        "t_vivo (h)",
        "R_in(t) (mg/h)",
        "ΔAUC (t_{i-1}→t_i)",
        "k10 (h⁻¹)",
        "f1 (%)",
        "f2",
        "R2_adj",
        "Cₘₐₓ",
        "AUC₀₋ₜ",
        "AUC₀₋∞",
    ] + [entry.get("label", "") for entry in GLOSSARY_REGISTRY.values()]

    for raw in sample_inputs:
        out = format_canvas_column_label(raw)
        assert not any(c in forbidden_chars for c in out), f"Còn subscript chữ cái lệch hàng trong '{raw}' -> '{out}'"
        assert "₀₋" not in out, f"Còn subscript ghép '₀₋' lệch hàng trong '{raw}' -> '{out}'"
        assert "₁/₂" not in out, f"Còn ký tự '₁/₂' lệch hàng trong '{raw}' -> '{out}'"
        assert "_{" not in out, f"Còn cú pháp thô '_{{...}}' trong '{raw}' -> '{out}'"

    assert [format_canvas_column_label(x) for x in ("Cmax", "AUC_0-t", "AUC_0-∞")] == ["Cmax", "AUC0-t", "AUC0-∞"]
    assert [format_canvas_column_label(x) for x in ("Cmax", "AUC0-t", "AUC0-inf")] == ["Cmax", "AUC0-t", "AUC0-∞"]
    assert format_canvas_column_label("k10 (h⁻¹)") == "k₁₀ (h⁻¹)"
    assert format_canvas_column_label("f1 (%)") == "f₁ (%)"
    assert format_canvas_column_label("f2") == "f₂"
    assert format_canvas_column_label("ΔAUC (t_{i-1}→t_i)") == "ΔAUC (t_(i-1)→t_i)"


def test_svg_diagrams_no_raw_unicode_subscripts():
    """Đảm bảo mọi thẻ <text> trong SVG đã chuyển hoàn toàn chỉ số sang <tspan>, không sót ký tự Unicode lệch hàng."""
    import inspect
    from components import svg_diagrams as sd

    sub_sup_re = re.compile(r"[\u2070-\u209F\u1D2C-\u1D6A\u00B2\u00B3\u00B9]")
    svg_calls = [
        ("pk_1_bolus", lambda: sd.get_pk_curve_svg("bolus", 1)),
        ("pk_2_bolus", lambda: sd.get_pk_curve_svg("bolus", 2)),
        ("pk_1_oral", lambda: sd.get_pk_curve_svg("oral", 1)),
        ("pk_1_inf", lambda: sd.get_pk_curve_svg("infusion", 1)),
        ("comp_1_bolus", lambda: sd.get_compartment_svg(1, False, "bolus")),
        ("comp_2_oral", lambda: sd.get_compartment_svg(2, True, "oral")),
    ]
    for attr in dir(sd):
        if attr.startswith("get_") and attr.endswith("_svg") and attr not in ("get_compartment_svg", "get_pk_curve_svg"):
            fn = getattr(sd, attr)
            sig = inspect.signature(fn)
            if len(sig.parameters) == 0 or all(p.default is not inspect.Parameter.empty for p in sig.parameters.values()):
                svg_calls.append((attr, fn))

    for name, fn in svg_calls:
        svg = fn()
        for line in svg.splitlines():
            if "<text" in line:
                assert not sub_sup_re.search(line), f"SVG {name} còn sót ký tự sub/sup Unicode thô: {line.strip()}"


class TestTableGlossary(unittest.TestCase):
    def test_vbe_columns(self):
        test_vbe_columns_resolved_in_glossary()

    def test_markdown_inline(self):
        test_markdown_inline_formatting()

    def test_column_config(self):
        test_get_column_config_vbe()

    def test_tab1_columns(self):
        test_tab1_columns_resolved_in_glossary()

    def test_tab2_deconv_columns(self):
        test_tab2_deconv_columns_resolved_in_glossary()

    def test_tab4_ivivc_columns(self):
        test_tab4_ivivc_columns_resolved_in_glossary()

    def test_tab5_tab6_columns(self):
        test_tab5_tab6_validation_and_whitebox_columns()

    def test_canvas_labels_no_misaligned_subscripts(self):
        test_canvas_labels_no_misaligned_subscripts()

    def test_svg_diagrams_no_raw_unicode_subscripts(self):
        test_svg_diagrams_no_raw_unicode_subscripts()


if __name__ == "__main__":
    unittest.main()
