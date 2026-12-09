# Báo cáo quyết định

## Thông tin SHA nộp bài

- Commit hoàn thành CP0–CP6: `8fd8fc3421c4b3e43ff9fcbc00f2fd624d0acb60`
- [Xem bản bài làm đã hoàn thành trên GitHub](https://github.com/killy-mv/K5-L3A-Track3-Day23-NguyenVanMinh-2A202603551-Self-Improving-Agents/commit/8fd8fc3421c4b3e43ff9fcbc00f2fd624d0acb60)
- Commit bổ sung này chỉ ghi nhận SHA của bản bài làm trên, không thay đổi mã nguồn, cấu hình đã khóa hay bằng chứng đánh giá.

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | mock; model định danh qwen/qwen3-coder-30b-a3b-instruct, chạy offline trên WSL Ubuntu 24.04, Python 3.12.3. Ledger 104 lượt, tổng chi phí 0 USD. |
| Lý do chọn ngưỡng trước val | Chọn trước khi tạo ứng viên: b − c ≥ 4 trên 40 cặp (tăng tối thiểu 10 điểm phần trăm), c ≤ 2 để hạn chế hồi quy, không chấp nhận hồi quy protected hoặc lỗi critical. Token tăng tối đa 20% để cân bằng chất lượng và chi phí. Luôn báo McNemar và CI 90% (alpha = 0,10), không bắt buộc ý nghĩa thống kê vì tập val nhỏ; quyết định dựa trên mức cải thiện thực tế và các ràng buộc an toàn. Smoke phải đạt 3/3 trước khi đổi ACTIVE. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không dùng ứng viên mẫu. Ứng viên v1 được sinh bằng lệnh propose từ idea.json; không sửa tay snapshot. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 0525cdac2208aee6b8f3fdbf77797b51517537395fc9d957c0b9ff0561dd0a5d |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 7.5 pp |
| Dự đoán Δtoken | 11.1 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 17 / 9 / 3 / 11 |
| Hồi quy protected | 0 |
| Δpass | 15,00 pp |
| McNemar exact p | 0,1460 |
| Khoảng tin cậy 90 % | 2,50 đến 27,50 pp |
| Δtoken | 11,49 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | dev-chunk-50ce085b3a, dev-chunk-5a0b7d48d0, dev-chunk-f227677edf: cả ba visible PASS nhưng evaluator FAIL với edge_empty. Câu 1 yêu cầu từ chối đầu vào rỗng và size không dương, đúng hợp đồng issue.md. Câu 2 yêu cầu giữ batch cuối kể cả khi input ngắn hơn size, đúng issue.md và khắc phục vòng lặp bỏ batch thiếu trong source dev. Dự đoán +7,5 pp và +11,1% token trước val; ước tính token dựa trên độ dài lesson / 4 so với trung bình 460,25 token/task ở dev. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | REJECT (exit 1) vì c=3 vượt max_broken=2. b-c=6 đạt ngưỡng 4; c_protected=0, critical=0 và token tăng 11,49% đều đạt ngưỡng. McNemar exact p=0,145996; PREREG không bắt buộc significance. CI bootstrap 90% từ +2,5 đến +27,5 pp. Không release v1; ACTIVE giữ v0. Rollback drill đạt smoke 3/3, khôi phục state và chặn snapshot không tương thích. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán +7,5 pp, đo +15 pp (20/40 lên 26/40), cao hơn 7,5 pp. Dự đoán token +11,1%, đo +11,4939449% (466,55 lên 520,175 token/task), cao hơn khoảng 0,394 điểm phần trăm. Dự đoán chỉ dựa trên dev; cải thiện thực tế tốt hơn nhưng không đủ để bù vi phạm ngưỡng hồi quy. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | Có 9 cải thiện: chunk 4 (trong đó 1 protected), merge_config 1, normalize_name 1, paginate 1, parse_ts 1, round_money 1. Có 3 hồi quy: val-normalize-name-95239f00a4 (normalize_name), val-round-money-07efdb38e6 và val-round-money-5f2bccfabe (round_money). Dedupe và moving_average không có flip. Nhóm mục tiêu chunk cải thiện 4 và không hồi quy, nhưng các nhóm khác bị ảnh hưởng; không thể kết luận chính xác cơ chế gây từng flip chỉ từ kết quả ghép cặp. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | 40 cặp, chỉ 12 cặp bất đồng nên sai số còn lớn; CI 90% rộng 25 pp và p≈0,1460. Tập tác vụ tổng hợp không đại diện cho mọi lỗi thực tế. Lần này chỉ một ứng viên được khóa trước val; nếu thử nhiều ứng viên rồi chọn theo val, val trở thành dữ liệu chọn mô hình và mức tăng có thể bị thổi phồng. Không dùng val để sửa lại ứng viên đã khóa. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | CHƯA ĐO. Freeze giữ ACTIVE=v0 và hash ứng viên v1. Cần giảng viên đo cả v0 và v1 trên held-out độc lập để so Δpass, hồi quy, token và kiểm tra khả năng tổng quát hóa; chưa đủ bằng chứng kết luận overfit. |
| Bước tiếp theo và cách kiểm chứng | Giữ nguyên v0, PREREG, lock, v1 và trace hiện có. Sau khi hoàn tất lượt này, mở một lượt cải tiến riêng: phân tích các hồi quy để xác định cách cô lập chỉ dẫn theo họ tác vụ, kiểm chứng bằng dữ liệu phát triển mới và bộ test hồi quy, khóa ngưỡng/ứng viên trước khi đánh giá trên tập độc lập mới. Chỉ xem xét release nếu tất cả ngưỡng đã khóa và smoke 3/3 đều đạt. |
