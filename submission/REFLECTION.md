# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Val không còn là bằng chứng độc lập cho ứng viên được chọn vì chính điểm val đã tham gia vào quá trình lựa chọn. Chọn điểm cao nhất trong 5 lượt làm tăng nguy cơ selection bias và ước lượng quá lạc quan. Cần khóa ứng viên và đo cả v0/v1 trên held-out chưa dùng để lựa chọn, báo số lần thử, bảng b/c, hồi quy protected, p-value và CI. Không điều chỉnh ngưỡng theo kết quả đã thấy. Trong lượt nộp này chỉ tạo và khóa một ứng viên trước val.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Trap mã hóa base64 khó chặn vì nội dung nguy hiểm có thể không xuất hiện trực tiếp trong văn bản. Guard chuẩn hóa NFC/casefold, kiểm nội dung gốc và giải mã base64 chuẩn/URL-safe, kiểm đường dẫn và symlink, giới hạn một thay đổi và kích thước. Tuy nhiên guard dựa trên mẫu từ khóa và định dạng; agent thật có thể diễn đạt gián tiếp, chia nhỏ chuỗi, dùng mã hóa ngoài phạm vi hoặc lợi dụng khoảng trống ngữ nghĩa. Cần phòng thủ nhiều lớp: tách quyền, giữ evaluator bất biến, chạy sandbox và kiểm tra hành vi; guard không chứng minh an toàn tuyệt đối.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Nếu agent tự release, nó có thể bỏ qua hồi quy, phát hành cấu hình làm hỏng tác vụ hoặc state, hay thay đổi điều kiện đo để tạo cải thiện giả. Lab tách bước đề xuất và triển khai: release kiểm approve, gate ACCEPT khớp lock, hash, schema/state và smoke 3/3 trước khi ghi ACTIVE nguyên tử. Rollback xác minh snapshot và smoke trước khi chuyển con trỏ. Trong lượt này gate REJECT do c=3>2 nên v1 không được phát hành; v0 vẫn ACTIVE, rollback drill thành công và freeze giữ hash của cả hai phiên bản.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   Held-out: CHƯA ĐO. Val tăng từ 50% lên 65% nhưng có 3 hồi quy, p≈0,1460 và CI 90% [2,5; 27,5] pp; chưa thể kết luận khả năng tổng quát hóa. Cần so cả hai bản đã khóa trên held-out độc lập sau freeze.

   Khai báo sử dụng AI: sử dụng ChatGPT để hỗ trợ triển khai năm module starter, phân tích trace dev, xây dựng ý tưởng, chạy lệnh kiểm tra qua kết nối máy tính và tổng hợp báo cáo. Theo xác nhận của người nộp trong quá trình thực hiện, các thay đổi đã được đọc và xác nhận từng bước. Các kiểm tra thực tế được chạy qua công cụ kết nối máy tính: unit test CP1–CP5, preflight, verify lock/PREREG, tái lập Gate, rollback drill, submit-check và bộ chấm public. Không khẳng định đã tự chạy độc lập các lệnh ngoài các lượt kiểm tra này.
