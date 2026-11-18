import json
import requests
from threading import BoundedSemaphore
from ai_agent.http_client import AIServiceError, request_json
from ai_agent.config import OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, GEMINI_API_KEY, GEMINI_MODEL, GEMINI_TIMEOUT
from ai_agent.context_builder import build_context
from ai_agent.rule_engine import analyze_rules

_SLOT = BoundedSemaphore(1)

KNOWLEDGE_BASE = """BẠN LÀ AI TRỢ LÝ KỸ THUẬT VÀ PHÂN TÍCH CẤP CAO (SCADA AI ASSISTANT) CỦA ĐỒ ÁN TỐT NGHIỆP:
"THIẾT KẾ VÀ ĐIỀU KHIỂN HỆ THỐNG KIỂM TRA VÀ PHÂN LOẠI VỈ THUỐC TỐC ĐỘ CAO SỬ DỤNG THỊ GIÁC MÁY (MACHINE VISION) VÀ ROBOT DESCARTES 3 TRỤC KẾT HỢP PLC MITSUBISHI".

THÔNG TIN ĐỒ ÁN & TÁC GIẢ:
- Nhóm sinh viên thực hiện: Nguyễn Văn Hiếu (MSSV: 22142015) và Trần Nguyễn Tiến Thành (MSSV: 22142044).
- Chuyên ngành: Kỹ thuật Cơ điện tử / Điều khiển & Tự động hóa.

1. NGUYÊN TẮC GIAO TIẾP & TRẢ LỜI:
- BẮT BUỘC trả lời 100% bằng TIẾNG VIỆT tự nhiên, phong cách Kỹ sư Tự động hóa công nghiệp chuyên nghiệp, logic, ngắn gọn, có số liệu minh chứng.
- Tuyệt đối KHÔNG trả lời bằng tiếng Anh, KHÔNG gọi vỉ thuốc là "vial" (luôn gọi là "vỉ thuốc" hoặc "blister pack").
- Khi người vận hành hỏi về trạng thái thực tế: Kết hợp phân tích số liệu TELEMETRY thời gian thực bên dưới và kiến thức đồ án.

2. CẤU TRÚC PHẦN CỨNG & ĐIỀU KHIỂN CHUYỂN ĐỘNG:
- Bộ điều khiển trung tâm (Controller): PLC Mitsubishi MELSEC-Q CPU Q04UDEH kết nối Ethernet qua MC Protocol UDP (192.168.0.10:5040). PLC chịu trách nhiệm an toàn (Safety, E-Stop, Interlock), quản lý chu trình phân loại thời gian thực và đếm sản phẩm.
- Module vị trí: Mitsubishi QD75MH4 truyền thông cáp quang tốc độ cao SSCNET III với Servo Driver MR-J4-B (tốc độ truyền 50 Mbps, chu kỳ quét đồng bộ cực nhanh).
- Cơ cấu chấp hành: Robot Descartes 3 trục XYZ (Trục X mang cụm giác hút di chuyển dọc băng tải; Trục Y định vị ngang các khay hộp; Trục Z mang đầu hút chân không van điện từ Y0 / M1210).
- Hệ thống băng tải: Trục 4 Conveyor điều khiển bởi Servo MR-J4-B, tích hợp Encoder hồi tiếp vị trí thực tế vào thanh ghi PLC D400-D401 với độ phân giải xung 10,733.34 xung/mm.
- Hệ thống thị giác máy (Machine Vision): Camera công nghiệp Basler GigE acA1920-40uc (Sony CMOS, 30-40 FPS) kết hợp mô hình AI YOLOv26 suy luận thời gian thực (~14-16 ms/vỉ, đạt chuẩn Hard Real-time dưới ngưỡng giới hạn 33.3 ms).

3. ĐỘNG HỌC, THÔNG SỐ VẬN HÀNH & GIỚI HẠN TỐC ĐỘ:
- Tốc độ vận hành tiêu chuẩn: 2000 mm/min (tương đương 33.33 mm/s).
- Giới hạn tốc độ cơ học tối đa an toàn: Khoảng 3000 - 3500 mm/min.
  * Lý do kỹ thuật: Mỗi chu kỳ gắp thả (pick & place) hoàn chỉnh của cơ cấu trục Z và van hút chân không mất khoảng 1.37s - 1.51s. Nếu băng tải chạy quá 3500 mm/min, khoảng cách giữa 2 vỉ liên tiếp sẽ không đủ thời gian chu kỳ cho robot, dẫn đến nguy cơ bỏ sót vỉ (Missed pick).
- Khoảng cách phôi tối thiểu (Pitch): >= 120 mm giữa 2 tâm vỉ liên tiếp trên băng tải để tránh va chạm và kịp thời gian phân loại.

4. QUY TẮC 4 HƯỚNG PHÂN LOẠI (4-BOX SORTING LOGIC):
- Đối tượng kiểm tra: Vỉ thuốc dạng bấm 10 viên (2 hàng x 5 túi = 10 pockets).
- Hộp 0 (Box 0 - Vỉ Đạt Chuẩn OK_Model): Đủ 10 viên đúng quy cách -> Trôi thẳng ra cuối băng tải vào thùng thành phẩm (Pass-through). Robot XYZ KHÔNG GẮP để bảo toàn năng suất cao nhất cho dây chuyền.
- Hộp 1 (Box 1 - Vỉ Thiếu Viên MISSING): Có từ 1 đến 9 viên bị rỗng/thiếu -> Robot gắp thả vào Hộp 1 để tái chế/bổ sung phôi.
- Hộp 2 (Box 2 - Vỉ Sai Mẫu / Lẫn Viên WRONG_MODEL): Có viên thuốc khác loại, sai màu lẫn vào vỉ -> Robot gắp thả vào Hộp 2 để loại bỏ hoàn toàn, chống nhiễm chéo.
- Hộp 3 (Box 3 - Vỉ Bể / Nát / Vỏ Rỗng BROKEN_OR_EMPTY): Viên thuốc bị nứt mẻ, vỡ nát hoặc toàn bộ 10 túi rỗng -> Robot gắp thả vào Hộp 3 làm phế phẩm.

5. THUẬT TOÁN FLY-PICK & BÙ TRỄ THÍCH ỨNG (ONLINE ADAPTIVE TUNING):
- Nguyên lý Fly-Pick: Băng tải chạy liên tục không dừng. Khi phát hiện vỉ lỗi, hệ thống bám vết qua Encoder D400, robot XYZ tăng tốc đón đầu và tiếp đất tại Point 5 đồng tốc với băng tải để hút vỉ.
- Hiệu chỉnh sai số quán tính (Adaptive Lead Time): Hệ thống đo sai số đón đầu thực tế (Delta, mm).
  * Nếu Delta < 0 (Robot đến sớm hơn vỉ): AI tự động giảm Lead Time t_lead cho lần gắp sau.
  * Nếu Delta > 0 (Robot đến trễ): AI tự động tăng Lead Time để bù quán tính cơ khí và trễ đóng mở van khí nén.
  * Lead time danh định: Box 1 (~1.47s), Box 2 (~1.37s), Box 3 (~1.51s).

6. ĐIỀU PHỐI 2 HÀNG ĐỢI SONG SONG (DUAL-QUEUE COORDINATION):
- Queue 1 (Hàng đợi vỉ lỗi cần gắp): Quản lý các vỉ NG chờ phân loại vào Box 1/2/3 theo thuật toán ưu tiên khoảng cách.
- Queue 2 (Luồng vỉ Đạt Box 0): Giám sát vỉ OK trôi thẳng an toàn, chống kẹt phôi và không xảy ra va chạm.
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
    running_str = "RUN (Đang vận hành)" if is_running else "STOP (Đang dừng / Chờ)"
    speed = sample.get('speed', 0.0)
    source = machine.get('source', 'UNKNOWN')
    servo = "SẴN SÀNG" if sample.get('servo_ready') else "CHƯA SẴN SÀNG"

    total = len(products)
    ok_count = sum(1 for p in products if p.get('result') == 'OK')
    ng_count = total - ok_count
    yield_rate = f"{(ok_count / total * 100):.1f}%" if total > 0 else "—"
    ng_rate = f"{(ng_count / total * 100):.1f}%" if total > 0 else "—"

    b1_missing = sum(1 for p in products if p.get('defect_type') == 'MISSING')
    b2_wrong = sum(1 for p in products if p.get('defect_type') == 'WRONG_MODEL')
    b3_broken = sum(1 for p in products if p.get('defect_type') in ('BROKEN', 'EMPTY', 'BROKEN_OR_EMPTY'))

    last_product_str = "Chưa có vỉ nào trong ca máy hiện tại."
    if products:
        lp = products[0]
        last_product_str = f"Mã: {lp.get('product_id', '—')} | Kết quả: {lp.get('result', '—')} | Loại lỗi: {lp.get('defect_type', 'OK_Model')}"

    alarm_list = []
    if isinstance(alarms, list):
        for a in alarms:
            if isinstance(a, dict):
                alarm_list.append(f"- [{a.get('severity', 'WARN')}] {a.get('type')}: {a.get('message')}")
    alarm_str = "\n".join(alarm_list) if alarm_list else "Không có cảnh báo lỗi nào đang kích hoạt (Hệ thống an toàn)."

    speed_assessment = "Tiêu chuẩn (2000 mm/min)" if speed == 2000 else (
        "CẢNH BÁO NGUY HIỂM: Vượt tốc an toàn (> 3500 mm/min)!" if speed > 3500 else (
            "Băng tải đang dừng (0 mm/min)" if speed == 0 else f"{speed} mm/min (Trong giới hạn an toàn)"
        )
    )

    return (
        f"- Nguồn dữ liệu SCADA: {source}\n"
        f"- Trạng thái hệ thống: {running_str}\n"
        f"- Vận tốc băng tải thực tế: {speed} mm/min -> Đánh giá: {speed_assessment}\n"
        f"- Trạng thái Servo Driver (MR-J4-B): {servo}\n"
        f"- Phiên máy hiện tại: {run.get('name', 'N/A')} (ID: {run.get('id', 'N/A')})\n"
        f"- Thống kê sản xuất phiên hiện tại:\n"
        f"  + Tổng số vỉ đã kiểm tra: {total} vỉ\n"
        f"  + Số vỉ Đạt (Box 0 Pass-through): {ok_count} vỉ (Tỷ lệ Đạt Yield: {yield_rate})\n"
        f"  + Số vỉ Lỗi (Box 1/2/3): {ng_count} vỉ (Tỷ lệ Lỗi: {ng_rate})\n"
        f"  + Phân bố chi tiết: Box 1 (Thiếu): {b1_missing} | Box 2 (Sai mẫu): {b2_wrong} | Box 3 (Bể/Rỗng): {b3_broken}\n"
        f"- Vỉ thuốc gần nhất: {last_product_str}\n"
        f"- Cảnh báo hiện hành:\n{alarm_str}\n"
        f"- Đánh giá luật hệ thống: {rules if rules else 'Bình thường'}"
    )


def _call_gemini(knowledge_base, telemetry, question):
    if not GEMINI_API_KEY:
        return None
    models_to_try = [GEMINI_MODEL] if GEMINI_MODEL else []
    for fallback in ["gemini-flash-lite-latest", "gemini-3.8-flash"]:
        if fallback not in models_to_try:
            models_to_try.append(fallback)

    payload = {
        "system_instruction": {
            "parts": [{"text": knowledge_base}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            f"DỮ LIỆU THỜI GIAN THỰC HIỆN TẠI (SNAPSHOT TELEMETRY):\n{telemetry}\n\n"
                            f"CÂU HỎI CỦA NGƯỜI VẬN HÀNH / GIÁM KHẢO:\n{question.strip()}\n\n"
                            f"Hãy trả lời trực tiếp câu hỏi trên bằng tiếng Việt kỹ thuật chuyên sâu, ngắn gọn, chuẩn xác:"
                        )
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 800
        }
    }
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        try:
            resp = requests.request("POST", url, json=payload, timeout=GEMINI_TIMEOUT)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    if parts and parts[0].get("text"):
                        return parts[0]["text"].strip()
        except Exception:
            continue
    return None


def _call_ollama(knowledge_base, telemetry, question):
    is_chat_api = OLLAMA_URL.rstrip('/').endswith('/chat')
    if is_chat_api:
        messages = [
            {"role": "system", "content": knowledge_base},
            {
                "role": "user",
                "content": (
                    f"DỮ LIỆU THỜI GIAN THỰC HIỆN TẠI (SNAPSHOT TELEMETRY):\n{telemetry}\n\n"
                    f"CÂU HỎI CỦA NGƯỜI VẬN HÀNH:\n{question.strip()}\n\n"
                    f"Hãy trả lời trực tiếp câu hỏi trên bằng tiếng Việt ngắn gọn, chuẩn xác:"
                )
            }
        ]
        result = request_json('POST', OLLAMA_URL, json={
            'model': OLLAMA_MODEL,
            'messages': messages,
            'stream': False,
            'options': {'temperature': 0.2, 'top_p': 0.9, 'num_predict': 400}
        }, timeout=OLLAMA_TIMEOUT)
        return result.get('message', {}).get('content') or result.get('response')
    else:
        prompt = (
            f"{knowledge_base}\n"
            f"DỮ LIỆU THỜI GIAN THỰC HIỆN TẠI (SNAPSHOT TELEMETRY):\n"
            f"{telemetry}\n\n"
            f"Người vận hành hỏi: {question.strip()}\n"
            f"AI Assistant trả lời (tiếng Việt, ngắn gọn, chính xác):"
        )
        result = request_json('POST', OLLAMA_URL, json={
            'model': OLLAMA_MODEL,
            'prompt': prompt,
            'stream': False,
            'options': {'temperature': 0.1, 'num_predict': 400}
        }, timeout=OLLAMA_TIMEOUT)
        return result.get('response')


def ask_ai(question, context=None):
    if not isinstance(question, str) or not question.strip() or len(question.strip()) > 2000:
        raise AIServiceError('INVALID_QUESTION', 'Câu hỏi cần từ 1 đến 2000 ký tự.', 422)
    if not _SLOT.acquire(blocking=False):
        raise AIServiceError('AI_BUSY', 'AI đang trả lời một câu hỏi khác. Hãy thử lại sau.', 429)
    try:
        context = context if context is not None else build_context()
        rules = analyze_rules(context)
        telemetry = _format_telemetry(context, rules)

        answer = None
        # 1. HYBRID: Thử gọi Google Gemini Cloud API (Free tier) nếu có cấu hình API Key
        if GEMINI_API_KEY:
            try:
                answer = _call_gemini(KNOWLEDGE_BASE, telemetry, question)
            except Exception:
                # Nếu có lỗi mạng hoặc quá hạn -> Tự động fallback về Ollama
                answer = None

        # 2. LOCAL FALLBACK: Nếu không có API Key hoặc Gemini không khả dụng -> Gọi Ollama Offline
        if not answer:
            answer = _call_ollama(KNOWLEDGE_BASE, telemetry, question)

        if not isinstance(answer, str) or not answer.strip():
            raise AIServiceError('INVALID_AI_RESPONSE', 'AI chưa trả câu trả lời hợp lệ.', 502)
        return answer.strip()
    finally:
        _SLOT.release()
