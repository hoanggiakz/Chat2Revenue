# Luật dự án

Áp dụng cho mọi tài liệu, báo cáo, notebook và commit trong dự án này.

## 1. Con số phải có nguồn

- Mọi con số trong tài liệu phải đến từ output của code.
- Ghi rõ nguồn ngay cạnh con số: tên file script/notebook, hoặc truy vấn đã chạy.
- Ví dụ: `312 hội thoại (nguồn: scripts/count_sessions.py)`.
- Không ước lượng, không làm tròn theo trí nhớ, không chép số từ chỗ khác mà không chạy lại.
- Chưa chạy code thì không viết số. Ghi "chưa có số liệu".

## 2. Ghi rõ loại dữ liệu

Dự án có ba loại dữ liệu:

| Loại | Vị trí | Ghi chú |
|---|---|---|
| Giả lập | `data/` | Do dự án tự sinh. |
| Công khai | Full-Ecom-Chatbot-Dataset | Tiếng Anh. Một phần do mô hình sinh. |
| Shop thật | Chỉ khi có | Dữ liệu khách hàng thật của shop. |

- Mỗi kết quả phải ghi rõ đến từ loại nào.
- Không gộp kết quả của các loại mà không nói rõ.
- Không gọi dữ liệu giả lập hay dữ liệu do mô hình sinh là "khách hàng thật". Dùng "hội thoại giả lập" hoặc "hội thoại trong bộ công khai".

## 3. Giới hạn của bộ công khai

- Bộ Full-Ecom-Chatbot-Dataset không có dấu thời gian.
- Bộ này không có nhãn đã mua.
- Vì vậy không dùng nó để kết luận về khung giờ.
- Không dùng nó để tính hay kết luận về tỉ lệ chuyển đổi.

## 4. A/B test và chuyển đổi

- Không viết kết quả A/B test nếu chưa chạy test.
- Không viết mức tăng chuyển đổi nếu chưa đo.
- Khi chưa có kết quả, chỉ viết:
  - Giả thuyết.
  - Mục tiêu.
  - Kế hoạch đo: chỉ số, nhóm so sánh, cỡ mẫu, thời gian chạy.

## 5. Cách viết

- Tài liệu viết bằng tiếng Việt.
- Câu ngắn. Mỗi câu một ý.
- Không dùng từ sáo rỗng như "vượt trội", "toàn diện", "đột phá", "tối ưu hóa trải nghiệm", "mang lại giá trị".
- Nói cụ thể: cái gì, bao nhiêu, nguồn ở đâu.

## 6. Bảo mật và git

- Không commit dữ liệu thô.
- Không commit API key, token, file `.env`.
- Các đường dẫn này đã có trong `.gitignore`. Thêm dữ liệu mới thì cập nhật `.gitignore` trước khi commit.
- Đọc key từ biến môi trường, không ghi thẳng vào code.
