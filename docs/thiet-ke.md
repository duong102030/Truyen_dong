# Mô hình PMSM và thiết kế bộ điều khiển

## Tổng quan

[Phân tích dự án](Huong_dan_thuyet_trinh_PMSM.md) so sánh hai bộ điều khiển tốc độ. Tài liệu này mô tả phương trình, cấu trúc dữ liệu và thứ tự cập nhật để tái lập từng đáp ứng. [Tài liệu vận hành](van-hanh.md) trình bày tham số đầu vào, câu lệnh và tiêu chí kiểm chứng.

## Kiến trúc hệ thống

Giao diện dòng lệnh (CLI) điều phối một tiến trình chạy cục bộ. Bộ giải trả về các mảng trong bộ nhớ. Các hàm thí nghiệm tính chỉ tiêu và lưu chuỗi mẫu. Mô-đun báo cáo nhận các dòng kết quả và đường dẫn hình.

```mermaid
flowchart LR
    User["Đối số dòng lệnh"] --> Main["run.py"]
    Config["Tham số JSON tùy chọn"] --> Params["parameters.py"]
    Main --> Params
    Params -->|Tham số hợp lệ| Main
    Main -->|Lưới thí nghiệm, kiểm chứng, khảo sát| Exp["experiments.py"]
    Main -->|Một điểm làm việc| Sim["simulation.py"]
    Exp --> Sim
    Sim -->|Trace| Metrics["metrics.py"]
    Sim -->|Trace| Save["Xuất chuỗi mẫu"]
    Ref["CSV chuẩn Python"] --> Compare["Đối chiếu dữ liệu chuẩn"]
    Metrics -->|Kết quả danh định| Compare
    Metrics -->|Các dòng chỉ tiêu| Files["Thư mục kết quả"]
    Compare --> Files
    Save --> Files
    Sim -->|Vẽ hình nếu bật| Plot["plotting.py"]
    Plot -->|PNG và SVG| Files
    Plot -->|Đường dẫn PNG| Report["html_report.py"]
    Metrics -->|Các dòng kết quả| Report
    Report -->|index.html| Files
    Main -->|Kiểm tra công thức, thông tin lần chạy và trạng thái| Files
```

Mũi tên chỉ hướng truyền dữ liệu. Bộ giải chỉ tính toán trong bộ nhớ. Lệnh `audit` bỏ qua mô phỏng, vẽ biểu đồ và tạo HTML.

## Thông số kỹ thuật

### Ràng buộc thời gian

Chu kỳ điều khiển `Ts = 1 / f_s` mặc định là 50 µs. Bộ giải yêu cầu `dt <= Ts`. Mỗi tỉ số `Ts / dt`, `stop / dt` và `load_time / Ts` phải cách số nguyên gần nhất không quá `1e-7`. Nhờ đó thời điểm đóng tải trùng một lần cập nhật điều khiển. Thời điểm kết thúc chỉ cần trùng với bước tích phân.

| Đại lượng | Công thức | Mặc định |
|---|---|---:|
| Số bước tích phân mỗi chu kỳ điều khiển | `round(Ts / dt)` | 2 |
| Chỉ số đóng tải, đếm từ 0 | `round(load_time / dt)` | 40 000 |
| Số mẫu kể cả hai đầu mút | `round(stop / dt) + 1` | 80 001 |
| Băng thông thiết kế vòng dòng điện | `f_s / 10` | 2 000 Hz |
| Băng thông thiết kế vòng tốc độ | `f_s / 100` | 200 Hz |

Thay đổi `f_s` làm thay đổi cả hệ số điều khiển và lịch cập nhật. Chỉ giảm một nửa `dt` sẽ giữ nguyên chu kỳ điều khiển.

## Thiết kế thành phần

| Mã nguồn | Giao diện | Chức năng |
|---|---|---|
| [run.py](../run.py) | `main() -> int` | Phân tích đối số, chọn lệnh, ghi trạng thái và thông tin lần chạy |
| [parameters.py](../pmsm/parameters.py) | `load_parameters(path=None)` | Đọc JSON UTF-8 có thể kèm BOM, ghép giá trị mặc định và kiểm tra |
| [simulation.py](../pmsm/simulation.py) | `simulate(p, method, rpm, load_fraction, plant=None) -> Trace` | Mô phỏng một lần đáp ứng vòng kín xác định |
| [metrics.py](../pmsm/metrics.py) | `calculate_metrics(o)`, `metric_row(o)` | Tính tám chỉ tiêu và bổ sung thông tin nhận dạng khi cần |
| [experiments.py](../pmsm/experiments.py) | `run_grid`, `compare_reference`, `audit`, `validate`, `sensitivity`, `save_trace` | Chạy thí nghiệm, đối chiếu từng dòng và lưu dữ liệu |
| [plotting.py](../pmsm/plotting.py) | `plot_grid`, `plot_validation`, `plot_sensitivity`, `plot_case` | Lưu PNG 180 dpi và SVG dạng vectơ, trả về đường dẫn tương đối đến PNG |
| [html_report.py](../pmsm/html_report.py) | `write_case_html(output, rows, figures, parameters)` cho `case`, `write_html(output, rows, figures, status, sensitivity_rows=None)` cho các báo cáo khác | Mã hóa ký tự đặc biệt và tạo báo cáo tiếng Việt với liên kết tương đối |

### Giao diện lập trình Python

[Tệp khởi tạo gói](../pmsm/__init__.py) cung cấp `Parameters`, `simulate`, `Trace` và `calculate_metrics`. Chạy ví dụ tại thư mục gốc dự án.

```python
from dataclasses import replace
from pmsm import Parameters, calculate_metrics, simulate

p = Parameters().validate()
nominal = simulate(p, "SMC_BL", 10, 0.9)
print(round(calculate_metrics(nominal)["undershoot_pct"], 3))  # 3.953

plant = replace(p, J_m=1.5 * p.J_m)
stressed = simulate(p, "SMC_BL", 10, 0.9, plant=plant)
print(stressed.data.shape)  # (80001, 11)
```

Cả hai bộ tham số đều được kiểm tra. Đối tượng `plant` cung cấp hệ số vật lý cho hệ phương trình vi phân. Đối tượng `p` quyết định lịch cập nhật, hệ số điều khiển, nhiễu đo, giới hạn và độ lớn tải thông qua `p.T_N`. Ví dụ chỉ thay đổi mômen quán tính. Thí nghiệm sai lệch tham số tích hợp sẵn thay đổi đồng thời ba đại lượng.

### Cấu trúc chuỗi mẫu

`Trace` lưu `data`, `method`, `rpm_ref`, `load_fraction`, `controller` và `plant`. Các thuộc tính `t`, `Id`, `Iq`, `rpm` truy cập trực tiếp các cột. `omega_m` đổi rpm sang rad/s. `torque` tính mômen điện từ từ dòng điện và tham số động cơ.

| Chỉ số | Cột | Đơn vị | Ý nghĩa |
|---:|---|---|---|
| 0 | `t_s` | s | Thời điểm lấy mẫu của mô hình |
| 1 | `Id_A` | A | Dòng điện trục d |
| 2 | `Iq_A` | A | Dòng điện trục q |
| 3 | `n_rpm` | rpm | Tốc độ cơ thực |
| 4 | `Iq_ref_A` | A | Dòng đặt trục q sau giới hạn |
| 5 | `usd_V` | V | Điện áp đặt lên trục d |
| 6 | `usq_V` | V | Điện áp đặt lên trục q |
| 7 | `Iq_raw_A` | A | Dòng yêu cầu trước giới hạn |
| 8 | `S_rad_s` | rad/s | Biến trượt, bằng 0 với PI |
| 9 | `current_command_saturated` | 0 hoặc 1 | Trị tuyệt đối của dòng yêu cầu vượt `I_max` |
| 10 | `voltage_saturated` | 0 hoặc 1 | Hệ số thu nhỏ vectơ điện áp nhỏ hơn 1 |

Mỗi dòng ghi trạng thái và lệnh đang áp dụng trước bước tích phân tiếp theo. Sau dòng cuối, bộ giải dừng. Cờ trạng thái lưu dưới dạng số thực 0 hoặc 1. Mảng không có cột riêng cho mômen, tốc độ đo hoặc mômen tải.

## Chi tiết triển khai

### Phương trình động cơ và quy ước

Phép biến đổi Park bảo toàn biên độ dùng dòng đỉnh trong hệ d–q. Trạng thái ban đầu là `(Id, Iq, w) = (0, 0, 0)`. Trong các phương trình dưới đây, `w` là tốc độ góc cơ thực (rad/s), `we` là tốc độ góc điện, `Te` là mômen điện từ và `TL` là mômen tải cản. Các hệ số lấy từ mô hình động cơ.

```text
we      = n_p * w
Te      = 1.5 * n_p * (Phi_M * Iq + (L_d - L_q) * Id * Iq)
dId/dt  = (usd - R_s * Id + we * L_q * Iq) / L_d
dIq/dt  = (usq - R_s * Iq - we * (L_d * Id + Phi_M)) / L_q
dw/dt   = (Te - TL - B_m * w) / J_m
```

Trước khi đóng tải, `TL = 0`. Từ khi đóng tải, `TL = load_fraction * p.T_N`. Hai điện cảm mặc định bằng nhau nên thành phần mômen từ trở bằng 0. Hằng số mômen `k_t = 1.5 * n_p * Phi_M` bằng 0,8325 N·m/A. Riêng tải 90% tương ứng 11,25 N·m và cần khoảng 13,51 A để cân bằng.

### Điều khiển theo chu kỳ lấy mẫu

Mỗi lần cập nhật, bộ giải cộng nhiễu `noise_rpm * sin(2π * noise_hz * t)` tính theo rpm vào phản hồi sau khi quy đổi đơn vị sang rad/s. Tốc độ đo `wm` dùng để tính sai lệch và bù trong vòng dòng điện. Cả tốc độ đặt lẫn phản hồi đều là tốc độ cơ. Đặt `e = rpm * π / 30 - wm`. Hàm `clip(x, b)` giới hạn x từ `-b` đến `+b`. Các bộ tích phân khởi tạo bằng 0.

| Đại lượng | Biểu thức | Giá trị mặc định |
|---|---|---:|
| `omega_ci` | `2π * f_s / 10` | 12566,37 rad/s |
| `omega_cw` | `2π * f_s / 100` | 1256,64 rad/s |
| `K_p_d`, `K_p_q` | `omega_ci` nhân với điện cảm từng trục | 106,8142 V/A |
| `K_i_current` | `omega_ci * R_s` | 3769,9112 V/(A·s) |
| `K_p_w` | `omega_cw * J_m / k_t` | 113,9653 A/(rad/s) |
| `K_i_w` | `omega_cw * B_m / k_t` | 1,5095 A/rad |
| `k_s` | `load_bound / J_m + eta` | 199,0066 rad/s² |

**Vòng tốc độ PI.** Dòng yêu cầu trục q là `K_p_w * e + zw`. Khi cho phép tích phân, bộ điều khiển cộng `Ts * K_i_w * e` vào `zw` cho lần cập nhật tiếp theo. Hệ số tỉ lệ được tính bằng cách chia cho `k_t` để thỏa `K_p_w * k_t / J_m = omega_cw`. Lệnh `audit` còn ghi kết quả phép nhân theo công thức (27) trong bài báo với hằng số mômen từ công thức (25).

**Vòng tốc độ SMC.** Biến `zs` là tích phân sai lệch tốc độ, đơn vị radian. Hàm chuyển mạch tuyến tính trong lớp biên và giữ giá trị cố định khi vượt mỗi ngưỡng.

```text
S      = e + zs / T_i_sw
u      = clip(S / phi, 1)
Iq_raw = (B_m * wm + J_m * (e / T_i_sw + k_s * u)) / k_t
```

Khi S = 0,025 rad/s và `phi` = 0,05 rad/s, thành phần chuyển mạch chuẩn hóa bằng 0,5. Dòng yêu cầu còn gồm thành phần bù ma sát và thành phần sai lệch. Khi được phép, bộ tích phân cộng `Ts * e` vào `zs`.

**Tích phân có điều kiện.** Hai phương pháp đều tính `Iq_ref = clip(Iq_raw, I_max)`. Bộ tích phân tốc độ chỉ cập nhật khi dòng yêu cầu nằm trong giới hạn hoặc `e * (Iq_raw - Iq_ref) < 0`. Điều kiện thứ hai cho phép giảm mức bão hòa.

**Điều khiển dòng điện.** Dòng đặt trục d bằng 0. Đặt `wr = p.n_p * wm`. Bộ điều khiển tính điện áp yêu cầu sau bù, thu nhỏ cả hai thành phần theo cùng hệ số rồi cập nhật các bộ tích phân dòng bằng phương pháp tính ngược.

```text
ed = -Id
eq = Iq_ref - Iq
vd = K_p_d * ed + zd - wr * L_q * Iq
vq = K_p_q * eq + zq + wr * (L_d * Id + Phi_M)
scale = min(1, U_max / max(hypot(vd, vq), 1e-15))
usd = scale * vd
usq = scale * vq
zd = zd + Ts * (K_i_current * ed + antiwindup * (usd - vd))
zq = zq + Ts * (K_i_current * eq + antiwindup * (usq - vq))
```

### Chỉ tiêu đánh giá

Các chỉ tiêu tốc độ dùng toàn bộ mẫu tốc độ cơ thực. Mẫu tại `load_time` thuộc khoảng sau đóng tải. Khoảng cuối kỳ bắt đầu từ `stop - 0.2`. Sai số tốc độ tính theo phần trăm lấy tốc độ đặt dương làm mẫu số.

| Chỉ tiêu | Khoảng đo | Định nghĩa |
|---|---|---|
| `overshoot_pct` | Trước đóng tải | Phần dương của tốc độ đỉnh trừ tốc độ đặt, tính theo phần trăm |
| `undershoot_pct` | Sau đóng tải | Phần dương của tốc độ đặt trừ tốc độ thấp nhất, tính theo phần trăm |
| `tail_mae_pct` | Cuối kỳ | Trung bình trị tuyệt đối sai lệch tốc độ theo phần trăm |
| `IAE_rpm_s` | Toàn kỳ | Tích phân trị tuyệt đối sai lệch tốc độ theo quy tắc hình thang (rpm·s) |
| `iq_peak_A` | Sau đóng tải | Trị tuyệt đối lớn nhất của dòng thực trục q (A) |
| `iq_tail_pp_A` | Cuối kỳ | Dòng trục q lớn nhất trừ nhỏ nhất (A) |
| `current_command_sat_pct` | Toàn kỳ | 100 lần giá trị trung bình cột 9 |
| `voltage_sat_pct` | Toàn kỳ | 100 lần giá trị trung bình cột 10 |

Tỉ lệ bão hòa tính trên tất cả mẫu, kể cả mẫu giữ nguyên lệnh và mẫu cuối. Thời gian phục hồi và IAE riêng cho từng giai đoạn cần tính thêm từ chuỗi mẫu đầy đủ.

## Trình tự xử lý

### Một lần mô phỏng

Bộ giải chọn tải cho khoảng hiện tại, cập nhật điều khiển đúng lịch và ghi mẫu trước khi tính trạng thái tiếp theo. Bốn lần đánh giá đạo hàm của RK4 trong cùng một bước dùng chung điện áp và mômen tải.

```mermaid
flowchart TD
    Start["Kiểm tra tham số điều khiển và động cơ"] --> Valid{"Phương pháp, tốc độ và tải hợp lệ?"}
    Valid -->|Không| Error["Báo lỗi ValueError"]
    Valid -->|Có| Init["Cấp phát bộ nhớ và đặt trạng thái ban đầu bằng 0"]
    Init --> Load["Chọn tải tại mẫu k"]
    Load --> Tick{"Đến kỳ điều khiển?"}
    Tick -->|Không| Hold["Giữ lệnh và cờ trạng thái"]
    Tick -->|Có| Speed["Tính tốc độ đo và sai lệch"]
    Speed --> Choice{"Phương pháp điều khiển tốc độ?"}
    Choice -->|PI_ZPE| PI["Tính dòng yêu cầu theo PI"]
    Choice -->|SMC_BL| SMC["Tính biến trượt và dòng yêu cầu"]
    PI --> Bound["Giới hạn dòng và tích phân có điều kiện"]
    SMC --> Bound
    Bound --> Inner["Điều khiển PI dòng điện và giới hạn điện áp"]
    Inner --> Record["Lưu trạng thái, lệnh và cờ"]
    Hold --> Record
    Record --> Last{"Mẫu cuối?"}
    Last -->|Không| Step["Tích phân RK4 và tăng k"]
    Step --> Load
    Last -->|Có| Finite{"Mọi mẫu đều hữu hạn?"}
    Finite -->|Có| Return["Trả về Trace"]
    Finite -->|Không| Fail["Báo lỗi FloatingPointError"]
```

### Toàn bộ thí nghiệm

Lệnh `all` chạy theo thứ tự dưới đây. Sơ đồ lược bỏ phần vẽ hình tùy chọn. Nếu kết quả khác bộ chuẩn, chương trình ghi nhận sai khác và tiếp tục. Nếu kiểm chứng phát sinh ngoại lệ, các bước còn lại dừng.

```mermaid
sequenceDiagram
    participant CLI as run.py
    participant Exp as experiments.py
    participant Kernel as simulation.py
    participant Disk as Thư mục kết quả
    participant HTML as html_report.py
    CLI->>Disk: Ghi RUNNING và kết quả kiểm tra công thức
    CLI->>Exp: run_grid
    loop Lần lượt 18 trường hợp
        Exp->>Kernel: simulate
        Kernel-->>Exp: Trace
        Exp->>Disk: Lưu NPZ và CSV lấy mẫu thưa
    end
    Exp->>Disk: Ghi chỉ tiêu danh định
    Exp-->>CLI: Các trường hợp và dòng kết quả
    CLI->>Exp: compare_reference
    Exp-->>CLI: PASS, FAIL hoặc SKIP
    CLI->>Disk: Ghi chi tiết đối chiếu
    CLI->>Exp: validate với dữ liệu danh định đã lưu trong bộ nhớ
    Exp->>Kernel: Giảm bước tích phân, thay đổi tham số và thêm nhiễu
    Exp->>Disk: Ghi kết quả kiểm chứng
    Exp-->>CLI: Tổng hợp kiểm chứng và chuỗi mẫu bổ sung
    CLI->>Exp: sensitivity
    Exp->>Kernel: Ba độ rộng lớp biên
    Exp->>Disk: Ghi kết quả khảo sát
    Exp-->>CLI: Các dòng chỉ tiêu và chuỗi mẫu
    CLI->>Disk: Ghi thông tin lần chạy
    CLI->>HTML: Truyền dữ liệu danh định, trạng thái và kết quả khảo sát
    HTML->>Disk: Ghi index.html
    CLI->>Disk: Ghi trạng thái cuối cùng
```
