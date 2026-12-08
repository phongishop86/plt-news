# PLT News — Trang tin công nghệ nghe được

Trang tin tức audio của **Phát Lộc Tech**. Người dùng bấm **PLAY** để nghe tin,
chọn **giọng Nam/Nữ** và **ngôn ngữ (Việt / Anh / Trung / Hàn)** để vừa cập nhật
tin vừa luyện nghe.

## Tính năng
- Thanh audio chạy ở đầu trang: PLAY/Dừng, tin trước/sau, tốc độ đọc.
- Sidebar lĩnh vực: Công nghệ, Thời sự, Xu hướng công nghệ, Mạng xã hội.
- Tab cờ quốc gia ở góc trên: bấm đổi cả giao diện và nội dung sang tiếng đó.
- Mỗi tin có nút PLAY riêng; có bản chữ để vừa nghe vừa đọc.
- Giọng đọc dùng Web Speech API sẵn trong trình duyệt (không cần API key).

## Chạy
Trang tĩnh một file. Mở `index.html` bằng trình duyệt, hoặc bật GitHub Pages
(Settings → Pages → Branch: main → /root). Có file `.nojekyll` để Pages phục vụ
nguyên trạng.

## Trỏ tên miền news.phatloctech.vn
Tạo bản ghi CNAME `news` trỏ về `<user>.github.io`, thêm file `CNAME` chứa
`news.phatloctech.vn`, rồi bật Custom domain trong Settings → Pages.

## Giới hạn & hướng nâng cấp
Web Speech đọc bằng giọng có sẵn trên máy người dùng, nên chất giọng và việc có
đủ 4 thứ tiếng phụ thuộc thiết bị. Để giọng ổn định và đều trên mọi máy, chuyển
sang **file âm thanh tạo sẵn** bằng Google Cloud TTS (miễn phí tới 4 triệu ký
tự/tháng) hoặc FPT.AI, rồi thay phần đọc bằng phát file MP3.

## Nội dung
Tin nằm trong `news.json` (mỗi tin có 4 bản ngôn ngữ và link nguồn thật).
Một tác vụ Claude theo lịch cập nhật file này mỗi sáng: thêm tin mới, bỏ tin cũ,
chạy `python3 scripts/validate_news.py` rồi commit lên `main`.
Sửa giao diện thì sửa `index.html`; thêm/bớt tin thì chỉ sửa `news.json`.

## Điểm báo
GitHub Actions chạy 30 phút/lần (`.github/workflows/ticker.yml` gọi `.github/workflows/pages.yml`): `scripts/fetch_feeds.py` đọc RSS các báo trong `scripts/feeds.json`, giữ tin 72 giờ qua (tối đa 1500 tin, bỏ trùng) và tạo `feed.json` khi đăng trang — file này không lưu vào repo. Chỉ lấy tiêu đề, mô tả ngắn và link bài gốc. Thêm/bớt báo: sửa `scripts/feeds.json`.
