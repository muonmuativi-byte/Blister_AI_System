import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Canvas dimensions (Standard GOT2000 1024x720)
W, H = 1024, 720
ARTIFACT_DIR = r"C:\Users\TnTT PC\.gemini\antigravity\brain\bd3caed5-0b77-4e9c-b5e2-2b50ed527972"
WORKSPACE_DIR = r"D:\Blister_AI_System"

# Fonts
font_title = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 22)
font_subtitle = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 13)
font_section = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 15)
font_btn = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 13)
font_btn_sm = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 11)
font_label = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 12)
font_val = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 16)
font_led = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 18)
font_led_lg = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 26)
font_badge = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 10)

# Color Palette (Modern Industrial Dark/Light Slate Theme)
BG_COLOR = (238, 242, 246)         # Soft Industrial Slate Light
CARD_BG = (255, 255, 255)          # Clean White Card
CARD_BORDER = (203, 213, 225)      # Slate-300 Border
HEADER_BG = (15, 23, 42)           # Deep Navy Header (Slate-900)
TEXT_MAIN = (30, 41, 59)           # Deep Slate Text
TEXT_MUTED = (100, 116, 139)       # Cool Slate Secondary
PRIMARY_BLUE = (37, 99, 235)       # Royal Blue Button
SUCCESS_GREEN = (16, 185, 129)     # Emerald Green
DANGER_RED = (239, 68, 68)         # Crimson Red
WARNING_AMBER = (245, 158, 11)     # Industrial Amber
LED_BG = (10, 15, 29)              # Dark Navy LED Display Box
CYAN_GLOW = (0, 240, 255)          # Cyan Digital Readout
GREEN_GLOW = (52, 211, 153)        # Green Digital Readout
AMBER_GLOW = (251, 191, 36)        # Amber Glow
GRAY_BTN = (226, 232, 240)         # Soft Button Gray

def draw_rounded_card(draw, xy, fill=CARD_BG, outline=CARD_BORDER, radius=8, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def draw_header(img, draw, title_text, active_tab="MANUAL"):
    # Header background bar
    draw.rectangle([0, 0, W, 72], fill=HEADER_BG)
    draw.line([0, 72, W, 72], fill=(59, 130, 246), width=2)
    
    # Try loading logos crop
    logo_path = os.path.join(ARTIFACT_DIR, "logos_crop.png")
    if os.path.exists(logo_path):
        try:
            logos = Image.open(logo_path).convert("RGBA")
            # Resize height to ~50px
            ratio = 50.0 / logos.height
            new_w = int(logos.width * ratio)
            logos = logos.resize((new_w, 50), Image.Resampling.LANCZOS)
            img.paste(logos, (15, 11), logos)
        except Exception as e:
            draw.text((20, 24), "HCMUTE - FEEE", font=font_title, fill=(255, 255, 255))
    else:
        draw.text((20, 24), "HCMUTE - FEEE", font=font_title, fill=(255, 255, 255))
        
    # Title in center
    draw.text((360, 14), title_text, font=font_title, fill=(255, 255, 255))
    draw.text((360, 44), "HỆ THỐNG KIỂM TRA & PHÂN LOẠI VỈ THUỐC TỰ ĐỘNG - BLISTER AI", font=font_subtitle, fill=(148, 163, 184))
    
    # Navigation tabs (Top Right)
    tabs = [("CHẾ ĐỘ TAY", "MANUAL", 740), ("CHẾ ĐỘ AUTO", "AUTO", 870)]
    for tab_label, tab_id, tx in tabs:
        is_active = (tab_id == active_tab)
        bg = PRIMARY_BLUE if is_active else (30, 41, 59)
        border = (96, 165, 250) if is_active else (71, 85, 105)
        draw.rounded_rectangle([tx, 18, tx + 115, 54], radius=6, fill=bg, outline=border, width=1)
        draw.text((tx + 14, 26), tab_label, font=font_btn, fill=(255, 255, 255))

def draw_led_display(draw, xy, label, val_text, unit="", tag=""):
    x1, y1, x2, y2 = xy
    draw.text((x1, y1 - 16), label, font=font_label, fill=TEXT_MUTED)
    if tag:
        draw.text((x2 - len(tag)*7 - 4, y1 - 15), f"[{tag}]", font=font_badge, fill=(99, 102, 241))
    draw.rounded_rectangle([x1, y1, x2, y2], radius=4, fill=LED_BG, outline=(51, 65, 85), width=1)
    # Right align LED text
    draw.text((x1 + 10, y1 + 5), val_text, font=font_led, fill=CYAN_GLOW)
    if unit:
        draw.text((x2 - 32, y1 + 8), unit, font=font_btn_sm, fill=(148, 163, 184))

def draw_button(draw, xy, text, tag="", color=PRIMARY_BLUE, text_color=(255, 255, 255)):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle([x1, y1, x2, y2], radius=6, fill=color, outline=(255, 255, 255, 100), width=1)
    # Center text
    bbox = font_btn.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = x1 + (x2 - x1 - tw) // 2
    ty = y1 + (y2 - y1 - th) // 2 - (4 if tag else 0)
    draw.text((tx, ty), text, font=font_btn, fill=text_color)
    if tag:
        tbox = font_badge.getbbox(tag)
        bw = tbox[2] - tbox[0]
        bx = x1 + (x2 - x1 - bw) // 2
        draw.text((bx, y2 - 13), tag, font=font_badge, fill=(226, 232, 240))

# ==============================================================================
# 1. GENERATE REDESIGNED MANUAL SCREEN MOCKUP
# ==============================================================================
img_man = Image.new("RGB", (W, H), BG_COLOR)
draw_man = ImageDraw.Draw(img_man)
draw_header(img_man, draw_man, "MANUAL OPERATION & MOTION CONTROL", active_tab="MANUAL")

# --- Column 1: JOG & AXIS SPEED (Left, x: 20 -> 320) ---
draw_rounded_card(draw_man, [20, 85, 320, 160])
draw_man.text((35, 95), "TỐC ĐỘ DI CHUYỂN JOG", font=font_section, fill=TEXT_MAIN)
draw_led_display(draw_man, [35, 122, 305, 150], "", "2000.00", "mm/min", tag="D40")

# 2D D-PAD FOR XY JOG
draw_rounded_card(draw_man, [20, 172, 320, 420])
draw_man.text((35, 182), "ĐIỀU HƯỚNG JOG TRỤC X - Y", font=font_section, fill=TEXT_MAIN)
draw_man.text((35, 202), "Phím chạy nhích tọa độ mặt phẳng", font=font_subtitle, fill=TEXT_MUTED)

cx, cy = 170, 310
btn_sz = 52
# Up (Y+ M7)
draw_button(draw_man, [cx - btn_sz//2, cy - btn_sz - 24, cx + btn_sz//2, cy - 24], "Y+", "M7", color=(59, 130, 246))
# Down (Y- M8)
draw_button(draw_man, [cx - btn_sz//2, cy + 24, cx + btn_sz//2, cy + btn_sz + 24], "Y-", "M8", color=(59, 130, 246))
# Left (X- M6)
draw_button(draw_man, [cx - btn_sz - 34, cy - btn_sz//2, cx - 34, cy + btn_sz//2], "X-", "M6", color=(59, 130, 246))
# Right (X+ M5)
draw_button(draw_man, [cx + 34, cy - btn_sz//2, cx + btn_sz + 34, cy + btn_sz//2], "X+", "M5", color=(59, 130, 246))
# Center indicator
draw_man.ellipse([cx-12, cy-12, cx+12, cy+12], fill=(15, 23, 42), outline=(148, 163, 184))

# Z-AXIS & AXIS 4 JOG
draw_rounded_card(draw_man, [20, 432, 320, 705])
draw_man.text((35, 442), "TRỤC Z (HÚT) & TRỤC 4", font=font_section, fill=TEXT_MAIN)
draw_man.text((35, 462), "Nâng hạ hút thuốc & xoay phụ", font=font_subtitle, fill=TEXT_MUTED)

# Z JOG
draw_button(draw_man, [35, 485, 160, 530], "Z LÊN (JOG)", "M10", color=(71, 85, 105))
draw_button(draw_man, [180, 485, 305, 530], "Z HẠ (JOG)", "M9", color=(71, 85, 105))

# Z POINT 2 / 3 QUICK POSITION TEST (USER'S DIRECT REQUEST!)
draw_man.text((35, 545), "VỊ TRÍ CHUẨN TRỤC Z (TEST ĐIỂM)", font=font_label, fill=(37, 99, 235))
draw_button(draw_man, [35, 565, 160, 615], "Z LÊN K2\n(3.5mm)", "M27", color=(16, 185, 129))
draw_button(draw_man, [180, 565, 305, 615], "Z HẠ K3\n(20.0mm)", "M26", color=(245, 158, 11))

# Axis 4 JOG
draw_man.text((35, 628), "TRỤC 4 (T- / T+)", font=font_label, fill=TEXT_MUTED)
draw_button(draw_man, [35, 648, 160, 690], "T- (QUAY)", "M20", color=(100, 116, 139))
draw_button(draw_man, [180, 648, 305, 690], "T+ (QUAY)", "M21", color=(100, 116, 139))

# --- Column 2: MASTER CONTROL & PRESETS (Right Top, x: 335 -> 1004) ---
draw_rounded_card(draw_man, [335, 85, 1004, 215])
draw_man.text((350, 95), "HỆ THỐNG ĐIỀU KHIỂN & VỊ TRÍ GỐC (MASTER & ZERO)", font=font_section, fill=TEXT_MAIN)

# Master Buttons
draw_button(draw_man, [350, 125, 455, 168], "SERVO ON", "M2 [Y80]", color=SUCCESS_GREEN)
draw_button(draw_man, [470, 125, 575, 168], "SERVO OFF", "M3", color=DANGER_RED)
draw_button(draw_man, [590, 125, 695, 168], "SET HOME", "M1", color=(180, 83, 9))
draw_button(draw_man, [710, 125, 815, 168], "GO HOME", "M16", color=PRIMARY_BLUE)
draw_button(draw_man, [830, 125, 985, 168], "ERROR RESET", "M4 [X40]", color=WARNING_AMBER)

# Preset Points Row
draw_man.text((350, 175), "ĐIỂM DẠY CỐ ĐỊNH:", font=font_btn_sm, fill=TEXT_MUTED)
draw_button(draw_man, [470, 175, 560, 205], "ĐIỂM GẮP", "M17 [Pt5]", color=(30, 41, 59))
draw_button(draw_man, [575, 175, 665, 205], "BOX 1 (Thiếu)", "M22 [Pt6]", color=(30, 41, 59))
draw_button(draw_man, [680, 175, 770, 205], "BOX 2 (Sai)", "M23 [Pt7]", color=(30, 41, 59))
draw_button(draw_man, [785, 175, 875, 205], "BOX 3 (Vỡ)", "M24 [Pt8]", color=(30, 41, 59))
draw_button(draw_man, [890, 175, 985, 205], "TEST BOX", "M25 [Blk0]", color=(79, 70, 229))

# --- Column 2: ABSOLUTE COORDINATES MONITOR & GO (x: 335 -> 1004, y: 227 -> 510) ---
draw_rounded_card(draw_man, [335, 227, 1004, 510])
draw_man.text((350, 237), "GIÁM SÁT TỌA ĐỘ THỰC & CHẠY VỊ TRÍ TUYỆT ĐỐI (ABSOLUTE POSITIONING)", font=font_section, fill=TEXT_MAIN)

# Table Header
headers = [("TRỤC", 350, 410), ("TỌA ĐỘ HIỆN TẠI (FEEDBACK)", 420, 610), ("TỌA ĐỘ CÀI ĐẶT (TARGET)", 625, 775), ("LỆNH CHẠY", 790, 895), ("TRẠNG THÁI / LỖI", 910, 990)]
draw_man.rectangle([345, 265, 995, 290], fill=(241, 245, 249))
for h_text, hx1, hx2 in headers:
    draw_man.text((hx1 + 10, 270), h_text, font=font_label, fill=TEXT_MUTED)

# Rows X, Y, Z
axes = [
    ("TRỤC X", "20000.00", "D0", "D34", "ABS X", "M11", "D50", 300, CYAN_GLOW),
    ("TRỤC Y", "20000.00", "D10", "D36", "ABS Y", "M12", "D60", 370, CYAN_GLOW),
    ("TRỤC Z", "3500.00", "D20", "D38", "ABS Z", "M13", "D70", 440, GREEN_GLOW)
]

for name, cur_val, d_cur, d_in, btn_name, m_run, d_err, ry, glow_col in axes:
    # Axis name
    draw_man.text((355, ry + 12), name, font=font_section, fill=TEXT_MAIN)
    # Current Pos LED box
    draw_led_display(draw_man, [420, ry, 610, ry + 42], "", cur_val, "mm", tag=d_cur)
    # Input Pos Box
    draw_rounded_card(draw_man, [625, ry, 775, ry + 42], fill=(248, 250, 252), outline=(148, 163, 184))
    draw_man.text((635, ry + 10), "0.00 mm", font=font_led, fill=TEXT_MAIN)
    draw_man.text((735, ry + 25), f"[{d_in}]", font=font_badge, fill=TEXT_MUTED)
    # Run Button
    draw_button(draw_man, [790, ry, 895, ry + 42], btn_name, m_run, color=PRIMARY_BLUE)
    # Error badge (Normal: Green '0 - OK')
    draw_rounded_card(draw_man, [910, ry, 990, ry + 42], fill=(236, 253, 245), outline=SUCCESS_GREEN)
    draw_man.text((930, ry + 6), "0", font=font_val, fill=SUCCESS_GREEN)
    draw_man.text((920, ry + 26), f"OK [{d_err}]", font=font_badge, fill=SUCCESS_GREEN)

# --- Column 2: CONVEYOR & VACUUM (Right Bottom, x: 335 -> 1004, y: 522 -> 705) ---
draw_rounded_card(draw_man, [335, 522, 1004, 705])

# Sub-card: Conveyor (Left half)
draw_man.text((350, 532), "ĐIỀU KHIỂN BĂNG TẢI DƯỢC PHẨM", font=font_section, fill=TEXT_MAIN)
draw_led_display(draw_man, [350, 565, 480, 605], "TỐC ĐỘ BĂNG TẢI", "2000.00", "mm/min", tag="D58")
draw_led_display(draw_man, [495, 565, 650, 605], "XUNG ENCODER", "581955.5", "pls", tag="D400")
draw_button(draw_man, [350, 635, 490, 685], "CHẠY BĂNG TẢI", "M14 [Y87]", color=SUCCESS_GREEN)
draw_button(draw_man, [510, 635, 650, 685], "DỪNG BĂNG TẢI", "M15", color=DANGER_RED)

# Divider
draw_man.line([670, 535, 670, 695], fill=(226, 232, 240), width=1)

# Sub-card: Vacuum & Single Cycle Test (Right half)
draw_man.text((685, 532), "VAN HÚT CHÂN KHÔNG & TEST AUTO", font=font_section, fill=TEXT_MAIN)
draw_button(draw_man, [685, 565, 825, 615], "BẬT HÚT Y0", "M28 [M1210]", color=SUCCESS_GREEN)
draw_button(draw_man, [840, 565, 985, 615], "NGẮT HÚT Y0", "M29", color=DANGER_RED)

# 1-Click Cycle Test Button (Requested by user!)
draw_button(draw_man, [685, 635, 985, 685], "⚡ TEST 1 CHU TRÌNH AUTO (Gắp -> Box 1)", "M30 [Full Cycle]", color=(99, 102, 241))

# Save Manual Mockup
man_out_path = os.path.join(WORKSPACE_DIR, "hmi_manual_screen_redesign.png")
img_man.save(man_out_path)
img_man.save(os.path.join(ARTIFACT_DIR, "hmi_manual_screen_redesign.png"))
print("Manual Mockup Saved!")


# ==============================================================================
# 2. GENERATE BRAND NEW AUTO SCREEN MOCKUP (CHUYÊN VỀ AUTO & HIỂN THỊ THUỐC)
# ==============================================================================
img_auto = Image.new("RGB", (W, H), BG_COLOR)
draw_auto = ImageDraw.Draw(img_auto)
draw_header(img_auto, draw_auto, "AUTO BLISTER INSPECTION & SORTING DASHBOARD", active_tab="AUTO")

# --- Top Banner: Master State Sequencer Pipeline (y: 82 -> 145) ---
draw_rounded_card(draw_auto, [20, 82, 1004, 150])
draw_auto.text((35, 90), "TRẠNG THÁI CHU TRÌNH TỰ ĐỘNG (PLC STATE MACHINE D200)", font=font_label, fill=TEXT_MUTED)

# Pipeline steps
steps = [
    ("10: CHỜ VỈ (READY)", 35, 205, False),
    ("20: ĐÓN ĐẦU (FLY-PICK)", 225, 395, True),   # Active step example!
    ("25: HẠ TRỤC Z", 415, 570, False),
    ("30: HÚT & RÚT ĐỒNG THỜI", 590, 785, False),
    ("40: XẢ THÙNG BOX 1/2/3", 805, 990, False)
]
for s_name, sx1, sx2, is_active in steps:
    bg = (37, 99, 235) if is_active else (241, 245, 249)
    border = (96, 165, 250) if is_active else (203, 213, 225)
    t_col = (255, 255, 255) if is_active else TEXT_MUTED
    draw_auto.rounded_rectangle([sx1, 108, sx2, 140], radius=5, fill=bg, outline=border, width=1)
    draw_auto.text((sx1 + 10, 116), s_name, font=font_btn_sm, fill=t_col)

# --- Left Column: 10-Pocket Real-time Blister Inspection (x: 20 -> 480, y: 160 -> 705) ---
draw_rounded_card(draw_auto, [20, 160, 480, 705])
draw_auto.text((35, 172), "CHI TIẾT VỈ THUỐC HIỆN TẠI (10 POCKETS)", font=font_section, fill=TEXT_MAIN)
draw_auto.text((35, 192), "Giám sát trực quan từng viên thuốc bằng AI YOLO & Camera Basler", font=font_subtitle, fill=TEXT_MUTED)

# Visual Graphic of 10-Pocket Blister (2 rows x 5 pills)
bx1, by1, bx2, by2 = 40, 215, 460, 390
draw_auto.rounded_rectangle([bx1, by1, bx2, by2], radius=16, fill=(241, 245, 249), outline=(148, 163, 184), width=2)
# Blister Notch and edge
draw_auto.arc([bx1-10, by1+70, bx1+10, by1+105], 270, 90, fill=(148, 163, 184), width=2)

# Pocket states (Simulate: 8 OK, 1 Empty at Col 2 Row 1, 1 Wrong at Col 4 Row 2)
pockets = [
    # Row 1 (y: 245)
    (0, "OK", SUCCESS_GREEN, "PASS"),
    (1, "EMPTY", DANGER_RED, "THIẾU"),
    (2, "OK", SUCCESS_GREEN, "PASS"),
    (3, "OK", SUCCESS_GREEN, "PASS"),
    (4, "OK", SUCCESS_GREEN, "PASS"),
    # Row 2 (y: 315)
    (5, "OK", SUCCESS_GREEN, "PASS"),
    (6, "OK", SUCCESS_GREEN, "PASS"),
    (7, "OK", SUCCESS_GREEN, "PASS"),
    (8, "WRONG", WARNING_AMBER, "SAI"),
    (9, "OK", SUCCESS_GREEN, "PASS"),
]

for idx, p_type, p_col, p_desc in pockets:
    row = idx // 5
    col = idx % 5
    px = bx1 + 25 + col * 78
    py = by1 + 22 + row * 80
    # Pill capsule shape
    draw_auto.rounded_rectangle([px, py, px + 58, py + 52], radius=12, fill=(255, 255, 255), outline=p_col, width=2)
    # Inner filled capsule
    if p_type == "OK":
        draw_auto.rounded_rectangle([px+8, py+12, px+50, py+40], radius=8, fill=SUCCESS_GREEN)
        draw_auto.text((px+16, py+18), "OK", font=font_btn_sm, fill=(255, 255, 255))
    elif p_type == "EMPTY":
        draw_auto.rounded_rectangle([px+8, py+12, px+50, py+40], radius=8, fill=(254, 226, 226), outline=DANGER_RED, width=1)
        draw_auto.text((px+11, py+18), "TRỐNG", font=font_badge, fill=DANGER_RED)
    else: # WRONG
        draw_auto.rounded_rectangle([px+8, py+12, px+50, py+40], radius=8, fill=WARNING_AMBER)
        draw_auto.text((px+15, py+18), "SAI", font=font_btn_sm, fill=(255, 255, 255))
    draw_auto.text((px+18, py+54), f"#{idx+1}", font=font_badge, fill=TEXT_MUTED)

# 3 Real-time Pocket Counters requested by user (D302, D303, D304)
draw_auto.text((35, 410), "THỐNG KÊ CHI TIẾT SỐ VIÊN TRÊN VỈ HIỆN TẠI:", font=font_label, fill=TEXT_MAIN)

# Card D302: OK Pockets
draw_rounded_card(draw_auto, [35, 435, 170, 525], fill=(236, 253, 245), outline=SUCCESS_GREEN)
draw_auto.text((45, 443), "VIÊN ĐẠT (OK)", font=font_label, fill=(4, 120, 87))
draw_auto.text((50, 465), "8 / 10", font=font_led_lg, fill=SUCCESS_GREEN)
draw_auto.text((45, 502), "Thanh ghi: D302", font=font_badge, fill=(4, 120, 87))

# Card D303: Empty Pockets
draw_rounded_card(draw_auto, [180, 435, 320, 525], fill=(254, 242, 242), outline=DANGER_RED)
draw_auto.text((190, 443), "VIÊN THIẾU", font=font_label, fill=(185, 28, 28))
draw_auto.text((220, 465), "1", font=font_led_lg, fill=DANGER_RED)
draw_auto.text((190, 502), "Thanh ghi: D303", font=font_badge, fill=(185, 28, 28))

# Card D304: Wrong Pockets
draw_rounded_card(draw_auto, [330, 435, 465, 525], fill=(254, 243, 199), outline=WARNING_AMBER)
draw_auto.text((340, 443), "VIÊN SAI / VỠ", font=font_label, fill=(180, 83, 9))
draw_auto.text((375, 465), "1", font=font_led_lg, fill=WARNING_AMBER)
draw_auto.text((340, 502), "Thanh ghi: D304", font=font_badge, fill=(180, 83, 9))

# AI Classification Decision Box
draw_rounded_card(draw_auto, [35, 540, 465, 620], fill=(239, 246, 255), outline=(59, 130, 246), width=2)
draw_auto.text((50, 550), "KẾT LUẬN PHÂN LOẠI CỦA AI:", font=font_label, fill=TEXT_MUTED)
draw_auto.text((50, 570), "NG - VỈ THIẾU VIÊN & SAI MÀU", font=font_title, fill=DANGER_RED)
draw_auto.text((50, 598), "HƯỚNG XẢ VÀO: BOX 1 (THIẾU VIÊN)", font=font_btn, fill=(37, 99, 235))

# Conveyor Tracking Data at bottom left
draw_led_display(draw_auto, [35, 650, 240, 690], "TỐC ĐỘ BĂNG TẢI", "2000.00", "mm/min", tag="D58")
draw_led_display(draw_auto, [260, 650, 465, 690], "ENCODER BĂNG TẢI", "581955.5", "pls", tag="D400")

# --- Right Column Top: Shift Production KPI (x: 495 -> 1004, y: 160 -> 410) ---
draw_rounded_card(draw_auto, [495, 160, 1004, 410])
draw_auto.text((510, 172), "TỔNG KẾT NĂNG SUẤT & SẢN LƯỢNG CA CHẠY", font=font_section, fill=TEXT_MAIN)
draw_auto.text((510, 192), "Số liệu kiểm đếm thực tế tích lũy từ PLC & Hệ thống Vision", font=font_subtitle, fill=TEXT_MUTED)

# 3 Massive Metric Badges (D300, D301, Yield %)
# D300: Total OK (PASS)
draw_rounded_card(draw_auto, [510, 220, 655, 335], fill=(236, 253, 245), outline=SUCCESS_GREEN, width=2)
draw_auto.text((525, 230), "TỔNG VỈ ĐẠT (OK)", font=font_label, fill=(4, 120, 87))
draw_auto.text((535, 255), "1,248", font=ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 34), fill=SUCCESS_GREEN)
draw_auto.text((525, 305), "Đạt chuẩn GMP xuất kho", font=font_badge, fill=TEXT_MUTED)
draw_auto.text((525, 318), "Thanh ghi PLC: D300", font=font_badge, fill=(4, 120, 87))

# D301: Total NG (DEFECT)
draw_rounded_card(draw_auto, [670, 220, 815, 335], fill=(254, 242, 242), outline=DANGER_RED, width=2)
draw_auto.text((685, 230), "TỔNG VỈ LỖI (NG)", font=font_label, fill=(185, 28, 28))
draw_auto.text((705, 255), "32", font=ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 34), fill=DANGER_RED)
draw_auto.text((685, 305), "Đã thu hồi vào Box 1-3", font=font_badge, fill=TEXT_MUTED)
draw_auto.text((685, 318), "Thanh ghi PLC: D301", font=font_badge, fill=(185, 28, 28))

# Yield Percentage
draw_rounded_card(draw_auto, [830, 220, 985, 335], fill=(239, 246, 255), outline=PRIMARY_BLUE, width=2)
draw_auto.text((845, 230), "TỶ LỆ ĐẠT (YIELD)", font=font_label, fill=(30, 64, 175))
draw_auto.text((850, 255), "97.5%", font=ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 34), fill=PRIMARY_BLUE)
draw_auto.text((845, 305), "Tiêu chuẩn: > 95%", font=font_badge, fill=TEXT_MUTED)
draw_auto.text((845, 318), "KPI Dây chuyền Đồ án", font=font_badge, fill=(30, 64, 175))

# Sorting Box Breakdown
draw_auto.text((510, 350), "PHÂN BỔ SẢN LƯỢNG VÀO 3 THÙNG CHỨA (SORTING BREAKDOWN):", font=font_label, fill=TEXT_MUTED)
draw_rounded_card(draw_auto, [510, 368, 655, 400], fill=(248, 250, 252), outline=(203, 213, 225))
draw_auto.text((520, 375), "BOX 1 (Thiếu): 18 vỉ", font=font_btn_sm, fill=TEXT_MAIN)

draw_rounded_card(draw_auto, [670, 368, 815, 400], fill=(248, 250, 252), outline=(203, 213, 225))
draw_auto.text((680, 375), "BOX 2 (Sai): 9 vỉ", font=font_btn_sm, fill=TEXT_MAIN)

draw_rounded_card(draw_auto, [830, 368, 985, 400], fill=(248, 250, 252), outline=(203, 213, 225))
draw_auto.text((840, 375), "BOX 3 (Vỡ): 5 vỉ", font=font_btn_sm, fill=TEXT_MAIN)

# --- Right Column Bottom: Operator Control & Realtime Speed (x: 495 -> 1004, y: 422 -> 705) ---
draw_rounded_card(draw_auto, [495, 422, 1004, 705])
draw_auto.text((510, 434), "BẢNG ĐIỀU KHIỂN VẬN HÀNH DÂY CHUYỀN (OPERATOR CONTROL)", font=font_section, fill=TEXT_MAIN)

# Massive Start / Stop Auto Buttons
draw_button(draw_auto, [510, 470, 735, 560], "AUTO START\n(BẬT CHẠY TỰ ĐỘNG)", "M500 / X0", color=SUCCESS_GREEN)
draw_button(draw_auto, [760, 470, 985, 560], "AUTO STOP\n(DỪNG TỰ ĐỘNG)", "M502 / X1", color=DANGER_RED)

# Performance & Tact time stats
draw_rounded_card(draw_auto, [510, 580, 735, 685], fill=(248, 250, 252), outline=(203, 213, 225))
draw_auto.text((525, 592), "THỜI GIAN NHỊP (TACT TIME)", font=font_label, fill=TEXT_MUTED)
draw_auto.text((525, 615), "2.85 giây / vỉ", font=ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 22), fill=PRIMARY_BLUE)
draw_auto.text((525, 655), "Năng suất: ~ 21 vỉ / phút", font=font_btn_sm, fill=SUCCESS_GREEN)

# Reset Stats button & Quick switch to manual
draw_button(draw_auto, [760, 580, 985, 625], "RESET SẢN LƯỢNG CA", "Xóa D300/D301", color=(100, 116, 139))
draw_button(draw_auto, [760, 640, 985, 685], "⚙️ VỀ MÀN HÌNH CHẾ ĐỘ TAY", "Manual Screen", color=(30, 41, 59))

# Save Auto Mockup
auto_out_path = os.path.join(WORKSPACE_DIR, "hmi_auto_screen_redesign.png")
img_auto.save(auto_out_path)
img_auto.save(os.path.join(ARTIFACT_DIR, "hmi_auto_screen_redesign.png"))
print("Auto Mockup Saved!")
