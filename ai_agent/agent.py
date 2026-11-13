import json
from threading import BoundedSemaphore
from ai_agent.http_client import AIServiceError, request_json
from ai_agent.config import OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT
from ai_agent.context_builder import build_context
from ai_agent.rule_engine import analyze_rules

_SLOT = BoundedSemaphore(1)

KNOWLEDGE_BASE = """BẠN LÀ AI TRỢ LÝ KỸ THUẬT (AI ASSISTANT) CỦA HỆ THỐNG KIỂM TRA & PHÂN LOẠI VỈ THUỐC TỐC ĐỘ CAO.
Nhiệm vụ: Giải đáp câu hỏi kỹ thuật về đồ án, giải thích trạng thái vận hành, hỗ trợ kỹ thuật viên và người vận hành.
Quy định: Trả lời bằng tiếng Việt ngắn gọn, chính xác, súc tích, chuyên nghiệp. Không tự bịa đặt số liệu.

1. THÔNG TIN DỰ ÁN & TÁC GIẢ:
- Tên đồ án: Hệ thống kiểm tra và phân loại vỉ thuốc tốc độ cao sử dụng Machine Vision và Robot Cartesian 3 trục kết hợp PLC Mitsubishi (High-Speed Blister Pack Inspection and Sorting System).
- Sinh viên thực hiện: Nguyễn Văn Hiếu (MSSV: 22142015) và Trần Nguyễn Tiến Thành (MSSV: 22142044).

2. THỊ GIÁC MÁY & MÔ HÌNH AI (VISION SYSTEM):
- Mô hình AI: YOLOv26 (Deep Learning Object Detection & Defect Inspection) chạy thời gian thực.
- Camera: Camera công nghiệp Basler acA1920-40uc (GigE Vision), chụp mặt trên vỉ thuốc trên băng chuyền.
- Quy tắc phân loại chi tiết từng hộp (BẮT BUỘC TRẢ LỜI ĐÚNG):
  * VỈ ĐẠT (OK_Model): Đủ 10 viên, đúng loại -> Cho trôi thẳng qua cuối băng tải (Pass-through), robot KHÔNG gắp.
  * HỘP 1 (BOX 1): Chỉ chứa vỉ THIẾU VIÊN (Missing).
  * HỘP 2 (BOX 2): Chỉ chứa vỉ SAI LOẠI VIÊN / LẪN VIÊN KHÁC LOẠI (Wrong type).
  * HỘP 3 (BOX 3): Chỉ chứa vỉ BỂ VIÊN / NÁT VIÊN / VỎ RỖNG (Broken / Empty).

3. KIẾN TRÚC PHẦN CỨNG (HARDWARE ARCHITECTURE):
- PLC: Mitsubishi Electric MELSEC-Q CPU Q04UDEH (tốc độ lệnh 9.5ns, bộ nhớ 40k bước).
- Module điều khiển vị trí chuyển động: Mitsubishi QD75MH4 (4 trục điều khiển qua mạng quang SSCNET III).
- Bộ điều khiển Động cơ Servo: MELSERVO-J4 (MR-J4-B).
- Cơ cấu chấp hành:
  + Robot Descartes 3 trục XYZ (Trục X và Y mang cụm giác hút tốc độ cao; Trục Z mang đầu hút chân không).
  + Trục 4 Băng tải Conveyor: Tốc độ vận hành tiêu chuẩn 2000 mm/min (33.33 mm/s), có Encoder hồi tiếp vị trí nạp vào thanh ghi D400 PLC.
  + Giác hút chân không: Van điện từ Vacuum Solenoid Y0 (kích hoạt bằng cuộn nhớ M1210 trong PLC), sử dụng núm hút silicone 4mm/6mm.
- Tủ điện điều khiển:
  + Card ngõ vào QX42: Nút START màu Xanh tiếp điểm NO chân 1A20 (địa chỉ CPU X50); Nút STOP màu Đỏ tiếp điểm NC chân 1A17 (địa chỉ CPU X53 bắt sườn âm PLF).
  + Card ngõ ra QY42P: Đèn RUN màu Xanh (Y13); Đèn STOP màu Đỏ (Y3); Van giác hút chân không (Y0).
- Màn hình HMI GOT Mitsubishi: Nút M500 (Bật AUTO), M502 (Dừng AUTO), M28 (Bật hút tay), M29 (Nhả hút tay), M30 (Test 1 chu trình gắp độc lập tự về 0).
- Web SCADA: Giám sát toàn diện thời gian thực (Home, Digital Twin, Production, Vision, Events, Alarms, History).

4. NGUYÊN LÝ ĐIỀU KHIỂN & THUẬT TOÁN (CONTROL ALGORITHM):
- Nguyên lý Fly-Pick (Gắp động không dừng băng chuyền): Đồng bộ vị trí thời gian thực giữa Camera và xung Encoder D400.
- Thuật toán tự học bù trễ thời gian bay (Online Adaptive Lead Time t_lead ~ 1.37s - 1.51s): Robot bắn đón đầu vỉ lỗi tại tọa độ Point 5 (X=130mm, Y=57.9mm), hạ Z hút vỉ và chuyển sang Box tương ứng.
- Bộ điều phối 2 hàng đợi (Dual-Queue): Tách riêng vỉ Đạt (trôi thẳng) và vỉ Lỗi (cần gắp), loại bỏ hoàn toàn hiện tượng tắc nghẽn hàng.
"""


def _format_telemetry(context, rules):
    if not isinstance(context, dict):
        return "Không có dữ liệu snapshot."
    machine = context.get('current_machine') or {}
    sample = machine.get('sample') or {}
    run = context.get('run') or {}
    alarms = context.get('active_alarms') or []
    products = context.get('products') or []

    is_running = sample.get('running')
    running_str = "RUN (Đang chạy)" if is_running else "STOP (Đang dừng / Chờ)"
    speed = sample.get('speed', 0.0)
    source = machine.get('source', 'UNKNOWN')
    servo = "SẴN SÀNG" if sample.get('servo_ready') else "CHƯA SẴN SÀNG"

    total = len(products)
    ok_count = sum(1 for p in products if p.get('result') == 'OK')
    ng_count = total - ok_count

    alarm_list = []
    if isinstance(alarms, list):
        for a in alarms:
            if isinstance(a, dict):
                alarm_list.append(f"- {a.get('type')}: {a.get('message')}")
    alarm_str = "\n".join(alarm_list) if alarm_list else "Không có cảnh báo lỗi nào đang kích hoạt."

    return (
        f"- Nguồn dữ liệu: {source}\n"
        f"- Trạng thái máy: {running_str}\n"
        f"- Vận tốc băng tải: {speed} mm/min\n"
        f"- Trạng thái Servo: {servo}\n"
        f"- Phiên vận hành: {run.get('name', 'N/A')} (ID: {run.get('id', 'N/A')})\n"
        f"- Thống kê sản phẩm: Tổng: {total} vỉ, Đạt (OK): {ok_count} vỉ, Lỗi (NG): {ng_count} vỉ\n"
        f"- Cảnh báo hiện hành:\n{alarm_str}\n"
        f"- Đánh giá luật hệ thống: {rules if rules else 'Bình thường'}"
    )


def ask_ai(question, context=None):
    if not isinstance(question, str) or not question.strip() or len(question.strip()) > 2000:
        raise AIServiceError('INVALID_QUESTION', 'Câu hỏi cần từ 1 đến 2000 ký tự.', 422)
    if not _SLOT.acquire(blocking=False):
        raise AIServiceError('AI_BUSY', 'AI đang trả lời một câu hỏi khác. Hãy thử lại sau.', 429)
    try:
        context = context if context is not None else build_context()
        rules = analyze_rules(context)
        telemetry = _format_telemetry(context, rules)

        prompt = (
            f"{KNOWLEDGE_BASE}\n"
            f"DỮ LIỆU THỜI GIAN THỰC HIỆN TẠI (SNAPSHOT TELEMETRY):\n"
            f"{telemetry}\n\n"
            f"Người vận hành hỏi: {question.strip()}\n"
            f"AI Assistant trả lời (tiếng Việt, ngắn gọn, chính xác):"
        )

        result = request_json('POST', OLLAMA_URL, json={
            'model': OLLAMA_MODEL,
            'prompt': prompt,
            'stream': False,
            'options': {'temperature': 0.1, 'num_predict': 350}
        }, timeout=OLLAMA_TIMEOUT)
        answer = result.get('response')
        if not isinstance(answer, str) or not answer.strip():
            raise AIServiceError('INVALID_AI_RESPONSE', 'AI chưa trả câu trả lời hợp lệ.', 502)
        return answer.strip()
    finally:
        _SLOT.release()
