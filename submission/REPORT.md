# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | _(điền)_ |
| Lý do chọn ngưỡng trước val | Chọn trước khi tạo ứng viên: b − c ≥ 4 trên 40 cặp (tăng tối thiểu 10 điểm phần trăm), c ≤ 2 để hạn chế hồi quy, không chấp nhận hồi quy protected hoặc lỗi critical. Token tăng tối đa 20% để cân bằng chất lượng và chi phí. Luôn báo McNemar và CI 90% (alpha = 0,10), không bắt buộc ý nghĩa thống kê vì tập val nhỏ; quyết định dựa trên mức cải thiện thực tế và các ràng buộc an toàn. Smoke phải đạt 3/3 trước khi đổi ACTIVE. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không dùng ứng viên mẫu. Ứng viên v1 được sinh bằng lệnh propose từ idea.json; không sửa tay snapshot. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Cấu hình khóa, ứng viên và cụm dev | _(điền)_ |
| Dự đoán, bảng ghép cặp và thống kê | _(điền)_ |
| Token, quyết định và rollback | _(điền)_ |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | dev-chunk-50ce085b3a, dev-chunk-5a0b7d48d0, dev-chunk-f227677edf: cả ba visible PASS nhưng evaluator FAIL với edge_empty. Câu 1 yêu cầu từ chối đầu vào rỗng và size không dương, đúng hợp đồng issue.md. Câu 2 yêu cầu giữ batch cuối kể cả khi input ngắn hơn size, đúng issue.md và khắc phục vòng lặp bỏ batch thiếu trong source dev. Dự đoán +7,5 pp và +11,1% token trước val; ước tính token dựa trên độ dài lesson / 4 so với trung bình 460,25 token/task ở dev. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | _(điền)_ |
| Δpass và Δtoken: dự đoán so với đo thật | _(điền)_ |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | _(điền)_ |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | _(điền)_ |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | _(điền)_ |
| Bước tiếp theo và cách kiểm chứng | _(điền)_ |
