"""Báo cáo HTML cục bộ, không cần internet hoặc máy chủ web."""

from html import escape
from pathlib import Path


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
