# Phân tích mở rộng trên lưới tốc độ và tải PMSM

[Trở về báo cáo 100 rpm, tải 90%](Huong_dan_thuyet_trinh_PMSM.md)

Phụ lục này sử dụng [bộ kết quả của lệnh `all`](../results/index.html). Lưới gồm ba tốc độ, ba mức tải và hai phương pháp. Các thí nghiệm sai lệch tham số, nhiễu đo và độ rộng lớp biên dùng cấu hình riêng.

## Đáp ứng khi đóng tải ở 10 rpm

![Tốc độ ở 10 rpm khi tải tăng từ 10% lên 50% và 90%](../results/figures/speed_10rpm.png)

Trục ngang biểu diễn thời gian từ 0,99 đến 1,08 s. Đường chấm biểu diễn tốc độ đặt, đường xanh là PI và đường đỏ là SMC. Ba đồ thị từ trên xuống lần lượt ứng với 10%, 50% và 90% mômen định mức. Mỗi đồ thị dùng thang tốc độ riêng.

| Mômen tải | Sụt tốc PI | Sụt tốc SMC | Tốc độ thấp nhất PI | Tốc độ thấp nhất SMC |
|---:|---:|---:|---:|---:|
| 1,25 N·m | 1,257% | 0,385% | 9,874 rpm | 9,961 rpm |
| 6,25 N·m | 6,289% | 1,927% | 9,371 rpm | 9,807 rpm |
| 11,25 N·m | 11,321% | 3,953% | 8,868 rpm | 9,605 rpm |

Ở đồ thị dưới cùng, mức sụt tốc của PI là 10 − 8,867906 = 1,132094 rpm. Với SMC, mức sụt là 0,395251 rpm. Hai tỉ lệ sụt tốc chênh nhau **7,368 điểm phần trăm**. Chia phần cải thiện cho mức sụt của PI thu được **mức giảm tương đối 65,1%**.

Theo chuỗi mẫu đầy đủ, PI chạm tốc độ thấp nhất sau 8,225 ms kể từ khi đóng tải, còn SMC sau 0,525 ms. Muốn xác định thời gian phục hồi cần quy định thêm dải sai số cho phép.

## Ảnh hưởng của tốc độ đặt và trường hợp 100 rpm

| Biểu đồ | Mức sụt PI (rpm) | Mức sụt SMC (rpm) | Sụt tốc PI | Sụt tốc SMC | Sai số cuối kỳ PI / SMC (%) |
|---|---:|---:|---:|---:|---:|
| [10 rpm](../results/figures/speed_10rpm.svg) | 1,1321 | 0,3953 | 11,321% | 3,953% | 11,188 / <0,001 |
| [100 rpm](../results/figures/speed_100rpm.png) | 1,1332 | 0,4013 | 1,133% | 0,401% | 1,120 / <0,001 |
| [1000 rpm](../results/figures/speed_1000rpm.png) | 1,1426 | 0,4901 | 0,114% | 0,049% | 0,113 / <0,001 |

Cả ba dòng đều ứng với tải 90%. Ở 100 rpm, tốc độ thấp nhất lần lượt là 98,867 và 99,599 rpm. Với cùng mức sụt tuyệt đối, tỉ lệ phần trăm sẽ nhỏ hơn khi tốc độ đặt tăng. Vì vậy, cần so sánh cả giá trị theo rpm và tỉ lệ phần trăm.

## Khởi động và nhu cầu dòng điện

![Hàng trên là tốc độ khởi động, hàng dưới là dòng trục q khi đóng tải ở ba tốc độ](../results/figures/startup_current.png)

Ba cột lần lượt ứng với 10, 100 và 1000 rpm. Hàng trên thể hiện tốc độ trong 0,65 s đầu. Hàng dưới thể hiện dòng điện thực trục q tính bằng ampe từ 0,99 đến 1,04 s với tải 90%.

| Tốc độ đặt | Quá điều chỉnh PI / SMC | Dòng đỉnh sau đóng tải PI / SMC | Tích phân sai số tuyệt đối toàn kỳ PI / SMC |
|---:|---:|---:|---:|
| 10 rpm | 0,001% / 5,629% | 13,515 / 14,081 A | 1,17354 / 0,05741 rpm·s |
| 100 rpm | 0,000% / 0,599% | 13,526 / 14,174 A | 3,95290 / 2,84186 rpm·s |
| 1000 rpm | 0,000% / 0,051% | 13,639 / 14,880 A | 235,98314 / 234,85924 rpm·s |

Ở 10 rpm, tốc độ đỉnh khi khởi động với SMC khoảng 10,563 rpm. Sau đóng tải, dòng đỉnh cao hơn PI 0,566 A, tương đương mômen đỉnh tăng khoảng 0,47 N·m. Ở 1000 rpm, lệnh dòng của cả hai phương pháp bão hòa trong khoảng 23% tổng số mẫu. Giai đoạn tăng tốc chiếm phần lớn tích phân sai số tuyệt đối (IAE).

## Tách giai đoạn khởi động và phục hồi

Ở 1000 rpm và tải 90%, SMC giảm IAE toàn kỳ khoảng **0,48%**. Nếu chỉ tích phân từ lúc đóng tải, IAE của PI là **1,13443 rpm·s**, còn SMC là **0,00743 rpm·s**, tương ứng mức giảm **99,34%**. Phép đo thứ nhất đánh giá toàn bộ quá trình. Phép đo thứ hai tập trung vào khả năng khắc phục nhiễu tải.

Đoạn mã dưới đây sử dụng chuỗi mẫu đầy đủ đã lưu. Thời điểm phục hồi là mẫu đầu tiên sau lần cuối tốc độ vượt ra ngoài dải ±0,1 rpm quanh giá trị đặt và duy trì trong dải đến hết mô phỏng. Nếu mẫu cuối vẫn ngoài dải, chương trình in `outside at end`. Thời gian phục hồi theo tiêu chí này và IAE sau đóng tải là hai chỉ tiêu tính bổ sung từ dữ liệu gốc.

```python
from pathlib import Path
import json
import numpy as np

for rpm in (10, 100, 1000):
    for method in ("PI_ZPE", "SMC_BL"):
        path = Path("results/traces") / f"{method}_{rpm}rpm_load0p9.npz"
        with np.load(path, allow_pickle=False) as trace:
            event = json.loads(trace["parameters_json"].item())["load_time"]
            t, speed = trace["data"][:, [0, 3]].T
        mask = t >= event
        elapsed = t[mask] - event
        error = np.abs(speed[mask] - rpm)
        outside = np.flatnonzero(error > 0.1)
        k = outside[-1] + 1 if outside.size else 0
        recovery = f"{elapsed[k] * 1000:.3f} ms" if k < len(elapsed) else "outside at end"
        print(rpm, method, round(np.trapezoid(error, elapsed), 5), recovery)
```

SMC trở lại và duy trì trong dải sau 25,475 ms ở 10 và 100 rpm, sau 25,225 ms ở 1000 rpm. Với PI, ở cả ba tốc độ, mẫu cuối tại 2 s vẫn nằm ngoài dải.

## Sai lệch tham số động cơ và nhiễu đo

![Đáp ứng tốc độ và dòng điện khi sai lệch tham số bên trái và khi có nhiễu đo bên phải](../results/figures/validation_stress_noise.png)

Cột trái thể hiện quá trình đóng tải ở 100 rpm khi mômen quán tính tăng 50%, điện trở tăng 20% và từ thông nam châm giảm 10%. Bộ điều khiển giữ nguyên hệ số danh định. Cột phải thể hiện 100 ms cuối ở 10 rpm với nhiễu đo hình sin 500 Hz, biên độ đỉnh 0,02 rpm. Hàng trên là tốc độ thực, hàng dưới là dòng điện thực.

| Thí nghiệm | PI | SMC | Nhận xét |
|---|---:|---:|---|
| Sai lệch tham số, độ sụt tốc lớn nhất | 1,260% | 0,376% | SMC duy trì mức sụt tốc thấp hơn khi ba tham số cùng thay đổi |
| Sai lệch tham số, dòng đỉnh sau đóng tải | 15,029 A | 15,310 A | Khi từ thông giảm, động cơ cần dòng lớn hơn để tạo cùng mômen |
| Nhiễu đo, sai số tốc độ tuyệt đối trung bình cuối kỳ | 11,188% | 0,116% | SMC bám tốc độ đặt sát hơn trong khoảng quan sát |
| Nhiễu đo, dòng đỉnh–đỉnh cuối kỳ | 0,481 A | 1,086 A | Sai số tốc độ giảm đi kèm độ gợn dòng lớn hơn |

[Bảng kiểm chứng](../results/validation.csv) dùng 200 ms cuối để tính chỉ tiêu. Đồ thị nhiễu chỉ phóng to nửa sau khoảng này. Hai cột có tốc độ đặt và khoảng thời gian khác nhau.

## Độ nhạy theo độ rộng lớp biên

![Tốc độ và dòng điện trục q thực ứng với ba độ rộng lớp biên SMC](../results/figures/boundary_sensitivity.png)

Cả hai đồ thị thể hiện khoảng 1,9–2,0 s ở 10 rpm, tải 90% và cùng nhiễu hình sin. Mỗi màu ứng với một độ rộng lớp biên. [Bảng khảo sát](../results/boundary_sensitivity.csv) còn bao gồm các chỉ tiêu khi khởi động và đóng tải nằm ngoài khoảng thời gian hiển thị.

| Độ rộng (rad/s) | Quá điều chỉnh | Sụt tốc | Sai số cuối kỳ | Dòng đỉnh–đỉnh cuối kỳ |
|---:|---:|---:|---:|---:|
| 0,01 | 9,253% | 6,007% | 0,131% | 1,232 A |
| 0,05 | 5,794% | 4,076% | 0,116% | 1,086 A |
| 0,20 | 2,375% | 12,411% | 0,043% | 0,404 A |

Trong ba giá trị đã thử, **0,05 rad/s** cho độ sụt tốc nhỏ nhất. **0,20 rad/s** cho độ gợn dòng cuối kỳ và độ quá điều chỉnh nhỏ nhất. Nếu chỉ nhìn đường cong ít dao động nhất trong 100 ms cuối, có thể bỏ qua mức sụt tốc lớn nhất khi đóng tải.

## Kiểm chứng số và đối chiếu với bài báo

[Kiểm thử hồi quy](../results/reference_comparison.json) đối chiếu 18 dòng với phiên bản Python dùng làm chuẩn. [Kiểm tra hội tụ](../results/validation.json) giảm một nửa bước tích phân và giữ nguyên chu kỳ điều khiển. Ở 10 rpm và tải 90%, chênh lệch lớn nhất của hai phương pháp vào khoảng 4,09 × 10⁻¹⁴ rpm và 7,90 × 10⁻¹³ A, thấp hơn các ngưỡng tương ứng 0,01 rpm và 0,05 A.

| Đại lượng | Bài báo PI / SMC | Python PI / SMC |
|---|---:|---:|
| Quá điều chỉnh khi khởi động ở 10 rpm | 5,88% / 0% | 0,001% / 5,629% |
| Sụt tốc ở 10 rpm và tải 90% | 4,66% / 4,66% | 11,321% / 3,953% |

[Bảng khởi động của bài báo](../paper_data/tables_2_5.csv) và mô phỏng cho thứ tự độ quá điều chỉnh của hai phương pháp ngược nhau. [Bảng đóng tải của bài báo](../paper_data/tables_3_4.csv) ghi nhận hai phương pháp có cùng độ sụt tốc tại điểm này. Mô hình trung bình, cách xác định hệ số và cách triển khai lớp biên hạn chế khả năng đối chiếu trực tiếp. Để xác định nguyên nhân cần có mô hình gốc, tham số điều khiển và cửa sổ đo của bài báo.
