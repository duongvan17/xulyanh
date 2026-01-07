"""
HYBRID BRIGHTNESS BALANCE
Kết hợp ưu điểm của các phương pháp:
- FORCE_EQ: Gradient mượt, không nhiễu
- Bidirectional: Cân bằng cả vùng tối VÀ vùng sáng quá

Nguyên lý:
1. Phân tích ảnh: tìm vùng tối và vùng sáng
2. Tạo gain map gradient từ vùng sáng sang vùng tối
3. BẢO VỆ vùng sáng: không tăng thêm
4. GIẢM vùng quá sáng: đưa về gần target
"""

import cv2
import numpy as np


def hybrid_brightness_balance(img_bgr, strength=1.0, darken_bright=True):
    """
    Phương pháp hybrid cân bằng sáng:
    - Làm sáng vùng tối bằng gradient (mượt như FORCE_EQ)
    - Giảm vùng quá sáng về gần target
    
    Args:
        img_bgr: Ảnh BGR
        strength: Mức độ cân bằng (0-1)
        darken_bright: Có làm tối vùng sáng quá không
    """
    h, w = img_bgr.shape[:2]
    mid = w // 2
    
    # Chuyển sang LAB
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    
    # Tính mean sáng mỗi bên
    meanL = np.mean(L[:, :mid])
    meanR = np.mean(L[:, mid:])
    
    print(f"  Do sang trai: {meanL:.1f}, phai: {meanR:.1f}")
    
    # Xác định bên tối và target brightness
    if meanL < meanR:
        dark_side = "left"
        bright_side = "right"
        target = meanR
        current = meanL
    else:
        dark_side = "right"
        bright_side = "left"
        target = meanL
        current = meanR
    
    # Target lý tưởng = trung bình của 2 bên (để không quá sáng cũng không quá tối)
    ideal_target = (meanL + meanR) / 2
    
    print(f"  Ben toi: {dark_side}, current={current:.1f}, target={target:.1f}")
    print(f"  Ideal target (balanced): {ideal_target:.1f}")
    
    # ============ PHẦN 1: LÀM SÁNG VÙNG TỐI ============
    # Tính gain cần thiết cho vùng tối
    gain_brighten = target / (current + 1e-6)
    gain_brighten = 1.0 + (gain_brighten - 1.0) * strength
    gain_brighten = min(gain_brighten, 2.5)
    
    print(f"  Gain lam sang: {gain_brighten:.2f}")
    
    # Tạo gradient cho việc làm sáng
    gradient_brighten = np.linspace(0, 1, w).astype(np.float32)
    if dark_side == "left":
        gradient_brighten = 1.0 - gradient_brighten  # 1 ở trái, 0 ở phải
    gradient_brighten = gradient_brighten[None, :].repeat(h, axis=0)
    gradient_brighten = cv2.GaussianBlur(gradient_brighten, (51, 51), 0)
    
    # Tạo mask bảo vệ vùng đã sáng: vùng có L > target*0.9 không cần tăng sáng nữa
    bright_protection = np.clip((L - current * 0.8) / (target - current * 0.8 + 1e-6), 0, 1)
    bright_protection = cv2.GaussianBlur(bright_protection, (21, 21), 0)
    
    # Effective brighten gain: giảm ở vùng đã sáng
    effective_brighten = 1 + (gain_brighten - 1) * gradient_brighten * (1 - bright_protection * 0.9)
    
    # Áp dụng làm sáng
    L_brightened = L * effective_brighten
    
    # ============ PHẦN 2: LÀM TỐI VÙNG QUÁ SÁNG ============
    if darken_bright:
        # Tìm vùng quá sáng (> ideal_target * 1.2)
        over_bright_threshold = ideal_target * 1.15
        
        # Tạo mask vùng quá sáng
        over_bright_mask = np.clip((L_brightened - ideal_target) / (over_bright_threshold - ideal_target + 1e-6) - 0.5, 0, 1)
        over_bright_mask = cv2.GaussianBlur(over_bright_mask, (31, 31), 0)
        
        # Gain làm tối: đưa về gần ideal_target
        # Nơi nào sáng quá thì gain < 1
        gain_darken = np.where(
            L_brightened > ideal_target,
            ideal_target / (L_brightened + 1e-6),
            1.0
        )
        gain_darken = np.clip(gain_darken, 0.6, 1.0)  # Không giảm quá 40%
        
        # Chỉ áp dụng ở vùng quá sáng, với mức độ strength
        effective_darken = 1 + (gain_darken - 1) * over_bright_mask * strength
        
        # Làm mượt
        effective_darken = cv2.GaussianBlur(effective_darken.astype(np.float32), (21, 21), 0)
        
        L_final = L_brightened * effective_darken
        
        bright_reduced = np.sum(over_bright_mask > 0.5)
        print(f"  Vung qua sang giam: {bright_reduced:,} pixels")
    else:
        L_final = L_brightened
    
    # Clip và chuyển về uint8
    L_final = np.clip(L_final, 0, 255).astype(np.uint8)
    
    lab[:, :, 0] = L_final
    result = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    
    return result


if __name__ == "__main__":
    img = cv2.imread("anh3.jpg")  # Test với anh3.jpg
    if img is None:
        print("Khong doc duoc anh!")
        exit(1)
    
    h, w = img.shape[:2]
    print(f"Kich thuoc anh: {w}x{h}\n")
    
    print("1. Hybrid Balance (lam sang + giam sang):")
    out1 = hybrid_brightness_balance(img, strength=1.0, darken_bright=True)
    cv2.imwrite("out_hybrid.jpg", out1)
    print()
    
    print("2. Hybrid Balance (chi lam sang, khong giam):")
    out2 = hybrid_brightness_balance(img, strength=1.0, darken_bright=False)
    cv2.imwrite("out_hybrid_brighten_only.jpg", out2)
    print()
    
    # So sánh
    font = cv2.FONT_HERSHEY_SIMPLEX
    compare = np.hstack([img, out1, out2])
    cv2.putText(compare, "GOC", (10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.putText(compare, "HYBRID_FULL", (w + 10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.putText(compare, "HYBRID_BRIGHT_ONLY", (2*w + 10, 20), font, 0.4, (0, 255, 0), 1)
    cv2.imwrite("compare_hybrid.jpg", compare)
    print("Da luu compare_hybrid.jpg")
