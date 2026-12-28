from __future__ import annotations

from typing import Any, Literal

ScaleKind = Literal["data_rate", "data_size"]


def scale_byte_value(value: int | float | None, kind: ScaleKind) -> tuple[float | None, str | None]:
    """Scale a byte-based value for display (B / KB / MB / GB).

    Rates use binary KB/s·MB/s·GB/s; sizes use B·KB·MB·GB. Returns
    ``(None, None)`` when the input is missing.
    """
    if value is None:
        return None, None
    try:
        amount = float(value)
    except TypeError, ValueError:
        return None, None
    if amount < 0:
        amount = 0.0

    units = ("B/s", "KB/s", "MB/s", "GB/s") if kind == "data_rate" else ("B", "KB", "MB", "GB")
    scaled = amount
    unit_index = 0
    while scaled >= 1024 and unit_index < len(units) - 1:
        scaled /= 1024
        unit_index += 1
    if unit_index == 0:
        return round(scaled), units[unit_index]
    return round(scaled, 2), units[unit_index]


def format_byte_value(value: int | float | None, kind: ScaleKind) -> str | None:
    scaled, unit = scale_byte_value(value, kind)
    if scaled is None or unit is None:
        return None
    if isinstance(scaled, float) and scaled != int(scaled):
        return f"{scaled:.2f} {unit}"
    return f"{int(scaled)} {unit}"


def compute_mac_offset(mac: str, delta: int, sep: str = ":") -> str:
    hex_str = mac.replace(sep, "").replace("-", "").lower()
    value = int(hex_str, 16)
    value = (value + delta) & ((1 << 48) - 1)
    new_hex = f"{value:012x}"
    return sep.join(new_hex[index : index + 2] for index in range(0, 12, 2)).lower()


def pick_first(data: dict[str, Any], aliases: tuple[str, ...]) -> Any:
    for alias in aliases:
        value = data.get(alias)
        if value is not None:
            return value
    return None


def get_first_int(data: Any, keys: tuple[str, ...], nested: tuple[str, ...] = ()) -> int | None:
    for source in _candidate_dicts(data, nested):
        for key in keys:
            value = source.get(key)
            if isinstance(value, bool):
                continue
            if isinstance(value, int):
                return value
            if isinstance(value, float):
                return int(value)
            if isinstance(value, str):
                try:
                    return int(value)
                except ValueError:
                    continue
    return None


def get_first_value(data: Any, keys: tuple[str, ...], nested: tuple[str, ...] = ()) -> str | None:
    for source in _candidate_dicts(data, nested):
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                return str(value)
    return None


def _candidate_dicts(data: Any, nested: tuple[str, ...]) -> list[dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    candidates = [data]
    for key in nested:
        value = data.get(key)
        if isinstance(value, dict):
            candidates.append(value)
    candidates.extend(_walk_nested_dicts(data))
    return candidates


def _walk_nested_dicts(value: Any) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for child in value.values():
            if isinstance(child, dict):
                candidates.append(child)
                candidates.extend(_walk_nested_dicts(child))
            elif isinstance(child, list):
                candidates.extend(_walk_nested_dicts(child))
    elif isinstance(value, list):
        for child in value:
            candidates.extend(_walk_nested_dicts(child))
    return candidates


def channel_to_band(channel: int | None) -> str | None:
    if channel is None:
        return None
    if 1 <= channel <= 14:
        return "2_4ghz"
    if 36 <= channel <= 177:
        return "5ghz"
    return None
