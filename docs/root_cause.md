# Nguyên nhân gốc của các nhóm lỗi

Loại dữ liệu: **công khai** (rescommons/Full-Ecom-Chatbot-Dataset).
Phạm vi: phần `synthetic_api_generated`. Đây là dữ liệu do Gemini sinh, không phải bot của shop và không phải khách hàng thật.
Tài liệu này chỉ nêu nguyên nhân. Không đề xuất giải pháp.

Nguồn số liệu:

- `[B mục N]` = output của `python src/bot_as_is.py`, mục N.
- `[R mục N]` = output của `python src/root_cause.py`, mục N.
- Nhóm lỗi A–D lấy từ `docs/bot_as_is.md`, mục 3.

## 0. Giới hạn chung: system prompt có thể không phải prompt đã sinh ra câu trả lời

Mọi liên hệ "dòng X trong system prompt gây ra lỗi Y" đều bị giới hạn bởi điểm này.

- Toàn bộ 44031 bản ghi dùng chung **1** system prompt. Cả 5 annotator đều vậy [R mục 1].
- Với `amazon_user` (23100 bản ghi), response là review do người mua viết. Ví dụ ecomm_00016ac3: "This is the only hair spray my husband will use…" [R mục 1].
- Review của người mua không thể do system prompt "You are Aria…" tạo ra. Vậy ít nhất với Amazon, trường `system` được gắn vào sau.
- Với Gemini, không biết prompt dùng để sinh dữ liệu là gì. Có thể khác trường `system`.

**Kết luận:** chỉ dựa vào dữ liệu thì không thể chứng minh một dòng system prompt *gây ra* lỗi. Phần dưới phân biệt hai loại liên hệ:

- **Chỗ thiếu trong flow:** thấy trực tiếp từ cấu trúc bản ghi (tools, context, response).
- **Chỗ thiếu trong system prompt:** prompt không có quy tắc tương ứng. Đây là quan sát, chưa phải quan hệ nhân quả.

System prompt nguyên văn, đánh số câu để tham chiếu:

- **S1:** "You are Aria, a helpful e-commerce assistant."
- **S2:** "You help customers search for products, track orders, manage returns, answer questions, and resolve issues."
- **S3:** "Always be polite, concise, and accurate."

## 1. Flow quan sát được

Từ cấu trúc bản ghi synthetic, flow thực tế như sau:

```mermaid
flowchart TD
    A["Tin nhắn khách"] --> B["intent gán sẵn"]
    B --> C["Bộ tools cố định theo intent<br/>(1 intent = 1 bộ tools)"]
    C --> D{"Có tools?"}
    D -- "có: 2012" --> E["Gọi hàm: 1987<br/>Chỉ trả lời chữ: 25"]
    D -- "không: 1921" --> F["Trả lời bằng chữ"]
    E --> G["Hết bản ghi"]
    F --> G
    X1["Bước không thấy:<br/>kiểm tra tham số bắt buộc → hỏi lại"]:::missing
    X2["Bước không thấy:<br/>đọc context để điền mã"]:::missing
    X3["Bước không thấy:<br/>xác nhận trước khi hành động"]:::missing
    C -.-> X1 -.-> E
    C -.-> X2 -.-> E
    C -.-> X3 -.-> E
    classDef missing stroke-dasharray: 5 5
```

Số liệu: [R mục 3, 5].

- **Tools đi theo intent, không theo nội dung tin nhắn.** Mỗi intent luôn có đúng một bộ tools. Ví dụ `cart_management` luôn có `add_to_cart,update_cart_qty`, `return_refund` luôn có `initiate_return` [R mục 5].
- **Có tools thì gần như luôn gọi hàm:** 1987/2012 (98,76 %) [R mục 3].
- **Gọi hàm thì không hỏi lại:** 0/1987 lời gọi hàm có câu hỏi kèm theo. 25 bản ghi có tools mà chỉ trả lời bằng chữ, và 0/25 trong số đó có câu hỏi [R mục 3].

## 2. Nguyên nhân theo từng nhóm lỗi

### NN1. Bộ tools cấp theo intent gán sẵn, không theo điều khách thực sự hỏi

- **Nhóm lỗi liên quan:** A (bỏ sót yêu cầu), B (hành động khác yêu cầu).
- **Chỗ trong flow:** bước "intent gán sẵn → bộ tools cố định". Thiếu bước đối chiếu nội dung tin nhắn trước khi chọn tools.
- **Chỗ trong system prompt:** S2 nói bot "search for products … answer questions". Nhưng các bản ghi lỗi dưới đây chỉ được cấp hàm hành động, không có hàm tra cứu nào.

**Bằng chứng** [R mục 2, 6]:

| id | Khách hỏi | Tools được cấp | Có hàm tra cứu? |
| --- | --- | --- | --- |
| ecomm_7a6a6f24 | Tình trạng hàng, giá, giao hàng | `add_to_cart`, `update_cart_qty` | Không |
| ecomm_7f15efc9 | Có mẫu nào trong ngân sách ₹999 không | `add_to_cart`, `update_cart_qty` | Không |
| ecomm_50b266f2 | Tăng số lượng + có khuyến mãi không | `add_to_cart`, `update_cart_qty` | Không |
| ecomm_c3e1de13 | Thêm vào giỏ, ngân sách ₹1999 | `add_to_cart`, `update_cart_qty` | Không |
| ecomm_5e298583 | Thêm vào giỏ, ngân sách ₹1499 | `add_to_cart`, `update_cart_qty` | Không |
| ecomm_0952c231 | Xin các bước trả hàng | `initiate_return` | Không |

- ecomm_7f15efc9 có nhãn `cart_management/update_qty`. Nhưng nội dung tin nhắn là hỏi có mẫu nào trong tầm giá. Nhãn không khớp với nội dung.

**Mức độ chắc chắn:**

- **Cao** rằng 6 bản ghi trên chỉ có hàm hành động. Thấy trực tiếp trong cột `tools`.
- **Cao** rằng tools đi 1–1 theo intent trong toàn bộ synthetic [R mục 5].
- **Trung bình** rằng đây là nguyên nhân gây ra lỗi. Vẫn có cách trả lời bằng chữ: 25 bản ghi có tools nhưng không gọi hàm [R mục 3]. Bot không bị *bắt buộc* gọi hàm.

**Chưa biết:**

- Dữ liệu được sinh theo thứ tự nào: gán intent trước rồi viết tin nhắn, hay ngược lại.
- Gemini có thấy danh sách tools khi viết response hay không.
- Ngoài 40 bản ghi đã đọc, có bao nhiêu bản ghi mà intent không khớp nội dung tin nhắn. Chưa đo.

### NN2. Không có bước kiểm tra tham số bắt buộc và hỏi lại trước khi gọi hàm

- **Nhóm lỗi liên quan:** C (thiếu tham số bắt buộc). Một phần nhóm B.
- **Chỗ trong flow:** thiếu bước "đủ tham số bắt buộc chưa? → nếu chưa thì hỏi lại".
- **Chỗ trong system prompt:** không câu nào nói phải hỏi lại khi thiếu dữ kiện. S3 có chữ "concise". Liên hệ giữa "concise" và việc không hỏi lại chỉ là suy đoán.

**Bằng chứng:**

- Nhóm C: ecomm_02326e57, ecomm_1c069b65, ecomm_48761bb8, ecomm_4c83c647, ecomm_65b14bfa [B mục 3].
- Ví dụ rõ nhất: ecomm_48761bb8. Khách viết "PS5 exchange, please." Bot gọi `initiate_exchange` với `{}`.
- Toàn bộ synthetic: 725/1987 lời gọi hàm (36,49 %) thiếu tham số bắt buộc [R mục 4].
- 0/1987 lời gọi hàm có câu hỏi kèm theo [R mục 3].

**Mức độ chắc chắn:**

- **Cao** rằng flow trong dữ liệu không có bước hỏi lại khi đã có tools. Tỉ lệ có câu hỏi là 0 trên cả 1987 lời gọi hàm và 25 câu trả lời bằng chữ.
- **Thấp** rằng S3 ("concise") là nguyên nhân. Có 476/1987 lời gọi hàm (23,96 %) vẫn kèm phần chữ [R mục 3], nên "concise" không ngăn bot viết thêm.

**Chưa biết:**

- Tỉ lệ thiếu tham số khác nhau rất xa theo hàm. `log_complaint` thiếu 379/379, `escalate_to_agent` thiếu 97/97, trong khi `search_products` thiếu 0/256 [R mục 4]. Mức 100 % ở hai hàm đầu cho thấy có thể schema `required` không khớp với cách dữ liệu được sinh. Nếu vậy thì đó là lỗi của schema, không phải lỗi bot không hỏi lại. Chưa kiểm.
- Không thấy lượt sau. Không biết sau khi hàm báo lỗi thì bot có hỏi lại hay không.

### NN3. Không dùng context khi điền tham số

- **Nhóm lỗi liên quan:** D (tham số không khớp hoặc không có nguồn).
- **Chỗ trong flow:** thiếu bước "đọc `user_profile`, `cart_state`, `order_details` trong context để lấy mã".
- **Chỗ trong system prompt:** S3 có chữ "accurate", nhưng không có câu nào nói phải lấy mã từ context.

**Bằng chứng:**

- **user_id khác context:** ecomm_2e1cf484 (`test_user` thay vì `USR-1504`), ecomm_64f8e0bb (`current` thay vì `USR-7927`).
- **sku khác context:** ecomm_c09ea65c (`Clean Code` thay vì `BOO-180`), ecomm_c3e1de13 (`Xbox Series X` thay vì `GAM-327`), ecomm_4c83c647 (`K70 RGB` thay vì `GAM-297`), ecomm_50f07fa7 (`Adidas Ultraboost 22` thay vì `FAS-898`) [R mục 2].
- **Toàn bộ synthetic** [R mục 4]:
  - Trong các lời gọi có `user_id` mà context có `user_id`: 94/94 không khớp.
  - Trong các lời gọi có `sku`/`item_sku` mà context có mã: 301/302 không khớp.
  - Các giá trị `user_id` hay gặp: `current` 84, `test_user` 13, `current_user_id` 8, `current_user` 7.

**Mức độ chắc chắn:**

- **Cao** rằng mã trong context gần như không được dùng. Tỉ lệ không khớp là 94/94 và 301/302.
- **Thấp** rằng S3 liên quan. Câu "accurate" có trong mọi bản ghi, nhưng tỉ lệ không khớp vẫn gần 100 %.

**Chưa biết:**

- Context có tồn tại vào lúc sinh response không. Các giá trị như `current`, `test_user` là dạng placeholder. Điều đó gợi ý context có thể được gắn vào sau khi response đã được sinh. Đây là suy luận, chưa kiểm được.
- Nếu context được gắn sau, nhóm D là lỗi ghép dữ liệu chứ không phải lỗi hành vi của bot.

### NN4. Lời gọi hàm không kèm lời trả lời cho phần câu hỏi còn lại

- **Nhóm lỗi liên quan:** A (bỏ sót yêu cầu).
- **Chỗ trong flow:** ở bước "gọi hàm", phần chữ không bắt buộc. Khi khách hỏi nhiều ý, các ý không có hàm tương ứng bị bỏ.
- **Chỗ trong system prompt:** không câu nào nói phải trả lời đủ mọi ý.

**Bằng chứng:**

- Cả 7 bản ghi nhóm A đều chỉ có JSON, không có phần chữ [R mục 2]: ecomm_50b266f2, ecomm_7a6a6f24, ecomm_7f15efc9, ecomm_c3e1de13, ecomm_2e1cf484, ecomm_3c6f81fd, ecomm_5e298583.
- Toàn bộ synthetic: 476/1987 lời gọi hàm (23,96 %) có phần chữ [R mục 3]. Phần chữ có tồn tại, nhưng không thường xuyên.

**Mức độ chắc chắn: trung bình.** Mối liên hệ "không có phần chữ" và "bỏ sót ý" thấy được ở 7/7 bản ghi. Nhưng 7 là cỡ mẫu nhỏ, và chưa so với những bản ghi có phần chữ.

**Chưa biết:**

- Trong 476 lời gọi hàm có phần chữ, tỉ lệ bỏ sót có thấp hơn không. Chưa đo.
- Kết quả hàm (ví dụ kết quả của `search_products`) có trả lời được câu hỏi phụ ở lượt sau không. Dataset không có lượt sau.

### NN5. Schema của tool không có chỗ cho điều kiện khách nêu

- **Nhóm lỗi liên quan:** A (một phần).
- **Chỗ trong flow:** bước "bộ tools cố định". Hàm có sẵn nhưng không có tham số để truyền điều kiện của khách.
- **Chỗ trong system prompt:** không liên quan.

**Bằng chứng:**

- ecomm_2e1cf484: khách nêu nhu cầu (năng suất, đồ họa nhẹ, pin, màn cảm ứng). Hàm `get_recommendations` chỉ có tham số `user_id`, `category`, `limit` (cột `tools` của bản ghi).
- ecomm_3c6f81fd: khách hỏi khuyến mãi. Hàm `search_products` có `query`, `category`, `max_price`, `filters`, nhưng không có tham số nào riêng cho khuyến mãi.

**Mức độ chắc chắn: trung bình** với ecomm_2e1cf484, vì schema không có chỗ nào cho các điều kiện đó. **Thấp** với ecomm_3c6f81fd, vì `filters` là object tự do và có thể đã chứa được điều kiện này.

**Chưa biết:** đây là giới hạn của tool, hay bot đáng lẽ phải trả lời phần đó bằng chữ. Dữ liệu không cho biết hành vi mong đợi.

## 3. Bảng tóm tắt

| Nhóm lỗi | Nguyên nhân | Chỗ trong flow | Chỗ trong system prompt | Chắc chắn |
| --- | --- | --- | --- | --- |
| A. Bỏ sót yêu cầu | NN1, NN4, NN5 | Tools theo intent; phần chữ không bắt buộc | Không câu nào yêu cầu trả lời đủ ý | Trung bình |
| B. Hành động khác yêu cầu | NN1, NN2 | Tools theo intent; không có bước xác nhận | S2 hứa "answer questions" nhưng tools chỉ có hàm hành động | Trung bình |
| C. Thiếu tham số bắt buộc | NN2 | Không có bước kiểm tra tham số → hỏi lại | Không câu nào nói phải hỏi lại | Cao (với flow) |
| D. Tham số không khớp | NN3 | Không có bước đọc context | S3 "accurate" không đủ | Cao (với flow) |

Không câu nào trong S1–S3 được xác định là nguyên nhân trực tiếp (xem mục 0).

## 4. Đối chiếu với điểm nghẽn ở dữ liệu giả lập: **chưa làm được**

- Không tìm thấy `report.html`. Đã tìm trong `d:\PHANTICHHOITHOAI`, toàn ổ D:, `C:\Users\hoang` (trừ AppData) và danh sách artifact.
- Thư mục `data/` hiện chỉ có `data/public/`. Chưa có dữ liệu giả lập.
- Phần này để trống. Tôi không đoán nội dung mục "Điểm nghẽn".

Khi có báo cáo, cần làm tiếp các việc sau:

- Lập bảng: điểm nghẽn (giả lập) ↔ nhóm lỗi A–D (công khai).
- Đánh dấu điểm nghẽn không có nhóm tương ứng, và nhóm lỗi không có điểm nghẽn tương ứng.
- Ghi rõ loại dữ liệu ở cả hai phía. Cả hai đều không phải khách hàng thật.
