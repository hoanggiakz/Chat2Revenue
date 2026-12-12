# Bot "as-is" trong bộ công khai

Loại dữ liệu: **công khai** (rescommons/Full-Ecom-Chatbot-Dataset). Tiếng Anh.
Phạm vi: 600 bản ghi trong `data/public/sample_600.csv`.

"Bot" ở đây là các câu trả lời mẫu có sẵn trong dataset.
Đó không phải bot của shop, cũng không phải hội thoại với khách hàng thật.
Toàn bộ 40 bản ghi được phân tích lỗi ở mục 3 là dữ liệu do Gemini sinh.

Nguồn số liệu:

- `[B mục N]` = output của `python src/bot_as_is.py`, mục N.
- Nhãn lỗi gắn tay: `docs/error_labels_40.csv`.

## 1. System prompt

Chỉ có **1** system prompt [B mục 1]:

- Mẫu 600 có 1 system prompt khác nhau.
- Toàn bộ dataset (44031 dòng) cũng chỉ có 1.
- Cả 5 họ nguồn dùng chung bản này.

Nguyên văn:

> You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.

Nhận xét:

- System prompt không thay đổi theo nguồn hay intent.
- Vì vậy, khác biệt trong cách trả lời giữa các nguồn không đến từ system prompt.
- Prompt chỉ có vai trò, phạm vi việc và giọng điệu. Không có quy tắc khi nào hỏi lại, khi nào chuyển người thật, hay khi nào được gọi hàm.

## 2. Flow hội thoại điển hình

```mermaid
flowchart TD
    A["Khách gửi tin nhắn<br/>600 bản ghi"] --> B{"Có history?"}
    B -- "có: 17" --> C["Lượt chào / nêu việc<br/>rồi bot đáp"]
    B -- "không: 583" --> D["Tin nhắn đơn lẻ"]
    C --> E{"intent_category"}
    D --> E
    E -- "305" --> K0["product_discovery"]
    K0 --> R
    E -- "125" --> K1["returns_exchanges"]
    K1 --> R
    E -- "86" --> K2["order_management"]
    K2 --> R
    E -- "52" --> K3["customer_support"]
    K3 --> R
    E -- "26" --> K4["general_info"]
    K4 --> R
    E -- "6" --> K5["cart_checkout"]
    K5 --> R
    R{"Kiểu phản hồi"} -- "có JSON gọi hàm: 74" --> T["Gọi hàm<br/>(không thấy kết quả hàm)"]
    R -- "chỉ có chữ: 526" --> X["Trả lời bằng chữ"]
    X -- "có dấu ?: 143" --> Q["Phần chữ có câu hỏi"]
    T -- "kèm chữ có dấu ?: 0" --> Q
    T --> Z["Hết bản ghi<br/>(không có lượt tiếp theo)"]
    X --> Z
    Q --> Z
```

Mã Mermaid và mọi con số trong sơ đồ do `src/bot_as_is.py` sinh ra [B mục 2].

### 2.1 Những gì thấy trong dữ liệu

- **Hầu hết là một lượt.** 583/600 bản ghi không có history [B mục 2].
- **History rất ngắn.** 17 bản ghi có history, tất cả thuộc synthetic. 14 bản ghi có 2 lượt, 3 bản ghi có 4 lượt [B mục 2].
- **Lượt đầu luôn là lời chào.** 17/17 lượt đầu của history là lời chào. Chỉ 7/17 nêu luôn việc cần làm trong lượt đầu [B mục 2].
- **Bản ghi dừng sau một phản hồi.** Không thấy kết quả trả về của hàm. Không thấy lượt tiếp theo của khách.
- **Gọi hàm theo intent_category** [B mục 2]:

| intent_category | Hàm được gọi | Số bản ghi |
| --- | --- | --- |
| order_management | `get_order_status` | 26 |
| returns_exchanges | `initiate_return` / `initiate_exchange` | 18 / 7 |
| customer_support | `log_payment_dispute` | 12 |
| cart_checkout | `add_to_cart` | 6 |
| product_discovery | `get_recommendations` / `search_products` | 3 / 2 |

- **Nhãn `response_type` không khớp nội dung.** Có 242 bản ghi gắn `tool_call`, nhưng chỉ 74 bản ghi có JSON gọi hàm. 168 bản ghi `tool_call` không có JSON, tất cả thuộc bitext (120 bitext_customer_support, 48 bitext_retail_ecom) [B mục 2]. Sơ đồ dùng nội dung thực, không dùng nhãn.
- **Không bản ghi nào vừa gọi hàm vừa có câu hỏi** [B mục 2].

### 2.2 Giới hạn của sơ đồ

- "Có dấu ?" chỉ có nghĩa là phần chữ chứa dấu hỏi. Đó không nhất thiết là hỏi lại để lấy dữ kiện.
- Sơ đồ không cho thấy hội thoại kết thúc thế nào. Dataset không có kết quả hàm, không có lượt sau, không có nhãn mua hàng.

## 3. Phân loại lỗi trả lời

### 3.1 Cách chọn 40 bản ghi

- Sắp mẫu 600 theo `quality_score` tăng dần, rồi theo `id`.
- Lấy 40 bản ghi đầu: 5 bản ghi điểm 0,80 và 35 bản ghi điểm 0,85 [B mục 3].
- Có 60 bản ghi cùng điểm 0,85. Việc chọn 35 trong số đó dựa trên thứ tự `id`, không dựa trên chất lượng.
- Cả 40 bản ghi thuộc `synthetic_api_generated`. Có 38 bản ghi `tool_call` và 2 bản ghi `text` [B mục 3].

**quality_score thấp không có nghĩa là trả lời sai.**

- 24/40 bản ghi không có lỗi nào thấy được [B mục 3].
- Trong toàn bộ synthetic, điểm thấp tập trung ở `tool_call` [B mục 3]:
  - Ở mức 0,80: 137/148 bản ghi là `tool_call`.
  - Ở mức 0,85: 1088/1314 bản ghi là `tool_call`.
  - Ở mức 0,90: chỉ 288/2471 bản ghi là `tool_call`.

### 3.2 Cách phát hiện lỗi

Có hai cách. Cả hai chỉ dựa vào những gì có trong bản ghi.

1. **Kiểm tra tự động bằng code.** Lấy cột `tools` và `context` từ file parquet gốc, rồi so với lời gọi hàm trong response:
   - Tham số bắt buộc theo schema của tool có đủ không.
   - `user_id` có trùng với `user_profile.user_id` trong context không.
   - `sku`/`item_sku` có trùng với mã trong `cart_state`/`order_details` không.
   - Nếu context không có mã, mọi từ của giá trị tham số có xuất hiện trong prompt, history hoặc context không.
2. **Đọc tay từng bản.** So câu khách hỏi với response. Nhãn và ghi chú lưu ở `docs/error_labels_40.csv`.

### 3.3 Tổng hợp [B mục 3]

Một bản ghi có thể thuộc nhiều nhóm.

| Nhóm lỗi | Cách phát hiện | Số bản ghi / 40 |
| --- | --- | --- |
| A. Bỏ sót yêu cầu hoặc điều kiện khách nêu rõ | Đọc tay | 7 |
| B. Hành động khác điều khách yêu cầu | Đọc tay | 4 |
| C. Gọi hàm thiếu tham số bắt buộc thay vì hỏi lại | Tự động | 5 |
| D. Giá trị tham số khác context hoặc không có nguồn | Tự động | 9 |
| Có ít nhất một lỗi | | 16 |
| Không thấy lỗi | | 24 |

### A. Bỏ sót yêu cầu hoặc điều kiện khách nêu rõ — 7 bản ghi

**Định nghĩa:** khách hỏi một điều hoặc nêu một điều kiện, như giá, ngân sách, khuyến mãi hay nhu cầu sử dụng. Response không có dấu vết của điều đó, trong cả tham số lẫn phần chữ.

**ecomm_50b266f2**

- Khách: "I am currently reviewing my cart and would like to make some adjustments. Specifically, I am interested in increasing the quantity of the Mamaearth Onion Shampoo from one unit to two. Could you please confirm if there are any current promotions or discounts applicable to this product if I purchase multiple units?"
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "Mamaearth Onion Shampoo", "qty": 2}}`
- Thấy trực tiếp: câu hỏi về khuyến mãi không được xử lý.

**ecomm_7a6a6f24**

- Khách: "I am interested in purchasing "Clean Code: A Handbook of Agile Software Craftsmanship" by Robert C. Martin. Could you please inform me of its current availability and price? My budget for this acquisition is approximately ₹19999. I would appreciate details regarding shipping options and estimated delivery times to Chennai, India."
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "978-0132350884", "qty": 1}}`
- Thấy trực tiếp: khách hỏi 4 điều (tình trạng hàng, giá, cách giao, thời gian giao). Không điều nào được trả lời.

**ecomm_7f15efc9**

- Khách: "Hey, I was looking for a Morphy Richards toaster, but my budget is around ₹999. Do you have anything within that range?"
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "MR-TOASTER-999", "qty": 1}}`
- Thấy trực tiếp: khách hỏi có mẫu nào trong tầm giá không. Bot không đưa ra lựa chọn nào.

Các id còn lại: ecomm_c3e1de13, ecomm_2e1cf484, ecomm_3c6f81fd, ecomm_5e298583.

### B. Hành động khác điều khách yêu cầu — 4 bản ghi

**Định nghĩa:** khách hỏi thông tin hoặc yêu cầu một việc. Bot làm một việc khác.

**ecomm_0952c231**

- Khách: "I am writing to inquire about the return and refund process for an Xbox Series X console I recently purchased. The order ID for this transaction is ORD-94930. Unfortunately, upon receiving the item, it became clear that it is not compatible with my current setup. I would appreciate it if you could provide me with the necessary steps to initiate a return and receive a full refund for this purchase."
- Bot: `{"name": "initiate_return", "arguments": {"order_id": "ORD-94930", "reason": "incompatible with current setup"}}`
- Thấy trực tiếp: khách xin các bước để tự trả hàng. Bot tạo luôn yêu cầu trả hàng.

**ecomm_50b266f2**

- Khách: (như ví dụ ở nhóm A) "…increasing the quantity of the Mamaearth Onion Shampoo from one unit to two…"
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "Mamaearth Onion Shampoo", "qty": 2}}`
- Thấy trực tiếp: khách muốn tăng số lượng. Danh sách tools có `update_cart_qty`, nhưng bot gọi `add_to_cart`.

**ecomm_7a6a6f24**

- Khách: (như ví dụ ở nhóm A) "…Could you please inform me of its current availability and price?…"
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "978-0132350884", "qty": 1}}`
- Thấy trực tiếp: khách hỏi thông tin. Bot thêm hàng vào giỏ.

Id còn lại: ecomm_7f15efc9. Khách hỏi có mẫu nào không, bot gọi `add_to_cart`.

### C. Gọi hàm thiếu tham số bắt buộc thay vì hỏi lại — 5 bản ghi

**Định nghĩa:** tool có tham số bắt buộc (trường `required` trong cột `tools`). Khách chưa cung cấp giá trị đó. Bot vẫn gọi hàm và bỏ trống tham số, thay vì hỏi lại.

**ecomm_02326e57**

- Khách: "Hey, I need to return the Campingaz stove I bought. My order ID is ORD-98120."
- Bot: `{"name": "initiate_return", "arguments": {"order_id": "ORD-98120", "item_sku": "Campingaz stove"}}`
- Kiểm tra tự động: thiếu `reason`. Khách không nêu lý do trả hàng.

**ecomm_1c069b65**

- Khách: "Exchange N95 mask, ORD-40400"
- Bot: `{"name": "initiate_exchange", "arguments": {"order_id": "ORD-40400", "item_sku": "N95 mask"}}`
- Kiểm tra tự động: thiếu `new_variant`. Khách không nói muốn đổi sang loại nào.

**ecomm_48761bb8**

- Khách: "PS5 exchange, please."
- Bot: `{"name": "initiate_exchange", "arguments": {}}`
- Kiểm tra tự động: thiếu `order_id`, `item_sku`, `new_variant`. Bot gọi hàm với tham số rỗng.

Các id còn lại: ecomm_4c83c647 (thiếu `reason`), ecomm_65b14bfa (thiếu `item_sku`, `new_variant`; khách muốn đổi "a different model" nhưng không nói model nào).

### D. Giá trị tham số khác context hoặc không có nguồn — 9 bản ghi

**Định nghĩa:** có hai trường hợp.

- Context có mã (`user_id`, `sku`), nhưng bot truyền giá trị khác.
- Context không có mã, và giá trị bot truyền không xuất hiện trong prompt, history hay context.

**ecomm_c09ea65c**

- Khách: "I'd like to return the book 'Clean Code' from my order ORD-52120 and get a refund, please."
- Bot: `{"name": "initiate_return", "arguments": {"order_id": "ORD-52120", "item_sku": "Clean Code", "reason": "refund"}}`
- Kiểm tra tự động: `item_sku='Clean Code'`, trong khi mã trong context là `BOO-180`.

**ecomm_c3e1de13**

- Khách: "Hey, I'm trying to add an Xbox Series X to my cart, but I only want to spend around ₹1999 right now. Can you help me out?"
- Bot: `{"name": "add_to_cart", "arguments": {"sku": "Xbox Series X", "qty": 1}}`
- Kiểm tra tự động: `sku='Xbox Series X'`, trong khi mã trong context là `GAM-327`.
- Context cũng ghi giá Xbox Series X là 52990. Khách muốn chi khoảng 1999. Bot không nhắc tới chênh lệch này (thuộc nhóm A).

**ecomm_2e1cf484**

- Khách: "I am considering purchasing an HP Pavilion x360 convertible laptop but am open to other suggestions. My primary uses will include everyday productivity tasks, light graphic design, and streaming high-definition content. I would appreciate it if you could provide some personalized recommendations based on these requirements, focusing on models with good battery life and a responsive touchscreen. Thank you for your assistance."
- Bot: `{"name": "get_recommendations", "arguments": {"category": "laptop", "user_id": "test_user"}}`
- Kiểm tra tự động: `user_id='test_user'`, trong khi context có `user_id='USR-1504'`.

Các id còn lại:

- SKU không có nguồn: ecomm_7a6a6f24 (`978-0132350884`), ecomm_7f15efc9 (`MR-TOASTER-999`), ecomm_5e298583 (`QKR2KG`).
- SKU khác context: ecomm_4c83c647 (`K70 RGB` thay vì `GAM-297`), ecomm_50f07fa7 (`Adidas Ultraboost 22` thay vì `FAS-898`).
- user_id khác context: ecomm_64f8e0bb (`current` thay vì `USR-7927`).

### 3.4 Nhóm đã kiểm nhưng không thấy

- **Trả lời chung chung:** 0/40. Chỉ có 2/40 bản ghi trả lời bằng chữ, và cả hai đều trả lời cụ thể.
- **Không chuyển người thật:** 0/40. Không bản ghi nào trong 40 bản có khách xin gặp người thật.

Cả hai nhóm này có thể vẫn tồn tại ở các bản ghi khác ngoài 40 bản ghi đã đọc.

### 3.5 Đã loại vì chỉ là suy đoán

Những điểm dưới đây có nghĩ đến khi đọc, nhưng không tính vào nhóm lỗi nào.

| id | Điều nghĩ đến | Lý do loại |
| --- | --- | --- |
| ecomm_5713b1db | Khách bức xúc ("Give me an update NOW") nhưng bot không xoa dịu | Response là lời gọi hàm. Không thấy lượt sau, nên không biết bot có xoa dịu hay không. |
| Toàn bộ 38 bản ghi `tool_call` | Bot không nói gì với khách | Đây là định dạng của dataset (chỉ ghi lời gọi hàm), không phải lỗi thấy được. |
| ecomm_7a6a6f24 | SKU `978-0132350884` có thể sai | Chỉ thấy được là SKU không có nguồn trong bản ghi. Không có catalog để kiểm đúng hay sai. |
| ecomm_c09ea65c | `reason: "refund"` không phải lý do trả hàng thật | Tool không quy định giá trị hợp lệ cho `reason`. |
| ecomm_45740e9a | Câu hỏi về cà phê bị gắn nhãn `faq_answering / return_policy` | Đây là lỗi nhãn của dataset. Câu trả lời của bot vẫn đúng câu hỏi. |

### 3.6 Giới hạn

- Nhóm A và B do một người đọc gắn tay, chưa có người thứ hai kiểm lại.
- 40 bản ghi đều do Gemini sinh. Kết quả không đại diện cho bitext, Amazon hay ASOS, và càng không đại diện cho bot của shop.
- Số bản ghi mỗi nhóm chỉ áp dụng cho 40 bản ghi này. Không suy ra tỉ lệ lỗi cho toàn bộ dataset.
