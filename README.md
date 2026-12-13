# Chat2Revenue

Phân tích câu trả lời của chatbot bán hàng để tìm chỗ trả lời chưa tốt và nguyên nhân.
Hiện mới phân tích một bộ công khai tiếng Anh, `rescommons/Full-Ecom-Chatbot-Dataset`: 44031 bản ghi (nguồn: `src/profile_public.py`).
Mọi phát hiện lỗi đến từ 3933 bản ghi do Gemini sinh trong bộ này (nguồn: `src/profile_public.py`, `src/root_cause.py`).
Đã đề xuất 5 thay đổi cho prompt và tools (T1–T5, `docs/bot_to_be.md`). Chưa thay đổi nào được chạy hay đo.
Chưa có dữ liệu shop thật. Chưa có dữ liệu giả lập. Chưa chạy A/B test.

## Cách chạy lại

Cần Python 3 và Git Bash (hoặc shell POSIX). Chạy ở thư mục gốc của dự án.

```bash
# 1. Cài thư viện
pip install -r requirements.txt

# 2. Tải bộ công khai vào data/public/ và kiểm checksum
mkdir -p data/public && \
B=https://huggingface.co/datasets/rescommons/Full-Ecom-Chatbot-Dataset/resolve/main && \
for f in README.md data/train-00000-of-00001.parquet data/test-00000-of-00001.parquet; do
  curl -fsSL --retry 5 --retry-all-errors -o "data/public/$(basename $f)" "$B/$f"
done && \
printf '%s  %s\n' \
  7df938fc32f4d09cb0829c9e72d1b1f4ccffd86f98d6f0df96271922164db52e data/public/train-00000-of-00001.parquet \
  1ddde4176db8f1dde7326b61b4ef26f5e41f64be460d7300db0cc019abb2acfb data/public/test-00000-of-00001.parquet \
  | sha256sum -c -

# 3. Chạy 4 script phân tích theo thứ tự
python src/profile_public.py > data/public/profile_output.txt && \
python src/sample_public.py  > data/public/sample_output.txt && \
python src/bot_as_is.py      > data/public/bot_as_is_output.txt && \
python src/root_cause.py     > data/public/root_cause_output.txt
```

Ghi chú:

- Lệnh 2 phải in `OK` cho cả hai file parquet. Nếu không, số liệu sẽ khác với tài liệu.
- `sample_public.py` tạo `data/public/sample_600.csv` với seed 42. `bot_as_is.py` và `root_cause.py` cần file này.
- Output có chứa bản ghi mẫu, nên nằm trong `data/public/` và không được commit.
- `src/replay_eval.py` không nằm trong 3 lệnh trên. Script này gọi API Anthropic và tốn phí. Cần đặt biến môi trường `ANTHROPIC_API_KEY`. Thư viện `anthropic` trong `requirements.txt` chỉ dùng cho script này. Chạy `python src/replay_eval.py --plan` để xem bản ghi được chọn mà không gọi API.

## Cấu trúc thư mục

```text
.
├── README.md
├── CLAUDE.md                 Quy tắc của dự án: nguồn số liệu, loại dữ liệu, bảo mật
├── BRD.md                    Tài liệu yêu cầu nghiệp vụ (bản nháp)
├── requirements.txt
├── src/
│   ├── profile_public.py     Profile bộ công khai, đối chiếu README của bộ với file
│   ├── sample_public.py      Lấy mẫu 600 bản ghi liên quan đến bán hàng
│   ├── bot_as_is.py          System prompt, flow, phân loại lỗi trên 40 bản ghi
│   ├── root_cause.py         Số liệu cho phân tích nguyên nhân gốc
│   └── replay_eval.py        So prompt cũ và mới, chấm bằng model khác. Chưa chạy
├── docs/
│   ├── data_card.md          Nguồn gốc, giấy phép, giới hạn của bộ công khai
│   ├── bot_as_is.md          Bot trong bộ công khai và 4 nhóm lỗi
│   ├── root_cause.md         Nguyên nhân gốc của từng nhóm lỗi
│   ├── bot_to_be.md          5 thay đổi đề xuất: giả thuyết và kế hoạch đo
│   └── error_labels_40.csv   Nhãn lỗi gắn tay cho 40 bản ghi
└── data/                     Không commit (xem .gitignore)
    └── public/               Bộ công khai, output của script, replay_cache/
```

## Giới hạn

### Loại dữ liệu đã dùng

Dự án chỉ dùng **một** loại dữ liệu: bộ công khai.

| Loại | Tình trạng |
| --- | --- |
| Công khai (`rescommons/Full-Ecom-Chatbot-Dataset`) | Đã dùng. Tiếng Anh. Một phần do mô hình sinh |
| Giả lập (do dự án tự sinh) | Chưa có. `data/` chỉ có `data/public/` |
| Shop thật | Chưa có |

Không bản ghi nào là hội thoại thật giữa khách và shop. Thành phần bộ công khai (nguồn: `src/profile_public.py`, mục 6):

| Họ nguồn | Bản ghi | Loại |
| --- | --- | --- |
| `amazon_reviews_2023_*` | 23100 | Review Amazon ghép vào prompt template. Không phải hội thoại |
| `bitext_customer_support` | 5000 | Dữ liệu sinh, theo mô tả của Bitext |
| `amazon_meta_2023_*` | 5000 | Mô tả catalog Amazon ghép vào prompt template. Không phải hội thoại |
| `bitext_retail_ecom` | 4998 | Dữ liệu sinh, theo mô tả của Bitext |
| `synthetic_api_generated` | 3933 | Dữ liệu sinh bằng Gemini |
| `asos_ecom_dataset` | 2000 | Mô tả catalog ASOS ghép vào prompt template. Không phải hội thoại |

### Giới hạn của kết quả

- "Bot" trong tài liệu là câu trả lời mẫu có sẵn trong bộ công khai. Đó không phải bot của shop.
- Bộ công khai không có dấu thời gian và không có nhãn mua hàng. Không dùng nó để kết luận về khung giờ hay tỉ lệ chuyển đổi.
- Chỉ có `en` (43906) và `hi-en` (125). Không có tiếng Việt (nguồn: `src/profile_public.py`).
- Chỉ 512/44031 bản ghi có lịch sử hội thoại (nguồn: `src/profile_public.py`). Không phân tích được hội thoại dài.
- 40 bản ghi đọc tay là 40 bản có `quality_score` thấp nhất **trong mẫu 600**, tách hòa theo `id`. Cả 40 đều do Gemini sinh, 38/40 là lời gọi hàm (nguồn: `src/bot_as_is.py`). Mẫu này không đại diện cho toàn bộ dữ liệu.
- Nhãn lỗi nhóm A và B do một người gắn. Chưa có người thứ hai kiểm lại.
- Các nguyên nhân trong `docs/root_cause.md` là quan sát trên dữ liệu, chưa phải quan hệ nhân quả:
  - 725/1987 lời gọi hàm thiếu tham số bắt buộc. Trong đó `log_complaint` thiếu 379/379 và `escalate_to_agent` thiếu 97/97, nên schema có thể sai (nguồn: `src/root_cause.py`).
  - 94/94 `user_id` và 301/302 `sku` không khớp context (nguồn: `src/root_cause.py`). Context có thể đã được ghép vào sau khi response được sinh.
- Chưa chạy thử nghiệm nào. `replay_eval.py` chưa chạy. Chưa có A/B test. Chưa có số liệu chuyển đổi.

### Giấy phép

README của bộ công khai ghi MIT. Các bộ gốc có điều khoản riêng (kiểm trên Hugging Face ngày 2026-12-12, xem `docs/data_card.md`):

- Bitext: CDLA-Sharing-1.0. Phát hành lại dữ liệu lấy từ Bitext phải giữ cùng giấy phép.
- ASOS: CC-BY-NC-ND-4.0, cấm dùng thương mại. Mẫu 600 có 120 bản ghi ASOS (nguồn: `src/sample_public.py`).
- Amazon Reviews 2023: card không ghi giấy phép. Coi như chỉ dùng cho nghiên cứu.
- Output Gemini: chưa kiểm điều khoản.

Chưa kiểm tra pháp lý. Không dùng bộ này cho mục đích thương mại trước khi kiểm.
