# Data card: Full-Ecom-Chatbot-Dataset (bộ công khai)

Loại dữ liệu: **công khai**. Tiếng Anh. Một phần do mô hình sinh.
Đây không phải hội thoại của khách hàng thật.

Ký hiệu nguồn số liệu dùng trong tài liệu này:

- `[P]` = output của `python src/profile_public.py`. Mục số ghi kèm.
- `[S]` = output của `python src/sample_public.py`. Mục số ghi kèm.
- `[HF]` = API Hugging Face, kiểm tra ngày 2026-12-12.

## 1. Thông tin chung

| Mục | Giá trị |
| --- | --- |
| Repo | `rescommons/Full-Ecom-Chatbot-Dataset` trên Hugging Face |
| Ngày tải | 2026-12-12 |
| File | `data/train-00000-of-00001.parquet`, `data/test-00000-of-00001.parquet` [HF] |
| sha256 train | `7df938fc32f4d09cb0829c9e72d1b1f4ccffd86f98d6f0df96271922164db52e` |
| sha256 test | `1ddde4176db8f1dde7326b61b4ef26f5e41f64be460d7300db0cc019abb2acfb` |
| Số dòng | train 35213, test 8818, tổng 44031 [P mục 1] |
| Số cột | 21 [P mục 1] |
| Lưu tại | `data/public/` (không commit) |

Chú ý: ví dụ `load_dataset` trong README trỏ sang repo khác (`V1rtucious/ecom-chatbot-train-data`) [P mục 6].
Hãy tải theo tên repo ở bảng trên.

## 2. Nguồn gốc từng source

README gom 47 giá trị `source` thành 6 họ nguồn [P mục 2].
README không dẫn link tới bộ gốc.
Cột "Bộ gốc" dưới đây là suy luận từ tên source và định dạng dữ liệu.

| Họ nguồn | Bản ghi | annotator | Bộ gốc (suy luận) | Cách tạo prompt / response | Đánh giá |
| --- | --- | --- | --- | --- | --- |
| `synthetic_api_generated` | 3933 | `gemini_synthetic` | Sinh bằng Gemini | Prompt và response đều do mô hình sinh | **Dữ liệu sinh** |
| `bitext_customer_support` | 5000 | `bitext` | `bitext/Bitext-customer-support-llm-chatbot-training-dataset` | Prompt và response từ Bitext | **Dữ liệu sinh** (theo mô tả của Bitext) |
| `bitext_retail_ecom` | 4998 | `bitext` | `bitext/Bitext-retail-ecommerce-llm-chatbot-training-dataset` | Prompt và response từ Bitext | **Dữ liệu sinh** (theo mô tả của Bitext) |
| `amazon_reviews_2023_*` (33 source) | 23100 | `amazon_user` | `McAuley-Lab/Amazon-Reviews-2023` (review) | Prompt = "Tell me about this product: " + tiêu đề review. Response = nội dung review | Văn bản review có thể thật. Không phải hội thoại |
| `amazon_meta_2023_*` (10 source) | 5000 | `amazon_catalog` | `McAuley-Lab/Amazon-Reviews-2023` (metadata) | Prompt template ("Tell me about:", "I need more of", "Show me something similar to:"). Response = mô tả sản phẩm | Văn bản catalog có thể thật. Không phải hội thoại |
| `asos_ecom_dataset` | 2000 | `asos_catalog` | `UniqueData/asos-e-commerce-dataset` | Prompt = "Show me something similar to: " + tên sản phẩm. Response = mô tả catalog | Văn bản catalog có thể thật. Không phải hội thoại |

Bằng chứng cho từng đánh giá:

- **Gemini:** annotator có chữ `synthetic` [P mục 2].
- **Bitext:** annotator không ghi synthetic. Bitext tự mô tả dữ liệu của họ là tạo bằng phương pháp NLG lai. Thông tin này đến từ Bitext, không kiểm được từ file. Mẫu trong file có lỗi chính tả được chèn ("I no longerr want purchase") và tên shop giả "ShopAria" [P mục 5].
- **Amazon reviews:** 23100/23100 prompt bắt đầu bằng "Tell me about this" [P mục 2, phần prompt template].
- **ASOS:** 2000/2000 prompt bắt đầu bằng "Show me something similar" [P mục 2]. Response có cùng định dạng `[{'Product Details': ...}]` với trường `description` của `UniqueData/asos-e-commerce-dataset` [HF].
- **Hội thoại nhiều lượt:** chỉ có 512/44031 bản ghi (1,16 %) có `history`. Cả 512 đều thuộc `synthetic_api_generated` [P mục 4].

**Kết luận:** không họ nguồn nào là hội thoại thật giữa khách và shop.

## 3. Giấy phép

Câu về giấy phép trong README, trích nguyên văn:

> This dataset is released under the **MIT License**. Individual source data may carry additional terms from their original providers (Amazon, ASOS, Bitext).

Giấy phép khai báo trên card của các bộ gốc [HF, 2026-12-12]:

| Bộ gốc (suy luận) | Giấy phép trên card |
| --- | --- |
| `bitext/Bitext-customer-support-llm-chatbot-training-dataset` | `cdla-sharing-1.0` |
| `bitext/Bitext-retail-ecommerce-llm-chatbot-training-dataset` | `cdla-sharing-1.0` |
| `UniqueData/asos-e-commerce-dataset` | `cc-by-nc-nd-4.0` |
| `McAuley-Lab/Amazon-Reviews-2023` | Card không có trường license |
| Output Gemini | Chưa kiểm điều khoản |

Nhận xét. Đây không phải tư vấn pháp lý.

- Nhãn MIT chỉ đáng tin cho phần do tác giả tự tạo.
- CDLA-Sharing-1.0 yêu cầu chia sẻ lại theo cùng điều khoản. Điều này có thể không khớp với việc gắn nhãn MIT cho phần Bitext.
- CC-BY-NC-ND-4.0 cấm dùng thương mại và cấm tạo sản phẩm phái sinh. Phần ASOS có thể vướng cả hai điều này.
- Amazon Reviews 2023 không có giấy phép rõ ràng trên card. Coi như chỉ dùng cho nghiên cứu cho đến khi kiểm tra được.
- Trước khi dùng thương mại hay phát hành lại, phải kiểm tra điều khoản gốc của từng nguồn.

## 4. Giới hạn

### 4.1 Ngôn ngữ và thị trường

- `language`: `en` 43906 bản ghi, `hi-en` 125 bản ghi [P mục 6].
- Cả 125 bản ghi `hi-en` thuộc `gemini_synthetic`, locale `en-IN` [P mục 2].
- Không có tiếng Việt.
- Giá trong dữ liệu Gemini ghi bằng rupee (₹) [P mục 5]. Bối cảnh giá và sản phẩm không phải thị trường Việt Nam.

### 4.2 Không có thời gian

- Không có cột dấu thời gian nào trong 21 cột [P mục 1].
- **Không dùng bộ này để kết luận về khung giờ, ngày trong tuần hay mùa vụ.**

### 4.3 Không có nhãn mua hàng

- Không có cột nào cho biết hội thoại dẫn tới mua hàng [P mục 1].
- **Không dùng bộ này để tính hay kết luận về tỉ lệ chuyển đổi.**

### 4.4 Nhãn không đáng tin

- **`response_type`:** bitext có 7894 bản ghi `tool_call`, nhưng 0,00 % trong số đó có response dạng JSON gọi hàm [P mục 2]. Với Gemini, tỉ lệ này là 99,87 %.
- **`intent` của Amazon reviews:** prompt luôn là tiêu đề review, nên intent không khớp nội dung. Ví dụ intent `bundle_suggestions` có prompt "Five Stars" [P mục 5].
- **`quality_score`:** điểm được gán theo nguồn. Ví dụ `amazon_meta` luôn là 0,91, `bitext_retail_ecom` luôn là 0,92, `asos` luôn là 0,88 [P mục 3]. Không dùng cột này để lọc chất lượng.
- **`domain`:** có 22 giá trị, trong khi README liệt kê 17 [P mục 6]. Có các cặp trùng nghĩa: `grocery`/`grocery_food`, `pets`/`pet_supplies`, `home`/`home_kitchen`.
- **`intent_category`:** không khớp README. File có `general_info`, không có "Inventory" [P mục 6].
- **Cột rỗng:** `test_tier` rỗng 100 %, `capability` rỗng 91,07 % [P mục 1].

### 4.5 Hội thoại ngắn

- 98,84 % bản ghi có `history` rỗng [P mục 1].
- Bộ này không phù hợp để phân tích diễn biến một cuộc hội thoại dài.

## 5. Được phép làm gì

### Được làm

- Dùng làm danh mục tham khảo các loại câu hỏi bán hàng: intent, sub_intent, chủ đề.
- Dùng làm dữ liệu thử cho bộ phân loại intent hoặc chủ đề ở giai đoạn prototype.
- Dùng làm ý tưởng để viết kịch bản tiếng Việt, với điều kiện viết lại chứ không dịch nguyên văn.
- So sánh phân bố intent với dữ liệu giả lập trong `data/`, có ghi rõ cả hai đều không phải khách thật.
- Phân tích nội bộ, nghiên cứu, học tập.

### Không được làm

- Kết luận về khung giờ hay tỉ lệ chuyển đổi (xem 4.2, 4.3).
- Gọi các bản ghi là "khách hàng thật" hay "hội thoại thật".
- Lấy bộ này làm bằng chứng cho mức tăng chuyển đổi hay kết quả A/B test.
- Dùng `response_type` của bitext làm đáp án chuẩn cho việc gọi hàm.
- Dùng thương mại hoặc phát hành lại phần ASOS khi chưa kiểm giấy phép CC-BY-NC-ND-4.0.
- Commit file parquet, CSV mẫu hay output có bản ghi mẫu lên git.

## 6. Mẫu 600 bản ghi bán hàng

File: `data/public/sample_600.csv`. Script: `src/sample_public.py`. Seed: 42.

### 6.1 Tiêu chí lọc

1. **Bỏ họ `amazon_reviews_2023`** (23100 bản ghi) [S mục 1]. Prompt là tiêu đề review, response là review, intent không khớp nội dung.
2. **Gắn chủ đề theo intent/sub_intent:**

| Chủ đề | Quy tắc |
| --- | --- |
| `san_pham` | `product_search` (trừ `add_to_cart`), `product_detail_qa`, `product_comparison`, `similarity_search`, `gift_recommendation`, `personalized_recommendations`, `bundle_suggestions` |
| `gia` | sub_intent `price_compare`, `price_filter`, `budget_gift`, hoặc có từ khóa giá |
| `giao_hang` | `order_status`, `faq_answering/delivery_info` |
| `doi_tra` | `return_refund`, `faq_answering/return_policy`, `exchange_request` (trừ `order_modification`) |
| `khuyen_mai` | sub_intent `promo_code_issue`, `bundle_deal`, hoặc có từ khóa khuyến mãi |
| `tinh_trang_hang` | `stock_availability` |

3. **Từ khóa chỉ áp dụng cho synthetic và bitext.** Prompt Amazon/ASOS là tên sản phẩm, nên dễ khớp nhầm, ví dụ "Wallet for Cards, Coupons".
4. **Không dùng từ "afford".** Từ này khớp với câu hủy đơn của bitext ("I cannot afford purchase ORD-…").
5. **Loại cứng** `order_cancellation`, `account_management`, `human_handoff`, `complaint_handling`, kể cả khi prompt có từ khóa. Bước này bỏ 29 bản ghi [S mục 1].
6. **Bỏ prompt trùng** trong cùng họ nguồn. Bước này bỏ 574 bản ghi [S mục 1].

Kết quả: tập ứng viên còn 12220 bản ghi [S mục 1].

### 6.2 Cách lấy mẫu

- Chia đều 600 bản ghi cho 5 họ nguồn, mỗi họ 120.
- Trong mỗi họ, chia đều cho các `intent_category`.
- Ô nào thiếu bản ghi thì lấy hết. Phần thiếu chuyển sang các ô khác **cùng họ nguồn**.
- Không họ nguồn nào thiếu, nên không có bản ghi nào bị bù chéo giữa các họ [S mục 3].

### 6.3 Số bản ghi mỗi nhóm [S mục 3, 4]

| Họ nguồn | intent_category | Có sẵn | Lấy |
| --- | --- | --- | --- |
| amazon_meta_2023 | product_discovery | 3999 | 120 |
| asos_ecom_dataset | product_discovery | 1480 | 120 |
| bitext_customer_support | order_management | 1000 | 60 |
| bitext_customer_support | returns_exchanges | 1342 | 60 |
| bitext_retail_ecom | customer_support | 410 | 40 |
| bitext_retail_ecom | product_discovery | 756 | 40 |
| bitext_retail_ecom | returns_exchanges | 592 | 40 |
| synthetic_api_generated | cart_checkout | **6** | 6 |
| synthetic_api_generated | customer_support | **12** | 12 |
| synthetic_api_generated | general_info | 194 | 26 |
| synthetic_api_generated | order_management | 239 | 26 |
| synthetic_api_generated | product_discovery | 1815 | 25 |
| synthetic_api_generated | returns_exchanges | 375 | 25 |
| **Tổng** | | 12220 | **600** |

**Nhóm quá nhỏ:**

- `synthetic / cart_checkout` chỉ có 6 bản ghi, thiếu 14 so với phần chia đều 20.
- `synthetic / customer_support` chỉ có 12 bản ghi, thiếu 8.
- 22 suất thiếu được chuyển sang 4 ô còn lại của synthetic. Mỗi ô nhận thêm 5–6 bản ghi.
- 18 bản ghi trong hai ô này vào mẫu chỉ nhờ từ khóa giá/khuyến mãi [S mục 4].

### 6.4 Số bản ghi theo chủ đề trong mẫu [S mục 4]

Một bản ghi có thể có nhiều chủ đề.

| Chủ đề | Số bản ghi | Đến từ |
| --- | --- | --- |
| san_pham | 262 | amazon_meta 120, asos 120, synthetic 22 |
| doi_tra | 171 | bitext_cs 60, bitext_retail 72, synthetic 39 |
| giao_hang | 98 | bitext_cs 60, synthetic 38 |
| tinh_trang_hang | 43 | bitext_retail 40, synthetic 3 |
| gia | **23** | chỉ synthetic |
| khuyen_mai | **12** | bitext_retail 8, synthetic 4 |

**Chủ đề quá nhỏ:**

- `gia` chỉ có 23 bản ghi, tất cả do Gemini sinh.
- `khuyen_mai` chỉ có 12 bản ghi.
- Lý do: lấy mẫu phân tầng theo `intent_category`, không theo chủ đề.
- Trong tập ứng viên, `gia` có 678 bản ghi, `khuyen_mai` có 157 [S mục 2].
- Nếu cần phân tích riêng giá hay khuyến mãi, cần lấy mẫu thêm theo chủ đề.

### 6.5 Loại dữ liệu trong mẫu [S mục 4]

| Loại | Số bản ghi |
| --- | --- |
| Sinh (Bitext, theo mô tả của Bitext) | 240 |
| Sinh (Gemini) | 120 |
| Prompt template + mô tả catalog Amazon | 120 |
| Prompt template + mô tả catalog ASOS | 120 |

Cả 600 bản ghi đều không phải hội thoại thật.
