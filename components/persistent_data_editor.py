"""
Wrapper Bảng Dữ liệu Bền vững (Persistent Data Editor Component).
Đảm bảo mọi thao tác thêm dòng, xóa dòng, sửa ô trực tiếp trong st.data_editor
được đồng bộ tức thời về pd.DataFrame gốc trong st.session_state và tuyệt đối
không bị mất dữ liệu khi chuyển Tab hoặc bật/tắt Bảng Trợ giúp bên phải.
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import streamlit as st


def _apply_editor_changes(base_df: pd.DataFrame, delta: Dict[str, Any]) -> pd.DataFrame:
    """Áp dụng dictionary thay đổi (edited_rows, added_rows, deleted_rows) của st.data_editor vào DataFrame gốc."""
    df = base_df.copy().reset_index(drop=True)

    # 1. Cập nhật các ô được chỉnh sửa
    edited_rows = delta.get("edited_rows", {})
    for row_idx_str, col_changes in edited_rows.items():
        row_idx = int(row_idx_str)
        if 0 <= row_idx < len(df):
            for col_name, new_val in col_changes.items():
                if col_name in df.columns:
                    df.at[row_idx, col_name] = new_val

    # 2. Xóa các dòng bị người dùng xóa
    deleted_rows = delta.get("deleted_rows", [])
    if deleted_rows:
        valid_del = [int(i) for i in deleted_rows if 0 <= int(i) < len(df)]
        df = df.drop(index=valid_del).reset_index(drop=True)

    # 3. Thêm các dòng mới
    added_rows = delta.get("added_rows", [])
    for new_row in added_rows:
        if isinstance(new_row, dict):
            row_data = {}
            for col in df.columns:
                row_data[col] = new_row.get(col, None)
            df = pd.concat([df, pd.DataFrame([row_data])], ignore_index=True)

    # Ép kiểu số thực cho các cột số và loại bỏ dòng trống hoàn toàn
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.reset_index(drop=True)


def render_persistent_editor(
    state_df_key: str,
    editor_key: str,
    column_config: Optional[Dict[str, Any]] = None,
    dict_subkey: Optional[str] = None,
    height: Optional[int] = None,
) -> pd.DataFrame:
    """
    Hiển thị bảng st.data_editor bền vững:
    - Nếu dict_subkey là None: đọc/ghi trực tiếp vào st.session_state[state_df_key]
    - Nếu dict_subkey có giá trị: đọc/ghi vào st.session_state[state_df_key][dict_subkey]
    Sử dụng version_counter để tránh xung đột trạng thái khi nạp Demo hoặc tải file CSV/Excel.
    """
    ver_key = f"_ver_{editor_key}"
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    current_widget_key = f"{editor_key}_v{st.session_state[ver_key]}"
    draft_key = f"_editor_draft_{editor_key}"
    invalid_key = f"_editor_invalid_{editor_key}"

    if dict_subkey is None:
        current_df = st.session_state[state_df_key].copy().reset_index(drop=True)
    else:
        current_df = st.session_state[state_df_key][dict_subkey].copy().reset_index(drop=True)
    canonical_df = current_df.copy(deep=True)
    if draft_key in st.session_state:
        current_df = st.session_state[draft_key].copy(deep=True)

    def _on_editor_change():
        delta = st.session_state.get(current_widget_key)
        if not isinstance(delta, dict):
            return
        # Delta is relative to this widget's immutable baseline, never the
        # already-edited canonical table. Rotate identity after each commit.
        updated = _apply_editor_changes(current_df, delta)
        valid = not updated.empty and np.isfinite(updated.to_numpy(dtype=float)).all()
        st.session_state[invalid_key] = not valid
        if valid:
            if dict_subkey is None:
                st.session_state[state_df_key] = updated
            else:
                st.session_state[state_df_key][dict_subkey] = updated
            st.session_state.pop(draft_key, None)
        else:
            st.session_state[draft_key] = updated
        st.session_state[ver_key] += 1

    st.data_editor(
        current_df,
        key=current_widget_key,
        column_config=column_config,
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        height=height if height is not None else "content",
        on_change=_on_editor_change,
    )

    if st.session_state.get(invalid_key):
        bad = np.argwhere(~np.isfinite(current_df.to_numpy(dtype=float)))
        locations = ', '.join(f'dòng {r + 1}, {current_df.columns[c]}' for r, c in bad[:8])
        st.error(f'Bảng đang hiển thị có dữ liệu chưa hợp lệ ({locations or "bảng trống"}). Chưa áp dụng cho tính toán; app dùng bảng hợp lệ gần nhất. Hãy nhập đủ số hoặc hoàn tác.')
        def discard():
            st.session_state.pop(draft_key, None)
            st.session_state[invalid_key] = False
            st.session_state[ver_key] += 1
        st.button('Hoàn tác dữ liệu chưa hợp lệ', key=f'discard_{editor_key}', on_click=discard)
    st.caption('Nhấn Enter hoặc rời ô để xác nhận chỉnh sửa trước khi chuyển phân hệ. Số được làm tròn để hiển thị; có thể mở ô để xem/sửa giá trị đầy đủ.')
    return canonical_df
