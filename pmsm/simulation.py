"""Điện áp dq giữ mẫu, vòng PI dòng, vòng PI/SMC tốc độ và RK4.

Id, Iq là dòng đỉnh theo Park bảo toàn biên độ của PDF (7)–(10).
usd/usq và Phi_M/n_p/J_m/B_m theo ký hiệu bài báo.
Phương trình dq suy từ (1)–(5); mômen từ (45), cơ học từ (6).
Không có IGBT/SVPWM đóng cắt, dead time hoặc mô hình thân xe.
"""

import math
from dataclasses import dataclass

import numpy as np

from .parameters import Parameters

RPM_PER_PI_RAD_S = 30
MIN_VOLTAGE_NORM_V = 1e-15
METHODS = {"PI_ZPE": 1, "SMC_BL": 2}
COLUMNS = (
    "t_s",
    "Id_A",
    "Iq_A",
    "n_rpm",
    "Iq_ref_A",
    "usd_V",
    "usq_V",
    "Iq_raw_A",
    "S_rad_s",
    "current_command_saturated",
    "voltage_saturated",
)


@dataclass
class Trace:
    """Lưu ma trận mẫu theo COLUMNS cùng cấu hình bộ điều khiển và máy."""

    data: np.ndarray
    method: str
    rpm_ref: float
    load_fraction: float
    controller: Parameters
    plant: Parameters

    @property
    def t(self) -> np.ndarray:
        return self.data[:, 0]

    @property
    def Id(self) -> np.ndarray:
        return self.data[:, 1]

    @property
    def Iq(self) -> np.ndarray:
        return self.data[:, 2]

    @property
    def rpm(self) -> np.ndarray:
        return self.data[:, 3]

    @property
    def omega_m(self) -> np.ndarray:
        return self.rpm * math.pi / RPM_PER_PI_RAD_S

    @property
    def torque(self) -> np.ndarray:
        motor = self.plant
        return (
            1.5
            * motor.n_p
            * (motor.Phi_M * self.Iq + (motor.L_d - motor.L_q) * self.Id * self.Iq)
        )


def clip(x: float, bound: float) -> float:
    """Giới hạn x trong đoạn đối xứng từ −bound đến bound."""
    return max(-bound, min(bound, x))


def simulate(
    p: Parameters,
    method: str,
    rpm: float,
    load_fraction: float,
    plant: Parameters | None = None,
) -> Trace:
    """Mô phỏng từ trạng thái nghỉ với điện áp giữ giữa hai mẫu điều khiển.

    Args:
        p: Cấu hình điều khiển, lưới thời gian và tải định mức.
        method: PI_ZPE hoặc SMC_BL.
        rpm: Tốc độ đặt dương (vòng/phút).
        load_fraction: Tỉ số không âm giữa tải và T_N.
        plant: Thông số máy thực, mặc định dùng p.

    Returns:
        Dữ liệu của mọi bước RK4, kể cả thời điểm kết thúc.

    Raises:
        ValueError: Cấu hình, phương pháp, tốc độ hoặc tải không hợp lệ.
        FloatingPointError: Có mẫu chứa giá trị không hữu hạn.
    """
    p.validate()
    motor = (plant or p).validate()
    if method not in METHODS:
        raise ValueError(f"method phải là một trong {list(METHODS)}")
    if not math.isfinite(rpm) or rpm <= 0:
        raise ValueError(
            "Tốc độ đặt phải > 0 rpm; chương trình hiện đánh giá chiều quay dương"
        )
    if not math.isfinite(load_fraction) or load_fraction < 0:
        raise ValueError("Tỷ số tải phải là số hữu hạn >= 0")
    step_s, sample_period_s = p.dt, p.sample_time
    steps_per_sample = round(sample_period_s / step_s)
    step_count = round(p.stop / step_s) + 1
    load_step = round(p.load_time / step_s)
    samples = np.zeros((step_count, len(COLUMNS)))
    state_vector = (0.0, 0.0, 0.0)
    d_integral_v = q_integral_v = speed_integral_a = sliding_integral = 0.0
    usd_v = usq_v = iq_ref_a = iq_raw_a = sliding_surface = 0.0
    noise_amplitude_rad_s = p.noise_rpm * math.pi / RPM_PER_PI_RAD_S
    target_speed_rad_s = rpm * math.pi / RPM_PER_PI_RAD_S
    voltage_saturated = False
    # Keep controller gains nominal even when the simulated plant differs.
    kp_d, kp_q, ki_current = p.K_p_d, p.K_p_q, p.K_i_current
    kp_speed, ki_speed, torque_constant, switching_gain = p.K_p_w, p.K_i_w, p.k_t, p.k_s

    # All four RK4 stages use the same sampled voltages and load.
    def compute_derivatives(state, load_torque_nm):
        id_a, iq_a, omega_m = state
        omega_r = motor.n_p * omega_m
        torque_nm = (
            1.5
            * motor.n_p
            * (motor.Phi_M * iq_a + (motor.L_d - motor.L_q) * id_a * iq_a)
        )
        return (
            (usd_v - motor.R_s * id_a + omega_r * motor.L_q * iq_a) / motor.L_d,
            (usq_v - motor.R_s * iq_a - omega_r * (motor.L_d * id_a + motor.Phi_M))
            / motor.L_q,
            (torque_nm - load_torque_nm - motor.B_m * omega_m) / motor.J_m,
        )

    for step in range(step_count):
        time_s = step * step_s
        load_torque_nm = load_fraction * p.T_N * (step >= load_step)
        if step % steps_per_sample == 0:
            noise_rad_s = noise_amplitude_rad_s * math.sin(
                2 * math.pi * p.noise_hz * time_s
            )
            measured_speed_rad_s = state_vector[2] + noise_rad_s
            speed_error_rad_s = target_speed_rad_s - measured_speed_rad_s
            if method == "PI_ZPE":
                iq_raw_a = kp_speed * speed_error_rad_s + speed_integral_a
            else:
                # Variant of Eq.30,40–41: normalized S, sat layer, bounded gain.
                sliding_surface = speed_error_rad_s + sliding_integral / p.T_i_sw
                iq_raw_a = (
                    p.B_m * measured_speed_rad_s
                    + p.J_m
                    * (
                        speed_error_rad_s / p.T_i_sw
                        + switching_gain * clip(sliding_surface / p.phi, 1)
                    )
                ) / torque_constant

            # Allow integration during saturation only when it unwinds the command.
            iq_ref_a = clip(iq_raw_a, p.I_max)
            if (
                abs(iq_raw_a) <= p.I_max
                or speed_error_rad_s * (iq_raw_a - iq_ref_a) < 0
            ):
                if method == "PI_ZPE":
                    speed_integral_a += sample_period_s * ki_speed * speed_error_rad_s
                else:
                    sliding_integral += sample_period_s * speed_error_rad_s

            d_error_a, q_error_a = -state_vector[0], iq_ref_a - state_vector[1]
            omega_r = p.n_p * measured_speed_rad_s
            # PI current + added decoupling and back-EMF feedforward.
            usd_raw = (
                kp_d * d_error_a + d_integral_v - omega_r * p.L_q * state_vector[1]
            )
            usq_raw = (
                kp_q * q_error_a
                + q_integral_v
                + omega_r * (p.L_d * state_vector[0] + p.Phi_M)
            )
            scale = min(
                1, p.U_max / max(math.hypot(usd_raw, usq_raw), MIN_VOLTAGE_NORM_V)
            )
            usd_v, usq_v = scale * usd_raw, scale * usq_raw
            voltage_saturated = scale < 1
            d_integral_v += sample_period_s * (
                ki_current * d_error_a + p.antiwindup * (usd_v - usd_raw)
            )
            q_integral_v += sample_period_s * (
                ki_current * q_error_a + p.antiwindup * (usq_v - usq_raw)
            )

        samples[step] = [
            time_s,
            state_vector[0],
            state_vector[1],
            state_vector[2] * RPM_PER_PI_RAD_S / math.pi,
            iq_ref_a,
            usd_v,
            usq_v,
            iq_raw_a,
            sliding_surface,
            abs(iq_raw_a) > p.I_max,
            voltage_saturated,
        ]

        if step < step_count - 1:
            f1 = compute_derivatives(state_vector, load_torque_nm)
            f2 = compute_derivatives(
                tuple(state_vector[i] + step_s * f1[i] / 2 for i in range(3)),
                load_torque_nm,
            )
            f3 = compute_derivatives(
                tuple(state_vector[i] + step_s * f2[i] / 2 for i in range(3)),
                load_torque_nm,
            )
            f4 = compute_derivatives(
                tuple(state_vector[i] + step_s * f3[i] for i in range(3)),
                load_torque_nm,
            )
            state_vector = tuple(
                state_vector[i] + step_s * (f1[i] + 2 * f2[i] + 2 * f3[i] + f4[i]) / 6
                for i in range(3)
            )

    if not np.isfinite(samples).all():
        raise FloatingPointError(
            "Trạng thái không hữu hạn; kiểm tra tham số, bước tích phân và gain"
        )
    return Trace(samples, method, float(rpm), float(load_fraction), p, motor)
