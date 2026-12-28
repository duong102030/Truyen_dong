"""Kiểm tra cấu hình, hệ số, chỉ tiêu và dữ liệu xuất."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pmsm import Parameters, Trace, calculate_metrics, simulate
from pmsm.experiments import case_name, save_trace
from pmsm.simulation import COLUMNS


class Contracts(unittest.TestCase):
    """Bảo vệ quy ước đầu vào và kết quả mô phỏng."""

    def test_configuration_prevents_misaligned_solver_events(self) -> None:
        parameters = Parameters()
        for change in (
            {"dt": 0.00003},
            {"dt": 0},
            {"phi": 0},
            {"Phi_M": float("nan")},
            {"n_p": 2.5},
            {"load_time": 1.9},
            {"I_max": -1},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(parameters, **change).validate()

    def test_gain_units_and_source_mapping(self) -> None:
        parameters = Parameters().validate()
        self.assertAlmostEqual(parameters.k_t, 0.8325)
        self.assertAlmostEqual(
            parameters.K_p_w * parameters.k_t / parameters.J_m, parameters.omega_cw
        )
        self.assertAlmostEqual(
            parameters.K_i_current / parameters.K_p_q, parameters.R_s / parameters.L_q
        )
        # Multiplication printed in Eq27 would not give the requested pole.
        literal = parameters.omega_cw * parameters.J_m * parameters.k_t
        self.assertNotAlmostEqual(
            literal * parameters.k_t / parameters.J_m, parameters.omega_cw
        )

    def test_unsupported_method_and_zero_reference_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simulate(Parameters(), "typo", 100, 0.9)
        with self.assertRaises(ValueError):
            simulate(Parameters(), "PI_ZPE", 0, 0.9)

    def test_metric_windows_do_not_count_startup_as_load_undershoot(self) -> None:
        parameters = Parameters()
        samples = np.zeros((5, 11))
        samples[:, 0] = [0, 0.5, 1, 1.8, 2]
        samples[:, 3] = [0, 110, 90, 99, 100]
        samples[:, 2] = [21, 20, 14, 13, 13]
        metrics = calculate_metrics(
            Trace(samples, "PI_ZPE", 100, 0.9, parameters, parameters)
        )
        self.assertEqual(metrics["overshoot_pct"], 10)
        self.assertEqual(metrics["undershoot_pct"], 10)
        self.assertEqual(metrics["tail_mae_pct"], 0.5)
        self.assertEqual(metrics["iq_peak_A"], 14)

    def test_lossless_trace_export_retains_every_sample_and_column(self) -> None:
        parameters = Parameters()
        samples = np.arange(41 * 11, dtype=float).reshape(41, 11) / 7
        trace = Trace(samples, "PI_ZPE", 100, 0.9, parameters, parameters)
        with TemporaryDirectory() as directory:
            save_trace(trace, directory)
            with np.load(
                Path(directory) / (case_name(trace) + ".npz"), allow_pickle=False
            ) as saved:
                np.testing.assert_array_equal(samples, saved["data"])
                self.assertEqual(list(saved["columns"]), list(COLUMNS))


if __name__ == "__main__":
    unittest.main()
