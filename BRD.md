# BRD: Chat2Revenue

Tài liệu yêu cầu nghiệp vụ. Bản nháp, đang duyệt từng mục.
Ngày: 2026-12-13.

Ký hiệu nguồn số liệu:

| Mã | Nguồn |
| --- | --- |
| [P1] | `python src/profile_public.py` |
| [P2] | `python src/sample_public.py`, `docs/data_card.md` |
| [P4] | `python src/bot_as_is.py`, `docs/bot_as_is.md` |
| [P5] | `python src/root_cause.py`, `docs/root_cause.md` |
| [P6] | `docs/bot_to_be.md` |
| [P7] | `python src/replay_eval.py` (chưa chạy) |

## 1. Tóm tắt điều hành

1. Mục tiêu: tìm chỗ chatbot bán hàng trả lời chưa tốt, tìm nguyên nhân, và đề xuất thay đổi đo được.
2. Dữ liệu duy nhất đã phân tích là một bộ công khai tiếng Anh gồm 44031 bản ghi [P1]. Bộ này không có hội thoại của khách hàng thật.
3. Trong 40 bản ghi có điểm thấp nhất, toàn bộ do Gemini sinh, 16 bản có lỗi thấy được. Các lỗi gom thành 4 nhóm [P4].
4. Hai nguyên nhân có mức chắc chắn cao. Bot không hỏi lại khi thiếu dữ kiện: 0/1987 lời gọi hàm kèm câu hỏi [P5]. Bot không lấy mã từ context: 94/94 `user_id` không khớp [P5].
5. Đề xuất 5 thay đổi nhỏ (T1–T5). Mỗi thay đổi có cờ bật/tắt và chỉ số bảo vệ riêng [P6].
6. Chưa có kết quả thử nghiệm nào: chưa chạy thử nghiệm ngoại tuyến [P7], chưa chạy A/B. Không có số liệu chuyển đổi.
7. Cần quyết định: cấp dữ liệu hội thoại shop thật, và cấp quyền gọi API để chạy thử nghiệm ngoại tuyến cho T1.

### Mục 1 chưa chứng minh được

- Các lỗi tìm thấy có xảy ra với bot của shop thật hay không. Mọi phát hiện đều đến từ dữ liệu sinh, tiếng Anh.
- Sửa các lỗi này có làm tăng doanh thu hay chuyển đổi hay không. Bộ công khai không có nhãn mua hàng.
- Mức độ phổ biến của từng nhóm lỗi. 40 bản ghi được chọn vì có điểm thấp, không phải mẫu đại diện.

## 2. Bối cảnh và dữ liệu

### 2.1 Bối cảnh

- Shop dùng chatbot để trả lời khách về sản phẩm, giá, giao hàng, đổi trả và khuyến mãi.
- Câu hỏi nghiệp vụ: bot trả lời chưa tốt ở đâu, và vì sao?
- Dự án dự kiến dùng ba loại dữ liệu. Hiện mới có một loại.

| Loại dữ liệu | Mô tả | Tình trạng |
| --- | --- | --- |
| Giả lập | Hội thoại do dự án tự sinh | Chưa có trong repo |
| Công khai | `rescommons/Full-Ecom-Chatbot-Dataset` (Hugging Face) | Đã tải và phân tích |
| Shop thật | Hội thoại khách hàng của shop | Chưa có |

**Mọi kết quả trong BRD này đến từ dữ liệu công khai**, trừ khi có ghi khác.

### 2.2 Bộ công khai

- Kích thước: train 35213 dòng, test 8818 dòng, tổng 44031 dòng, 21 cột [P1].
- Tải ngày 2026-12-12. Checksum sha256 ghi trong `docs/data_card.md`.
- Gồm 6 họ nguồn [P1]:

| Họ nguồn | Bản ghi | Loại dữ liệu |
| --- | --- | --- |
| `amazon_reviews_2023_*` | 23100 | Review có thể thật, ghép vào prompt template. Không phải hội thoại |
| `bitext_customer_support` | 5000 | Dữ liệu sinh (theo mô tả của Bitext) |
| `amazon_meta_2023_*` | 5000 | Mô tả catalog có thể thật, ghép vào prompt template. Không phải hội thoại |
| `bitext_retail_ecom` | 4998 | Dữ liệu sinh (theo mô tả của Bitext) |
| `synthetic_api_generated` | 3933 | Dữ liệu sinh (Gemini) |
| `asos_ecom_dataset` | 2000 | Mô tả catalog có thể thật, ghép vào prompt template. Không phải hội thoại |

**Không họ nguồn nào là hội thoại thật giữa khách và shop** [P2].

### 2.3 Giấy phép

Câu về giấy phép trong README của bộ dữ liệu, trích nguyên văn:

> This dataset is released under the **MIT License**. Individual source data may carry additional terms from their original providers (Amazon, ASOS, Bitext).

Giấy phép trên card Hugging Face của các bộ gốc, kiểm tra ngày 2026-12-12 [P2]:

- Bitext (2 bộ): `cdla-sharing-1.0`.
- ASOS: `cc-by-nc-nd-4.0`. Cấm dùng thương mại, cấm tạo phái sinh.
- Amazon Reviews 2023: card không ghi giấy phép.

Bộ gốc của từng họ nguồn được suy ra từ tên source và định dạng. README của bộ dữ liệu không dẫn link [P2].

### 2.4 Giới hạn của bộ công khai

| Giới hạn | Số liệu | Hệ quả |
| --- | --- | --- |
| Gần như toàn tiếng Anh | `en` 43906, `hi-en` 125 [P1] | Không có tiếng Việt |
| Không có dấu thời gian | Không có cột nào trong 21 cột [P1] | Không kết luận được về khung giờ |
| Không có nhãn mua hàng | Không có cột nào [P1] | Không đo được chuyển đổi |
| Hội thoại ngắn | 512/44031 bản ghi có history (1,16 %) [P1] | Không phân tích được hội thoại dài |
| Nhãn `tool_call` của Bitext sai | 7894 bản ghi, 0,00 % có JSON gọi hàm [P1] | Không dùng làm đáp án chuẩn |
| `quality_score` gán theo nguồn | Ví dụ: `amazon_meta` luôn 0,91, `bitext_retail_ecom` luôn 0,92 [P1] | Không dùng để lọc chất lượng |
| README không khớp file | Domain: README 17, file 22 [P1] | Phải kiểm từ file, không tin README |

### 2.5 Mẫu 600 bản ghi bán hàng

Loại dữ liệu: công khai.

- Bỏ `amazon_reviews_2023`, vì prompt là tiêu đề review chứ không phải câu hỏi của khách.
- Lọc theo 6 chủ đề: sản phẩm, giá, giao hàng, đổi trả, khuyến mãi, tình trạng hàng.
- Tập ứng viên: 12220 bản ghi. Mẫu: 600 bản ghi, 120 bản cho mỗi họ nguồn, seed 42 [P2].
- Thành phần mẫu theo loại dữ liệu [P2]:

| Loại | Bản ghi |
| --- | --- |
| Sinh (Bitext) | 240 |
| Sinh (Gemini) | 120 |
| Prompt template + catalog Amazon | 120 |
| Prompt template + catalog ASOS | 120 |

- Chủ đề giá chỉ có 23 bản ghi trong mẫu, khuyến mãi chỉ có 12 [P2].

### Mục 2 chưa chứng minh được

- Bộ công khai có giống hội thoại của shop thật hay không: ngôn ngữ, ngành hàng, cách khách hỏi.
- Có được phép dùng thương mại hay không. Giấy phép ở mục 2.3 chưa được kiểm tra pháp lý.
- Họ nguồn Bitext là dữ liệu sinh: điều này dựa vào mô tả của Bitext, không kiểm được từ file.
- Mẫu 600 đại diện cho phân bố chủ đề thật. Mẫu chia đều theo họ nguồn, không theo tần suất thật.
