# Báo cáo mô phỏng điều khiển tốc độ PMSM ở 100 rpm, tải 90%

## 1. Tổng quan

Khi đóng tải **11,25 N·m** tại giây thứ nhất, tốc độ thấp nhất của động cơ đồng bộ nam châm vĩnh cửu (PMSM) là **98,867 rpm với PI ZPE** và **99,599 rpm với SMC BL**. So với PI, bộ điều khiển trượt giảm **64,59% mức sụt tốc**. Đổi lại, dòng đỉnh sau đóng tải tăng 0,648 A và tốc độ khi khởi động vượt giá trị đặt 0,599%.

![Đáp ứng tốc độ, dòng trục q và mômen điện từ ở 100 rpm, tải 90%](pmsm-100rpm.png)

**Hình 1.** Đường xanh liền biểu diễn PI ZPE, đường đỏ đứt biểu diễn SMC BL. Cột trái bao quát 2 s mô phỏng. Cột phải phóng to từ 2 ms trước đến 40 ms sau khi đóng tải. Vạch đứng ở 1 s bên trái và 0 ms bên phải chỉ cùng một sự kiện. Đường chấm ngang ở hàng trên là tốc độ đặt.

## 2. Mục tiêu và phạm vi

So sánh khả năng bám tốc độ khi khởi động và khả năng phục hồi sau khi đóng tải. Chỉ thay đổi bộ điều khiển tốc độ. Hai phương pháp dùng chung động cơ, vòng điều khiển dòng điện, giới hạn điện áp và lịch đóng tải. Các kết quả dưới đây ứng với một lần chạy `case` không có nhiễu đo.

## 3. Kiến trúc hệ thống

```mermaid
flowchart LR
    Ref["Tốc độ đặt"] --> E["Tốc độ đặt trừ tốc độ đo"]
    E --> Outer["PI_ZPE hoặc SMC_BL"]
    Outer --> Limit["Giới hạn dòng đặt trục q"]
    Limit --> Inner["Vòng PI dòng điện với dòng đặt trục d bằng 0"]
    Inner --> V["Giới hạn vectơ điện áp"]
    V --> Plant["Động cơ trong hệ tọa độ quay d–q"]
    Load["Mômen cản"] --> Plant
    Plant -->|Dòng điện hai trục| Inner
    Plant -->|Tốc độ thực| Sensor["Thêm nhiễu đo"]
    Sensor --> E
    Sensor -->|Tốc độ dùng để bù| Inner
    Plant -->|Tốc độ và dòng điện thực| Data["Chuỗi mẫu và chỉ tiêu"]
```

Hệ tọa độ quay cho phép tách hai thành phần dòng điện liên quan đến từ thông và mômen. Dòng đặt trục d bằng 0. Khi điện cảm hai trục bằng nhau, mômen điện từ tỉ lệ với dòng trục q. Ngay sau khi đóng tải, mômen điện từ chưa đủ bù mômen cản nên tốc độ giảm. Bộ điều khiển tăng dòng đặt. Động cơ tăng tốc trở lại khi mômen điện từ vượt tổng mômen tải và mômen ma sát.

## 4. Môi trường và thư viện

Lần chạy dùng Python 3.13.0, NumPy 2.5.5 và Matplotlib 3.11.2 trên Windows. Xem [hướng dẫn cài đặt](van-hanh.md) để tạo môi trường ảo.

## 5. Thông số kỹ thuật

| Thông số | Giá trị | Ý nghĩa |
|---|---:|---|
| Tốc độ đặt | 100 rpm | Tương đương 10,472 rad/s |
| Mômen định mức | 12,5 N·m | Hệ số tải 0,9 tạo mômen cản 11,25 N·m |
| Hằng số mômen | 0,8325 N·m/A | Quy đổi dòng trục q thành mômen điện từ khi hai điện cảm bằng nhau |
| Giới hạn lệnh | ±21,1 A và 255 V | Giới hạn dòng đặt trục q và độ lớn vectơ điện áp |
| Chu kỳ điều khiển / bước tích phân | 50 µs / 25 µs | Hai bước tích phân mỗi chu kỳ điều khiển |
| Khoảng mô phỏng | 0–2 s | 80 001 mẫu cho mỗi phương pháp |

## 6. Thiết kế bộ điều khiển

| Vòng tốc độ | Mã trong CSV | Nguyên lý |
|---|---:|---|
| PI khử cực và zero (`PI_ZPE`) | 1 | Thành phần tỉ lệ đáp ứng sai lệch tức thời. Thành phần tích phân tích lũy sai lệch còn lại |
| Điều khiển trượt có lớp biên (`SMC_BL`) | 2 | Biến trượt kết hợp sai lệch hiện tại và tích phân sai lệch. Thành phần hiệu chỉnh có giới hạn đổi dấu khi biến trượt qua 0 |

Thời gian tích phân của PI tốc độ là `J_m / B_m` = 75,5 s. Trong một giây sau khi đóng tải, thành phần tỉ lệ cung cấp phần lớn dòng điện tăng thêm. Với hệ số tỉ lệ 113,97 A/(rad/s), để tạo dòng 13,51 A cần sai lệch khoảng 0,119 rad/s, tương đương **1,13 rpm**. Điều này giải thích vì sao mức sụt tốc tuyệt đối của PI gần bằng nhau ở ba tốc độ đặt.

Với SMC, `S = e + integral(e) / T_i_sw`. Biến `e` là sai lệch tốc độ cơ tính bằng rad/s. Khi lệnh dòng bão hòa, bộ điều khiển chỉ tích phân nếu thỏa điều kiện chống bão hòa. Thành phần chuyển mạch dùng `clip(S / phi, -1, 1)`. Khi S = 0,025 rad/s và độ rộng lớp biên `phi` = 0,05 rad/s, mức hiệu chỉnh bằng một nửa giá trị cực đại. Mở rộng lớp biên làm giảm mức hiệu chỉnh với cùng một sai lệch nhỏ.

## 7. Chi tiết triển khai

[Bộ giải](../pmsm/simulation.py) cập nhật điều khiển ở 20 kHz và giữ điện áp không đổi giữa hai lần cập nhật. Phương pháp Runge–Kutta bậc bốn tính dòng điện hai trục và tốc độ trục động cơ. Nhiễu đo tác động lên tín hiệu phản hồi. [Các chỉ tiêu](../pmsm/metrics.py) dùng tốc độ thực của mô hình.

Mô hình tính hằng số mômen từ từ thông và xác định hệ số PI theo `omega_cw × J_m / k_t`. Nếu giả định dòng định mức là giá trị hiệu dụng (RMS), công thức thay thế cho 0,5932 N·m/A. Dùng giá trị này sẽ thay đổi quan hệ giữa dòng điện và mômen. [Tài liệu thiết kế](thiet-ke.md) mô tả cách kiểm tra hệ số, chống tích lũy tích phân khi bão hòa và giới hạn điện áp.

## 8. Trình tự mô phỏng

| Thời điểm | Sự kiện | Dữ liệu cần phân tích |
|---|---|---|
| 0 s | Đặt tốc độ dương khi động cơ đứng yên | Quá trình tăng tốc, độ quá điều chỉnh và bão hòa lệnh |
| 1 s | Đóng tải tại chỉ số mẫu 40 000 | Tốc độ thấp nhất, thời gian đến điểm thấp nhất và dòng trục q cực đại |
| 1,8–2 s | Quan sát 200 ms cuối | Sai số tốc độ tuyệt đối trung bình và độ gợn dòng đỉnh–đỉnh |
| Sau mô phỏng | Tổng hợp chỉ tiêu và đối chiếu dữ liệu chuẩn | Ghép các dòng theo tốc độ, hệ số tải và phương pháp |

## 9. Cấu hình và sử dụng

Chạy tại thư mục gốc `Truyen_dong` trong PowerShell.

```powershell
.venv\Scripts\python.exe run.py case --rpm 100 --load 0.9 --output results_demo
```

Mở [báo cáo HTML](../results_demo/index.html). Khi không chỉ định `--method`, chương trình chạy cả hai phương pháp. Lệnh trên ghi lại kết quả trong `results_demo/`. Hình 1 là bản lưu của biểu đồ tại điểm làm việc này.

## 10. Kiểm tra trạng thái lần chạy

[Trạng thái](../results_demo/run_status.json) phải ghi `command = case`, `status = COMPLETED` và `exit_code = 0`. Kiểm tra [bảng chỉ tiêu](../results_demo/metrics.csv) có hai dòng cùng `rpm_ref = 100` và `load_fraction = 0.9`. Nếu lệnh bị gián đoạn, tệp HTML từ lần trước có thể vẫn còn trong thư mục.

## 11. Phân tích kết quả

### Bảng 1. So sánh tám chỉ tiêu trong báo cáo HTML

| Chỉ tiêu | PI ZPE | SMC BL | Cách đọc |
|---|---:|---:|---|
| Quá điều chỉnh khi khởi động | 0,000% | 0,599% | Phần vượt 100 rpm trước 1 s |
| Sụt tốc sau đóng tải | 1,133% | 0,401% | Mức thiếu hụt lớn nhất so với 100 rpm từ 1 s |
| Sai số tuyệt đối trung bình cuối kỳ | 1,120% | < 0,001% | Trung bình trong 200 ms cuối |
| Tích phân sai số tuyệt đối (IAE) | 3,953 rpm·s | 2,842 rpm·s | Diện tích giữa tốc độ thực và tốc độ đặt trong 2 s, lấy trị tuyệt đối |
| Dòng trục q đỉnh sau đóng tải | 13,526 A | 14,174 A | Trị tuyệt đối lớn nhất từ 1 s đến 2 s |
| Dòng trục q đỉnh–đỉnh cuối kỳ | < 0,001 A | < 0,001 A | Hiệu giữa dòng lớn nhất và nhỏ nhất trong 200 ms cuối |
| Tỉ lệ mẫu bão hòa lệnh dòng | 2,630% | 2,517% | Tỉ lệ mẫu có yêu cầu dòng vượt giới hạn |
| Tỉ lệ mẫu bão hòa điện áp | 0,020% | 0,065% | Tỉ lệ mẫu phải thu nhỏ vectơ điện áp |

HTML làm tròn đến ba chữ số thập phân. Các phép so sánh bên dưới dùng số liệu chưa làm tròn từ CSV và chuỗi mẫu NPZ. Trong CSV, mã 1 là PI ZPE và mã 2 là SMC BL.

### Hàng trên — tốc độ động cơ

**Khởi động.** Tốc độ tăng từ 0 đến gần 100 rpm. PI không vượt tốc độ đặt. SMC đạt 100,599 rpm tại 54,25 ms. Đỉnh này khó thấy trên thang 0–100 rpm của cột trái.

**Đóng tải.** Cột phải cho thấy SMC chạm đáy 99,599 rpm sau 0,525 ms rồi tăng trở lại. PI tiếp tục giảm đến 98,867 rpm sau 8,225 ms. Khi kết thúc mô phỏng, PI đạt 98,882 rpm, còn SMC đạt xấp xỉ 100 rpm.

Mức sụt tốc bằng tốc độ đặt trừ tốc độ thấp nhất sau đóng tải. Vì tốc độ đặt đúng 100 rpm, giá trị tính theo rpm và theo phần trăm có cùng trị số trong trường hợp này.

| Phép tính | Kết quả |
|---|---:|
| Mức sụt PI = 100 − 98,866821 | 1,133179 rpm |
| Mức sụt SMC = 100 − 99,598734 | 0,401266 rpm |
| Chênh lệch tuyệt đối | 0,731913 rpm |
| Mức giảm tương đối = (1,133179 − 0,401266) / 1,133179 × 100 | **64,589%** |

Con số 64,589% trên HTML là phần mức sụt được giảm so với PI. Hai tỉ lệ sụt tốc chênh nhau khoảng 0,732 điểm phần trăm.

**Phục hồi.** Nếu yêu cầu tốc độ trở lại dải 99,9–100,1 rpm và duy trì trong dải đến hết mô phỏng, SMC đạt yêu cầu sau 25,475 ms. PI vẫn ngoài dải tại 2 s. Thời gian đến đáy 0,525 ms và thời gian phục hồi 25,475 ms đo hai sự kiện khác nhau.

### Hàng giữa — dòng điện tạo mômen

Ở cột trái, dòng trục q đạt gần 20 A khi tăng tốc từ trạng thái đứng yên. Sau đó dòng giảm về khoảng 0,013 A vì động cơ chỉ cần bù ma sát. Bảng 1 đo dòng đỉnh **từ lúc đóng tải**, nên không tính đỉnh khởi động.

Ở cột phải, dòng SMC tăng lên 14,174 A sau 0,650 ms, cao hơn đỉnh của PI khoảng 0,648 A (4,79%). Sau quá độ, cả hai phương pháp duy trì khoảng 13,526 A. SMC tạo thêm mômen trong thời gian ngắn để bù phần tốc độ đã mất.

### Hàng dưới — mômen điện từ

Với điện cảm hai trục bằng nhau, mômen điện từ bằng 0,8325 nhân với dòng trục q. Vì vậy, hai hàng dưới có dạng đường cong tương tự nhưng khác đơn vị và thang đo.

- **SMC BL** đạt mômen đỉnh sau đóng tải khoảng 11,800 N·m. Phần vượt mômen tải và ma sát giúp động cơ tăng tốc trở lại.
- **PI ZPE** tiến đến khoảng 11,260 N·m, gần mức cân bằng tải và ma sát. Gia tốc lúc này gần 0 dù tốc độ vẫn thấp hơn giá trị đặt.

Tại 100 rpm, mômen ma sát xấp xỉ 0,001 × 10,472 = 0,01047 N·m. Dòng cần để giữ tốc độ là (11,25 + 0,01047) / 0,8325 ≈ **13,526 A**, phù hợp với hàng giữa.

### Sai số tích lũy và giới hạn điều khiển

IAE toàn kỳ giảm **28,11%** khi chuyển từ PI sang SMC. Nếu chỉ tính từ lúc đóng tải, IAE giảm từ 1,12503 xuống 0,00718 rpm·s, tương ứng **99,36%**. Hai bộ điều khiển có sai số lớn tương tự nhau khi tăng tốc từ 0 rpm, nên mức cải thiện tính trên toàn kỳ thấp hơn.

SMC có tỉ lệ bão hòa lệnh dòng thấp hơn nhưng tỉ lệ bão hòa điện áp cao hơn. Hai tỉ lệ này tính trên toàn bộ số mẫu. Chúng không biểu thị phần trăm dòng điện hoặc điện áp vượt định mức.

### Kiểm tra các chỉ tiêu bổ sung từ dữ liệu gốc

Đoạn mã sau tính tốc độ thấp nhất, thời gian đến đáy, thời gian phục hồi và IAE sau đóng tải. CSV chuỗi thời gian cách nhau 0,5 ms nên có thể bỏ qua điểm đáy tại 0,525 ms. NPZ giữ toàn bộ mẫu cách nhau 0,025 ms.

```python
import json
from pathlib import Path

import numpy as np

for method in ("PI_ZPE", "SMC_BL"):
    path = Path("results_demo/traces") / f"{method}_100rpm_load0p9.npz"
    with np.load(path, allow_pickle=False) as trace:
        event = json.loads(trace["parameters_json"].item())["load_time"]
        rpm_ref = trace["rpm_ref"].item()
        t, speed = trace["data"][:, [0, 3]].T
    post = t >= event
    elapsed = t[post] - event
    speed = speed[post]
    error = np.abs(speed - rpm_ref)
    minimum = np.argmin(speed)
    outside = np.flatnonzero(error > 0.1)
    k = outside[-1] + 1 if outside.size else 0
    recovery = f"{elapsed[k] * 1000:.3f} ms" if k < len(elapsed) else "chưa phục hồi"
    print(method, f"{speed[minimum]:.6f} rpm", f"{elapsed[minimum] * 1000:.3f} ms",
          recovery, f"{np.trapezoid(error, elapsed):.5f} rpm·s")
```

## 12. Chẩn đoán sai khác

| Hiện tượng | Cách kiểm tra |
|---|---|
| Hai đường tốc độ gần như trùng nhau | Xem cột phải và đọc trục thời gian theo ms |
| Tỉ lệ sụt tốc của PI là 11,321% | Đây là trường hợp 10 rpm. Kiểm tra tốc độ đặt trong CSV |
| Thiếu hình hoặc số liệu không khớp | Kiểm tra thư mục đầu ra, bỏ `--no-plots` và chạy lại lệnh ở mục 9 |

## 13. Kết luận và giới hạn

Ở 100 rpm và tải 90%, **SMC BL phù hợp hơn khi ưu tiên giảm sụt tốc và phục hồi sau đóng tải**. PI ZPE có ưu điểm không quá điều chỉnh khi khởi động và yêu cầu dòng đỉnh sau đóng tải thấp hơn. Kết quả giới hạn trong mô hình d–q trung bình, thời gian quan sát 2 s và bộ tham số đã chọn. Chưa có dữ liệu thực nghiệm trên động cơ.

## 14. Tài liệu tham khảo

- [Thông số lần chạy](../results_demo/run_metadata.json) và [biểu đồ do lệnh case tạo](../results_demo/figures/single_case.png).
- [Mô hình và bộ điều khiển](../pmsm/simulation.py), [công thức tính chỉ tiêu](../pmsm/metrics.py) và [mã vẽ biểu đồ](../pmsm/plotting.py).
- [Phụ lục phân tích lưới tốc độ, mức tải, nhiễu và lớp biên](phan-tich-luoi.md).
- [Báo cáo rà soát dự án](review.md) và [tài liệu vận hành](van-hanh.md).
