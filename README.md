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

## 6. Lời khuyên theo biểu hiện

Tầng khuyến nghị dùng **suy diễn tiến bằng luật rõ trên các mức trội** của
từng nhóm, lấy trực tiếp `FuzzyResult.memberships`. Độ thuộc không được coi
là xác suất hiệu quả, không nhân trọng số và không lọc bằng ngưỡng tuyệt đối.

### Chọn mức trội

Với mỗi nhóm, tìm `m = max(Thấp, Vừa, Cao)`, rồi giữ mọi mức cách `m` không
quá **1e-9**. So sánh trên giá trị đầy đủ trước khi làm tròn. Đây là dung sai
tuyệt đối để xử lý sai số số thực, không phải ngưỡng lựa chọn lời khuyên.

- Thấp trội: áp dụng luật Thấp, trả danh sách rỗng và ghi nhận luật trong vết suy luận.
- Vừa trội: áp dụng luật Vừa.
- Cao trội: áp dụng luật Cao.
- Thấp/Vừa hòa: áp dụng cả hai; nội dung lấy từ luật Vừa.
- Vừa/Cao hòa: áp dụng cả hai, ghép các lời khuyên theo mã và giữ đủ nguồn gốc.

Dữ liệu phải có đúng ba nhóm, mỗi nhóm đủ ba độ thuộc hữu hạn trong [0, 1],
và ít nhất một độ thuộc lớn hơn 0. Dữ liệu thiếu/sai được báo lỗi, không giả
thành kết quả rỗng. Không yêu cầu tổng độ thuộc bằng 1 vì đó không phải điều
kiện chung của tập mờ.

### Kho nội dung và nguồn tham khảo

| Mã | Nhóm | Nội dung |
|---|---|---|
| TG01 | Khó thư giãn | Dành khoảng nghỉ |
| TG02 | Khó thư giãn | Hoạt động yêu thích |
| TG03 | Khó thư giãn | Hướng chú ý về hiện tại |
| TG04 | Khó thư giãn | Nhận diện suy nghĩ |
| KD01 | Dễ kích động | Nhận diện dấu hiệu |
| KD02 | Dễ kích động | Nhận diện tình huống |
| KD03 | Dễ kích động | Tạm dừng phản hồi |
| KD04 | Dễ kích động | Trao đổi với người tin cậy |
| CT01 | Căng thẳng kéo dài | Xác định ưu tiên |
| CT02 | Căng thẳng kéo dài | Tập trung việc có thể thay đổi |
| CT03 | Căng thẳng kéo dài | Chia nhỏ nhiệm vụ |
| CT04 | Căng thẳng kéo dài | Tìm sự hỗ trợ |

Nội dung đầy đủ nằm trong `advice_kb.py`, mỗi mục có mã, nhóm, tiêu đề, hướng
dẫn thực hiện, thứ tự hiển thị và liên kết nguồn:

- TG01–TG02, CT01–CT04: [NHS — Stress](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/stress/).
- TG03–TG04: [WHO — Doing What Matters in Times of Stress](https://www.who.int/publications/i/item/9789240003927).
- KD01–KD04: [NHS — Anger](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anger/).

Các nguồn hỗ trợ nội dung tự chăm sóc. **Việc gán nội dung vào mức Vừa/Cao
là thiết kế của đồ án, không phải bộ luật do WHO/NHS xác nhận và chưa được
kiểm định lâm sàng.**

### Toàn bộ 9 luật

Điều kiện mỗi luật là mức tương ứng nằm trong tập các mức trội của nhóm.

| Mã luật | Nhóm | Mức | Kết quả |
|---|---|---|---|
| R_TG_LOW | Khó thư giãn | Thấp | Không thêm lời khuyên |
| R_TG_MED | Khó thư giãn | Vừa | TG01, TG02 |
| R_TG_HIGH | Khó thư giãn | Cao | TG01, TG03, TG04 |
| R_KD_LOW | Dễ kích động | Thấp | Không thêm lời khuyên |
| R_KD_MED | Dễ kích động | Vừa | KD01, KD02 |
| R_KD_HIGH | Dễ kích động | Cao | KD01, KD03, KD04 |
| R_CT_LOW | Căng thẳng kéo dài | Thấp | Không thêm lời khuyên |
| R_CT_MED | Căng thẳng kéo dài | Vừa | CT01, CT02 |
| R_CT_HIGH | Căng thẳng kéo dài | Cao | CT01, CT03, CT04 |

Mọi luật khớp đều được áp dụng. Nội dung trùng mã chỉ xuất hiện một lần,
nhưng lưu đủ mọi luật đề xuất. Sắp xếp theo thứ tự biên soạn rồi theo mã,
không phụ thuộc thứ tự khai báo luật. Không cắt thành danh sách top-k.

### Ví dụ và số lượng kết quả

Trung bình **3, 0, 1** lần lượt cho ba nhóm:

| Nhóm | Mức trội | Luật | Kết quả |
|---|---|---|---|
| Khó thư giãn | Cao | R_TG_HIGH | TG01, TG03, TG04 (3 mục) |
| Dễ kích động | Thấp | R_KD_LOW | Rỗng (0 mục) |
| Căng thẳng kéo dài | Vừa | R_CT_MED | CT01, CT02 (2 mục) |

Đầu vào tổng hợp `Thấp = 0, Vừa = 0.5, Cao = 0.5` cho nhóm Khó thư giãn sẽ
chọn cả R_TG_MED và R_TG_HIGH, trả **4 mục** TG01–TG04. TG01 giữ cả hai luật
làm lý do lựa chọn.

Với kho hiện tại, số lượng mỗi nhóm có thể là **0, 2, 3 hoặc 4**, chưa có
trường hợp đúng 1 mục. Bộ suy diễn không áp đặt các số lượng này; thay đổi
kho nội dung/luật có thể thay đổi số kết quả.

**Lưu ý về trường hợp hòa:** ba câu có điểm nguyên 0–3 tạo ra trung bình
cách nhau 1/3. Các điểm hòa 0,75 và 2,25 không đạt được từ bảng hỏi hiện tại.
Vì vậy đầu vào thực tế hiện cho 0, 2 hoặc 3 mục; trường hợp 4 mục được hỗ trợ
và kiểm thử bằng dữ liệu tổng hợp để phục vụ việc mở rộng bảng hỏi sau này.

### Giao diện và giới hạn

Sau khi gửi khảo sát, giao diện hiển thị **điểm stress, kết luận và đầy đủ lời
khuyên theo từng nhóm trước**. Phần **Giải thích kết quả** nằm phía sau, gồm
trung bình, mờ hóa, kích hoạt luật, tổng hợp, giải mờ và giải thích lựa chọn
lời khuyên. Các đồ thị vẫn nằm trực tiếp trong bước mờ hóa và tổng hợp.
Phần giải thích lời khuyên có ba độ thuộc, giá trị lớn nhất, mọi luật đã áp
dụng và liên kết giữa lời khuyên với các luật đề xuất. Có thể xem toàn bộ
9 luật trong phần mở rộng ở cuối trang, kể cả trước khi trả lời khảo sát.

Kết quả rỗng được mô tả là chưa có lời khuyên bổ sung được chọn theo bộ luật,
**không có nghĩa là không cần hỗ trợ**. Tầng chọn lời khuyên chỉ xét biểu hiện
tương ứng, không dùng mức stress tổng thể làm điều kiện lựa chọn.

Cách chọn mức trội bỏ qua các mức có độ thuộc nhỏ hơn. Khi vượt ranh giới
giữa hai mức, danh sách có thể thay đổi đột ngột; đây là đặc tính của quy tắc
lựa chọn, không phải một hệ suy luận mờ liên tục cho mức phù hợp lời khuyên.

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
- `advice_kb.py`: 12 nội dung có nguồn tham khảo và 9 luật chọn lời khuyên.
- `advice_engine.py`: chọn mức trội, suy diễn luật, gộp trùng và giải thích.
- `app.py`: giao diện, vết suy luận, đồ thị và kết luận.
- `stress_kb.pl`: cơ sở luật Prolog của phiên bản cũ, không dùng trong mô hình mới.
- `tests/`: kiểm tra điểm trung bình, các luật, phép min/max, trọng tâm, ranh giới
  kết luận và toàn bộ 1.000 bộ điểm trung bình có thể có; kiểm tra lời khuyên,
  trường hợp hòa, gộp trùng, tính độc lập từng nhóm và giao diện bước 6.

```bash
python3 -m unittest discover -s tests -v
```
