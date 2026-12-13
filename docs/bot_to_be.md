# Bot "to-be": các thay đổi đề xuất

Tài liệu này dựa trên [root_cause.md](root_cause.md).
Mỗi thay đổi ứng với một nguyên nhân có mức chắc chắn cao hoặc trung bình.

Đây là **giả thuyết và kế hoạch đo**. Chưa thay đổi nào được chạy hay đo.
Tài liệu không có kết quả định lượng nào.

## Phạm vi

- Bot gốc là bot "Aria" trong bộ công khai. Bộ này là tiếng Anh và phần lớn do mô hình sinh. Vì vậy các đoạn prompt dưới đây viết bằng tiếng Anh, giống bản gốc.
- Bot của shop thật chưa có prompt trong repo. Khi có, cần viết lại từng thay đổi theo prompt thật rồi mới đo.
- Bộ công khai không có nhãn mua hàng. Không dùng bộ này để đo chuyển đổi (xem CLAUDE.md, luật 3). Mọi chỉ số kinh doanh chỉ đo được trên dữ liệu shop thật.

## Nguyên tắc

- **Mỗi thay đổi nhỏ và độc lập.** Mỗi thay đổi có cờ bật/tắt riêng.
- **Mỗi lần chỉ bật một thay đổi** so với bản gốc. Không đo nhiều thay đổi cùng lúc.
- **Mỗi hội thoại ghi lại** `prompt_version` và danh sách cờ đang bật.
- **Diff luôn so với system prompt gốc**, không so với các thay đổi khác.

System prompt gốc:

```text
You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
```

## Danh sách thay đổi

| Mã | Nguyên nhân | Loại thay đổi | Mức chắc chắn của nguyên nhân | Cờ |
| --- | --- | --- | --- | --- |
| T1 | NN2: không hỏi lại khi thiếu tham số | Prompt + flow | Cao | `ask_missing_args` |
| T2 | NN3: không dùng context khi điền mã | Prompt + flow | Cao | `ids_from_context` |
| T3 | NN1: tools cấp theo intent, không theo câu hỏi | Tools + prompt | Trung bình | `lookup_tools` |
| T4 | NN4: gọi hàm không kèm lời cho phần còn lại | Prompt + flow | Trung bình | `answer_all_parts` |
| T5 | NN5: schema tool thiếu chỗ cho điều kiện khách nêu | Schema tool | Trung bình (một bản ghi) | `rec_requirements` |

Thứ tự kiểm tra đề xuất: T1 → T2 → T3 → T4 → T5. Xếp theo mức chắc chắn của nguyên nhân, rồi theo độ nhỏ của thay đổi.

---

## T1. Hỏi lại khi thiếu tham số bắt buộc

Nguyên nhân: NN2. Bằng chứng: ecomm_48761bb8, ecomm_02326e57, ecomm_1c069b65, ecomm_4c83c647, ecomm_65b14bfa.

### 1. System prompt

```diff
 You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
+Before calling a function, check that you have every required argument from the customer's messages or the context. If one is missing, do not call the function. Ask one short question for the missing information.
```

### 2. Flow

Trước:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> B["Chọn hàm"] --> C["Gọi hàm<br/>(có thể thiếu tham số)"]
```

Sau:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> B["Chọn hàm"] --> D{"Đủ tham số bắt buộc?"}
    D -- "đủ" --> C["Gọi hàm"]
    D -- "thiếu" --> Q["Hỏi một câu ngắn<br/>về thông tin còn thiếu"]
    Q --> A
```

### 3. Giả thuyết

- **Nếu** thêm bước kiểm tra tham số bắt buộc trước khi gọi hàm,
- **thì** tỉ lệ lời gọi hàm thiếu tham số bắt buộc sẽ giảm, và tỉ lệ yêu cầu đổi/trả được tạo thành công ngay lần đầu sẽ tăng,
- **vì** bot sẽ hỏi lại khách thay vì gửi lời gọi hàm với tham số trống.

### 4. Rủi ro và chỉ số bảo vệ

| Rủi ro | Chỉ số bảo vệ |
| --- | --- |
| Bot hỏi thừa khi đã đủ tham số | Tỉ lệ câu hỏi lại trong khi tham số đã có trong tin nhắn hoặc context |
| Hội thoại dài hơn, khách bỏ đi giữa chừng | Số lượt trung bình mỗi hội thoại. Tỉ lệ khách không trả lời sau câu hỏi lại |
| Bot hỏi về tham số mà khách không biết (ví dụ mã SKU) | Tỉ lệ khách trả lời "không biết" hoặc chuyển sang người thật sau câu hỏi lại |

### 5. Điều kiện trước khi đo

- Kiểm tra schema `required` của `log_complaint` và `escalate_to_agent` (xem root_cause.md, NN2, mục "Chưa biết").
- Nếu schema đòi những tham số không hợp lý, T1 sẽ làm bot hỏi lại cả những điều không cần hỏi. Khi đó phải sửa schema trước, hoặc loại hai hàm này khỏi phạm vi đo của T1.

### 6. Kế hoạch đo

- **Offline (bộ công khai, dữ liệu sinh):** chạy lại bot có bật T1 trên các bản ghi synthetic có tools. Chấm bằng hàm `check_call` trong `src/bot_as_is.py`. Chỉ số: tỉ lệ thiếu tham số bắt buộc, tỉ lệ hỏi lại.
- **Online (shop thật):** A/B. Nhóm A dùng prompt gốc, nhóm B bật `ask_missing_args`. Cỡ mẫu và thời gian chạy tính sau khi có tỉ lệ nền từ dữ liệu shop thật.

### 7. Cách quay lại bản cũ

- Tắt cờ `ask_missing_args`. Câu prompt mới bị bỏ và flow quay về gọi hàm trực tiếp.
- Không có dữ liệu hay schema nào phải hoàn tác.

---

## T2. Lấy mã từ context khi điền tham số

Nguyên nhân: NN3. Bằng chứng: ecomm_2e1cf484, ecomm_64f8e0bb, ecomm_c09ea65c, ecomm_c3e1de13, ecomm_4c83c647, ecomm_50f07fa7.

### 1. System prompt

```diff
 You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
+When a function needs an ID, copy it exactly from the context: user_id from user_profile, sku from cart_state or order_details. Never use placeholders such as "current" or "test_user". Never put a product name in an ID field.
```

### 2. Flow

Trước:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> B["Chọn hàm"] --> C["Điền tham số<br/>từ lời khách"] --> D["Gọi hàm"]
```

Sau:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> B["Chọn hàm"] --> K["Đọc context:<br/>user_profile, cart_state, order_details"]
    K --> C["Điền mã từ context,<br/>phần còn lại từ lời khách"] --> D["Gọi hàm"]
```

### 3. Giả thuyết

- **Nếu** yêu cầu bot lấy `user_id` và `sku` từ context,
- **thì** tỉ lệ lời gọi hàm có mã khớp context sẽ tăng, và tỉ lệ thao tác lỗi do sai mã (đổi/trả nhầm món, gợi ý cho nhầm người) sẽ giảm,
- **vì** context đã có sẵn mã đúng, còn hiện tại bot điền tên sản phẩm hoặc placeholder vào các trường mã.

### 4. Rủi ro và chỉ số bảo vệ

| Rủi ro | Chỉ số bảo vệ |
| --- | --- |
| Context có nhiều món, bot chọn sai món | Tỉ lệ đổi/trả bị khách sửa lại hoặc hủy sau khi tạo |
| Context thiếu mã, bot từ chối gọi hàm | Tỉ lệ hội thoại không gọi hàm dù khách đã yêu cầu rõ |
| Prompt dài hơn, tốn thêm chi phí | Số token đầu vào trung bình mỗi lượt |

### 5. Điều kiện trước khi đo

- Phải xác nhận context **có sẵn lúc bot chạy** (xem root_cause.md, NN3, mục "Chưa biết").
- Nếu context chỉ được ghép vào sau, T2 không có tác dụng. Khi đó nhóm D là lỗi ghép dữ liệu, không phải lỗi hành vi của bot.

### 6. Kế hoạch đo

- **Offline (bộ công khai, dữ liệu sinh):** chạy lại bot có bật T2 trên các bản ghi synthetic có context chứa `user_id` hoặc `sku`. Chỉ số: tỉ lệ không khớp, chấm bằng `check_call`.
- **Online (shop thật):** A/B với cờ `ids_from_context`. Chỉ số chính: tỉ lệ thao tác thành công ngay lần đầu.

### 7. Cách quay lại bản cũ

- Tắt cờ `ids_from_context`.
- Không có dữ liệu nào phải hoàn tác.

---

## T3. Thêm tools tra cứu và chỉ hành động khi khách yêu cầu

Nguyên nhân: NN1. Bằng chứng: ecomm_7a6a6f24, ecomm_7f15efc9, ecomm_50b266f2, ecomm_c3e1de13, ecomm_5e298583, ecomm_0952c231.

### 1. System prompt

```diff
 You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
+Only take an action (add to cart, update cart, return, exchange, cancel) when the customer clearly asks for it. If the customer asks for information, look it up or answer it instead.
```

### 2. Flow

Thay đổi về tools: luôn cấp thêm một bộ hàm tra cứu chỉ đọc (`search_products`, `get_order_status`), bất kể intent. Bộ hàm theo intent vẫn giữ nguyên.

Trước:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> I["intent gán sẵn"] --> T["Chỉ tools của intent<br/>(ví dụ: add_to_cart, update_cart_qty)"] --> C["Gọi hàm hành động"]
```

Sau:

```mermaid
flowchart LR
    A["Tin nhắn khách"] --> I["intent gán sẵn"] --> T["Tools của intent<br/>+ tools tra cứu chỉ đọc"]
    T --> H{"Khách yêu cầu<br/>hành động?"}
    H -- "có" --> C["Gọi hàm hành động"]
    H -- "không, hỏi thông tin" --> L["Gọi hàm tra cứu<br/>hoặc trả lời bằng chữ"]
```

### 3. Giả thuyết

- **Nếu** bot luôn có hàm tra cứu và chỉ hành động khi khách yêu cầu,
- **thì** tỉ lệ câu hỏi về giá, tình trạng hàng, giao hàng được trả lời sẽ tăng, và tỉ lệ hành động khách không yêu cầu (thêm vào giỏ, tạo yêu cầu trả hàng) sẽ giảm,
- **vì** hiện tại khi khách hỏi thông tin trong một intent hành động, bot chỉ có hàm hành động để dùng.

### 4. Rủi ro và chỉ số bảo vệ

| Rủi ro | Chỉ số bảo vệ |
| --- | --- |
| Khách muốn mua ngay, bot lại tra cứu, thêm bước, giảm số lần thêm vào giỏ | Tỉ lệ thêm vào giỏ trong các hội thoại có ý định mua. Tỉ lệ đơn hoàn tất |
| Thêm tools làm tăng độ trễ và chi phí | Độ trễ phản hồi trung bình. Số token mỗi lượt |
| Bot dùng hàm tra cứu sai chỗ, ví dụ tra đơn khi khách hỏi sản phẩm | Tỉ lệ gọi hàm tra cứu không liên quan đến câu hỏi (chấm tay trên mẫu) |

### 5. Kế hoạch đo

- **Offline (bộ công khai, dữ liệu sinh):** chạy lại trên các bản ghi intent hành động mà prompt hỏi thông tin. Chỉ số: tỉ lệ gọi hàm hành động khi khách chỉ hỏi thông tin (chấm tay theo tiêu chí của nhóm B trong bot_as_is.md).
- **Online (shop thật):** A/B với cờ `lookup_tools`. Chỉ số chính: tỉ lệ câu hỏi thông tin được trả lời. Chỉ số bảo vệ quan trọng nhất: tỉ lệ đơn hoàn tất.

### 6. Cách quay lại bản cũ

- Tắt cờ `lookup_tools`. Câu prompt mới bị bỏ và bộ tools quay về chỉ còn tools của intent.
- Nếu đã có thao tác tạo nhầm trong thời gian chạy thử, xử lý theo quy trình hủy đơn/trả hàng hiện có. Thay đổi này không tạo thêm loại dữ liệu mới.

---

## T4. Trả lời đủ các ý mà lời gọi hàm không xử lý

Nguyên nhân: NN4. Bằng chứng: ecomm_50b266f2, ecomm_7a6a6f24, ecomm_7f15efc9, ecomm_c3e1de13, ecomm_2e1cf484, ecomm_3c6f81fd, ecomm_5e298583.

### 1. System prompt

```diff
 You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
+If the customer's message has questions that your function call does not cover, address each one in a short text in the same reply. If you do not have the information, say so. Do not guess prices, discounts, or delivery times.
```

### 2. Flow

Trước:

```mermaid
flowchart LR
    A["Tin nhắn có nhiều ý"] --> C["Gọi hàm cho một ý"] --> Z["Hết lượt<br/>(các ý khác bị bỏ)"]
```

Sau:

```mermaid
flowchart LR
    A["Tin nhắn có nhiều ý"] --> C["Gọi hàm cho ý có hàm"]
    C --> R{"Còn ý chưa xử lý?"}
    R -- "không" --> Z["Hết lượt"]
    R -- "có" --> X["Thêm phần chữ ngắn:<br/>trả lời hoặc nói chưa có thông tin"] --> Z
```

### 3. Giả thuyết

- **Nếu** bot phải xử lý mọi ý trong tin nhắn,
- **thì** tỉ lệ tin nhắn có ý bị bỏ sót sẽ giảm, và tỉ lệ khách phải hỏi lại cùng một câu sẽ giảm,
- **vì** hiện tại khi bot gọi hàm, phần chữ là tùy chọn, nên các ý không có hàm tương ứng không được trả lời.

### 4. Rủi ro và chỉ số bảo vệ

| Rủi ro | Chỉ số bảo vệ |
| --- | --- |
| Bot bịa giá, khuyến mãi hay thời gian giao để trả lời đủ ý. Hứa sai khuyến mãi làm giảm lợi nhuận và tăng khiếu nại | Tỉ lệ câu trả lời có giá/khuyến mãi/thời gian giao không có nguồn trong context hay kết quả hàm (chấm tay). Số khiếu nại về khuyến mãi |
| Câu trả lời dài hơn, trái với "concise" | Độ dài trung bình của câu trả lời |
| Bot nói "chưa có thông tin" quá nhiều, khách mất niềm tin | Tỉ lệ câu trả lời chứa "chưa có thông tin". Tỉ lệ khách bỏ đi sau câu trả lời đó |

### 5. Kế hoạch đo

- **Offline (bộ công khai, dữ liệu sinh):** chạy lại trên các bản ghi có tools mà prompt hỏi nhiều ý. Chấm tay theo tiêu chí của nhóm A trong bot_as_is.md. Đồng thời chấm rủi ro bịa thông tin.
- **Online (shop thật):** A/B với cờ `answer_all_parts`. Chỉ số bảo vệ về khuyến mãi phải được theo dõi hằng ngày trong thời gian chạy.

### 6. Cách quay lại bản cũ

- Tắt cờ `answer_all_parts`.
- Nếu bot đã hứa sai khuyến mãi trong thời gian chạy, lấy danh sách các hội thoại đó từ log có `prompt_version` để xử lý từng trường hợp.

---

## T5. Thêm tham số `requirements` cho `get_recommendations`

Nguyên nhân: NN5. Bằng chứng: ecomm_2e1cf484. **Chỉ có một bằng chứng.**

### 1. System prompt

Không đổi. Thay đổi nằm ở schema của tool:

```diff
 {"name": "get_recommendations",
  "parameters": {"type": "object",
   "properties": {"user_id": {"type": "string"},
                  "category": {"type": "string"},
-                 "limit": {"type": "integer"}},
+                 "limit": {"type": "integer"},
+                 "requirements": {"type": "string",
+                   "description": "Customer's stated needs, e.g. use case, budget, features"}},
   "required": ["user_id"]}}
```

### 2. Flow

Trước:

```mermaid
flowchart LR
    A["Khách nêu nhu cầu cụ thể"] --> C["get_recommendations(user_id, category)"] --> Z["Nhu cầu không được truyền đi"]
```

Sau:

```mermaid
flowchart LR
    A["Khách nêu nhu cầu cụ thể"] --> C["get_recommendations(user_id, category, requirements)"] --> Z["Hệ thống gợi ý nhận được nhu cầu"]
```

### 3. Giả thuyết

- **Nếu** `get_recommendations` nhận được nhu cầu khách nêu,
- **thì** tỉ lệ gợi ý phù hợp với nhu cầu sẽ tăng,
- **vì** hiện tại schema không có chỗ để truyền nhu cầu, nên gợi ý chỉ dựa vào `category`.

### 4. Rủi ro và chỉ số bảo vệ

| Rủi ro | Chỉ số bảo vệ |
| --- | --- |
| Hệ thống gợi ý phía sau không dùng trường mới, nên thay đổi không có tác dụng | Kiểm tra log: trường `requirements` có được đọc không |
| Văn bản tự do chứa thông tin cá nhân | Tỉ lệ `requirements` chứa SĐT/email (quét tự động) |
| Gợi ý bị thu hẹp quá mức, không còn kết quả | Tỉ lệ lần gọi trả về danh sách rỗng |

### 5. Điều kiện trước khi đo

- Hệ thống gợi ý phía sau phải đọc được trường `requirements`. Nếu không, chỉ đổi schema là vô ích.
- Vì mới có một bằng chứng, trước khi làm cần đếm xem có bao nhiêu bản ghi `get_recommendations` mà khách nêu nhu cầu cụ thể. Việc này chưa làm.

### 6. Cách quay lại bản cũ

- Tắt cờ `rec_requirements`. Bot dùng lại schema cũ.
- Trường mới là tùy chọn, nên phía sau vẫn chạy được với lời gọi kiểu cũ.

---

## Prompt khi bật cả T1–T4 (chỉ để tham khảo)

Không đo bản này trước khi từng thay đổi đã được đo riêng.

```diff
 You are Aria, a helpful e-commerce assistant. You help customers search for products, track orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.
+Before calling a function, check that you have every required argument from the customer's messages or the context. If one is missing, do not call the function. Ask one short question for the missing information.
+When a function needs an ID, copy it exactly from the context: user_id from user_profile, sku from cart_state or order_details. Never use placeholders such as "current" or "test_user". Never put a product name in an ID field.
+Only take an action (add to cart, update cart, return, exchange, cancel) when the customer clearly asks for it. If the customer asks for information, look it up or answer it instead.
+If the customer's message has questions that your function call does not cover, address each one in a short text in the same reply. If you do not have the information, say so. Do not guess prices, discounts, or delivery times.
```

Hai câu có thể xung đột khi bật cùng lúc:

- **T1 và T3:** khách hỏi thông tin nhưng thiếu dữ kiện. Bot phải hỏi lại hay tra cứu với những gì đã có?
- **T4 và "concise" (S3):** trả lời đủ ý làm câu trả lời dài hơn.

Đây là lý do phải đo riêng từng thay đổi trước.

## Không nằm trong tài liệu này

- **Chuyển sang người thật:** root_cause.md không có nguyên nhân nào liên quan. Trong 40 bản ghi đã đọc không thấy lỗi "không chuyển người thật".
- **Khuyến mãi, freeship:** chưa có nguyên nhân nào được xác định ở mức cao hay trung bình.
- **Đối chiếu với điểm nghẽn của dữ liệu giả lập:** chưa làm, vì chưa có `report.html`.
