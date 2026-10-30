"""
Wrapper Bảng Dữ liệu Bền vững (Persistent Data Editor Component) chuẩn hóa với st.form (Batch Editing).
Đảm bảo:
1. Nhập liệu liên tục nhiều ô/dòng mà không bị giật lag, không reload script sau mỗi ô, không mất focus bàn phím.
2. Xác nhận lưu dữ liệu thông qua nút '💾 Lưu & Áp dụng thay đổi' (st.form_submit_button).
3. Hỗ trợ nạp dữ liệu từ tệp CSV / Excel kèm kiểm tra tính hợp lệ về cấu trúc bảng trước khi ghi đè.
4. Bảo toàn tuyệt đối kết quả fit và session state khi số liệu không thay đổi.
"""

from typing import Dict, Any, Optional, List, Callable
import pandas as pd
import numpy as np
import streamlit as st


def validate_and_parse_uploaded_file(
    file_obj: Any,
    filename: str,
    target_cols: List[str],
    min_rows: int = 2,
) -> pd.DataFrame:
    """
    Kiểm tra và chuẩn hóa tệp CSV/Excel tải lên:
    - Kiểm tra định dạng tệp (.csv, .xlsx, .xls)
    - Kiểm tra số lượng cột tối thiểu và tên cột
    - Ép kiểu dữ liệu số, kiểm tra không để trống ô và số hữu hạn
    - Kiểm tra số lượng dòng tối thiểu
    """
    fn = filename.lower()
    if fn.endswith(".csv"):
        try:
            df_up = pd.read_csv(file_obj, encoding="utf-8-sig")
        except UnicodeDecodeError:
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)
            df_up = pd.read_csv(file_obj, encoding="latin1")
    elif fn.endswith((".xlsx", ".xls")):
        df_up = pd.read_excel(file_obj)
    else:
        raise ValueError("Định dạng tệp không được hỗ trợ. Vui lòng chọn tệp .csv hoặc .xlsx / .xls.")

    expected_count = len(target_cols)
    if df_up.shape[1] < expected_count:
        cols_needed = ", ".join(target_cols)
        raise ValueError(
            f"Tệp tải lên cần có ít nhất {expected_count} cột dữ liệu ({cols_needed}). "
            f"Tệp hiện tại chỉ có {df_up.shape[1]} cột."
        )

    # Khớp cột theo tên (không phân biệt chữ hoa/thường) nếu có, hoặc lấy các cột đầu tiên
    col_map = {str(c).strip().lower(): c for c in df_up.columns}
    target_clean = [str(tc).strip().lower() for tc in target_cols]
    has_all_names = all(tc in col_map for tc in target_clean)

    if has_all_names:
        df_clean = pd.DataFrame()
        for tc_clean, orig_name in zip(target_clean, target_cols):
            df_clean[orig_name] = df_up[col_map[tc_clean]]
    else:
        df_clean = df_up.iloc[:, :expected_count].copy()
        df_clean.columns = target_cols

    # Ép kiểu số thực cho toàn bộ các cột mục tiêu
    for col in target_cols:
        df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")

    # Loại bỏ các dòng trống hoàn toàn nếu có ở cuối tệp
    df_clean = df_clean.dropna(how="all").reset_index(drop=True)

    if len(df_clean) < min_rows:
        raise ValueError(
            f"Tệp dữ liệu cần có tối thiểu {min_rows} dòng số liệu (tệp hiện chỉ có {len(df_clean)} dòng hợp lệ)."
        )

    # Kiểm tra ô trống hoặc giá trị NaN / Inf
    arr = df_clean.to_numpy(dtype=float)
    if not np.isfinite(arr).all():
        bad = np.argwhere(~np.isfinite(arr))
        locs = ", ".join(f"dòng {r + 1}, cột '{target_cols[c]}'" for r, c in bad[:5])
        if len(bad) > 5:
            locs += f" và {len(bad) - 5} vị trí khác"
        raise ValueError(f"Dữ liệu có ô trống hoặc chứa ký tự không phải số tại: {locs}.")

    # Kiểm tra giá trị âm cho cột thời gian (nếu có cột thời gian)
    first_col_lower = str(target_cols[0]).lower()
    if any(k in first_col_lower for k in ("thời gian", "time", "t_")):
        if (df_clean.iloc[:, 0] < 0).any():
            raise ValueError("Giá trị thời gian tại cột đầu tiên không được âm (< 0).")

    return df_clean.reset_index(drop=True)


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
    Hiển thị bảng st.data_editor bền vững theo cơ chế Batch Editing (st.form):
    - Đệm sự kiện sửa ô, thêm/xóa dòng ở client-side, cho phép gõ Tab/Enter liên tục không giật lag.
    - Nút 'Lưu & Áp dụng thay đổi' commit dữ liệu về st.session_state và kích hoạt tính toán.
    - Hỗ trợ tải file CSV / Excel kèm xác thực cấu trúc bảng nghiêm ngặt.
    - Kiểm tra Data Mutation: Không reset/hủy model fit nếu dữ liệu không thực sự thay đổi.
    """
    from core.state_manager import bump_editor_version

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

    # --- KHỐI TẢI TỆP CSV / EXCEL KÈM XÁC THỰC CẤU TRÚC ---
    if enable_upload:
        with st.expander("📥 Tải lên tệp CSV / Excel cho bảng này", expanded=False):
            up_k = upload_key or f"upload_{editor_key}"
            app_k = apply_upload_key or f"apply_{editor_key}"
            target_cols = list(canonical_df.columns)
            cols_hint = ", ".join(target_cols)
            st.caption(f"📋 **Yêu cầu cấu trúc:** Tệp cần có tối thiểu {len(target_cols)} cột dữ liệu: `{cols_hint}`.")

            up_file = st.file_uploader(
                "Chọn tệp dữ liệu (.csv, .xlsx, .xls):",
                type=["csv", "xlsx", "xls"],
                key=up_k,
                help=upload_help or f"Tệp phải có ít nhất {len(target_cols)} cột: {cols_hint}",
            )
            if up_file is not None:
                if st.button("📥 Áp dụng file vào bảng", key=app_k, type="secondary"):
                    try:
                        df_validated = validate_and_parse_uploaded_file(
                            file_obj=up_file,
                            filename=up_file.name,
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

    # --- KHỐI BẢNG DỮ LIỆU ĐÓNG GÓI TRONG ST.FORM (BATCH EDITING) ---
    with st.form(key=form_key, clear_on_submit=False):
        edited_df = st.data_editor(
            current_df,
            key=current_widget_key,
            column_config=column_config,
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
            st.caption("✏️ *Dùng phím Tab/Enter để nhập liên tục nhiều ô, sau đó bấm Lưu.*")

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
