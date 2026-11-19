"""
Wrapper Bảng Dữ liệu Bền vững (Persistent Data Editor Component) chuẩn hóa với st.form (Batch Editing).
Hỗ trợ đầy đủ: Gõ trực tiếp, Copy/Paste, Upload CSV/Excel kèm Column Mapping, Thêm/Xóa dòng.
"""

from typing import Dict, Any, Optional, List, Callable
import pandas as pd
import streamlit as st
from core.input_validation import is_blank, parse_date, validate_input_frame
from components.table_glossary import get_column_config, render_table_glossary_popover


def read_uploaded_file_raw(file_obj: Any, filename: str) -> pd.DataFrame:
    """
    Đọc tệp CSV hoặc Excel tải lên thành DataFrame thô ban đầu.
    Tự động xử lý encoding cho CSV và đọc các sheet Excel.
    """
    fn = filename.lower()
    if fn.endswith(".csv"):
        try:
            try:
                raw = pd.read_csv(file_obj, encoding="utf-8-sig", keep_default_na=False, skip_blank_lines=False)
            except UnicodeDecodeError:
                if hasattr(file_obj, 'seek'):
                    file_obj.seek(0)
                raw = pd.read_csv(file_obj, encoding="latin1", keep_default_na=False, skip_blank_lines=False)
        except pd.errors.EmptyDataError as exc:
            raise ValueError('Tệp CSV đang trống. Cần có hàng tiêu đề và dữ liệu.') from exc
        except pd.errors.ParserError as exc:
            raise ValueError('Tệp CSV sai cấu trúc. Kiểm tra số cột và dấu phân cách ở mỗi dòng.') from exc
        if not isinstance(raw.index, pd.RangeIndex):
            raise ValueError('Tệp CSV có dòng nhiều trường hơn tiêu đề. Dùng dấu chấm cho số thập phân.')
        return raw
    elif fn.endswith((".xlsx", ".xls")):
        return pd.read_excel(file_obj, keep_default_na=False)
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
    column_rules: Optional[Dict[str, Any]] = None,
) -> pd.DataFrame:
    """Map and validate raw values before dropping genuinely empty input rows."""
    mapped = {}
    for target in target_cols:
        source = mapping.get(target)
        if source not in df_raw.columns:
            raise ValueError(f"Chưa chọn cột nguồn từ tệp tải lên cho cột '{target}'.")
        mapped[target] = df_raw[source]

    clean = validate_input_frame(pd.DataFrame(mapped), column_rules,
                                 min_rows=min_rows, discard_blank_rows=True)
    first = target_cols[0]
    if ((column_rules or {}).get(first, {}).get('type', 'number') == 'number'
            and any(token in first.lower() for token in ('thời gian', 'time', 't_'))
            and (clean[first] < 0).any()):
        raise ValueError('Giá trị thời gian tại cột đầu tiên không được âm.')
    return clean


def validate_and_parse_uploaded_file(
    file_obj: Any,
    filename: str,
    target_cols: List[str],
    min_rows: int = 2,
    column_rules: Optional[Dict[str, Any]] = None,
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
    return validate_and_build_df(df_raw, {tc: str(mapping[tc]) for tc in target_cols}, target_cols, min_rows, column_rules)


def _editor_input_config(columns, column_config):
    """Use text cells to preserve invalid values until the form is validated."""
    config = get_column_config(columns)
    config.update(column_config or {})
    rules = {}
    for column in columns:
        settings = config.get(column)
        if settings is None and column in config:
            continue
        if isinstance(settings, str):
            settings = {'label': settings}
        settings = dict(settings or {})
        options = settings.get('type_config') or {}
        kind = options.get('type', 'number')
        rules[column] = {**options, 'type': kind, 'required': settings.get('required') is not False}
        if kind in ('number', 'date'):
            hint = ('Nhập theo DD/MM/YYYY hoặc YYYY-MM-DD.' if kind == 'date'
                    else 'Nhập số. Dùng dấu chấm thập phân, ví dụ 1.25.')
            settings['help'] = ' '.join(filter(None, (settings.get('help'), hint)))
            settings['type_config'] = {'type': 'text'}
            settings['default'] = None if settings.get('default') is None else str(settings['default'])
            config[column] = settings
    return config, rules


def _editor_text_view(frame, rules):
    def display(value, kind):
        if is_blank(value):
            return None
        if kind == 'date':
            try:
                return parse_date(value).isoformat()
            except ValueError:
                pass
        return str(value)

    current = frame.copy()
    for column in current:
        kind = rules.get(column, {}).get('type', 'number')
        current[column] = current[column].map(lambda value: display(value, kind), na_action='ignore').astype('string')
    return current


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

    effective_column_config, rules = _editor_input_config(canonical_df.columns, column_config)
    current_df = _editor_text_view(st.session_state.get(draft_key, canonical_df), rules)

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
                            column_rules=rules,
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
            st.caption("Nhập hoặc dán dữ liệu rồi bấm Lưu để kiểm tra định dạng của từng ô.")

        if submitted:
            proposed = edited_df.reset_index(drop=True)
            try:
                updated = validate_input_frame(proposed, rules, min_rows=min_rows)
            except ValueError as exc:
                st.session_state[draft_key] = proposed
                st.session_state[invalid_key] = str(exc)
                st.session_state[ver_key] += 1
                st.rerun()

            had_draft = draft_key in st.session_state
            st.session_state.pop(draft_key, None)
            st.session_state.pop(invalid_key, None)
            # Comparing normalized values also avoids commits on harmless dtype changes.
            try:
                previous = validate_input_frame(canonical_df, rules)
                data_changed = not previous.equals(updated)
            except ValueError:
                data_changed = True
            if data_changed:
                if dict_subkey is None:
                    st.session_state[state_df_key] = updated
                else:
                    st.session_state[state_df_key][dict_subkey] = updated
                if on_commit is not None:
                    on_commit()
                st.toast('Đã lưu và áp dụng bảng dữ liệu vào tính toán.', icon='✅')
            else:
                st.toast('Số liệu không đổi.', icon='ℹ️')
            if data_changed or had_draft:
                st.session_state[ver_key] += 1
                st.rerun()

    if error := st.session_state.get(invalid_key):
        st.error(f'Bảng có dữ liệu chưa hợp lệ. Hệ thống vẫn dùng bảng đã lưu gần nhất.\n\n{error}')
        st.button('Hoàn tác dữ liệu chưa hợp lệ', key=f'discard_{editor_key}',
                  on_click=bump_editor_version, args=(editor_key,))

    return canonical_df
