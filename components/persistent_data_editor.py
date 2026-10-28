"""
Wrapper Bảng Dữ liệu Bền vững (Persistent Data Editor Component).
Đảm bảo mọi thao tác thêm dòng, xóa dòng, sửa ô trực tiếp trong st.data_editor
được đồng bộ tức thời về pd.DataFrame gốc trong st.session_state và tuyệt đối
không bị mất dữ liệu khi chuyển Tab hoặc bật/tắt Bảng Trợ giúp bên phải.
"""

from typing import Dict, Any, Optional
import pandas as pd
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
                val = new_row.get(col, 0.0)
                row_data[col] = 0.0 if val is None else val
            df = pd.concat([df, pd.DataFrame([row_data])], ignore_index=True)

    # Ép kiểu số thực cho các cột số và loại bỏ dòng trống hoàn toàn
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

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

    if dict_subkey is None:
        current_df = st.session_state[state_df_key].copy().reset_index(drop=True)
    else:
        current_df = st.session_state[state_df_key][dict_subkey].copy().reset_index(drop=True)

    def _on_editor_change():
        delta = st.session_state.get(current_widget_key)
        if not isinstance(delta, dict):
            return
        if dict_subkey is None:
            base = st.session_state[state_df_key]
            st.session_state[state_df_key] = _apply_editor_changes(base, delta)
        else:
            base = st.session_state[state_df_key][dict_subkey]
            st.session_state[state_df_key][dict_subkey] = _apply_editor_changes(base, delta)

    edited_df = st.data_editor(
        current_df,
        key=current_widget_key,
        column_config=column_config,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        height=height,
        on_change=_on_editor_change,
    )

    # Đảm bảo DataFrame trong session_state luôn phản ánh bản mới nhất
    clean_df = edited_df.copy().reset_index(drop=True)
    for col in clean_df.columns:
        clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(0.0)

    if dict_subkey is None:
        st.session_state[state_df_key] = clean_df
    else:
        st.session_state[state_df_key][dict_subkey] = clean_df

    return clean_df
