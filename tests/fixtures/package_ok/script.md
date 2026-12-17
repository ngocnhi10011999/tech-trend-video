# example/fastparse

[00:00-00:03] HOOK: Đọc file CSV nhanh gấp 8 lần pandas, có thật không?
[00:03-00:15] WHAT: Đây là fastparse, một thư viện Python nhưng phần lõi được viết bằng Rust. Nó chỉ làm đúng một việc: đọc những file CSV thật lớn, thật nhanh, mà không ngốn hết bộ nhớ máy bạn.
[00:15-00:30] WHY: Repo này đang có hơn 12 nghìn sao trên GitHub, và riêng hôm nay đã tăng thêm 1.850 sao, đứng trong nhóm đầu của GitHub Trending. Lý do rất đơn giản: ai làm dữ liệu cũng từng ngồi chờ pandas đọc file đến mức muốn tắt máy.
[00:30-00:48] HOW: Theo benchmark trong README, khi đọc một file 2 GB, fastparse nhanh hơn 8x so với pandas 2.2. Điều hay nhất là cách dùng gần như giống hệt, bạn đổi một dòng import là chạy được, kết quả vẫn trả về dạng bảng quen thuộc để làm tiếp.
[00:48-01:00] WHO: Nếu bạn là data engineer, hay đơn giản là thường xuyên phải mở những file log, file export cả trăm nghìn dòng, thì đây là thứ đáng thử ngay trong tuần này trước khi viết thêm code tối ưu.
[01:00-01:08] CTA: Follow kênh để xem một repo hot mỗi ngày, link repo mình để ở bình luận ghim nhé.
