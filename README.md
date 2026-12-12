# Chat2Revenue

Phân tích hội thoại giữa chatbot bán hàng và khách hàng.
Mục tiêu: tìm chỗ bot trả lời chưa tốt trong các tình huống bán hàng, và hiểu vì sao.

Trạng thái: **đang làm**. Hiện mới phân tích bộ dữ liệu công khai.
Chưa có kết quả trên dữ liệu shop thật. Chưa chạy A/B test nào.

## Quy tắc của dự án

Toàn bộ quy tắc nằm trong [CLAUDE.md](CLAUDE.md). Tóm tắt:

- Mọi con số phải đến từ output của code, và phải ghi nguồn.
- Mỗi kết quả phải ghi rõ đến từ loại dữ liệu nào.
- Không gọi dữ liệu sinh là khách hàng thật.
- Không dùng bộ công khai để kết luận về khung giờ hay tỉ lệ chuyển đổi.
- Không viết kết quả A/B test hay mức tăng chuyển đổi khi chưa đo.
- Không commit dữ liệu thô hay API key.

## Ba loại dữ liệu

| Loại | Vị trí | Trạng thái |
| --- | --- | --- |
| Giả lập | `data/` | Chưa có trong repo |
| Công khai | `data/public/` (không commit) | Đã tải và phân tích |
| Shop thật | — | Chưa có |

### Bộ công khai

- Nguồn: [`rescommons/Full-Ecom-Chatbot-Dataset`](https://huggingface.co/datasets/rescommons/Full-Ecom-Chatbot-Dataset) trên Hugging Face.
- Tiếng Anh. Không có dấu thời gian. Không có nhãn mua hàng.
- Gồm 44031 bản ghi từ 6 họ nguồn (nguồn: `src/profile_public.py`).
- Không họ nguồn nào là hội thoại thật giữa khách và shop. Gemini và Bitext là dữ liệu sinh. Amazon và ASOS là văn bản review/catalog được ghép vào prompt dạng template.
- Chi tiết về nguồn gốc, giấy phép và giới hạn: [docs/data_card.md](docs/data_card.md).

**Lưu ý giấy phép:** README của bộ dữ liệu ghi MIT. Nhưng các bộ gốc có điều khoản riêng: Bitext dùng CDLA-Sharing-1.0, ASOS dùng CC-BY-NC-ND-4.0. Phải kiểm tra trước khi dùng thương mại.

## Cấu trúc thư mục

```text
.
├── CLAUDE.md                 Quy tắc của dự án
├── README.md
├── requirements.txt
├── src/
│   ├── profile_public.py     Profile bộ công khai, đối chiếu README với file
│   ├── sample_public.py      Lấy mẫu 600 bản ghi liên quan đến bán hàng
│   ├── bot_as_is.py          System prompt, flow, phân loại lỗi trả lời
│   └── root_cause.py         Số liệu cho phân tích nguyên nhân gốc
├── docs/
│   ├── data_card.md          Nguồn gốc, giấy phép, giới hạn của bộ công khai
│   ├── bot_as_is.md          Mô tả bot hiện tại và các nhóm lỗi
│   ├── root_cause.md         Nguyên nhân gốc của từng nhóm lỗi
│   └── error_labels_40.csv   Nhãn lỗi gắn tay cho 40 bản ghi
└── data/                     Không commit (xem .gitignore)
    └── public/               Bộ công khai và output của các script
```

## Cách chạy

### 1. Cài thư viện

```bash
pip install -r requirements.txt
```

### 2. Tải bộ công khai

```bash
mkdir -p data/public
B=https://huggingface.co/datasets/rescommons/Full-Ecom-Chatbot-Dataset/resolve/main
for f in README.md data/train-00000-of-00001.parquet data/test-00000-of-00001.parquet; do
  curl -sSL --retry 5 --retry-all-errors -o "data/public/$(basename $f)" "$B/$f"
done
sha256sum data/public/*.parquet
```

Checksum mong đợi:

- train: `7df938fc32f4d09cb0829c9e72d1b1f4ccffd86f98d6f0df96271922164db52e`
- test: `1ddde4176db8f1dde7326b61b4ef26f5e41f64be460d7300db0cc019abb2acfb`

### 3. Chạy các script theo thứ tự

```bash
python src/profile_public.py > data/public/profile_output.txt
python src/sample_public.py  > data/public/sample_output.txt
python src/bot_as_is.py      > data/public/bot_as_is_output.txt
python src/root_cause.py     > data/public/root_cause_output.txt
```

- `sample_public.py` tạo `data/public/sample_600.csv`. Seed cố định là 42.
- `bot_as_is.py` và `root_cause.py` cần file `sample_600.csv`.
- Output có chứa bản ghi mẫu, nên được lưu trong `data/public/` và không commit.

## Kết quả đến nay

Tất cả kết quả dưới đây đến từ **bộ công khai**, phần lớn là dữ liệu sinh. Không phải khách hàng thật.

### Bộ dữ liệu ([docs/data_card.md](docs/data_card.md))

- README của dataset không khớp với file ở nhiều chỗ. Ví dụ: số domain, intent_category, ngôn ngữ, và ví dụ code trỏ sang một repo khác.
- Nhãn `response_type=tool_call` của Bitext không đáng tin. 0 % trong số đó có lời gọi hàm thật (nguồn: `src/profile_public.py`).
- `quality_score` được gán theo nguồn, không chấm theo từng bản ghi.

### Mẫu 600 bản ghi bán hàng

- Lọc theo 6 chủ đề: sản phẩm, giá, giao hàng, đổi trả, khuyến mãi, tình trạng hàng.
- Lấy mẫu phân tầng theo họ nguồn × intent_category.
- Chủ đề giá và khuyến mãi có rất ít bản ghi trong mẫu (nguồn: `src/sample_public.py`).

### Bot hiện tại ([docs/bot_as_is.md](docs/bot_as_is.md))

- Cả dataset chỉ có 1 system prompt.
- Gần như mọi bản ghi chỉ có một lượt. Không thấy kết quả hàm, không thấy lượt sau.
- Đã đọc 40 bản ghi có `quality_score` thấp nhất và gom được 4 nhóm lỗi thấy trực tiếp:
  - Bỏ sót yêu cầu của khách.
  - Hành động khác điều khách yêu cầu.
  - Gọi hàm thiếu tham số bắt buộc thay vì hỏi lại.
  - Tham số không khớp context.
- quality_score thấp không có nghĩa là trả lời sai. Hơn một nửa trong 40 bản ghi không có lỗi thấy được (nguồn: `src/bot_as_is.py`).

### Nguyên nhân gốc ([docs/root_cause.md](docs/root_cause.md))

- Tools được cấp theo intent gán sẵn, không theo điều khách thực sự hỏi.
- Không có bước hỏi lại khi thiếu tham số.
- Mã trong context gần như không được dùng khi điền tham số.
- Không chứng minh được câu nào trong system prompt gây ra lỗi. Trường `system` có thể đã được gắn vào sau, không phải prompt sinh ra câu trả lời.

## Việc còn dở

- [ ] Đánh giá bộ gắn nhãn `src/llm_tagger.py` trên bộ công khai. File chưa có trong repo.
- [ ] Đối chiếu nhóm lỗi với mục "Điểm nghẽn" trong báo cáo dữ liệu giả lập (`report.html`). File chưa có trong repo.
- [ ] Đưa dữ liệu giả lập vào `data/` cùng script sinh dữ liệu.
- [ ] Người thứ hai kiểm lại nhãn lỗi trong `docs/error_labels_40.csv`.
- [ ] Lấy mẫu riêng theo chủ đề giá và khuyến mãi.
