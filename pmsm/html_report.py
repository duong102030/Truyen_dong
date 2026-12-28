"""Báo cáo HTML cục bộ, không cần internet hoặc máy chủ web."""

from html import escape
from pathlib import Path

from .parameters import TAIL_DURATION_S, Parameters
from .simulation import METHODS

CASE_METRICS = (
    ("overshoot_pct", "Quá điều chỉnh khi khởi động", "%"),
    ("undershoot_pct", "Sụt tốc sau đóng tải", "%"),
    ("tail_mae_pct", "Sai số tuyệt đối trung bình cuối kỳ", "%"),
    ("IAE_rpm_s", "Tích phân sai số tuyệt đối (IAE)", "rpm·s"),
    ("iq_peak_A", "Dòng q đỉnh sau đóng tải", "A"),
    ("iq_tail_pp_A", "Dòng q đỉnh–đỉnh cuối kỳ", "A"),
    ("current_command_sat_pct", "Tỉ lệ mẫu bão hòa lệnh dòng", "%"),
    ("voltage_sat_pct", "Tỉ lệ mẫu bão hòa điện áp", "%"),
)
METHOD_LABELS = {METHODS["PI_ZPE"]: "PI ZPE", METHODS["SMC_BL"]: "SMC BL"}
DISPLAY_DIGITS = 3
DISPLAY_THRESHOLD = 10 ** -DISPLAY_DIGITS


def _number(value: float) -> str:
    """Hiển thị số đo theo quy ước tiếng Việt, phân biệt số nhỏ với 0."""
    if 0 < value < DISPLAY_THRESHOLD:
        return f"&lt; {str(DISPLAY_THRESHOLD).replace('.', ',')}"
    return f"{value:.{DISPLAY_DIGITS}f}".replace(".", ",")


def _case_table(rows: list[dict]) -> str:
    """Đặt mỗi phương pháp trong một cột để so sánh cùng chỉ tiêu."""
    headers = "".join(
        f'<th scope="col">{METHOD_LABELS[row["method_id"]]}</th>' for row in rows
    )
    body = []
    for key, label, unit in CASE_METRICS:
        values = "".join(f"<td>{_number(row[key])}</td>" for row in rows)
        body.append(f'<tr><th scope="row">{label} ({unit})</th>{values}</tr>')
    return (
        '<table aria-label="Chỉ tiêu đáp ứng"><thead><tr>'
        f'<th scope="col">Chỉ tiêu</th>{headers}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table>'
    )


def _case_summary(rows: list[dict]) -> str:
    """So sánh độ sụt tốc khi có đủ hai phương pháp và mốc PI dương."""
    drops = {row["method_id"]: row["undershoot_pct"] for row in rows}
    baseline = drops.get(METHODS["PI_ZPE"], 0)
    if baseline >= DISPLAY_THRESHOLD and METHODS["SMC_BL"] in drops:
        change = 100 * (drops[METHODS["SMC_BL"]] - baseline) / baseline
        if change:
            direction = "thấp" if change < 0 else "cao"
            return (
                f"Độ sụt tốc của SMC BL {direction} hơn PI ZPE "
                f"<strong>{_number(abs(change))}%</strong>."
            )
    return "Độ sụt tốc sau đóng tải — " + " · ".join(
        f"{METHOD_LABELS[method]} {_number(drop)}%" for method, drop in drops.items()
    )


def write_case_html(
    output: Path, rows: list[dict], figures: list[str], parameters: Parameters
) -> None:
    """Ghi báo cáo một điểm làm việc vào index.html.

    Args:
        output: Thư mục kết quả đã tạo.
        rows: Một hoặc hai dòng chỉ tiêu của cùng điểm làm việc.
        figures: Đường dẫn tương đối tới hình tổng hợp hoặc danh sách rỗng.
        parameters: Tham số của lần chạy hiện tại.

    Raises:
        OSError: Không ghi được tệp báo cáo.
    """
    rpm = rows[0]["rpm_ref"]
    load = rows[0]["load_fraction"]
    title = f"Điều khiển tốc độ PMSM ở {rpm:g} rpm".replace(".", ",")
    conditions = (
        f"Tải {100 * load:g}% định mức ({load * parameters.T_N:g} N·m)"
        f" · Đóng tải tại {parameters.load_time:g} s · Mô phỏng {parameters.stop:g} s"
    ).replace(".", ",")
    plots = ""
    if figures:
        path = escape(figures[0])
        plots = f"""
<figure>
<h2>Đáp ứng theo thời gian</h2>
<a href="{path}"><img src="{path}" alt="Tốc độ, dòng trục q và mômen điện từ"></a>
<figcaption>Vạch đứng đánh dấu lúc đóng tải. Đường ngang chấm chỉ tốc độ đặt.</figcaption>
</figure>"""
    html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body{{max-width:900px;margin:32px auto;padding:0 4%;font:16px/1.5 system-ui;color:#183044}}
header{{border-top:4px solid #1764a0;padding-top:12px}}
small,footer,figcaption{{font-size:14px;color:#465f73}}
h1{{font-size:clamp(23px,4vw,32px);line-height:1.2;margin:8px 0}}
h2{{font-size:20px;margin:20px 0 8px}}
p{{margin:8px 0}}.result{{background:#edf6fb;padding:12px 16px;margin-top:16px}}
table{{width:100%;border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}}
td,th{{padding:7px 12px;text-align:right;border-bottom:1px solid #dce5eb}}
th:first-child{{text-align:left}}tbody th{{font-weight:400}}
thead{{background:#183c56;color:white}}tbody tr:nth-child(even){{background:#f5f8fa}}
figure{{margin:0;break-inside:avoid}}img{{display:block;width:100%}}
footer{{border-top:1px solid #dce5eb;padding-top:12px;margin-top:20px}}a{{color:#145e91}}
@media(max-width:540px){{td,th{{padding:7px 4px}}table{{font-size:13px}}}}
@media print{{body{{margin:0;font-size:10pt}}table{{font-size:9pt}}td,th{{padding:3px}}
thead{{color:#183044;background:white}}img{{max-height:112mm;object-fit:contain}}
h1,h2,footer,.result{{margin:4px 0}}small,footer,figcaption{{font-size:9pt}}}}
</style></head><body>
<header><small>BÁO CÁO MÔ PHỎNG · MÔ HÌNH d–q</small>
<h1>{title}</h1><p>{conditions}</p></header>
<main><p class="result">{_case_summary(rows)}</p>
<h2>Chỉ tiêu đáp ứng</h2>
{_case_table(rows)}
<small>Cuối kỳ tính trên {TAIL_DURATION_S * 1000:g} ms cuối. IAE tính trên toàn bộ mô phỏng.</small>
{plots}</main>
<footer><a href="metrics.csv">Số liệu CSV</a> ·
<a href="run_metadata.json">Thông số mô phỏng</a> ·
<a href="run_status.json">Trạng thái lần chạy</a></footer>
</body></html>"""
    (output / "index.html").write_text(html, encoding="utf-8")


def _table(rows):
    if not rows:
        return ""
    keys = list(rows[0])

    def cell(value):
        if isinstance(value, float):
            return "< 1e-9" if abs(value) < 1e-9 else f"{value:.6g}"
        return str(value)

    return (
        '<div class="table"><table><thead><tr>'
        + "".join("<th>" + escape(column) + "</th>" for column in keys)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>"
            + "".join("<td>" + escape(cell(row[column])) + "</td>" for column in keys)
            + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def write_html(
    output: Path,
    rows: list[dict],
    figures: list[str],
    status: str,
    sensitivity_rows: list[dict] | None = None,
) -> None:
    """Ghi trang index.html có bảng và liên kết tương đối.

    Args:
        output: Thư mục kết quả đã tồn tại.
        rows: Bảng chính, các dòng có cùng khóa.
        figures: Đường dẫn hình PNG từ trang báo cáo.
        status: Trạng thái của lệnh hiện tại.
        sensitivity_rows: Bảng khảo sát bổ sung nếu có.

    Raises:
        OSError: Không thể ghi trang báo cáo.
    """
    status = escape(status)
    plots = "".join(
        '<figure><a href="'
        + escape(figure_path)
        + '"><img src="'
        + escape(figure_path)
        + '" alt="Đồ thị mô phỏng PMSM"></a>'
        "<figcaption>" + escape(Path(figure_path).stem) + "</figcaption></figure>"
        for figure_path in figures
    )
    html = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kết quả mô phỏng PMSM bằng Python</title>
<style>body{max-width:1160px;margin:40px auto;padding:0 24px;font:16px/1.65 system-ui,sans-serif;color:#172735;background:#fff}
h1{font-size:30px;line-height:1.3}h2{margin-top:36px}a{color:#145e91}img{width:100%;height:auto}figure{margin:24px 0 40px}
figcaption{font-size:13px;color:#526271}.table{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #d5dde3;padding:9px;text-align:right;white-space:nowrap}th{background:#edf2f6}code{background:#f0f3f6;padding:2px 5px}
small{color:#526271}.status{font-weight:600}</style>
<h1>Điều khiển tốc độ PMSM bằng Python</h1>
<p>PI ZPE và SMC lớp biên trên mô hình dq trung bình. Mã không cần MATLAB hoặc Simulink.</p>
<p class="status">Trạng thái chạy: STATUS</p>
<p>Nguồn bài báo: Hau Huu Vo (2023), DOI <a href="https://doi.org/10.55579/jaec.202373.414">10.55579/jaec.202373.414</a>.</p>
<p>Thông số máy và kịch bản lấy từ bài báo. Hệ số SMC, lớp biên, chống bão hòa, bù liên kết chéo và giới hạn vector điện áp là giả thiết triển khai.
Kết quả này không xác nhận tái lập chính xác bài báo. Giá trị gần 0 trong mô hình lý tưởng không phải độ chính xác phần cứng.</p>
<h2>Dữ liệu kết quả</h2><p><a href="metrics.csv">Bảng chỉ tiêu CSV</a> · <a href="run_metadata.json">Thông số và thông tin lần chạy</a></p>
<p><code>method_id=1</code>: PI_ZPE; <code>method_id=2</code>: SMC_BL. <code>tail_mae_pct</code> là trung bình trị tuyệt đối sai lệch trên 0,2 giây cuối,
không phải sai lệch xác lập vô hạn. <code>iq_peak_A</code> là đỉnh dòng thực sau đóng tải, khác giới hạn dòng đặt.</p>
ROWS
<h2>Đồ thị</h2>PLOTS
SENSITIVITY
<h2>Cách kiểm tra lại</h2><p>Đọc <code>validation.json</code> và <code>reference_comparison.json</code> nếu đã chạy chế độ all.
Tệp NPZ trong thư mục traces giữ toàn bộ mẫu. CSV của mỗi đường đáp ứng chỉ giữ mỗi 20 mẫu và mẫu cuối để mở nhẹ trong Excel.
Mọi chỉ tiêu được tính từ toàn bộ mẫu. Đồ thị này dùng ký hiệu Id, Iq theo PDF.</p>
<p>Kiểm tra hội tụ bước tích phân và đối chiếu phần mềm không chứng minh ổn định toàn cục hoặc xác nhận bằng thực nghiệm motor.</p></html>"""
    html = (
        html.replace("STATUS", status)
        .replace("ROWS", _table(rows))
        .replace("PLOTS", plots)
    )
    html = html.replace(
        "SENSITIVITY",
        "<h2>Khảo sát lớp biên</h2>" + _table(sensitivity_rows)
        if sensitivity_rows
        else "",
    )
    (Path(output) / "index.html").write_text(html, encoding="utf-8")
