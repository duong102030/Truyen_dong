"""Kiểm tra luồng dòng lệnh, đối chiếu và xuất báo cáo trong thư mục tạm."""

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

import run
from pmsm import Parameters, Trace
from pmsm.experiments import compare_reference, save_trace, validate
from pmsm.html_report import write_case_html
from pmsm.metrics import metric_row
from pmsm.parameters import load_parameters
from pmsm.plotting import plot_validation
from pmsm.simulation import COLUMNS, METHODS


class Workflows(unittest.TestCase):
    """Tách dữ liệu kiểm thử khỏi kết quả dự án."""

    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name)

    def test_case_report_compares_methods_and_load(self) -> None:
        args = ["run.py", "case", "--output", str(self.output), "--no-plots"]
        with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()):
            self.assertEqual(run.main(), 0)
        html = (self.output / "index.html").read_text(encoding="utf-8")
        for value in ("100 rpm", "11,25 N·m", "64,589%", "PI ZPE", "SMC BL"):
            self.assertIn(value, html)
        for value in ("Nguồn bài báo", "giả thiết triển khai", "<figure", "method_id"):
            self.assertNotIn(value, html)

    def test_case_report_single_method_with_custom_timing(self) -> None:
        config = self.output / "custom.json"
        config.write_text('{"T_N": 8, "load_time": 0.5}', encoding="utf-8")
        args = [
            "run.py", "case", "--rpm", "50", "--load", "0.25",
            "--method", "SMC_BL", "--no-plots", "--config", str(config),
            "--output", str(self.output),
        ]
        with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()):
            self.assertEqual(run.main(), 0)
        html = (self.output / "index.html").read_text(encoding="utf-8")
        for value in ("50 rpm", "25% định mức (2 N·m)", "0,5 s", "SMC BL"):
            self.assertIn(value, html)
        self.assertNotIn("PI ZPE", html)

    def test_case_report_zero_baseline_and_escaped_image(self) -> None:
        trace = Trace(
            np.zeros((2, len(COLUMNS))), "PI_ZPE", 100, 0, Parameters(), Parameters()
        )
        trace.data[:, 0] = [0, 2]
        trace.data[:, 3] = 100
        rows = [metric_row(trace)]
        rows.append({**rows[0], "method_id": METHODS["SMC_BL"]})
        write_case_html(self.output, rows, ["figures/a&b.png"], Parameters())
        html = (self.output / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="figures/a&amp;b.png"', html)
        self.assertIn("PI ZPE 0,000%", html)
        self.assertNotIn("thấp hơn", html)

    def test_configuration_rejects_invalid_json_and_tail_boundary(self) -> None:
        config = self.output / "config.json"
        for content in (
            "{",
            "[]",
            '{"unknown": 1}',
            '{"phi": true}',
            '{"load_time": 1.8}',
        ):
            with self.subTest(content=content), self.assertRaises(ValueError):
                config.write_text(content, encoding="utf-8")
                load_parameters(config)

    def test_reference_status_and_incomplete_row(self) -> None:
        reference = self.output / "reference.csv"
        parameters = Parameters()
        self.assertEqual(compare_reference([], reference, parameters)["status"], "SKIP")
        reference.write_text("rpm_ref\n10\n", encoding="utf-8")
        self.assertEqual(compare_reference([], reference, parameters)["status"], "FAIL")
        self.assertEqual(
            compare_reference([{}], reference, Parameters(phi=0.1))["status"], "SKIP"
        )
        with self.assertRaisesRegex(ValueError, "load_fraction"):
            compare_reference([{}], reference, parameters)

    def test_csv_keeps_last_sample_between_strides(self) -> None:
        parameters = Parameters()
        samples = np.arange(42 * len(COLUMNS)).reshape(42, -1)
        save_trace(
            Trace(samples, "PI_ZPE", 100, 0.9, parameters, parameters), self.output
        )
        exported = np.loadtxt(
            next(self.output.glob("*.csv")), delimiter=",", skiprows=1
        )
        np.testing.assert_array_equal(exported, samples[[0, 20, 40, 41]])

    def test_status_write_failure_preserves_original_error(self) -> None:
        errors = io.StringIO()
        with (
            patch.object(
                sys, "argv", ["run.py", "audit", "--output", str(self.output)]
            ),
            patch.object(
                run, "write_json", side_effect=[OSError("first"), OSError("second")]
            ),
            redirect_stderr(errors),
        ):
            self.assertEqual(run.main(), 1)
        self.assertIn("first", errors.getvalue())
        self.assertIn("second", errors.getvalue())

    def test_audit_without_plots(self) -> None:
        with (
            patch.object(
                sys, "argv", ["run.py", "audit", "--output", str(self.output)]
            ),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(run.main(), 0)
        status = json.loads(
            (self.output / "run_status.json").read_text(encoding="utf-8")
        )
        self.assertEqual(status["status"], "COMPLETED")
        self.assertFalse((self.output / "index.html").exists())

    def test_validation_compares_both_time_grids(self) -> None:
        with redirect_stdout(io.StringIO()):
            result, traces = validate(Parameters(stop=0.4, load_time=0.1), self.output)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual({row["method"] for row in result["cases"]}, set(METHODS))
        self.assertEqual(len(traces), 4)

    @unittest.skipUnless(find_spec("matplotlib"), "Cần Matplotlib để kiểm tra hình")
    def test_noise_plot_uses_configured_frequency(self) -> None:
        parameters = Parameters(noise_hz=125, noise_rpm=0.02)
        samples = np.zeros((3, len(COLUMNS)))
        samples[:, 0] = [0, 1, 2]
        traces = {
            (method, kind): Trace(samples, method, 10, 0.9, parameters, parameters)
            for method in METHODS
            for kind in ("noise", "stress")
        }
        with patch("pmsm.plotting._save") as save:
            plot_validation(traces, self.output)
            figure, _, _, pyplot = save.call_args.args
            self.addCleanup(pyplot.close, figure)
            self.assertIn("125 Hz", figure.axes[1].get_title())
