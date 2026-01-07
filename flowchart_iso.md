# Sơ Đồ Thuật Toán Cân Bằng Sáng Patch-BFS
## Theo Tiêu Chuẩn ISO 5807:1985

---

## Sơ Đồ Tổng Quan

```mermaid
flowchart TD
    START([BẮT ĐẦU]) --> INPUT[/Nhập ảnh BGR/]
    INPUT --> CONVERT["Chuyển BGR → LAB"]
    CONVERT --> STAGE1["GIAI ĐOẠN 1: Cân bằng thô"]
    STAGE1 --> STAGE2["GIAI ĐOẠN 2: Tinh chỉnh BFS"]
    STAGE2 --> STAGE3["GIAI ĐOẠN 3: Giảm chói"]
    STAGE3 --> OUTPUT[/Xuất ảnh kết quả/]
    OUTPUT --> END([KẾT THÚC])
```

---

## Giai Đoạn 1: Phát Hiện và Cân Bằng Thô

```mermaid
flowchart TD
    S1_START([Bắt đầu GĐ1]) --> S1_CALC["Tính meanL, meanR"]
    S1_CALC --> S1_DEC{meanL < meanR?}
    S1_DEC -->|Có| S1_LEFT["dark_side = left<br/>target = meanR"]
    S1_DEC -->|Không| S1_RIGHT["dark_side = right<br/>target = meanL"]
    S1_LEFT --> S1_GAIN["Tính coarse_gain = target / current"]
    S1_RIGHT --> S1_GAIN
    S1_GAIN --> S1_LIMIT{"gain > 2.0?"}
    S1_LIMIT -->|Có| S1_CAP["gain = 2.0"]
    S1_LIMIT -->|Không| S1_GRAD
    S1_CAP --> S1_GRAD
    S1_GRAD["Tạo gradient mask"] --> S1_PROTECT["Tạo bright_protection mask"]
    S1_PROTECT --> S1_APPLY["L_coarse = L × effective_gain"]
    S1_APPLY --> S1_END([Kết thúc GĐ1])
```

---

## Giai Đoạn 2: Tinh Chỉnh BFS

```mermaid
flowchart TD
    S2_START([Bắt đầu GĐ2]) --> S2_PATCH["Chia ảnh thành patches NxM"]
    S2_PATCH --> S2_BRIGHT["Tính brightness mỗi patch"]
    S2_BRIGHT --> S2_THRESH["Tính ngưỡng từ median + mode"]
    S2_THRESH --> S2_MARK["Đánh dấu patches sáng = processed"]
    S2_MARK --> S2_BORDER["Tìm patches tối ở biên"]
    S2_BORDER --> S2_QUEUE["Thêm vào Queue"]
    S2_QUEUE --> S2_BFS{Queue rỗng?}
    S2_BFS -->|Có| S2_SMOOTH["Làm mượt gain map"]
    S2_BFS -->|Không| S2_POP["Lấy patch từ Queue"]
    S2_POP --> S2_CHECK{Đã xử lý?}
    S2_CHECK -->|Có| S2_BFS
    S2_CHECK -->|Không| S2_MAX["Tìm MAX brightness neighbor"]
    S2_MAX --> S2_CALC_G["Tính gain = target / current"]
    S2_CALC_G --> S2_APPLY_G["Áp dụng gain, đánh dấu processed"]
    S2_APPLY_G --> S2_ADD["Thêm neighbors chưa xử lý vào Queue"]
    S2_ADD --> S2_BFS
    S2_SMOOTH --> S2_RESULT["L_stage2 = L_coarse × fine_gain_map"]
    S2_RESULT --> S2_END([Kết thúc GĐ2])
```

---

## Giai Đoạn 3: Giảm Vùng Chói

```mermaid
flowchart TD
    S3_START([Bắt đầu GĐ3]) --> S3_RECALC["Tính lại brightness patches"]
    S3_RECALC --> S3_LOOP["Duyệt từng patch"]
    S3_LOOP --> S3_CHECK{L > 160?}
    S3_CHECK -->|Có| S3_REDUCE["Tính gain giảm<br/>gain = 0.75 - 1.0"]
    S3_CHECK -->|Không| S3_NEXT
    S3_REDUCE --> S3_NEXT{Còn patch?}
    S3_NEXT -->|Có| S3_LOOP
    S3_NEXT -->|Không| S3_SMOOTH["Làm mượt darken_gain_map"]
    S3_SMOOTH --> S3_APPLY["L_final = L_stage2 × darken_gain_map"]
    S3_APPLY --> S3_CLIP["Clip L_final về 0-255"]
    S3_CLIP --> S3_CONVERT["Chuyển LAB → BGR"]
    S3_CONVERT --> S3_END([Kết thúc GĐ3])
```

---

## Ký Hiệu Theo ISO 5807

| Ký hiệu | Ý nghĩa |
|---------|---------|
| `([...])` | Terminator - Bắt đầu/Kết thúc |
| `[...]` | Process - Xử lý |
| `{...}` | Decision - Quyết định |
| `[/.../]` | Data - Dữ liệu vào/ra |
| `-->` | Flow line - Luồng điều khiển |

---

## Công Thức Chính

| Bước | Công thức |
|------|-----------|
| Coarse gain | `gain = min(target/current × 0.7, 2.0)` |
| Fine gain | `gain = min(max_neighbor × 0.97 / current, 1.3)` |
| Darken gain | `gain = max(target_glare / current, 0.75)` |
