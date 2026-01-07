"""
THUẬT TOÁN CÂN BẰNG SÁNG 2 GIAI ĐOẠN
=====================================

Giai đoạn 1: Phát hiện và cân bằng thô (gradient-based)
- Xác định bên tối/sáng của ảnh
- Áp dụng gradient làm sáng vùng tối
- Bảo vệ vùng đã sáng

Giai đoạn 2: Tinh chỉnh chi tiết (patch BFS - thuật toán của bạn)
- Chia thành patches nhỏ
- BFS lan truyền từ biên vùng sáng
- Điều chỉnh cục bộ cho tự nhiên
"""

import cv2
import numpy as np
from collections import deque


def two_stage_brightness_balance(img_bgr, patch_size=8, strength=1.0):
    """
    Thuật toán 2 giai đoạn:
    1. Gradient-based: xác định và cân bằng thô vùng tối/sáng
    2. Patch BFS: tinh chỉnh chi tiết
    
    Args:
        img_bgr: Ảnh BGR input
        patch_size: Kích thước patch cho giai đoạn 2
        strength: Mức độ cân bằng (0-1)
    """
    h, w = img_bgr.shape[:2]
    mid = w // 2
    
    # Chuyển sang LAB
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    
    print("=" * 50)
    print("GIAI ĐOẠN 1: Phát hiện và cân bằng thô (Gradient)")
    print("=" * 50)
    
    # Phân tích ảnh
    meanL = np.mean(L[:, :mid])
    meanR = np.mean(L[:, mid:])
    
    print(f"  Độ sáng trái: {meanL:.1f}, phải: {meanR:.1f}")
    
    # Xác định bên tối
    if meanL < meanR:
        dark_side = "left"
        target = meanR
        current = meanL
    else:
        dark_side = "right" 
        target = meanL
        current = meanR
    
    ideal_target = (meanL + meanR) / 2
    
    print(f"  Bên tối: {dark_side}")
    print(f"  Target lý tưởng: {ideal_target:.1f}")
    
    # Tính gain thô
    coarse_gain = target / (current + 1e-6)
    coarse_gain = 1.0 + (coarse_gain - 1.0) * strength * 0.7  # 70% để dành cho giai đoạn 2
    coarse_gain = min(coarse_gain, 2.0)
    
    print(f"  Gain thô: {coarse_gain:.2f}")
    
    # Tạo gradient
    gradient = np.linspace(0, 1, w).astype(np.float32)
    if dark_side == "left":
        gradient = 1.0 - gradient
    gradient = gradient[None, :].repeat(h, axis=0)
    gradient = cv2.GaussianBlur(gradient, (51, 51), 0)
    
    # Bảo vệ vùng đã sáng
    bright_protection = np.clip((L - current) / (target - current + 1e-6), 0, 1)
    bright_protection = cv2.GaussianBlur(bright_protection, (21, 21), 0)
    
    # Áp dụng cân bằng thô
    effective_gain_coarse = 1 + (coarse_gain - 1) * gradient * (1 - bright_protection * 0.8)
    L_coarse = L * effective_gain_coarse
    
    print(f"  Đã hoàn thành giai đoạn 1")
    
    print()
    print("=" * 50)
    print("GIAI ĐOẠN 2: Tinh chỉnh chi tiết (Patch BFS)")
    print("=" * 50)
    
    # Chia thành patches
    n_patches_h = h // patch_size
    n_patches_w = w // patch_size
    total_patches = n_patches_h * n_patches_w
    
    print(f"  Chia thành {n_patches_h}x{n_patches_w} = {total_patches} patches (size={patch_size}x{patch_size})")
    
    # Tính độ sáng mỗi patch sau giai đoạn 1
    patch_brightness = np.zeros((n_patches_h, n_patches_w), dtype=np.float32)
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            y1, y2 = i * patch_size, (i + 1) * patch_size
            x1, x2 = j * patch_size, (j + 1) * patch_size
            patch_brightness[i, j] = np.mean(L_coarse[y1:y2, x1:x2])
    
    # Tính ngưỡng từ phân bố patches
    all_brightness = patch_brightness.flatten()
    median_brightness = np.median(all_brightness)
    
    # Histogram để tìm mode
    hist, bin_edges = np.histogram(all_brightness, bins=30)
    mode_idx = np.argmax(hist)
    mode_brightness = (bin_edges[mode_idx] + bin_edges[mode_idx + 1]) / 2
    
    # Ngưỡng = trung bình mode và median
    threshold = (median_brightness + mode_brightness) / 2
    dark_threshold = threshold * 0.9  # Mở rộng vùng tối
    
    print(f"  Median: {median_brightness:.1f}, Mode: {mode_brightness:.1f}")
    print(f"  Ngưỡng tối (<): {dark_threshold:.1f}")
    
    # Mảng gain cho patches
    patch_gain = np.ones((n_patches_h, n_patches_w), dtype=np.float32)
    adjusted_brightness = patch_brightness.copy()
    processed = np.zeros((n_patches_h, n_patches_w), dtype=bool)
    
    # 8 hướng neighbor
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1), 
                  (-1, -1), (-1, 1), (1, -1), (1, 1)]
    
    # Đánh dấu patches không tối là đã xử lý
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            if patch_brightness[i, j] >= dark_threshold:
                processed[i, j] = True
    
    # Tìm patches tối ở biên
    queue = deque()
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            if not processed[i, j]:
                for di, dj in directions:
                    ni, nj = i + di, j + dj
                    if 0 <= ni < n_patches_h and 0 <= nj < n_patches_w:
                        if processed[ni, nj]:
                            queue.append((i, j))
                            break
    
    dark_count = np.sum(~processed)
    print(f"  Patches tối: {dark_count}, ở biên: {len(queue)}")
    
    # BFS tinh chỉnh
    fine_tuned = 0
    max_fine_gain = 1.0 + 0.3 * strength  # Chỉ tinh chỉnh tối đa 30%
    
    while queue:
        i, j = queue.popleft()
        
        if processed[i, j]:
            continue
        
        # Tìm MAX brightness từ neighbors đã xử lý
        max_neighbor = 0
        for di, dj in directions:
            ni, nj = i + di, j + dj
            if 0 <= ni < n_patches_h and 0 <= nj < n_patches_w:
                if processed[ni, nj]:
                    max_neighbor = max(max_neighbor, adjusted_brightness[ni, nj])
        
        if max_neighbor > 0:
            current_b = patch_brightness[i, j]
            local_target = max_neighbor * 0.97  # Giảm nhẹ để tự nhiên
            
            if current_b < local_target:
                gain = local_target / (current_b + 1e-6)
                gain = min(gain, max_fine_gain)
                patch_gain[i, j] = gain
                adjusted_brightness[i, j] = current_b * gain
            
            processed[i, j] = True
            fine_tuned += 1
            
            for di, dj in directions:
                ni, nj = i + di, j + dj
                if 0 <= ni < n_patches_h and 0 <= nj < n_patches_w:
                    if not processed[ni, nj]:
                        queue.append((ni, nj))
    
    print(f"  Đã tinh chỉnh {fine_tuned} patches tối")
    
    # Tạo gain map từ patches
    fine_gain_map = np.ones((h, w), dtype=np.float32)
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            y1, y2 = i * patch_size, (i + 1) * patch_size
            x1, x2 = j * patch_size, (j + 1) * patch_size
            fine_gain_map[y1:y2, x1:x2] = patch_gain[i, j]
    
    # Làm mượt bằng bilateral filter (bảo toàn edge)
    fine_gain_map = cv2.bilateralFilter(fine_gain_map, 9, 50, 50)
    
    # Áp dụng tinh chỉnh lên kết quả giai đoạn 1
    L_stage2 = L_coarse * fine_gain_map
    
    print()
    print("=" * 50)
    print("GIAI ĐOẠN 3: Giảm vùng CHÓI (L rất cao)")
    print("=" * 50)
    
    # Tính lại độ sáng patches sau giai đoạn 2
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            y1, y2 = i * patch_size, (i + 1) * patch_size
            x1, x2 = j * patch_size, (j + 1) * patch_size
            adjusted_brightness[i, j] = np.mean(L_stage2[y1:y2, x1:x2])
    
    # Ngưỡng CHÓI = những patch sáng (> 160 trong thang 0-255)
    glare_threshold = 160  # Giảm từ 180 xuống 160
    
    print(f"  Ngưỡng chói (>): {glare_threshold}")
    
    # TRỰC TIẾP giảm các patch chói - KHÔNG dùng BFS
    darken_gain = np.ones((n_patches_h, n_patches_w), dtype=np.float32)
    glare_count = 0
    
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            current_b = adjusted_brightness[i, j]
            if current_b > glare_threshold:
                # Giảm về gần ngưỡng chói - giữ ít hơn phần vượt ngưỡng
                target = glare_threshold + (current_b - glare_threshold) * 0.2  # Giữ 20% (giảm từ 30%)
                gain = target / (current_b + 1e-6)
                gain = max(gain, 0.75)  # Giảm tối đa 25% (tăng từ 15%)
                darken_gain[i, j] = gain
                glare_count += 1
    
    print(f"  Patches chói (L>{glare_threshold}): {glare_count}")
    
    # Tạo darken gain map
    darken_gain_map = np.ones((h, w), dtype=np.float32)
    for i in range(n_patches_h):
        for j in range(n_patches_w):
            y1, y2 = i * patch_size, (i + 1) * patch_size
            x1, x2 = j * patch_size, (j + 1) * patch_size
            darken_gain_map[y1:y2, x1:x2] = darken_gain[i, j]
    
    # Làm mượt nhẹ
    darken_gain_map = cv2.GaussianBlur(darken_gain_map, (15, 15), 0)
    
    # Áp dụng giảm chói
    L_final = L_stage2 * darken_gain_map
    L_final = np.clip(L_final, 0, 255).astype(np.uint8)
    
    lab[:, :, 0] = L_final
    result = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    
    print()
    print("=" * 50)
    print("HOÀN THÀNH - 3 GIAI ĐOẠN")
    print("=" * 50)
    
    return result


if __name__ == "__main__":
    img = cv2.imread("anh3.jpg")
    if img is None:
        print("Khong doc duoc anh!")
        exit(1)
    
    h, w = img.shape[:2]
    print(f"Kich thuoc anh: {w}x{h}\n")
    
    # Test với các patch size khác nhau
    print("\n>>> Test patch_size=8:")
    out1 = two_stage_brightness_balance(img, patch_size=8, strength=1.0)
    cv2.imwrite("out_twostage_8.jpg", out1)
    
    print("\n>>> Test patch_size=4:")
    out2 = two_stage_brightness_balance(img, patch_size=4, strength=1.0)
    cv2.imwrite("out_twostage_4.jpg", out2)
    
    # So sánh
    font = cv2.FONT_HERSHEY_SIMPLEX
    compare = np.hstack([img, out1, out2])
    cv2.putText(compare, "GOC", (10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.putText(compare, "PATCH_8x8", (w + 10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.putText(compare, "PATCH_4x4", (2*w + 10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.imwrite("compare_twostage.jpg", compare)
    print("\nDa luu compare_twostage.jpg")
