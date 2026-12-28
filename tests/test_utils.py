import pytest

from custom_components.glinet_router.utils import (
    channel_to_band,
    compute_mac_offset,
    format_byte_value,
    scale_byte_value,
)


@pytest.mark.parametrize(
    ("mac", "delta", "expected"),
    [
        ("00:00:00:00:00:01", 1, "00:00:00:00:00:02"),
        ("00-00-00-00-00-01", 1, "00:00:00:00:00:02"),
        ("00:00:00:00:00:10", -1, "00:00:00:00:00:0f"),
        ("ff:ff:ff:ff:ff:ff", 1, "00:00:00:00:00:00"),
        ("00:00:00:00:00:00", -1, "ff:ff:ff:ff:ff:ff"),
    ],
)
def test_compute_mac_offset(mac: str, delta: int, expected: str) -> None:
    assert compute_mac_offset(mac, delta) == expected


def test_compute_mac_offset_supports_custom_separator() -> None:
    assert compute_mac_offset("00-00-00-00-00-01", 1, sep="-") == "00-00-00-00-00-02"


@pytest.mark.parametrize(
    ("value", "kind", "expected"),
    [
        (512, "data_rate", (512, "B/s")),
        (2048, "data_rate", (2.0, "KB/s")),
        (3 * 1024 * 1024, "data_rate", (3.0, "MB/s")),
        (512, "data_size", (512, "B")),
        (5 * 1024, "data_size", (5.0, "KB")),
        (1.5 * 1024 * 1024, "data_size", (1.5, "MB")),
        (None, "data_size", (None, None)),
    ],
)
def test_scale_byte_value(value, kind, expected) -> None:
    assert scale_byte_value(value, kind) == expected


def test_format_byte_value() -> None:
    assert format_byte_value(2048, "data_rate") == "2 KB/s"
    assert format_byte_value(1.5 * 1024 * 1024, "data_size") == "1.50 MB"


@pytest.mark.parametrize(
    ("channel", "expected"),
    [
        (1, "2_4ghz"),
        (6, "2_4ghz"),
        (11, "2_4ghz"),
        (14, "2_4ghz"),
        (36, "5ghz"),
        (44, "5ghz"),
        (149, "5ghz"),
        (165, "5ghz"),
        (177, "5ghz"),
        (None, None),
        (0, None),
        (15, None),
        (35, None),
    ],
)
def test_channel_to_band(channel: int | None, expected: str | None) -> None:
    assert channel_to_band(channel) == expected
