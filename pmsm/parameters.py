"""Tham số SI, dùng tên theo PDF Vo (2023), Table 1 và Eq. (1)–(45)."""

import json
import math
from dataclasses import asdict, dataclass, fields
from pathlib import Path

TAIL_DURATION_S = 0.2
MIN_DURATION_S = 0.4
ALIGNMENT_TOLERANCE = 1e-7
CURRENT_BANDWIDTH_DIVISOR = 10
SPEED_BANDWIDTH_DIVISOR = 100


@dataclass(frozen=True)
class Parameters:
    """Thông số SI bất biến. Tên trường giữ theo bài báo và cấu hình JSON."""

    # Table 1 leaves RMS/peak and line/phase conventions unresolved.
    R_s: float = 0.3
    L_d: float = 8.5e-3
    L_q: float = 8.5e-3
    Phi_M: float = 0.185
    n_p: int = 3
    J_m: float = 0.0755
    B_m: float = 1e-3
    T_N: float = 12.5
    I_N: float = 14.9
    U_N: float = 180
    P_N: float = 3900
    n_N: float = 3000
    # Section 3 ratings. Circular voltage limiting is a model assumption.
    f_s: float = 20000
    I_max: float = 21.1
    U_max: float = 255
    # Implementation assumptions beyond the paper.
    dt: float = 25e-6
    stop: float = 2.0
    load_time: float = 1.0
    T_i_sw: float = 0.02
    phi: float = 0.05
    load_bound: float = 11.25
    eta: float = 50
    antiwindup: float = 2000
    noise_rpm: float = 0
    noise_hz: float = 500

    @property
    def sample_time(self) -> float:
        """Chu kỳ điều khiển (s)."""
        return 1 / self.f_s

    @property
    def k_t(self) -> float:
        """Hệ số mômen theo dòng đỉnh (N·m/A)."""
        # Use peak current per Eq. 45 throughout, including the speed loop.
        return 1.5 * self.n_p * self.Phi_M

    @property
    def omega_ci(self) -> float:
        """Tần số góc cắt vòng dòng theo (21), rad/s."""
        return 2 * math.pi * self.f_s / CURRENT_BANDWIDTH_DIVISOR

    @property
    def omega_cw(self) -> float:
        """Tần số góc cắt vòng tốc độ theo (28), rad/s."""
        return 2 * math.pi * self.f_s / SPEED_BANDWIDTH_DIVISOR

    @property
    def K_p_d(self) -> float:
        """Hệ số tỉ lệ dòng trục d theo (20)."""
        return self.omega_ci * self.L_d

    @property
    def K_p_q(self) -> float:
        """Hệ số tỉ lệ dòng trục q theo (19)."""
        return self.omega_ci * self.L_q

    @property
    def K_i_current(self) -> float:
        """Hệ số tích phân chung của hai vòng dòng."""
        return self.omega_ci * self.R_s

    @property
    def K_p_w(self) -> float:
        """Hệ số tỉ lệ tốc độ sau hiệu chỉnh (27)."""
        # Divide by k_t to recover the pole in Eq. 26 despite the product in Eq. 27.
        return self.omega_cw * self.J_m / self.k_t

    @property
    def K_i_w(self) -> float:
        """Hệ số tích phân tốc độ."""
        return self.omega_cw * self.B_m / self.k_t

    @property
    def k_s(self) -> float:
        """Hệ số chuyển mạch SMC (rad/s²)."""
        return self.load_bound / self.J_m + self.eta

    def validate(self) -> "Parameters":
        """Kiểm tra miền giá trị và sự đồng bộ của lưới thời gian.

        Returns:
            Chính bộ tham số này nếu hợp lệ.

        Raises:
            ValueError: Tham số sai miền hoặc sự kiện lệch bước tích phân.
        """
        for field in fields(self):
            value = getattr(self, field.name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{field.name}: phải là số hữu hạn")
        positive = (
            "R_s",
            "L_d",
            "L_q",
            "Phi_M",
            "J_m",
            "T_N",
            "I_N",
            "U_N",
            "P_N",
            "n_N",
            "f_s",
            "I_max",
            "U_max",
            "dt",
            "stop",
            "T_i_sw",
            "phi",
            "eta",
        )
        for name in positive:
            if getattr(self, name) <= 0:
                raise ValueError(f"{name}: phải > 0")
        if self.n_p <= 0 or self.n_p != int(self.n_p):
            raise ValueError("n_p: phải là số nguyên dương")
        for name in ("B_m", "load_bound", "antiwindup", "noise_rpm", "noise_hz"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name}: không được âm")
        if not 0 < self.load_time < self.stop:
            raise ValueError("load_time phải nằm giữa 0 và stop")
        if self.stop < MIN_DURATION_S or self.load_time >= self.stop - TAIL_DURATION_S:
            raise ValueError("Cần stop ≥ 0,4 s và hơn 0,2 s sau khi đóng tải")
        for value, name in [
            (self.sample_time / self.dt, "sample_time/dt"),
            (self.stop / self.dt, "stop/dt"),
            (self.load_time / self.sample_time, "load_time/sample_time"),
        ]:
            if not math.isclose(
                value, round(value), rel_tol=0, abs_tol=ALIGNMENT_TOLERANCE
            ):
                raise ValueError(
                    f"{name} phải nguyên để sự kiện và mẫu điều khiển trùng bước"
                )
        if self.dt > self.sample_time:
            raise ValueError("dt không được lớn hơn chu kỳ điều khiển")
        return self

    def to_dict(self) -> dict:
        """Xuất các trường và nhóm hệ số tính từ chúng để lưu kết quả."""
        result = asdict(self)
        result["derived"] = {
            name: getattr(self, name)
            for name in (
                "sample_time",
                "k_t",
                "omega_ci",
                "omega_cw",
                "K_p_d",
                "K_p_q",
                "K_i_current",
                "K_p_w",
                "K_i_w",
                "k_s",
            )
        }
        return result


def load_parameters(path: Path | None = None) -> Parameters:
    """Đọc các giá trị thay thế cho cấu hình mặc định.

    Args:
        path: Tệp JSON UTF-8 có thể chứa BOM hoặc None để dùng mặc định.

    Returns:
        Bộ tham số đã kiểm tra.

    Raises:
        OSError: Không đọc được tệp.
        ValueError: JSON sai, khóa lạ hoặc giá trị không hợp lệ.
    """
    if path is None:
        return Parameters().validate()
    overrides = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(overrides, dict):
        raise ValueError("Cấu hình phải là đối tượng JSON")  # noqa: TRY004 - Preserve the configuration error contract.
    unknown = set(overrides) - {field.name for field in fields(Parameters)}
    if unknown:
        raise ValueError(f"Tên tham số không được hỗ trợ: {sorted(unknown)}")
    return Parameters(**overrides).validate()
