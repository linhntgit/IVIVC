import unittest
from components.table_glossary import find_glossary_entry, _format_markdown_inline, get_column_config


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


class TestTableGlossary(unittest.TestCase):
    def test_vbe_columns(self):
        test_vbe_columns_resolved_in_glossary()

    def test_markdown_inline(self):
        test_markdown_inline_formatting()

    def test_column_config(self):
        test_get_column_config_vbe()

    def test_tab1_columns(self):
        test_tab1_columns_resolved_in_glossary()


if __name__ == "__main__":
    unittest.main()
