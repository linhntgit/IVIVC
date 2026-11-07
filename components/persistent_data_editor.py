"""
Wrapper Bảng Dữ liệu Bền vững (Persistent Data Editor Component) chuẩn hóa với st.form (Batch Editing).
Hỗ trợ đầy đủ: Gõ trực tiếp, Copy/Paste, Upload CSV/Excel kèm Column Mapping, Thêm/Xóa dòng.
"""

from typing import Dict, Any, Optional, List, Callable
import pandas as pd
import numpy as np
import streamlit as st
from components.table_glossary import get_column_config, render_table_glossary_popover


def read_uploaded_file_raw(file_obj: Any, filename: str) -> pd.DataFrame:
    """
    Đọc tệp CSV hoặc Excel tải lên thành DataFrame thô ban đầu.
    Tự động xử lý encoding cho CSV và đọc các sheet Excel.
    """
    fn = filename.lower()
    if fn.endswith(".csv"):
        try:
            return pd.read_csv(file_obj, encoding="utf-8-sig")
        except UnicodeDecodeError:
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)
            return pd.read_csv(file_obj, encoding="latin1")
    elif fn.endswith((".xlsx", ".xls")):
        return pd.read_excel(file_obj)
    else:
        raise ValueError("Định dạng tệp không được hỗ trợ. Vui lòng chọn tệp .csv hoặc .xlsx / .xls.")


def auto_map_columns(raw_cols: List[str], target_cols: List[str]) -> Dict[str, Optional[str]]:
    """
    Tự động tìm kiếm mapping giữa target_cols và raw_cols:
    - Bước 1: Khớp chính xác hoặc khớp không phân biệt hoa/thường theo tên.
    - Bước 2: Với các cột chưa khớp, fallback theo thứ tự xuất hiện của các cột nguồn chưa dùng.
    """
    raw_cols_clean = {str(c).strip().lower(): c for c in raw_cols}
    mapping: Dict[str, Optional[str]] = {}
    used_raw = set()

    # Khớp theo tên (case-insensitive)
    for tc in target_cols:
        tc_clean = str(tc).strip().lower()
        if tc_clean in raw_cols_clean:
            matched = raw_cols_clean[tc_clean]
            mapping[tc] = matched
            used_raw.add(matched)
        else:
            mapping[tc] = None

    # Fallback theo thứ tự cột cho các cột chưa được ghép
    remaining_raw = [c for c in raw_cols if c not in used_raw]
    idx = 0
    for tc in target_cols:
        if mapping[tc] is None:
            if idx < len(remaining_raw):
                mapping[tc] = remaining_raw[idx]
                idx += 1
            elif len(raw_cols) > 0:
                mapping[tc] = raw_cols[0]

    return mapping


def validate_and_build_df(
    df_raw: pd.DataFrame,
    mapping: Dict[str, str],
    target_cols: List[str],
    min_rows: int = 2,
) -> pd.DataFrame:
    """
    Trích xuất các cột theo mapping, ép kiểu số thực và xác thực dữ liệu:
    - Kiểm tra có đủ các cột nguồn được chỉ định
    - Ép kiểu số thực (numeric)
    - Loại bỏ dòng trống ở cuối
    - Kiểm tra số lượng dòng tối thiểu
    - Kiểm tra ô trống, NaN, Inf
    - Chặn giá trị âm cho cột thời gian
    """
    df_clean = pd.DataFrame()
    for tc in target_cols:
        source_col = mapping.get(tc)
        if not source_col or source_col not in df_raw.columns:
            raise ValueError(f"Chưa chọn cột nguồn từ file tải lên cho cột mục tiêu '{tc}'.")
        df_clean[tc] = pd.to_numeric(df_raw[source_col], errors="coerce")

    # Loại bỏ các dòng trống hoàn toàn
    df_clean = df_clean.dropna(how="all").reset_index(drop=True)

    if len(df_clean) < min_rows:
        raise ValueError(
            f"Tệp dữ liệu cần có tối thiểu {min_rows} dòng số liệu hợp lệ (hiện chỉ có {len(df_clean)} dòng)."
        )

    # Kiểm tra ô trống hoặc giá trị NaN / Inf
    arr = df_clean.to_numpy(dtype=float)
    if not np.isfinite(arr).all():
        bad = np.argwhere(~np.isfinite(arr))
        locs = ", ".join(f"dòng {r + 1}, cột '{target_cols[c]}'" for r, c in bad[:5])
        if len(bad) > 5:
            locs += f" và {len(bad) - 5} vị trí khác"
        raise ValueError(f"Dữ liệu có ô trống hoặc chứa ký tự không phải số tại: {locs}.")

    # Kiểm tra giá trị âm cho cột thời gian
    first_col_lower = str(target_cols[0]).lower()
    if any(k in first_col_lower for k in ("thời gian", "time", "t_")):
        if (df_clean.iloc[:, 0] < 0).any():
            raise ValueError("Giá trị thời gian tại cột đầu tiên không được âm (< 0).")

    return df_clean.reset_index(drop=True)


def validate_and_parse_uploaded_file(
    file_obj: Any,
    filename: str,
    target_cols: List[str],
    min_rows: int = 2,
) -> pd.DataFrame:
    """
    Hàm tiện ích tương thích ngược: tự động đọc và map cột theo quy tắc mặc định.
    """
    df_raw = read_uploaded_file_raw(file_obj, filename)
    expected_count = len(target_cols)
    if df_raw.shape[1] < expected_count:
        cols_needed = ", ".join(target_cols)
        raise ValueError(
            f"Tệp tải lên cần có ít nhất {expected_count} cột dữ liệu ({cols_needed}). "
            f"Tệp hiện tại chỉ có {df_raw.shape[1]} cột."
        )
    raw_cols = [str(c) for c in df_raw.columns]
    mapping = auto_map_columns(raw_cols, target_cols)
    for tc in target_cols:
        if mapping.get(tc) is None:
            raise ValueError(f"Không tìm thấy cột phù hợp cho '{tc}' trong tệp tải lên.")
    return validate_and_build_df(df_raw, {tc: str(mapping[tc]) for tc in target_cols}, target_cols, min_rows)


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

    # Ép kiểu số thực cho các cột số
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.reset_index(drop=True)


def bump_editor_version(editor_key: str) -> None:
    """Tăng bộ đếm phiên bản của bảng dữ liệu để làm mới st.data_editor khi nạp file/demo."""
    ver_key = f"_ver_{editor_key}"
    st.session_state[ver_key] = st.session_state.get(ver_key, 0) + 1
    st.session_state.pop(f"_editor_draft_{editor_key}", None)
    st.session_state.pop(f"_editor_invalid_{editor_key}", None)


def render_persistent_editor(
    state_df_key: str,
    editor_key: str,
    column_config: Optional[Dict[str, Any]] = None,
    dict_subkey: Optional[str] = None,
    height: Optional[int] = None,
    enable_upload: bool = True,
    upload_help: Optional[str] = None,
    min_rows: int = 2,
    upload_key: Optional[str] = None,
    apply_upload_key: Optional[str] = None,
    on_commit: Optional[Callable[[], None]] = None,
) -> pd.DataFrame:
    """
    Hiển thị bảng st.data_editor bền vững theo cơ chế Batch Editing (st.form).
    Hỗ trợ đầy đủ:
      1. Gõ trực tiếp liên tục (Tab/Enter).
      2. Copy/Paste từ Excel (Ctrl+C / Ctrl+V).
      3. Upload CSV/Excel kèm xem trước và tương tác ghép cột (Column Mapping).
      4. Thêm dòng, xóa dòng động (num_rows="dynamic").
    """
    ver_key = f"_ver_{editor_key}"
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    current_ver = st.session_state[ver_key]
    current_widget_key = f"{editor_key}_v{current_ver}"
    form_key = f"form_{editor_key}_v{current_ver}"
    draft_key = f"_editor_draft_{editor_key}"
    invalid_key = f"_editor_invalid_{editor_key}"

    # Lấy dữ liệu cơ sở từ session_state
    if dict_subkey is None:
        canonical_df = st.session_state[state_df_key].copy().reset_index(drop=True)
    else:
        canonical_df = st.session_state[state_df_key][dict_subkey].copy().reset_index(drop=True)

    # Nếu đang có bản nháp chưa hợp lệ, ưu tiên hiển thị bản nháp để người dùng sửa tiếp
    if draft_key in st.session_state:
        current_df = st.session_state[draft_key].copy(deep=True)
    else:
        current_df = canonical_df.copy(deep=True)

    # --- KHỐI TẢI TỆP CSV / EXCEL KÈM XÁC THỰC VÀ GHÉP CỘT (COLUMN MAPPING) ---
    if enable_upload:
        with st.expander("📥 Tải lên tệp CSV / Excel cho bảng này", expanded=False):
            up_k = upload_key or f"upload_{editor_key}"
            app_k = apply_upload_key or f"apply_{editor_key}"
            target_cols = list(canonical_df.columns)
            cols_hint = ", ".join(f"`{c}`" for c in target_cols)
            st.caption(f"📋 **Cấu trúc bảng mục tiêu:** Gồm các cột: {cols_hint}.")

            up_file = st.file_uploader(
                "Chọn tệp dữ liệu (.csv, .xlsx, .xls):",
                type=["csv", "xlsx", "xls"],
                key=up_k,
                help=upload_help or f"Tệp tải lên cần chứa dữ liệu cho các cột: {cols_hint}",
            )
            if up_file is not None:
                try:
                    df_raw = read_uploaded_file_raw(up_file, up_file.name)
                    raw_cols = [str(c) for c in df_raw.columns]

                    st.markdown("##### 🔀 Ghép cột dữ liệu (Column Mapping)")
                    st.caption(
                        "Hệ thống tự động nhận diện nếu tên cột trùng khớp. "
                        "Bạn có thể tùy chọn lại cột nguồn tương ứng từ tệp tải lên:"
                    )

                    auto_maps = auto_map_columns(raw_cols, target_cols)
                    chosen_mapping: Dict[str, str] = {}

                    # Hiển thị UI chọn ghép cột
                    n_cols = min(max(len(target_cols), 1), 3)
                    map_ui_cols = st.columns(n_cols)
                    for idx, tc in enumerate(target_cols):
                        ui_col = map_ui_cols[idx % n_cols]
                        default_source = auto_maps.get(tc)
                        default_idx = raw_cols.index(default_source) if default_source in raw_cols else 0
                        with ui_col:
                            chosen_mapping[tc] = st.selectbox(
                                f"Cột nguồn cho `{tc}`:",
                                options=raw_cols,
                                index=default_idx,
                                key=f"map_{editor_key}_{idx}_{current_ver}",
                            )

                    # Xem trước 5 dòng dữ liệu sau khi map
                    with st.expander("👀 Xem trước dữ liệu sau khi ghép cột (5 dòng đầu)", expanded=False):
                        preview_df = pd.DataFrame()
                        for tc in target_cols:
                            src_c = chosen_mapping.get(tc)
                            if src_c and src_c in df_raw.columns:
                                preview_df[tc] = df_raw[src_c].head(5)
                        st.table(preview_df)

                    if st.button("📥 Áp dụng file vào bảng", key=app_k, type="secondary"):
                        if len(raw_cols) < len(target_cols):
                            cols_needed = ", ".join(target_cols)
                            raise ValueError(
                                f"Tệp tải lên cần có ít nhất {len(target_cols)} cột dữ liệu ({cols_needed}). "
                                f"Tệp hiện tại chỉ có {len(raw_cols)} cột."
                            )
                        df_validated = validate_and_build_df(
                            df_raw=df_raw,
                            mapping=chosen_mapping,
                            target_cols=target_cols,
                            min_rows=min_rows,
                        )
                        if dict_subkey is None:
                            st.session_state[state_df_key] = df_validated
                        else:
                            st.session_state[state_df_key][dict_subkey] = df_validated
                        st.session_state.pop(draft_key, None)
                        st.session_state[invalid_key] = False
                        bump_editor_version(editor_key)
                        if on_commit is not None:
                            on_commit()
                        st.toast("✅ Đã nạp thành công dữ liệu từ tệp vào bảng!", icon="✅")
                        st.rerun()
                except Exception as exc:
                    st.error(f"❌ Không thể nạp tệp: {exc}")

    # Tự động bổ sung tooltip cho column_config từ từ điển chuẩn nếu chưa có
    auto_config = get_column_config(canonical_df.columns)
    if column_config is None:
        effective_column_config = auto_config
    else:
        effective_column_config = dict(column_config)
        for col, cfg in auto_config.items():
            if col not in effective_column_config:
                effective_column_config[col] = cfg

    # Thanh công cụ xem chú thích các cột ngay tại bảng
    top_c1, top_c2 = st.columns([0.60, 0.40], vertical_alignment="center")
    with top_c2:
        render_table_glossary_popover(
            canonical_df.columns,
            title="ℹ️ Chú thích các cột của bảng này",
            button_label="ℹ️ Chú thích cột",
            key=f"pop_{editor_key}",
        )

    # --- KHỐI BẢNG DỮ LIỆU ĐÓNG GÓI TRONG ST.FORM (BATCH EDITING) ---
    with st.form(key=form_key, clear_on_submit=False):
        edited_df = st.data_editor(
            current_df,
            key=current_widget_key,
            column_config=effective_column_config,
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            height=height if height is not None else "content",
        )

        btn_c, hint_c = st.columns([0.45, 0.55], vertical_alignment="center")
        with btn_c:
            submitted = st.form_submit_button(
                "💾 Lưu & Áp dụng thay đổi",
                type="primary",
                use_container_width=True,
                help="Lưu toàn bộ chỉnh sửa trong bảng và đưa vào tính toán mô hình.",
            )
        with hint_c:
            st.caption("✏️ *Gõ số liên tục (Tab/Enter), dán từ Excel (Ctrl+V), thêm/xóa dòng, sau đó bấm Lưu.*")

        if submitted:
            delta = st.session_state.get(current_widget_key)
            if isinstance(delta, dict) and any(delta.get(k) for k in ("edited_rows", "added_rows", "deleted_rows")):
                updated = _apply_editor_changes(current_df, delta)
            else:
                updated = edited_df.copy().reset_index(drop=True)
                for col in updated.columns:
                    updated[col] = pd.to_numeric(updated[col], errors="coerce")

            valid = not updated.empty and len(updated) >= min_rows and np.isfinite(updated.to_numpy(dtype=float)).all()
            st.session_state[invalid_key] = not valid

            if valid:
                # Kiểm tra Data Mutation thực tế để bảo vệ model fits
                data_changed = True
                if canonical_df.shape == updated.shape and list(canonical_df.columns) == list(updated.columns):
                    try:
                        if np.allclose(
                            canonical_df.to_numpy(dtype=float),
                            updated.to_numpy(dtype=float),
                            equal_nan=False,
                            rtol=1e-12,
                            atol=1e-12,
                        ):
                            data_changed = False
                    except Exception:
                        if canonical_df.equals(updated):
                            data_changed = False

                if data_changed:
                    if dict_subkey is None:
                        st.session_state[state_df_key] = updated
                    else:
                        st.session_state[state_df_key][dict_subkey] = updated
                    st.session_state.pop(draft_key, None)
                    st.session_state[ver_key] += 1
                    if on_commit is not None:
                        on_commit()
                    st.toast("✅ Đã lưu và áp dụng bảng dữ liệu vào tính toán!", icon="✅")
                    st.rerun()
                else:
                    st.session_state.pop(draft_key, None)
                    st.toast("ℹ️ Số liệu không đổi. Mô hình và kết quả tính toán được giữ nguyên.", icon="ℹ️")
            else:
                st.session_state[draft_key] = updated
                st.rerun()

    # --- KHỐI CẢNH BÁO LỖI VÀ NÚT HOÀN TÁC ---
    if st.session_state.get(invalid_key):
        bad_df = st.session_state.get(draft_key, current_df)
        if bad_df.empty or len(bad_df) < min_rows:
            st.error(
                f"❌ Bảng đang hiển thị cần tối thiểu {min_rows} dòng dữ liệu số. "
                "Chưa áp dụng cho tính toán; app đang dùng bảng hợp lệ gần nhất."
            )
        else:
            arr_bad = bad_df.to_numpy(dtype=float)
            bad = np.argwhere(~np.isfinite(arr_bad))
            locations = ", ".join(f"dòng {r + 1}, {bad_df.columns[c]}" for r, c in bad[:8])
            st.error(
                f"❌ Bảng đang hiển thị có dữ liệu chưa hợp lệ tại: {locations}. "
                "Chưa áp dụng cho tính toán; app dùng bảng hợp lệ gần nhất. Hãy nhập đủ số hoặc hoàn tác."
            )

        def discard():
            st.session_state.pop(draft_key, None)
            st.session_state[invalid_key] = False
            st.session_state[ver_key] += 1

        st.button("↩️ Hoàn tác dữ liệu chưa hợp lệ", key=f"discard_{editor_key}", on_click=discard)

    return canonical_df
