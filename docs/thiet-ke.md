# Thiết kế mô hình PMSM

## Mục tiêu và phạm vi

Hai bộ điều khiển tốc độ dùng chung vòng dòng PI và cùng mô hình máy.
Lưới gồm các tốc độ 10, 100 và 1 000 rpm, mỗi tốc độ có ba mức tải
0,1, 0,5 và 0,9 lần mômen định mức. Máy khởi động từ trạng thái nghỉ.

## Kiến trúc hệ thống

```mermaid
flowchart LR
    CLI["run.py"] --> P["Cấu hình JSON và Parameters"]
    P --> E["Điều phối thí nghiệm"]
    E --> S["Bộ điều khiển và máy dq"]
    S --> T["Trace gồm 11 cột"]
    T --> M["Tính chỉ tiêu"]
    T --> A["Lưu NPZ và CSV"]
    T --> G["Vẽ PNG và SVG"]
    M --> R["Đối chiếu chuẩn"]
    M --> H["Báo cáo HTML"]
    G --> H
    R --> J["Trạng thái JSON"]
```

| Thành phần | Giao diện | Trách nhiệm |
| --- | --- | --- |
| [Tham số](../pmsm/parameters.py) | `load_parameters(path)` | Đọc JSON, kiểm tra và trả về `Parameters` bất biến |
| [Mô phỏng](../pmsm/simulation.py) | `simulate(p, method, rpm, load_fraction, plant=None)` | Tích phân RK4 và trả về `Trace` |
| [Chỉ tiêu](../pmsm/metrics.py) | `calculate_metrics(o)` | Tính tám chỉ tiêu từ toàn bộ mẫu |
| [Thí nghiệm](../pmsm/experiments.py) | `run_grid`, `validate`, `sensitivity`, `audit` | Tổ chức ca, đối chiếu và lưu dữ liệu |
| [Đồ thị](../pmsm/plotting.py) | `plot_grid`, `plot_validation`, `plot_sensitivity`, `plot_case` | Ghi PNG 180 dpi và SVG bằng Matplotlib Agg |
| [Báo cáo](../pmsm/html_report.py) | `write_html` | Ghi bảng và liên kết hình vào `index.html` |

## Mô hình và hệ số điều khiển

Các số phương trình dưới đây theo cách đối chiếu của dự án với bài báo
ở phần tài liệu tham khảo. Các tham số máy lấy từ Bảng 1, trang in 168.
Kịch bản và tần số lấy mẫu dựa trên mục 3.

### Máy điện và cơ học

Dòng `Id` và `Iq` là giá trị đỉnh theo phép Park bảo toàn biên độ.
Tốc độ góc cơ bằng `rpm × π / 30`. Tốc độ góc điện `ωr = n_p × ωm`.
Mô hình tích phân trực tiếp trong hệ dq theo (1)–(6), (9)–(10) và (45).

```text
dId/dt = (usd − R_s Id + ωr L_q Iq) / L_d
dIq/dt = (usq − R_s Iq − ωr (L_d Id + Phi_M)) / L_q
T_e    = 1,5 n_p (Phi_M Iq + (L_d − L_q) Id Iq)
dωm/dt = (T_e − T_L − B_m ωm) / J_m
```

Khi `L_d = L_q`, hệ số mômen bằng `1,5 × n_p × Phi_M`, mặc định
0,8325 N·m/A. Lệnh `audit` cũng tính `T_N / (√2 × I_N)` theo giả thiết
dòng hiệu dụng ở (25). Quy ước dòng đỉnh hay hiệu dụng và điện áp dây
hay pha của nguồn vẫn cần xác nhận.

### Vòng tốc độ

- **PI ZPE** dùng `ωcw = 2π f_s / 100`, `K_p_w = ωcw J_m / k_t` và
  `K_i_w = ωcw B_m / k_t`. Dự án thay phép nhân với `k_t` trong (27)
  bằng phép chia để thỏa `K_p_w k_t / J_m = ωcw` theo (24), (26), (28),
  (29). Đây là hiệu chỉnh của dự án, chưa có xác nhận của tác giả.
- **SMC lớp biên** dùng sai số tốc độ `e` tính bằng rad/s, tích phân `z`,
  mặt trượt `S = e + z / T_i_sw` và `k_s = load_bound / J_m + eta`.
  Lệnh dòng trước giới hạn bằng
  `(B_m ωđo + J_m (e / T_i_sw + k_s sat(S / phi))) / k_t`.
  Hàm `sat` giới hạn đối số trong đoạn từ −1 đến 1. Biến thể này dựa
  trên (30), (35), (40)–(42), bỏ qua luật (43) và bộ ước lượng (44).
  Bộ điều khiển không nhận trực tiếp mômen tải thực.

Cả hai phương pháp giới hạn lệnh dòng trong khoảng ±`I_max`. Khi bão hòa,
tích phân chỉ cập nhật nếu sai số kéo lệnh trở lại miền cho phép.

### Vòng dòng và bước tích phân

Vòng dòng đặt `Id_ref = 0`. Theo (11)–(23), `ωci = 2π f_s / 10`,
`K_p_d = ωci L_d`, `K_p_q = ωci L_q` và `K_i_current = ωci R_s`.
Mô hình bổ sung bù liên kết chéo và sức phản điện động. Nếu chuẩn vectơ
điện áp vượt `U_max`, cả hai thành phần được giảm theo cùng một tỉ lệ.
Sai khác trước và sau giới hạn được hồi tiếp về bộ tích phân dòng.

```mermaid
flowchart TD
    A["Tính thời điểm và tải của bước"] --> B{"Đến mẫu điều khiển?"}
    B -->|Có| C["Cộng nhiễu vào tốc độ đo"]
    C --> D["Tính và giới hạn lệnh dòng PI hoặc SMC"]
    D --> E["PI dòng, bù chéo và giới hạn điện áp"]
    B -->|Chưa| F["Giữ lệnh và điện áp cũ"]
    E --> G["Ghi mẫu trước khi tích phân"]
    F --> G
    G --> H{"Mẫu cuối?"}
    H -->|Chưa| I["RK4 với tải và điện áp giữ nguyên"]
    I --> A
    H -->|Rồi| J{"Mọi mẫu hữu hạn?"}
    J -->|Có| K["Trả về Trace"]
    J -->|Không| L["Báo FloatingPointError"]
```

## Trình tự chạy toàn bộ thí nghiệm

```mermaid
sequenceDiagram
    participant C as run.py
    participant E as Thí nghiệm
    participant S as Mô phỏng
    participant F as Thư mục kết quả
    C->>F: Ghi RUNNING và kiểm tra công thức
    C->>E: Chạy lưới
    loop 18 ca
        E->>S: Mô phỏng một ca
        S-->>E: Trace
        E->>F: Ghi NPZ và CSV
    end
    E-->>C: Lưới và chỉ tiêu
    C->>E: Đối chiếu chuẩn Python
    E-->>C: PASS, FAIL hoặc SKIP
    C->>E: Kiểm chứng và khảo sát lớp biên
    E->>F: Ghi các ca bổ sung và bảng kết quả
    C->>F: Ghi siêu dữ liệu, HTML và trạng thái cuối
```

Khi chạy `all`, phần kiểm chứng dùng lại hai ca 10 rpm ở tải 0,9 từ lưới.
Nếu truyền `plant` riêng cho `simulate`, mô hình máy dùng bộ tham số đó.
Hệ số điều khiển, lưới thời gian và tải định mức vẫn lấy từ `p`.

## Giới hạn mô hình

Mô hình nghịch lưu trung bình bỏ qua đóng cắt IGBT/SVPWM, thời gian chết,
lượng tử hóa cảm biến, pin, tái sinh và động lực học thân xe. Lệnh dòng âm
được phép khi hãm. Chưa có chứng minh ổn định toàn cục cho hệ lấy mẫu
có bão hòa. Xem [phạm vi kiểm chứng](../KIEM_CHUNG.md).

## Tài liệu tham khảo

Hau Huu Vo (2023), *Sliding Mode Speed Controller Design for Field Oriented
Controlled PMSM Drive of an Electric Vehicle*, JAEC 7(3), 164–173.
[DOI 10.55579/jaec.202373.414](https://doi.org/10.55579/jaec.202373.414).

Các bảng chép từ bài báo nằm trong [bảng 2 và 5](../paper_data/tables_2_5.csv)
và [bảng 3 và 4](../paper_data/tables_3_4.csv). Chương trình đối chiếu với
[chuẩn Python](../reference/metrics_legacy_python.csv).
