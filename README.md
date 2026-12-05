# Hệ chuyên gia đánh giá mức độ căng thẳng (DASS-21)

Ứng dụng đồ án môn học **Hệ chuyên gia** theo kiến trúc tách biệt 2 tầng:
- **Tầng Tri thức (Backend):** SWI-Prolog (`stress_kb.pl`).
- **Tầng Giao diện & Tích hợp (Frontend):** Python + Streamlit (`app.py`).

## 1. Cấu trúc thư mục

```text
stress_expert_system/
├── app.py              # Giao diện Streamlit, cầu nối PySwip và Mock Mode
├── requirements.txt    # Danh sách thư viện Python cần thiết
├── README.md           # Tài liệu hướng dẫn cài đặt & vận hành
└── stress_kb.pl        # (Đặt vào đây khi nhóm Prolog hoàn thiện)
```

## 2. Yêu cầu cài đặt

1. **Python 3.10+**
2. **SWI-Prolog** (cần thiết khi chạy với `stress_kb.pl` thật):
   - Tải tại: https://www.swi-prolog.org/Download.html
   - Trên Windows: khi cài đặt hãy chọn tùy chọn thêm SWI-Prolog vào biến môi trường `PATH` (hoặc cài bản 64-bit khớp với kiến trúc Python 64-bit).

> **Lưu ý:** Nếu máy chưa cài SWI-Prolog hoặc chưa có file `stress_kb.pl`, ứng dụng sẽ **tự động chuyển sang Chế độ giả lập (Mock Mode)** để bạn có thể chạy thử toàn bộ giao diện ngay lập tức.

## 3. Cài đặt thư viện & Chạy ứng dụng

Mở terminal tại thư mục `stress_expert_system` và chạy các lệnh sau:

```bash
# (Khuyến nghị) Tạo và kích hoạt môi trường ảo
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

# Cài đặt thư viện
pip install -r requirements.txt

# Khởi chạy ứng dụng Streamlit
streamlit run app.py
```

Trình duyệt sẽ tự động mở tại địa chỉ `http://localhost:8501`.

## 4. Hợp đồng dữ liệu (Data Contract) với tầng Prolog (`stress_kb.pl`)

Khi nhóm Prolog bàn giao file `stress_kb.pl`, đặt file vào cùng thư mục với `app.py`. File `stress_kb.pl` cần định nghĩa đúng 3 predicates sau:

1. `stress_level(+Score, -Level).`
   - `Score`: số nguyên từ `0` đến `63`.
   - `Level`: chuỗi/atom mức độ (`'Bình thường'`, `'Nhẹ'`, `'Vừa'`, `'Nặng'`, `'Rất nặng'`).
2. `recommendation(+Level, +Symptom, -Rec).`
   - `Symptom`: một trong các giá trị `'Mất ngủ'`, `'Căng cơ'`, `'Đau đầu'`, `'Mệt mỏi kéo dài'`, `'Hồi hộp / Lo âu'`.
   - `Rec`: từng giải pháp đề xuất (có thể trả về nhiều nghiệm qua backtracking). Nếu không khớp `Symptom` cụ thể, frontend sẽ tự fallback sang truy vấn `recommendation(Level, _, Rec)`.
3. `explain(+Score, +Level, -Reason).`
   - `Reason`: chuỗi giải thích vết suy luận của hệ chuyên gia.
