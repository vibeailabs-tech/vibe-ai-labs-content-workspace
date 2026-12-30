# Vibe AI Labs — workspace skill

Chuỗi nội dung: `fb-writing` (bài Facebook) → `poster-layout` (bố cục poster) → `design-brief` (brief thiết kế). Skill `post-to-brief` chạy cả chuỗi, có bước duyệt sau bài viết và sau bố cục.

## Vị trí file

- `.devin/skills/fb-writing`, `poster-layout`, `design-brief`, `titles-to-posters` là **symlink** tới bản gốc:
  - `1. fb-writing/`
  - `2. poster-layout/.devin/skills/poster-layout/`
  - `3. brief-design/skill/`
  - `5. titles-to-posters/`
- `.devin/skills/post-to-brief/` là thư mục thật.
- `brandkit` ở gốc là symlink tới `3. brief-design/brandkit/`.
- Công cụ sửa file không ghi qua symlink: khi sửa skill hoặc brandkit, dùng đường dẫn gốc ở trên. Tìm kiếm đệ quy từ gốc cũng bỏ qua symlink, nên hãy tìm thẳng trong `brandkit/`.
- Kết quả mỗi lần chạy chuỗi nằm trong `outputs/<ngày>-<tên-ngắn>/`.
- `4. poster-frames/` là skill `tin-frame`: đổ ảnh và tiêu đề vào khung tin vuông. Gọi skill, đưa title và ảnh. Không áp giới hạn 8 từ của poster thiết kế. Devin nhận skill này qua symlink `.cursor/skills/tin-frame`; đổi tên thư mục thì phải sửa lại symlink. Phần còn lại của `.cursor/` nằm trong `.gitignore`. Skill này đặt `disable-model-invocation: true` nên công cụ skill không gọi được; cần thì đọc thẳng `4. poster-frames/SKILL.md`.
- `5. titles-to-posters/` là skill `titles-to-posters`: nhận nhiều tiêu đề, tự tìm ảnh chính thức cho từng tiêu đề, dựng bằng khung của `tin-frame` rồi gom PNG đánh số 01, 02… vào `outputs/<ngày>-<tên-bộ>/` (file nguồn nằm trong `source/`). Script của nó tìm `render.py` qua `.cursor/skills/tin-frame`.

## Quy tắc chung

- `poster-layout` chỉ trả một bản phác họa bằng chữ (một khung chứa đúng các dòng chữ của poster, dòng lớn nhất được đánh dấu). Nó không đọc brandkit, không đếm từ, không chia vùng hay giải thích.
- Giới hạn chữ trên poster lấy theo `brandkit/07_Copy_Library/poster-copy-library.md` (tiêu đề ≤ 8 từ, tổng ≤ 30 từ, ≤ 40 từ với danh sách/sự kiện). `design-brief` là bước kiểm tra các mức này.
- Khi viết tiếng Việt, dùng thuật ngữ `open weights`, không viết `mở weights`.
- Workspace chỉ giữ bản mới nhất của mỗi skill. Các bản snapshot cũ và thư mục `*-workspace` đã bị xoá ngày 2026-11-11, trước khi có git, nên không khôi phục được.
- `outputs/` nằm ngoài git. Thư mục này được xoá sạch theo yêu cầu ngày 2026-12-20 (các lần chạy 2026-12-17 đến 2026-12-19) và ngày 2026-12-30 (các lần chạy 2026-12-20 đến 2026-12-29), nên không khôi phục được. Ngày 2026-12-20, brief Hermes Agent nằm lạc trong `brandkit/08_Export_Handoff/` được gỡ khỏi brandkit; bản cũ còn trong lịch sử git (trước commit `85014fc`).
- Workspace là git repo, remote `origin` = https://github.com/vibeailabs-tech/vibe-ai-labs-working (public, nhánh `main`). Bản đưa lên ngày 2026-12-30 là remote `content-workspace` = https://github.com/vibeailabs-tech/vibe-ai-labs-content-workspace (public, nhánh `main`). Repo cũ https://github.com/vibeailabs-tech/vibe-ai-labs-fb-poster-brief là remote `fb-poster-brief`; chỉ push sang đó khi được yêu cầu. Git chưa cấu hình user; commit dùng `-c user.name="vibeailabs-tech" -c user.email="vibeailabs@gmail.com"`.

## Lệnh kiểm tra

- Liệt kê skill Devin nhận được: `devin skills list`
- Rà bài Facebook: `python3 ".devin/skills/fb-writing/scripts/check_post.py" <file> --type content|service`
- Đọc PDF trong brandkit khi không có `pdftotext`: `swift ".devin/skills/design-brief/scripts/pdf_text.swift" <file.pdf>`
- Tải ảnh ứng viên từ bài X hoặc trang web: `python3 ".devin/skills/titles-to-posters/scripts/find_image.py" <link>`
- Dựng bộ poster từ file kê: `python3 ".devin/skills/titles-to-posters/scripts/make_set.py" <file-kê.json> [--only 2]`
