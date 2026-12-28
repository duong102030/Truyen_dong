"""Chạy thí nghiệm, lưu dữ liệu và đối chiếu chuẩn đã có."""

import csv
import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np

from .metrics import HEADERS, METRIC_NAMES, calculate_metrics, metric_row
from .parameters import Parameters
from .simulation import COLUMNS, METHODS, RPM_PER_PI_RAD_S, Trace, simulate

GRID_SPEEDS_RPM = (10, 100, 1000)
GRID_LOAD_FRACTIONS = (0.1, 0.5, 0.9)
TRACE_CSV_STRIDE = 20
REFERENCE_ABS_TOL = 1e-5
REFERENCE_REL_TOL = 1e-4
IDENTITY_TOL = 1e-12
CURRENT_TOL_A = 1e-9
VOLTAGE_TOL_V = 1e-8
MAX_SPEED_DELTA_RPM = 0.01
MAX_CURRENT_DELTA_A = 0.05
TEST_NOISE_RPM = 0.02
BOUNDARY_WIDTHS_RAD_S = (0.01, 0.05, 0.2)
TEST_SPEED_RPM = 10
TEST_LOAD_FRACTION = 0.9
STRESS_SPEED_RPM = 100
INERTIA_FACTOR = 1.5
RESISTANCE_FACTOR = 1.2
FLUX_FACTOR = 0.9

GridCases = dict[tuple[int, float, str], Trace]


def write_json(path: Path | str, value: object) -> None:
    """Ghi JSON UTF-8, tạo thư mục cha và từ chối NaN hoặc vô cực."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def write_rows(
    path: Path | str, rows: Iterable[dict], headers: Sequence[str] | None = None
) -> None:
    """Ghi CSV có BOM, mặc định lấy tên cột từ dòng đầu.

    Args:
        path: Tệp đích, được ghi đè nếu đã tồn tại.
        rows: Các bản ghi có cùng cấu trúc.
        headers: Thứ tự cột tùy chọn.

    Raises:
        ValueError: Không có dòng hoặc bản ghi chứa khóa ngoài tiêu đề.
        OSError: Không thể tạo thư mục hoặc ghi tệp.
    """
    rows = list(rows)
    if not rows:
        raise ValueError("Không có dòng dữ liệu để xuất")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=headers or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def case_name(o: Trace) -> str:
    """Tạo tên cơ sở theo phương pháp, tốc độ đặt và tỉ số tải."""
    speed_label = f"{o.rpm_ref:g}".replace(".", "p")
    load_label = f"{o.load_fraction:g}".replace(".", "p")
    return f"{o.method}_{speed_label}rpm_load{load_label}"


def save_trace(o: Trace, directory: Path | str) -> None:
    """Lưu dữ liệu đầy đủ ở dạng NPZ và bản rút gọn ở dạng CSV.

    Args:
        o: Dữ liệu một ca mô phỏng.
        directory: Thư mục đích, tạo mới nếu thiếu.

    Raises:
        OSError: Không tạo được thư mục hoặc không ghi được tệp.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / case_name(o)
    np.savez_compressed(
        stem.with_suffix(".npz"),
        data=np.asfortranarray(o.data),
        columns=np.array(COLUMNS),
        method=o.method,
        rpm_ref=o.rpm_ref,
        load_fraction=o.load_fraction,
        parameters_json=json.dumps(o.controller.to_dict()),
        plant_json=json.dumps(o.plant.to_dict()),
    )
    # Always include the endpoint, even when it falls between CSV samples.
    indexes = np.unique(np.r_[np.arange(0, len(o.t), TRACE_CSV_STRIDE), len(o.t) - 1])
    with stem.with_suffix(".csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(COLUMNS)
        writer.writerows(o.data[indexes])


def _has_bounded_commands(trace: Trace, p: Parameters) -> bool:
    peak_current_a = np.max(np.abs(trace.data[:, 4]))
    peak_voltage_v = np.max(np.hypot(trace.data[:, 5], trace.data[:, 6]))
    return bool(
        peak_current_a <= p.I_max + CURRENT_TOL_A
        and peak_voltage_v <= p.U_max + VOLTAGE_TOL_V
    )


def run_grid(p: Parameters, output: Path) -> tuple[GridCases, list[dict]]:
    """Chạy lưới 18 ca, lưu từng ca và bảng chỉ tiêu.

    Args:
        p: Bộ tham số dùng chung.
        output: Thư mục đích cho traces và metrics.csv.

    Returns:
        Các ca theo khóa (rpm, tải, phương pháp) và các dòng chỉ tiêu.

    Raises:
        AssertionError: Lệnh dòng hoặc điện áp vượt giới hạn.
    """
    cases, rows = {}, []
    for rpm in GRID_SPEEDS_RPM:
        for load in GRID_LOAD_FRACTIONS:
            for method in METHODS:
                print(f"  {method:7s} | {rpm:4g} rpm | T_L={load:g} T_N", flush=True)
                trace = simulate(p, method, rpm, load)
                if not _has_bounded_commands(trace, p):
                    raise AssertionError("Lệnh dòng hoặc điện áp vượt giới hạn")
                cases[rpm, load, method] = trace
                rows.append(metric_row(trace))
                save_trace(trace, output / "traces")
    write_rows(output / "metrics.csv", rows, HEADERS)
    return cases, rows


def compare_reference(
    rows: list[dict], reference_path: Path | str, p: Parameters
) -> dict:
    """Đối chiếu theo thứ tự dòng với chuẩn Python cũ.

    Args:
        rows: Bảng chỉ tiêu của lưới.
        reference_path: Đường dẫn CSV chuẩn.
        p: Cấu hình đã dùng để tính bảng.

    Returns:
        Trạng thái PASS, FAIL hoặc SKIP và sai số nếu có thể so sánh.

    Raises:
        KeyError: Kết quả mô phỏng thiếu cột bắt buộc.
        ValueError: Bảng chuẩn thiếu giá trị hoặc chứa số không hợp lệ.
    """
    if p != Parameters():
        return {
            "status": "SKIP",
            "reason": "Đã thay cấu hình; không áp chuẩn số danh định cũ",
        }
    if not Path(reference_path).is_file():
        return {"status": "SKIP", "reason": "Không tìm thấy tệp chuẩn để đối chiếu"}
    with Path(reference_path).open(encoding="utf-8-sig", newline="") as csv_file:
        references = list(csv.DictReader(csv_file))
    if len(references) != len(rows):
        return {"status": "FAIL", "reason": "Số dòng kết quả không bằng số dòng chuẩn"}
    for line_number, reference in enumerate(references, start=2):
        for column in HEADERS:
            value = reference.get(column)
            if value is None or not math.isfinite(float(value)):
                raise ValueError(
                    f"Dữ liệu chuẩn không hợp lệ tại dòng {line_number}, cột {column}"
                )
    differences, passed = [], True
    for actual, expected in zip(rows, references):
        identity_ok = all(
            abs(float(actual[k]) - float(expected[k])) < IDENTITY_TOL
            for k in HEADERS[:3]
        )
        details = {k: abs(actual[k] - float(expected[k])) for k in METRIC_NAMES}
        ok = identity_ok and all(
            details[k]
            <= REFERENCE_ABS_TOL + REFERENCE_REL_TOL * abs(float(expected[k]))
            for k in METRIC_NAMES
        )
        passed &= ok
        differences.append(
            {**{k: actual[k] for k in HEADERS[:3]}, "passed": bool(ok), **details}
        )
    return {
        "status": "PASS" if passed else "FAIL",
        "absolute_tolerance": REFERENCE_ABS_TOL,
        "relative_tolerance": REFERENCE_REL_TOL,
        "differences": differences,
        "max_absolute_difference": max(v[k] for v in differences for k in METRIC_NAMES),
        "reference_kind": "Legacy Python benchmark; MATLAB Online previously reported matching this benchmark",
    }


def audit(p: Parameters) -> dict:
    """Đối chiếu hệ số mômen, hệ số PI và điểm làm việc 1 000 rpm.

    Args:
        p: Tham số đã kiểm tra.

    Returns:
        Các giá trị theo mô hình và theo giả thiết dòng định mức hiệu dụng.
    """
    rating_kt = p.T_N / (math.sqrt(2) * p.I_N)
    rpm = 1000
    omega_m = rpm * math.pi / RPM_PER_PI_RAD_S
    iq_a = (0.9 * p.T_N + p.B_m * omega_m) / p.k_t
    usd = -p.n_p * omega_m * p.L_q * iq_a
    usq = p.R_s * iq_a + p.n_p * omega_m * p.Phi_M
    return {
        "source": "Vo (2023), DOI 10.55579/jaec.202373.414",
        "model_kt_from_Eq45_Nm_per_A": p.k_t,
        "source_kt_from_Eq25_if_IN_is_RMS": rating_kt,
        "model_Kpw_corrected_from_Eq27": p.K_p_w,
        "literal_Eq27_numeric_product_with_Eq25_kt": p.omega_cw * p.J_m * rating_kt,
        "Ti_speed_s_Eq26": p.J_m / p.B_m if p.B_m > 0 else None,
        "Ti_d_s_Eq18": p.L_d / p.R_s,
        "Ti_q_s_Eq17": p.L_q / p.R_s,
        "Iq_1000rpm_09TN_A": iq_a,
        "voltage_1000rpm_09TN_V": math.hypot(usd, usq),
        "torque_at_current_command_limit_Nm": p.k_t * p.I_max,
        "assumed_minimum_ideal_SVPWM_Vdc_V": math.sqrt(3) * p.U_max,
        "warning": "Không xác nhận quy ước RMS/đỉnh hay Vdc của nguồn; mô hình dùng Eq45 nhất quán và hiệu chỉnh Eq27.",
    }


def validate(
    p: Parameters, output: Path, base_cases: GridCases | None = None
) -> tuple[dict, dict[tuple[str, str], Trace]]:
    """Kiểm chứng hệ số và bước RK4, ghi thêm các ca sai lệch máy và nhiễu.

    Args:
        p: Cấu hình danh định.
        output: Thư mục chứa báo cáo và mẫu kiểm chứng.
        base_cases: Lưới đã tính với cùng cấu hình để tái sử dụng nếu có.

    Returns:
        Báo cáo kiểm chứng và dữ liệu dùng để vẽ.

    Raises:
        AssertionError: Sai hệ số, vượt giới hạn hoặc sai khác bước quá lớn.
    """
    # Explicit exceptions survive python -O, unlike bare asserts.
    identities = {
        "Kpw_kt_over_J": abs(p.K_p_w * p.k_t / p.J_m - p.omega_cw) < 1e-8,
        "Kii_over_Kpq": abs(p.K_i_current / p.K_p_q - p.R_s / p.L_q) < 1e-9,
    }
    if not all(identities.values()):
        raise AssertionError("Đồng nhất hệ số PI không đạt")
    validation, extra = [], {}
    for method in METHODS:
        print(f"  Kiểm chứng {method}: bước tích phân, tham số lệch, nhiễu", flush=True)
        key = (TEST_SPEED_RPM, TEST_LOAD_FRACTION, method)
        coarse = (
            base_cases[key]
            if base_cases and key in base_cases
            else simulate(p, method, TEST_SPEED_RPM, TEST_LOAD_FRACTION)
        )
        fine = simulate(
            replace(p, dt=p.dt / 2), method, TEST_SPEED_RPM, TEST_LOAD_FRACTION
        )
        speed_delta_rpm = float(np.max(abs(coarse.rpm - fine.rpm[::2])))
        current_delta_a = float(np.max(abs(coarse.Iq - fine.Iq[::2])))
        bounded = _has_bounded_commands(coarse, p)
        if (
            not bounded
            or speed_delta_rpm >= MAX_SPEED_DELTA_RPM
            or current_delta_a >= MAX_CURRENT_DELTA_A
        ):
            raise AssertionError(
                f"{method}: kiểm tra giới hạn/hội tụ không đạt: {speed_delta_rpm=}, {current_delta_a=}"
            )
        stressed = simulate(
            p,
            method,
            STRESS_SPEED_RPM,
            TEST_LOAD_FRACTION,
            replace(
                p,
                J_m=INERTIA_FACTOR * p.J_m,
                R_s=RESISTANCE_FACTOR * p.R_s,
                Phi_M=FLUX_FACTOR * p.Phi_M,
            ),
        )
        noisy = simulate(
            replace(p, noise_rpm=TEST_NOISE_RPM),
            method,
            TEST_SPEED_RPM,
            TEST_LOAD_FRACTION,
        )
        extra[method, "stress"] = stressed
        extra[method, "noise"] = noisy
        row = {
            "method": method,
            "max_delta_rpm": speed_delta_rpm,
            "max_delta_Iq_A": current_delta_a,
            "command_bounds": bool(bounded),
            "stress": calculate_metrics(stressed),
            "noise": calculate_metrics(noisy),
        }
        validation.append(row)
        save_trace(stressed, output / "validation_traces" / "stress")
        save_trace(noisy, output / "validation_traces" / "noise")
    result = {
        "status": "PASS",
        "gain_identities": identities,
        "cases": validation,
        "scope": "Finite numerical tests, not a proof of global robustness or hardware validation",
    }
    write_json(output / "validation.json", result)
    write_rows(
        output / "validation.csv",
        [
            {
                "method": r["method"],
                "max_delta_rpm": r["max_delta_rpm"],
                "max_delta_Iq_A": r["max_delta_Iq_A"],
                **{"stress_" + k: v for k, v in r["stress"].items()},
                **{"noise_" + k: v for k, v in r["noise"].items()},
            }
            for r in validation
        ],
    )
    return result, extra


def sensitivity(p: Parameters, output: Path) -> tuple[list[dict], dict[float, Trace]]:
    """Khảo sát ba lớp biên SMC với cùng biên độ nhiễu đo.

    Args:
        p: Tham số gốc trước khi thay phi và noise_rpm.
        output: Thư mục lưu bảng CSV và các ca khảo sát.

    Returns:
        Bảng chỉ tiêu và dữ liệu theo chiều rộng lớp biên (rad/s).
    """
    rows, traces = [], {}
    for phi in BOUNDARY_WIDTHS_RAD_S:
        print(f"  Khảo sát SMC: phi={phi:g}, nhiễu đo 0,02 rpm", flush=True)
        trace = simulate(
            replace(p, phi=phi, noise_rpm=TEST_NOISE_RPM),
            "SMC_BL",
            TEST_SPEED_RPM,
            TEST_LOAD_FRACTION,
        )
        traces[phi] = trace
        rows.append({"phi_rad_s": phi, **calculate_metrics(trace)})
        save_trace(trace, output / "sensitivity_traces" / f"phi_{phi:g}")
    write_rows(output / "boundary_sensitivity.csv", rows)
    return rows, traces
