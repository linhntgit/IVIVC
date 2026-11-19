"""Parse user-entered values before committing them to model inputs."""
from datetime import date, datetime, time
from decimal import Decimal
from numbers import Real
import re

import numpy as np
import pandas as pd


_NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
_DATE_FORMATS = ((re.compile(r'[0-9]{2}/[0-9]{2}/[0-9]{4}'), '%d/%m/%Y'),
                 (re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}'), '%Y-%m-%d'))


def is_blank(value):
    return not value.strip() if isinstance(value, str) else pd.api.types.is_scalar(value) and bool(pd.isna(value))


def parse_number(value):
    if isinstance(value, str):
        if _NUMBER.fullmatch(value.strip()):
            value = float(value)
    if isinstance(value, (Real, Decimal)) and not isinstance(value, (bool, np.bool_)):
        try:
            number = float(value)
            if np.isfinite(number):
                return number
        except OverflowError:
            pass
    raise ValueError('không phải số hữu hạn. Nhập số như 12 hoặc 1.25 và dùng dấu chấm thập phân')


def parse_date(value):
    if isinstance(value, datetime) and value.time() == time():
        return value.date()
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, str):
        value = value.strip()
        for pattern, fmt in _DATE_FORMATS:
            if pattern.fullmatch(value):
                try:
                    return datetime.strptime(value, fmt).date()
                except ValueError:
                    break
    raise ValueError('không phải ngày hợp lệ. Nhập theo DD/MM/YYYY hoặc YYYY-MM-DD, ví dụ 19/11/2026')


def _parse_cell(value, rules):
    kind = rules.get('type', 'number')
    if is_blank(value):
        if rules.get('required', True):
            raise ValueError('ô bắt buộc đang để trống')
        return None
    if kind == 'text':
        return str(value).strip()
    parsed = parse_date(value) if kind == 'date' else parse_number(value)
    if kind == 'number' and rules.get('format') == '%d' and not parsed.is_integer():
        raise ValueError('phải nhập số nguyên, ví dụ 12')
    low, high = rules.get('min_value'), rules.get('max_value')
    if kind == 'date':
        low = parse_date(low) if low is not None else None
        high = parse_date(high) if high is not None else None
    if low is not None and parsed < low:
        raise ValueError(f'phải nhập giá trị từ {low} trở lên')
    if high is not None and parsed > high:
        raise ValueError(f'phải nhập giá trị không vượt quá {high}')
    return parsed


def validate_input_frame(frame, rules=None, *, min_rows=0, discard_blank_rows=False):
    """Validate before coercion, with one-based positions in the input table."""
    rules = rules or {}
    row_rules = [rules.get(column, {}) for column in frame]
    valid_rows = []
    issues, count = [], 0
    for row_number, row in enumerate(frame.itertuples(index=False, name=None), 1):
        if discard_blank_rows and all(is_blank(value) for value in row):
            continue
        parsed = []
        for column, value, rule in zip(frame.columns, row, row_rules):
            try:
                parsed.append(_parse_cell(value, rule))
            except ValueError as exc:
                count += 1
                if len(issues) < 8:
                    issues.append(f'Dòng {row_number}, cột "{column}" — {exc}.')
        valid_rows.append(parsed)
    if issues:
        if count > len(issues):
            issues.append(f'Còn {count - len(issues)} ô chưa hợp lệ khác.')
        raise ValueError('\n\n'.join(issues))
    if len(valid_rows) < min_rows:
        raise ValueError(f'Cần tối thiểu {min_rows} dòng dữ liệu hợp lệ. Hiện có {len(valid_rows)} dòng.')
    return pd.DataFrame(valid_rows, columns=frame.columns)
