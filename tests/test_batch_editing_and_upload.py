"""
Bộ kiểm thử tự động cho cơ chế Batch Editing (st.form) và Nạp tệp CSV/Excel kèm kiểm tra cấu trúc.
Xác nhận:
1. Nhập liệu đệm qua st.form: Lưu thành công, dữ liệu được chuyển vào session_state để app tính toán.
2. Dữ liệu không đổi khi bấm Lưu: Không gây mutation, bảo toàn kết quả fit.
3. Dữ liệu lỗi khi sửa: Bị chặn, không làm hỏng bảng gốc.
4. Nạp file CSV/Excel hợp lệ: Nạp thành công vào bảng.
5. Nạp file CSV/Excel sai cấu trúc (thiếu cột, chứa chữ, rỗng, số âm): Bị từ chối và báo lỗi rõ ràng.
"""

import io
import json
from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
import numpy as np
import streamlit as st
from streamlit.testing.v1 import AppTest

from components.persistent_data_editor import validate_and_parse_uploaded_file, render_persistent_editor
from core.state_manager import init_session_state


def edit_form(at, delta, index=0):
    """Giả lập việc sửa bảng và bấm nút Lưu & Áp dụng thay đổi trên form."""
    states = at._tree.get_widget_states()
    widget = states.widgets.add()
    df_proto = at.dataframe[index].proto
    widget.id = df_proto.id
    widget.string_value = json.dumps(delta)
    if df_proto.form_id:
        for btn in at.button:
            if btn.proto.form_id == df_proto.form_id:
                sub = states.widgets.add()
                sub.id = btn.proto.id
                sub.bool_value = True
                break
    at._run(states)
    assert not at.exception, [e.message for e in at.exception]


def test_validator_csv_and_excel():
    target_cols = ["Thời gian (h)", "Nồng độ (mg/L)"]

    # 1. CSV hợp lệ
    csv_bytes = b"Time,Conc\n0,0\n1,5.2\n2,8.4\n4,12.1\n"
    df_csv = validate_and_parse_uploaded_file(io.BytesIO(csv_bytes), "test.csv", target_cols, min_rows=3)
    assert df_csv.shape == (4, 2)
    assert list(df_csv.columns) == target_cols
    assert df_csv.iloc[1, 1] == 5.2

    # 2. Excel hợp lệ
    buf = io.BytesIO()
    df_sample = pd.DataFrame({"Thời gian (h)": [0.0, 1.0, 2.0], "Nồng độ (mg/L)": [0.0, 10.5, 7.2]})
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_sample.to_excel(writer, index=False)
    buf.seek(0)
    df_xl = validate_and_parse_uploaded_file(buf, "test.xlsx", target_cols, min_rows=2)
    assert df_xl.shape == (3, 2)
    assert df_xl.iloc[1, 1] == 10.5

    # 3. File thiếu cột
    short_csv = b"Time\n0\n1\n2\n"
    try:
        validate_and_parse_uploaded_file(io.BytesIO(short_csv), "short.csv", target_cols)
        assert False, "Phải bắt lỗi thiếu cột"
    except ValueError as e:
        assert "cần có ít nhất 2 cột" in str(e)

    # 4. File chứa chữ trong cột số
    bad_csv = b"Time,Conc\n0,0\n1,KhongXacDinh\n2,8.4\n"
    try:
        validate_and_parse_uploaded_file(io.BytesIO(bad_csv), "bad.csv", target_cols)
        assert False, "Phải bắt lỗi ô chứa chữ"
    except ValueError as e:
        assert "không phải số" in str(e)

    # 5. File có thời gian âm
    neg_csv = b"Time,Conc\n-1,0\n1,5.2\n2,8.4\n"
    try:
        validate_and_parse_uploaded_file(io.BytesIO(neg_csv), "neg.csv", target_cols)
        assert False, "Phải bắt lỗi thời gian âm"
    except ValueError as e:
        assert "không được âm" in str(e)

    # 6. File không đủ số dòng tối thiểu
    few_csv = b"Time,Conc\n0,0\n"
    try:
        validate_and_parse_uploaded_file(io.BytesIO(few_csv), "few.csv", target_cols, min_rows=3)
        assert False, "Phải bắt lỗi không đủ dòng"
    except ValueError as e:
        assert "tối thiểu 3 dòng" in str(e)

    print("PASS: test_validator_csv_and_excel")


def test_batch_editing_tab1_saves_and_updates_model():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    initial_c0 = at.session_state["df_iv"].iloc[0, 1]
    updated_c0 = float(initial_c0 * 1.01)

    # Sửa ô nồng độ rồi lưu bảng.
    col_name = at.session_state["df_iv"].columns[1]
    edit_form(at, {"edited_rows": {"0": {col_name: updated_c0}}, "added_rows": [], "deleted_rows": []})

    # Số liệu trong session_state phải được cập nhật
    assert at.session_state["df_iv"].iloc[0, 1] == updated_c0
    # Số liệu hiển thị trong bảng cũng phải là số liệu vừa sửa
    assert float(at.dataframe[0].value.iloc[0, 1]) == updated_c0
    print("PASS: test_batch_editing_tab1_saves_and_updates_model")


def test_upload_valid_file_tab1_updates_session_and_table():
    from data.sample_datasets import get_demo_iv_dataframe
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    new_data = pd.DataFrame({
        "Thời gian (h)": [0.0, 0.5, 1.0, 2.0, 4.0],
        "Nồng độ (mg/L)": [50.0, 40.0, 30.0, 20.0, 10.0],
    })
    csv_bytes = new_data.to_csv(index=False).encode("utf-8-sig")

    at.file_uploader(key="upload_tab1_iv").upload("new_iv.csv", csv_bytes, "text/csv").run()
    at.button(key="apply_tab1_upload").click().run()
    assert not at.exception

    # Bảng trong session_state phải nhận dữ liệu từ file
    assert at.session_state["df_iv"].shape == (5, 2)
    assert at.session_state["df_iv"].iloc[0, 1] == 50.0
    assert at.session_state["df_iv"].iloc[4, 1] == 10.0
    # Bảng hiển thị cũng phải khớp chính xác
    assert float(at.dataframe[0].value.iloc[0, 1]) == 50.0
    print("PASS: test_upload_valid_file_tab1_updates_session_and_table")


def test_upload_invalid_file_tab1_shows_error_and_preserves_table():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    original_shape = at.session_state["df_iv"].shape
    original_val = at.session_state["df_iv"].iloc[0, 1]

    # Tải file lỗi (chỉ có 1 cột)
    invalid_csv = b"OnlyTime\n0\n1\n2\n"
    at.file_uploader(key="upload_tab1_iv").upload("bad.csv", invalid_csv, "text/csv").run()
    at.button(key="apply_tab1_upload").click().run()

    # Phải có thông báo lỗi hiển thị
    assert at.error, "Phải hiển thị thông báo lỗi khi tải file sai cấu trúc"
    # Dữ liệu bảng ban đầu KHÔNG được bị thay đổi hoặc hư hỏng
    assert at.session_state["df_iv"].shape == original_shape
    assert at.session_state["df_iv"].iloc[0, 1] == original_val
    print("PASS: test_upload_invalid_file_tab1_shows_error_and_preserves_table")


def test_wrong_formats_are_reported_at_the_original_row():
    csv_bytes = b'Time,Conc\n0,2\n\nnot-a-time,not-a-number\n2,3\n3,4\n'
    try:
        validate_and_parse_uploaded_file(io.BytesIO(csv_bytes), 'test.csv', ['Time', 'Conc'])
        assert False, 'A row with two invalid values must not disappear'
    except ValueError as exc:
        assert 'Dòng 3, cột "Time"' in str(exc)
        assert 'Dòng 3, cột "Conc"' in str(exc)

    file = io.BytesIO()
    pd.DataFrame({' Time ': [0, 1], 'Conc': [date(2026, 11, 19), 2]}).to_excel(file, index=False)
    file.seek(0)
    try:
        validate_and_parse_uploaded_file(file, 'test.xlsx', ['Time', 'Conc'])
        assert False, 'An Excel date must not become a number'
    except ValueError as exc:
        assert 'Dòng 1, cột "Conc"' in str(exc) and 'không phải số' in str(exc)


def test_editor_preserves_invalid_number_and_date_draft():
    at = AppTest.from_string('''
from datetime import date
import pandas as pd
import streamlit as st
from components.persistent_data_editor import render_persistent_editor
st.session_state.setdefault('input_table', pd.DataFrame({'Số': [1., 2.], 'Ngày': [date(2026, 11, 19)] * 2}))
render_persistent_editor('input_table', 'mixed', enable_upload=False,
                         column_config={'Ngày': st.column_config.DateColumn('Ngày', min_value=date(2026, 1, 1))})
''').run()
    edit_form(at, {'edited_rows': {'0': {'Số': 'abc', 'Ngày': '31/02/2026'}}})
    assert at.session_state['input_table'].iloc[0].tolist() == [1., date(2026, 11, 19)]
    assert at.session_state['_editor_draft_mixed'].iloc[0].tolist() == ['abc', '31/02/2026']
    assert 'Dòng 1, cột "Số"' in at.error[0].value
    assert 'Dòng 1, cột "Ngày"' in at.error[0].value
    edit_form(at, {'edited_rows': {'0': {'Số': '1.25', 'Ngày': '20/11/2026'}}})
    assert at.session_state['input_table'].iloc[0].tolist() == [1.25, date(2026, 11, 20)]
    assert not at.error


def test_spec_limits_4_columns_validation():
    target_cols = ["Thời gian (h)", "Giới hạn Dưới (%)", "Hòa tan Đích (%)", "Giới hạn Trên (%)"]
    valid_csv = b"Time,Lower,Target,Upper\n1,10,15,20\n2,25,30,35\n4,50,60,70\n"
    df = validate_and_parse_uploaded_file(io.BytesIO(valid_csv), "spec.csv", target_cols, min_rows=2)
    assert df.shape == (3, 4)
    assert list(df.columns) == target_cols

    # File chỉ có 3 cột -> phải báo lỗi
    short_csv = b"Time,Lower,Target\n1,10,15\n2,25,30\n"
    try:
        validate_and_parse_uploaded_file(io.BytesIO(short_csv), "spec_short.csv", target_cols)
        assert False, "Phải bắt lỗi thiếu 4 cột của bảng Spec Limits"
    except ValueError as e:
        assert "cần có ít nhất 4 cột" in str(e)
    print("PASS: test_spec_limits_4_columns_validation")


if __name__ == "__main__":
    test_validator_csv_and_excel()
    test_spec_limits_4_columns_validation()
    test_batch_editing_tab1_saves_and_updates_model()
    test_upload_valid_file_tab1_updates_session_and_table()
    test_upload_invalid_file_tab1_shows_error_and_preserves_table()
    test_wrong_formats_are_reported_at_the_original_row()
    test_editor_preserves_invalid_number_and_date_draft()
    print("\nALL BATCH EDITING & UPLOAD TESTS PASSED SUCCESSFULLY!")
