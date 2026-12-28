"""Đồ thị khoa học Matplotlib, nền sáng, PNG 180 dpi và SVG vector."""

import os
from pathlib import Path
from types import ModuleType

from .experiments import GRID_LOAD_FRACTIONS, GRID_SPEEDS_RPM, GridCases
from .simulation import Trace

METHOD_COLORS = {"PI_ZPE": "#1764a0", "SMC_BL": "#c14632"}
FIGURE_DPI = 180
PRE_LOAD_S = 0.01
SPEED_RESPONSE_S = 0.08
CURRENT_RESPONSE_S = 0.04
STARTUP_S = 0.65
DETAIL_S = 0.1
CASE_PRE_LOAD_S = 0.002
MILLISECONDS_PER_SECOND = 1000


def prepare_plotting(directory: Path) -> ModuleType:
    """Khởi tạo Matplotlib với bộ kết xuất Agg và bộ nhớ đệm cạnh thư mục hình."""
    os.environ.setdefault(
        "MPLCONFIGDIR", str(Path(directory).parent / ".matplotlib_cache")
    )
    # Load the optional renderer only after setting its cache path.
    import matplotlib

    matplotlib.use("Agg")
    # Select the headless backend before importing pyplot.
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.22,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "axes.formatter.useoffset": False,
        }
    )
    return plt


def _save(fig, directory, name, plt):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "svg"):
        fig.savefig(
            directory / f"{name}.{extension}", dpi=FIGURE_DPI, bbox_inches="tight"
        )
    plt.close(fig)
    return f"figures/{name}.png"


def plot_grid(cases: GridCases, directory: Path) -> list[str]:
    """Vẽ đáp ứng cho lưới tốc độ và tải.

    Args:
        cases: Dữ liệu đầy đủ cho lưới tốc độ và tải.
        directory: Thư mục ghi PNG và SVG.

    Returns:
        Đường dẫn PNG tương đối từ trang báo cáo.
    """
    plt = prepare_plotting(directory)
    paths = []
    p = next(iter(cases.values())).controller
    event = p.load_time
    for rpm in GRID_SPEEDS_RPM:
        fig, axes = plt.subplots(3, 1, figsize=(7.2, 9), layout="constrained")
        for ax, load in zip(axes, GRID_LOAD_FRACTIONS):
            for method, color in METHOD_COLORS.items():
                trace = cases[rpm, load, method]
                mask = (trace.t >= max(0, event - PRE_LOAD_S)) & (
                    trace.t <= min(p.stop, event + SPEED_RESPONSE_S)
                )
                ax.plot(
                    trace.t[mask],
                    trace.rpm[mask],
                    label=method,
                    color=color,
                    linewidth=1.3,
                )
            ax.axhline(rpm, color="black", linestyle=":", linewidth=0.9, label="Đặt")
            ax.set(
                xlim=(
                    max(0, event - PRE_LOAD_S),
                    min(p.stop, event + SPEED_RESPONSE_S),
                ),
                ylabel="n (rpm)",
                title=rf"{rpm} rpm, $T_L={load:g}T_N$",
            )
            ax.yaxis.set_major_locator(plt.MaxNLocator(5))
            ax.ticklabel_format(axis="y", style="plain", useOffset=False)
            ax.set_xlabel("Thời gian (s)")
        axes[0].legend(ncol=3, loc="best")
        fig.suptitle("Phản ứng khi đóng tải — mô hình dq trung bình", fontsize=13)
        paths.append(_save(fig, directory, f"speed_{rpm}rpm", plt))
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.5), layout="constrained")
    for col, rpm in enumerate(GRID_SPEEDS_RPM):
        for method, color in METHOD_COLORS.items():
            trace = cases[rpm, 0.9, method]
            startup = trace.t <= min(p.stop, STARTUP_S)
            after_load = (trace.t >= max(0, event - PRE_LOAD_S)) & (
                trace.t <= min(p.stop, event + CURRENT_RESPONSE_S)
            )
            axes[0, col].plot(
                trace.t[startup],
                trace.rpm[startup],
                color=color,
                label=method,
                linewidth=1.2,
            )
            axes[1, col].plot(
                trace.t[after_load],
                trace.Iq[after_load],
                color=color,
                label=method,
                linewidth=1.2,
            )
        axes[0, col].set(
            xlim=(0, min(p.stop, STARTUP_S)),
            ylabel="n (rpm)",
            title=f"Khởi động {rpm} rpm",
            xlabel="Thời gian (s)",
        )
        axes[1, col].set(
            xlim=(max(0, event - PRE_LOAD_S), min(p.stop, event + CURRENT_RESPONSE_S)),
            ylabel=r"$I_q$ (A)",
            title=rf"Đóng tải $0.9T_N$, {rpm} rpm",
            xlabel="Thời gian (s)",
        )
    axes[0, 0].legend()
    fig.suptitle("Khởi động và dòng tạo mômen — PI ZPE / SMC lớp biên", fontsize=13)
    paths.append(_save(fig, directory, "startup_current", plt))
    return paths


def plot_validation(traces: dict[tuple[str, str], Trace], directory: Path) -> list[str]:
    """Vẽ đáp ứng cho các ca sai lệch máy và nhiễu.

    Args:
        traces: Dữ liệu đầy đủ cho các ca sai lệch máy và nhiễu.
        directory: Thư mục ghi PNG và SVG.

    Returns:
        Đường dẫn PNG tương đối từ trang báo cáo.
    """
    plt = prepare_plotting(directory)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), layout="constrained")
    for method, color in METHOD_COLORS.items():
        stress, noise = traces[method, "stress"], traces[method, "noise"]
        stress_window = (
            stress.t >= max(0, stress.controller.load_time - PRE_LOAD_S)
        ) & (
            stress.t
            <= min(stress.controller.stop, stress.controller.load_time + DETAIL_S)
        )
        noise_window = noise.t >= noise.controller.stop - DETAIL_S
        axes[0, 0].plot(
            stress.t[stress_window],
            stress.rpm[stress_window],
            label=method,
            color=color,
        )
        axes[1, 0].plot(
            stress.t[stress_window], stress.Iq[stress_window], label=method, color=color
        )
        axes[0, 1].plot(
            noise.t[noise_window],
            noise.rpm[noise_window],
            label=method,
            color=color,
            linewidth=0.8,
        )
        axes[1, 1].plot(
            noise.t[noise_window],
            noise.Iq[noise_window],
            label=method,
            color=color,
            linewidth=0.7,
        )
    p = stress.controller
    axes[0, 0].set(title="Sai lệch máy: Jm +50%, Rs +20%, ΦM −10%", ylabel="n (rpm)")
    axes[1, 0].set(ylabel=r"$I_q$ (A)")
    axes[0, 1].set(
        title=f"Nhiễu đo sin {noise.controller.noise_hz:g} Hz, biên độ 0,02 rpm",
        ylabel="n thực (rpm)",
    )
    axes[1, 1].set(ylabel=r"$I_q$ thực (A)")
    for ax in axes[:, 0]:
        ax.set_xlim(
            max(0, p.load_time - PRE_LOAD_S), min(p.stop, p.load_time + DETAIL_S)
        )
    for ax in axes[:, 1]:
        ax.set_xlim(p.stop - DETAIL_S, p.stop)
    for ax in axes.flat:
        ax.set_xlabel("Thời gian (s)")
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    axes[0, 0].legend()
    return [_save(fig, directory, "validation_stress_noise", plt)]


def plot_sensitivity(traces: dict[float, Trace], directory: Path) -> list[str]:
    """Vẽ đáp ứng cho các lớp biên SMC.

    Args:
        traces: Dữ liệu đầy đủ cho các lớp biên SMC.
        directory: Thư mục ghi PNG và SVG.

    Returns:
        Đường dẫn PNG tương đối từ trang báo cáo.
    """
    plt = prepare_plotting(directory)
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), layout="constrained")
    for phi, trace in traces.items():
        mask = trace.t >= trace.controller.stop - DETAIL_S
        for ax, values in zip(axes, (trace.rpm, trace.Iq)):
            ax.plot(
                trace.t[mask],
                values[mask],
                linewidth=0.85,
                label=rf"$\varphi={phi:g}$ rad/s",
            )
    axes[0].set(ylabel="n thực (rpm)", title="Ảnh hưởng lớp biên SMC khi có nhiễu đo")
    axes[1].set(ylabel=r"$I_q$ thực (A)")
    for ax in axes:
        ax.set(
            xlim=(trace.controller.stop - DETAIL_S, trace.controller.stop),
            xlabel="Thời gian (s)",
        )
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    axes[0].legend(ncol=3)
    return [_save(fig, directory, "boundary_sensitivity", plt)]


def plot_case(traces: list[Trace], directory: Path) -> list[str]:
    """Vẽ đáp ứng cho một điểm làm việc.

    Args:
        traces: Dữ liệu đầy đủ cho một điểm làm việc.
        directory: Thư mục ghi PNG và SVG.

    Returns:
        Đường dẫn PNG tương đối từ trang báo cáo.
    """
    plt = prepare_plotting(directory)
    fig, axes = plt.subplots(
        3, 2, figsize=(11, 7), sharex="col", layout="constrained"
    )
    event = traces[0].controller.load_time
    start = max(0, event - CASE_PRE_LOAD_S)
    stop = min(traces[0].controller.stop, event + CURRENT_RESPONSE_S)
    axes[0, 0].set_title("Toàn bộ mô phỏng", pad=12)
    axes[0, 1].set_title("Chi tiết khi đóng tải", pad=12)
    for column in range(2):
        axes[0, column].axhline(
            traces[0].rpm_ref, color="#445566", linestyle=":", linewidth=1.2
        )
    for trace in traces:
        window = (trace.t >= start) & (trace.t <= stop)
        elapsed_ms = (trace.t[window] - event) * MILLISECONDS_PER_SECOND
        style = {
            "color": METHOD_COLORS[trace.method],
            "label": trace.method.replace("_", " "),
            "linestyle": "--" if trace.method == "SMC_BL" else "-",
            "linewidth": 1.6,
        }
        for (full, detail), values in zip(axes, (trace.rpm, trace.Iq, trace.torque)):
            full.plot(trace.t, values, **style)
            detail.plot(elapsed_ms, values[window], **style)
    labels = ("Tốc độ (rpm)", "Dòng q (A)", "Mômen (N·m)")
    for (full, detail), label in zip(axes, labels):
        full.set_ylabel(label)
        for axis, marker in ((full, event), (detail, 0)):
            axis.axvline(marker, color="#657686", linewidth=1, linestyle="-.")
            axis.margins(x=0)
            axis.ticklabel_format(axis="y", style="plain", useOffset=False)
    axes[2, 0].set_xlabel("Thời gian (s)")
    axes[2, 1].set_xlabel("Thời gian so với lúc đóng tải (ms)")
    axes[0, 0].legend(loc="lower right")
    return [_save(fig, directory, "single_case", plt)]
