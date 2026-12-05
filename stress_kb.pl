:- encoding(utf8).
% ==============================================================================
% CƠ SỞ TRI THỨC HỆ CHUYÊN GIA ĐÁNH GIÁ MỨC ĐỘ CĂNG THẲNG (DASS-21)
% Tệp: stress_kb.pl
% Hợp đồng dữ liệu (Data Contract) với tầng giao diện Python/Streamlit:
%   1. stress_level(+Score, -Level).
%   2. recommendation(+Level, +Symptom, -Rec).
%   3. explain(+Score, +Level, -Reason).
% ==============================================================================

% ------------------------------------------------------------------------------
% 1. LUẬT PHÂN LOẠI MỨC ĐỘ CĂNG THẲNG (Thang điểm tổng 21 câu: 0 - 63)
%    - 0  .. 14 : Bình thường
%    - 15 .. 18 : Nhẹ
%    - 19 .. 25 : Vừa
%    - 26 .. 33 : Nặng
%    - 34 .. 63 : Rất nặng
% ------------------------------------------------------------------------------

score_range('Bình thường', '0 - 14').
score_range('Nhẹ', '15 - 18').
score_range('Vừa', '19 - 25').
score_range('Nặng', '26 - 33').
score_range('Rất nặng', '34 - 63').

stress_level(Score, 'Bình thường') :-
    Score >= 0, Score =< 14, !.
stress_level(Score, 'Nhẹ') :-
    Score >= 15, Score =< 18, !.
stress_level(Score, 'Vừa') :-
    Score >= 19, Score =< 25, !.
stress_level(Score, 'Nặng') :-
    Score >= 26, Score =< 33, !.
stress_level(Score, 'Rất nặng') :-
    Score >= 34, Score =< 63, !.

% ------------------------------------------------------------------------------
% 2. CƠ SỞ TRI THỨC KHUYẾN NGHỊ THEO TRIỆU CHỨNG & MỨC ĐỘ
% ------------------------------------------------------------------------------

% --- Khuyến nghị chuyên biệt theo từng triệu chứng ---
symptom_advice('Mất ngủ',
    'Thiết lập giờ ngủ cố định và tránh màn hình điện tử ít nhất 45 phút trước khi ngủ.').
symptom_advice('Mất ngủ',
    'Thử ngâm chân nước ấm hoặc uống trà hoa cúc không caffeine vào buổi tối.').

symptom_advice('Căng cơ',
    'Thực hiện bài tập giãn cơ cổ - vai - gáy nhẹ nhàng mỗi 2 giờ làm việc.').
symptom_advice('Căng cơ',
    'Chườm ấm vùng cơ bị co cứng hoặc tắm nước ấm để tăng lưu thông máu.').

symptom_advice('Đau đầu',
    'Áp dụng quy tắc 20-20-20 để thư giãn mắt và điều chỉnh ánh sáng phòng làm việc dịu nhẹ.').
symptom_advice('Đau đầu',
    'Uống đủ nước, xoa bóp nhẹ vùng thái dương và nghỉ ngơi ở không gian yên tĩnh.').

symptom_advice('Mệt mỏi kéo dài',
    'Bổ sung đủ nước, vitamin nhóm B và chất đạm trong bữa ăn hằng ngày.').
symptom_advice('Mệt mỏi kéo dài',
    'Chia nhỏ mục tiêu công việc trong ngày thành từng bước ngắn để tránh kiệt sức.').

symptom_advice('Hồi hộp / Lo âu',
    'Áp dụng kỹ thuật tiếp đất 5-4-3-2-1 để ổn định tâm trí khi xuất hiện cơn lo âu.').
symptom_advice('Hồi hộp / Lo âu',
    'Thực hành thở chậm: hít vào 4 giây, giữ 2 giây, thở ra nhẹ nhàng 6 giây.').

% --- Khuyến nghị nền theo 5 mức độ căng thẳng ---
level_advice('Bình thường',
    'Duy trì nhịp sinh hoạt điều độ và ngủ đủ 7-8 giờ mỗi đêm.').
level_advice('Bình thường',
    'Tập thể dục nhẹ nhàng 20-30 phút mỗi ngày (đi bộ, đạp xe, giãn cơ).').
level_advice('Bình thường',
    'Dành thời gian cho sở thích cá nhân và kết nối tích cực với bạn bè, gia đình.').

level_advice('Nhẹ',
    'Thực hành bài tập hít thở sâu 4-7-8 từ 5-10 phút mỗi ngày để điều hòa thần kinh.').
level_advice('Nhẹ',
    'Sắp xếp thời gian biểu hợp lý, làm việc theo chu kỳ Pomodoro (25 phút làm - 5 phút nghỉ).').
level_advice('Nhẹ',
    'Hạn chế caffeine (cà phê, trà đặc) vào buổi chiều và tối.').

level_advice('Vừa',
    'Thực hành thiền chánh niệm (Mindfulness) hoặc yoga 15-20 phút mỗi ngày.').
level_advice('Vừa',
    'Viết nhật ký cảm xúc để nhận diện nguyên nhân gây áp lực và giải tỏa tâm lý.').
level_advice('Vừa',
    'Giảm tải tạm thời các đầu việc không khẩn cấp và chia sẻ với người tin cậy.').

level_advice('Nặng',
    'Ưu tiên phục hồi tinh thần, tạm gác các tác nhân gây căng thẳng chưa cấp bách.').
level_advice('Nặng',
    'Áp dụng kỹ thuật thư giãn cơ bắp tiến triển (PMR) trước khi đi ngủ.').
level_advice('Nặng',
    'Chủ động trao đổi với chuyên viên tâm lý học đường hoặc bác sĩ chuyên khoa để được hỗ trợ.').

level_advice('Rất nặng',
    'Liên hệ sớm với bác sĩ tâm thần hoặc chuyên gia tâm lý lâm sàng để được thăm khám chuyên sâu.').
level_advice('Rất nặng',
    'Chia sẻ tình trạng hiện tại với người thân/gia đình để có sự đồng hành và hỗ trợ kịp thời.').
level_advice('Rất nặng',
    'Không tự ý sử dụng thuốc an thần hoặc chất kích thích khi chưa có chỉ định y khoa.').

% Luật tổng hợp: Trả về lời khuyên theo triệu chứng (nếu có) và lời khuyên theo mức độ.
recommendation(_Level, Symptom, Rec) :-
    nonvar(Symptom),
    symptom_advice(Symptom, Rec).
recommendation(Level, _, Rec) :-
    level_advice(Level, Rec).

% ------------------------------------------------------------------------------
% 3. BỘ GIẢI THÍCH SUY LUẬN (EXPLANATION FACILITY)
% ------------------------------------------------------------------------------

explain(Score, Level, Reason) :-
    score_range(Level, Range),
    format(atom(Reason),
        '[Suy luận từ SWI-Prolog]~n1. Luật stress_level/2: Tổng điểm DASS-21 đạt ~w/63, nằm trong ngưỡng [~w] => Kết luận mức độ: ~w.~n2. Luật recommendation/3: Hệ thống đối chiếu mức độ "~w" kết hợp với triệu chứng đi kèm để trích xuất các giải pháp thư giãn phù hợp từ cơ sở tri thức.',
        [Score, Range, Level, Level]), !.

explain(Score, Level, Reason) :-
    format(atom(Reason),
        '[Suy luận từ SWI-Prolog] Tổng điểm khảo sát đạt ~w/63, tương ứng mức độ "~w" theo tập luật trong stress_kb.pl.',
        [Score, Level]).
