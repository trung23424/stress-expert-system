# Hệ chuyên gia đánh giá stress bằng logic mờ

Ứng dụng Streamlit phục vụ đồ án Hệ chuyên gia, dùng hệ suy luận **Mamdani**
thuần Python để kết luận một trong năm mức: **Bình thường, Nhẹ, Vừa, Nặng,
Rất nặng**. Không yêu cầu SWI-Prolog hoặc thư viện fuzzy bên ngoài.

Bộ câu hỏi, hàm thuộc và bộ luật tự xây dựng cho đồ án, chưa được kiểm định
lâm sàng. Chỉ số của mô hình không phải điểm DASS-21 chuẩn hóa và kết quả
không thay thế chẩn đoán chuyên môn.

## 1. Bảng hỏi và trung bình từng biểu hiện

Người dùng trả lời về tình trạng **trong 1 tuần qua**, gồm 9 câu chia thành 3 nhóm:

| Nhóm | Nội dung câu hỏi |
|---|---|
| Khó thư giãn | Khó thả lỏng khi nghỉ; khó ngừng nghĩ về công việc/việc học lúc nghỉ; khó thoải mái khi làm điều yêu thích |
| Dễ kích động | Dễ cáu vì chuyện nhỏ; mất kiên nhẫn khi chờ; phản ứng gay gắt khi việc không như ý |
| Căng thẳng kéo dài | Căng thẳng ở nhiều thời điểm trong ngày; còn căng sau khi việc gây áp lực kết thúc; lặp lại nhiều ngày |

Mỗi câu chọn một điểm:

- **0:** Không đúng.
- **1:** Đúng một phần.
- **2:** Đúng phần lớn.
- **3:** Hoàn toàn đúng.

Mỗi nhóm có 3 câu với trọng số bằng nhau:

```text
Điểm trung bình nhóm = (Điểm câu 1 + Điểm câu 2 + Điểm câu 3) / 3
```

Ứng dụng yêu cầu trả lời đủ cả 9 câu. Không coi câu bỏ trống là 0 điểm.
Giữ nguyên độ chính xác trong tính toán; chỉ làm tròn khi hiển thị.

## 2. Mờ hóa

Mỗi điểm trung bình x thuộc [0, 3] được mờ hóa bằng cùng bộ hàm:

```text
Thấp(x) = max(0, 1 - x/1.5)
Vừa(x)  = max(0, 1 - abs(x - 1.5)/1.5)
Cao(x)  = max(0, (x - 1.5)/1.5)
```

Độ thuộc trong [0, 1] không phải xác suất. Ví dụ x = 2 có độ thuộc Vừa = 2/3,
Cao = 1/3, Thấp = 0.

## 3. Bộ 27 luật và mức kích hoạt

Ba đầu vào theo thứ tự: **Khó thư giãn, Dễ kích động, Căng thẳng kéo dài**.
Mỗi đầu vào có ba tập Thấp/Vừa/Cao nên có 27 tổ hợp, mỗi tổ hợp có đúng một luật.
Ba nhóm có vai trò như nhau trong bộ luật ban đầu.

Để khai báo gọn, gán chỉ số tập Thấp = 0, Vừa = 1, Cao = 2, rồi ánh xạ tổng
chỉ số của ba điều kiện theo bảng dưới. Đây chỉ là cách xây dựng bảng luật;
**không cộng điểm khảo sát rồi phân loại trực tiếp**.

| Tổng chỉ số các tập trong điều kiện luật | Kết luận luật |
|---|---|
| 0 | Bình thường |
| 1 | Nhẹ |
| 2 hoặc 3 | Vừa |
| 4 hoặc 5 | Nặng |
| 6 | Rất nặng |

Ví dụ: NẾU Khó thư giãn Cao VÀ Dễ kích động Vừa VÀ Căng thẳng kéo dài Cao
THÌ Stress Nặng.

Mức kích hoạt mỗi luật = **min** ba độ thuộc điều kiện. Mọi luật có mức kích
hoạt > 0 đều đóng góp, không đặt thêm ngưỡng lọc. Các luật cùng kết luận được
kết hợp bằng **max**, không cộng các mức kích hoạt.

## 4. Đầu ra Mamdani và giải mờ

Miền đầu ra z thuộc [0, 100]. Năm hàm thuộc tam giác có tâm tại:

| Mức | Tâm c |
|---|---:|
| Bình thường | 0 |
| Nhẹ | 25 |
| Vừa | 50 |
| Nặng | 75 |
| Rất nặng | 100 |

```text
mu_mức(z) = max(0, 1 - abs(z - c)/25)
```

Hai hàm ở đầu miền là nửa tam giác (hàm vai). Cắt mỗi hàm đầu ra tại mức kích
hoạt tương ứng bằng min; ghép các vùng đã cắt bằng max:

```text
mu_out(z) = max_mức(min(kích_hoạt_mức, mu_mức(z)))
Chỉ số = integral(z * mu_out(z)) / integral(mu_out(z))
```

Tính diện tích và mômen của đường tuyến tính từng đoạn trên lưới bước **0,1**.
Đây là xấp xỉ số của trọng tâm vùng tổng hợp, không phải trung bình trọng số
các đỉnh, và không chọn riêng luật mạnh nhất.

Vì dùng trọng tâm, khi chỉ có Bình thường kích hoạt hoàn toàn, chỉ số là
khoảng **8,33**, không phải 0; tương tự chỉ Rất nặng là khoảng **91,67**, không
phải 100. Hai trường hợp vẫn kết luận Bình thường và Rất nặng tương ứng.

## 5. Nhãn kết luận

Chọn hàm thuộc đầu ra có độ thuộc lớn nhất **tại điểm giải mờ**. Nếu bằng nhau,
chọn mức cao hơn (so sánh độ thuộc với 12 chữ số thập phân để xử lý sai số số thực).
Quy tắc tương đương các khoảng sau, không dùng các ngưỡng điểm DASS cũ:

| Chỉ số chưa làm tròn | Kết luận |
|---|---|
| [0; 12,5) | Bình thường |
| [12,5; 37,5) | Nhẹ |
| [37,5; 62,5) | Vừa |
| [62,5; 87,5) | Nặng |
| [87,5; 100] | Rất nặng |

Độ thuộc tại điểm giải mờ khác với mức kích hoạt của luật. Giao diện hiển thị
riêng các đại lượng này để có thể kiểm tra kết luận.

Các đồ thị hiển thị trực tiếp tại từng bước:

- **Mờ hóa:** ba đồ thị riêng cho ba biểu hiện, gồm đường đứng tại điểm trung
  bình thực tế, giao điểm với các hàm thuộc và đường ngang chiếu lên trục độ thuộc.
- **Tổng hợp:** năm đồ thị riêng cho năm mức, mỗi đồ thị có hàm gốc, mức cắt α
  và vùng sau cắt. Đồ thị cuối ghép các vùng bằng max và đánh dấu trọng tâm.

### Ví dụ

Trung bình ba nhóm lần lượt **2, 1, 3**:

| Điều kiện luật theo thứ tự ba nhóm | Kết luận | Kích hoạt |
|---|---|---:|
| Vừa, Thấp, Cao | Vừa | 1/3 |
| Vừa, Vừa, Cao | Nặng | 2/3 |
| Cao, Thấp, Cao | Nặng | 1/3 |
| Cao, Vừa, Cao | Nặng | 1/3 |

Tổng hợp: Vừa = 1/3, Nặng = 2/3, các mức khác = 0.
Giải mờ cho chỉ số khoảng **65,91/100**, kết luận **Nặng**.

### Giới hạn mô hình

Bộ luật không giảm mức khi tăng một điều kiện từ Thấp → Vừa → Cao.
Tuy nhiên phép min/max và giải mờ trọng tâm không bảo đảm **chỉ số số học**
tăng tại mọi điểm trung gian: chỉ số có thể giảm nhẹ khi một đầu vào tăng.
Kiểm thử trên toàn bộ 1.000 bộ trung bình có thể đạt được với bảng hỏi hiện tại
cho thấy **nhãn kết luận không giảm** khi tăng một đầu vào và giữ hai đầu vào
còn lại cố định. Đây không phải bằng chứng cho mọi điểm đầu vào liên tục hoặc
cho một phiên bản bảng hỏi/bộ luật khác.

## Chạy ứng dụng

Cần Python **3.10+**:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Trên Windows PowerShell, kích hoạt môi trường bằng `.venv\Scripts\Activate.ps1`.
Mở <http://localhost:8501>. Dừng bằng **Ctrl+C**.

## Các tệp chính và kiểm thử

- `questionnaire.py`: câu hỏi, nhóm biểu hiện và tính trung bình.
- `fuzzy_engine.py`: hàm thuộc, 27 luật, mức kích hoạt, tổng hợp và giải mờ.
- `fuzzy_charts.py`: đồ thị đầu vào, các vùng đầu ra sau cắt và vùng tổng hợp.
- `app.py`: giao diện, vết suy luận, đồ thị và kết luận.
- `stress_kb.pl`: cơ sở luật Prolog của phiên bản cũ, không dùng trong mô hình mới.
- `tests/`: kiểm tra điểm trung bình, các luật, phép min/max, trọng tâm, ranh giới
  kết luận và toàn bộ 1.000 bộ điểm trung bình có thể có.

```bash
python3 -m unittest discover -s tests -v
```
