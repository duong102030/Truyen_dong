"""Chỉ tiêu hữu hạn; không gọi tail_mae là sai lệch xác lập vô hạn."""

import numpy as np

from .parameters import TAIL_DURATION_S
from .simulation import METHODS, Trace

METRIC_NAMES = (
    "overshoot_pct",
    "undershoot_pct",
    "tail_mae_pct",
    "IAE_rpm_s",
    "iq_peak_A",
    "iq_tail_pp_A",
    "current_command_sat_pct",
    "voltage_sat_pct",
)
HEADERS = ("rpm_ref", "load_fraction", "method_id") + METRIC_NAMES


def calculate_metrics(o: Trace) -> dict[str, float]:
    """Tính chỉ tiêu trên toàn bộ mẫu tốc độ thực và dòng máy.

    Args:
        o: Kết quả mô phỏng có đủ mẫu trước và sau khi đóng tải.

    Returns:
        Tám giá trị theo METRIC_NAMES, dùng cửa sổ cuối dài 0,2 s.
    """
    trace = o
    before_load, after_load = (
        trace.t < trace.controller.load_time,
        trace.t >= trace.controller.load_time,
    )
    tail = trace.t >= trace.controller.stop - TAIL_DURATION_S
    reference_rpm, speed_rpm = trace.rpm_ref, trace.rpm
    values = [
        100 * max(0, speed_rpm[before_load].max() - reference_rpm) / reference_rpm,
        100 * max(0, reference_rpm - speed_rpm[after_load].min()) / reference_rpm,
        100 * np.abs(reference_rpm - speed_rpm[tail]).mean() / reference_rpm,
        float(np.trapezoid(abs(reference_rpm - speed_rpm), trace.t)),
        abs(trace.Iq[after_load]).max(),
        np.ptp(trace.Iq[tail]),
        100 * trace.data[:, 9].mean(),
        100 * trace.data[:, 10].mean(),
    ]
    return dict(zip(METRIC_NAMES, map(float, values)))


def metric_row(o: Trace) -> dict[str, float]:
    """Ghép thông tin nhận dạng ca và tám chỉ tiêu theo thứ tự HEADERS."""
    trace = o
    return {
        "rpm_ref": trace.rpm_ref,
        "load_fraction": trace.load_fraction,
        "method_id": METHODS[trace.method],
        **calculate_metrics(trace),
    }
