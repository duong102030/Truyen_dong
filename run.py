"""Điều phối mô phỏng PMSM, kiểm chứng số và xuất báo cáo từ dòng lệnh."""

import argparse
import hashlib
import importlib.metadata
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Keep --help available when NumPy has not been installed yet.
IMPORT_ERROR = None
try:
    import numpy as np

    from pmsm import __version__, plotting
    from pmsm.experiments import (
        TRACE_CSV_STRIDE,
        audit,
        compare_reference,
        run_grid,
        save_trace,
        sensitivity,
        validate,
        write_json,
        write_rows,
    )
    from pmsm.html_report import write_case_html, write_html
    from pmsm.metrics import HEADERS, metric_row
    from pmsm.parameters import TAIL_DURATION_S, Parameters, load_parameters
    from pmsm.simulation import METHODS, simulate
except ImportError as e:
    IMPORT_ERROR = e

ROOT = Path(__file__).resolve().parent


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Mô phỏng PI/SMC PMSM bằng Python, không cần MATLAB"
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="all",
        choices=("all", "grid", "validate", "sensitivity", "audit", "case"),
    )
    parser.add_argument("--config", type=Path, help="JSON tham số; tên theo PDF")
    parser.add_argument(
        "--output", type=Path, help="Thư mục xuất dữ liệu, mặc định trong dự án"
    )
    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Chỉ tính và xuất dữ liệu, không cần Matplotlib",
    )
    parser.add_argument(
        "--rpm", type=float, default=100, help="Tốc độ đặt cho lệnh case"
    )
    parser.add_argument(
        "--load", type=float, default=0.9, help="Tải theo TN cho lệnh case"
    )
    parser.add_argument(
        "--method", choices=("both", "PI_ZPE", "SMC_BL"), default="both"
    )
    return parser.parse_args()


def _build_metadata(args: argparse.Namespace, p: "Parameters", started: float) -> dict:
    return {
        "project_version": __version__,
        "engine": "Python RK4 / NumPy, no MATLAB runtime",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "command": args.command,
        "elapsed_seconds": time.perf_counter() - started,
        "python": sys.version,
        "numpy": np.__version__,
        "matplotlib": importlib.metadata.version("matplotlib")
        if not args.no_plots and args.command != "audit"
        else None,
        "parameters": p.to_dict(),
        "metric_windows_s": {
            "pre": [0, p.load_time],
            "post": [p.load_time, p.stop],
            "tail": [p.stop - TAIL_DURATION_S, p.stop],
        },
        "trace_csv_stride": TRACE_CSV_STRIDE,
        "npz_contains_all_samples": True,
        "scope": "Averaged dq model, added assumptions; not exact source SVPWM reproduction",
        "code_sha256": {
            str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in [ROOT / "run.py", *sorted((ROOT / "pmsm").glob("*.py"))]
        },
    }


def _compare_grid(rows: list[dict], output: Path, p: "Parameters") -> tuple[str, int]:
    comparison = compare_reference(
        rows, ROOT / "reference/metrics_legacy_python.csv", p
    )
    write_json(output / "reference_comparison.json", comparison)
    if "differences" in comparison:
        write_rows(
            output / "reference_absolute_differences.csv",
            comparison["differences"],
        )
    print("Đối chiếu chuẩn:", comparison["status"], flush=True)
    if comparison["status"] == "FAIL":
        return "REFERENCE_MISMATCH", 1
    if comparison["status"] == "SKIP":
        return "COMPLETED_REFERENCE_SKIPPED", 0
    return "PASS_REFERENCE", 0


def main() -> int:
    """Chạy lệnh và trả mã 0 khi hoàn tất, 1 khi lỗi hoặc 2 khi thiếu NumPy."""
    args = _parse_arguments()
    if IMPORT_ERROR is not None:
        print(
            f"Thiếu thư viện: {IMPORT_ERROR}\nHãy chạy: python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 2
    output = (
        args.output
        or ROOT / ("results" if args.command == "all" else "results_" + args.command)
    ).resolve()
    started = time.perf_counter()
    rows, figures, cases, sensitivity_rows = [], [], None, None
    status, exit_code = "COMPLETED", 0
    try:
        p = load_parameters(args.config)
        if not args.no_plots and args.command != "audit":
            plotting.prepare_plotting(output / "figures")
        output.mkdir(parents=True, exist_ok=True)
        # An incomplete run must never leave a fresh PASS certificate.
        write_json(
            output / "run_status.json", {"status": "RUNNING", "command": args.command}
        )
        audit_result = audit(p)
        write_json(output / "equation_audit.json", audit_result)
        print(f"PMSM Python {__version__} | chế độ {args.command}", flush=True)
        print(f"Kết quả: {output}", flush=True)

        if args.command in ("all", "grid"):
            cases, rows = run_grid(p, output)
            status, exit_code = _compare_grid(rows, output, p)
            if not args.no_plots:
                figures += plotting.plot_grid(cases, output / "figures")

        if args.command in ("all", "validate"):
            validation, extra = validate(p, output, cases)
            print("Kiểm chứng số:", validation["status"], flush=True)
            if not args.no_plots:
                figures += plotting.plot_validation(extra, output / "figures")
            if args.command == "validate":
                rows = [
                    {
                        "method": r["method"],
                        "max_delta_rpm": r["max_delta_rpm"],
                        "max_delta_Iq_A": r["max_delta_Iq_A"],
                    }
                    for r in validation["cases"]
                ]
                write_rows(output / "metrics.csv", rows)
                status = "PASS_NUMERICAL_VALIDATION"

        if args.command in ("all", "sensitivity"):
            sensitivity_rows, extra = sensitivity(p, output)
            if not args.no_plots:
                figures += plotting.plot_sensitivity(extra, output / "figures")
            if args.command == "sensitivity":
                rows = sensitivity_rows
                write_rows(output / "metrics.csv", rows)

        if args.command == "case":
            methods = METHODS if args.method == "both" else (args.method,)
            traces = [simulate(p, method, args.rpm, args.load) for method in methods]
            for trace in traces:
                save_trace(trace, output / "traces")
                rows.append(metric_row(trace))
            write_rows(output / "metrics.csv", rows, HEADERS)
            if not args.no_plots:
                figures += plotting.plot_case(traces, output / "figures")

        if args.command == "audit":
            print(json.dumps(audit_result, ensure_ascii=False, indent=2))
        meta = _build_metadata(args, p, started)
        write_json(output / "run_metadata.json", meta)

        if args.command == "case":
            write_case_html(output, rows, figures, p)
        elif args.command != "audit":
            write_html(output, rows, figures, status, sensitivity_rows)
        write_json(
            output / "run_status.json",
            {
                "status": status,
                "exit_code": exit_code,
                "command": args.command,
                "elapsed_seconds": meta["elapsed_seconds"],
            },
        )
        print(f"{status} | {meta['elapsed_seconds']:.1f} s", flush=True)

        if args.command != "audit":
            print(f"Mở báo cáo: {output / 'index.html'}", flush=True)
        return exit_code
    except (ValueError, OSError, AssertionError, FloatingPointError, ImportError) as e:
        print(f"KHÔNG HOÀN TẤT: {e}", file=sys.stderr)
        if isinstance(e, ImportError):
            print(
                "Cài thư viện: python -m pip install -r requirements.txt; hoặc chạy --no-plots",
                file=sys.stderr,
            )
        if output.is_dir():
            try:
                write_json(
                    output / "run_status.json",
                    {"status": "FAILED", "error": str(e), "command": args.command},
                )
            except OSError as status_error:
                print(f"Không ghi được trạng thái: {status_error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
