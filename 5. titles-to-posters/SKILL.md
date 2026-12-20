---
name: titles-to-posters
description: Nhận một danh sách tiêu đề (thường là 4 tiêu đề của bản tin AI), tự tìm ảnh chính thức cho từng tiêu đề, đổ ảnh và tiêu đề vào khung tin vuông của Vibe AI Labs (khung của skill tin-frame) rồi xuất cả bộ poster PNG đánh số 01, 02… trong một thư mục. Dùng khi người dùng đưa nhiều tiêu đề và muốn có poster mà không kèm ảnh, ví dụ "4 poster cho 4 title này", "làm poster cho mấy tin này", "tự tìm ảnh bỏ vào", "tự research ảnh", "làm bộ poster tin" - kể cả khi họ không nhắc tên skill. Không dùng khi họ đã đưa sẵn ảnh cho một poster lẻ (đó là việc của tin-frame), khi cần poster tự thiết kế hoặc design brief, hay khi chỉ xin danh sách tiêu đề.
argument-hint: "<các tiêu đề, mỗi dòng một tiêu đề>"
allowed-tools:
  - read
---

# Từ tiêu đề đến bộ poster tin

Người dùng đưa các tiêu đề, thường là 4. Với mỗi tiêu đề: tìm một ảnh chính thức nói đúng tin đó, đổ ảnh và tiêu đề vào khung tin, rồi gom cả bộ PNG vào một thư mục, đánh số theo đúng thứ tự họ đưa.

Skill này không có khung riêng. Khung, cỡ chữ, nhãn và cách rút gọn tiêu đề là của skill `tin-frame`. Công cụ skill không gọi được `tin-frame`, nên hãy đọc thẳng `4. poster-frames/SKILL.md` trước khi làm. Hai bên lệch nhau thì theo `tin-frame`.

## Đầu vào

- Mỗi dòng một tiêu đề. Giữ nguyên văn và giữ thứ tự. Ít hay nhiều hơn 4 tiêu đề vẫn làm như nhau.
- Tiêu đề nào người dùng đã đưa ảnh thì dùng ảnh đó, không tìm ảnh khác.
- Link nguồn của từng tin đã có trong cuộc trò chuyện (bài X, blog, thông cáo) là điểm bắt đầu tốt nhất. Không hỏi lại những gì đã có.
- Nhãn, cụm tô xanh và số in trên poster chỉ dùng khi họ yêu cầu.

Chưa có tiêu đề thì hỏi đúng phần đó rồi dừng.

## Quy trình

### 1. Tìm ảnh cho từng tiêu đề

Ảnh phải nói đúng thứ tiêu đề nói tới: đúng sản phẩm, đúng phiên bản, đúng sự kiện. Lấy theo thứ tự ưu tiên:

1. Ảnh trong bài công bố chính thức của hãng: ảnh trong bài X, ảnh bìa bài blog, ảnh chia sẻ (`og:image`) của trang sản phẩm hoặc thông cáo.
2. Ảnh header hoặc logo trong newsroom, press kit của hãng, khi tin chưa có ảnh riêng (ví dụ tin mới ở mức báo chí đưa lại).

Không dùng:

- Ảnh của hãng thông tấn và kho ảnh (Getty, Reuters, AP, Shutterstock…), ảnh minh họa của báo khác.
- Ảnh do tài khoản đưa tin hoặc người hâm mộ tự làm, ảnh có watermark.
- Ảnh của phiên bản cũ, ảnh chân dung người không phải nhân vật chính của tin.
- Ảnh tự tạo bằng AI và `4. poster-frames/mau/nen.svg`.

Lý do: poster lên fanpage chính thức. Một ảnh sai phiên bản hoặc ảnh báo chí có bản quyền gây hại nhiều hơn là thiếu một tấm.

Dùng web search và web fetch để ra đúng trang chính thức, rồi tải ảnh ứng viên:

```bash
python3 ".devin/skills/titles-to-posters/scripts/find_image.py" "<link bài X hoặc trang chính thức>" --prefix <tên-ngắn>
```

Script lấy ảnh và ảnh bìa video trong bài X (kèm ảnh chia sẻ của các link trong bài), hoặc `og:image` của một trang web. Nó lưu vào thư mục tạm, in đường dẫn và kích thước. Truyền được nhiều link một lần.

**Mở từng ảnh ứng viên ra xem rồi mới chọn.** Kích thước không cho biết ảnh có đúng tin hay không. Khi nhiều ảnh cùng đạt, ưu tiên ảnh có tên hoặc giao diện sản phẩm, ảnh ngang rộng từ 1600px, chủ thể nằm giữa. Ảnh bìa video thường chỉ là một khung hình bất kỳ, nên xếp sau ảnh bìa blog và ảnh chia sẻ. Ghi lại link nguồn của ảnh đã chọn.

Tiêu đề nào không tìm được ảnh đạt yêu cầu (kể cả tiêu đề kiến thức chung, không gắn với sản phẩm hay sự kiện nào): vẫn làm các tiêu đề còn lại, rồi nói rõ tiêu đề đó thiếu ảnh, đã thử nguồn nào, và xin ảnh. Không lấy ảnh kém liên quan cho đủ bộ.

### 2. Viết file kê

Lưu một file JSON vào thư mục tạm. `set` là tên ngắn không dấu của cả bộ. Trong ngày đã có bộ cùng tên từ lần chạy khác thì đặt tên khác (ví dụ `ban-tin-ai-toi`), vì script ghi đè tấm cùng số trong cùng thư mục.

```json
{
  "set": "ban-tin-ai",
  "posters": [
    {
      "title": "Seedance 2.6 sắp lên CapCut,|tạo video 4K gốc",
      "slug": "seedance-capcut-4k",
      "image": "/đường/dẫn/x-capcutapp-1.jpg",
      "source": "https://x.com/capcutapp/status/2133170054439313533",
      "pad": "bottom",
      "pad_band": 58
    },
    {
      "title": "LangChain ra raven-1|để chấm điểm agent|đang chạy thật",
      "slug": "langchain-raven-1",
      "image": "/đường/dẫn/langchain-1.png",
      "source": "https://www.langchain.com/blog/raven-1-evaluating-agent-trajectories"
    }
  ]
}
```

| Trường | Ý nghĩa |
|---|---|
| `title` | Bắt buộc. Nguyên văn tiêu đề. Ngắt dòng bằng dấu gạch đứng, như ví dụ trên. |
| `image` | Đường dẫn ảnh đã chọn. Tấm chưa có ảnh thì bỏ trống; nó vẫn giữ số thứ tự của mình. |
| `slug` | Tên file không dấu, 2–4 từ khóa của tin. Bỏ trống thì lấy vài từ đầu của tiêu đề. |
| `source` | Link nguồn của ảnh. Được lưu lại cùng bộ poster. |
| `crop` | Vùng giữ lại khi ảnh bị cắt, ví dụ `center top`, `left center`, `30% center`. Mặc định căn giữa. |
| `pad`, `pad_mode`, `pad_band` | Nối thêm ảnh theo chiều dọc để giữ trọn chiều ngang. Xem mục "Ảnh và ô ảnh". |
| `upscale` | Đặt `false` để không tự phóng ảnh nhỏ. |
| `hl` | Cụm tô xanh. Chỉ khi người dùng chỉ rõ. |

Ở cấp ngoài cùng: `nhan` đổi nhãn cho cả bộ, `"so": true` dùng khung có số 01, 02… in trên poster (tiêu đề khi đó tối đa 2 dòng). Cả hai chỉ dùng khi người dùng yêu cầu.

### 3. Dựng bộ poster

```bash
python3 ".devin/skills/titles-to-posters/scripts/make_set.py" <file-kê.json>
```

Script chuẩn bị ảnh, gọi `render.py` của `tin-frame` cho từng mục, rồi xếp kết quả:

```
outputs/<ngày>-<set>/
├── 01-<slug>.png
├── 02-<slug>.png
├── …
└── source/        posters.json (file kê đã dùng) và mỗi tấm một thư mục chứa poster.html, ảnh
```

Với mỗi tấm, script in ra các dòng tiêu đề đúng như trên poster và những gì đã làm với ảnh. Có tấm chưa có ảnh thì dựng các tấm còn lại bằng `--only`, ví dụ `--only 1,3,4`.

### 4. Kiểm tra và sửa

Sửa file kê rồi dựng lại riêng tấm cần sửa: `make_set.py <file-kê.json> --only 2`. Sửa một bộ đã giao ở phiên trước thì chạy với `outputs/<ngày>-<set>/source/posters.json`.

Tiêu đề, đọc từ các dòng script in ra:

- `CẢNH BÁO: tiêu đề bị cắt`: rút gọn tiêu đề theo quy tắc của `tin-frame`. Giữ chủ thể, hành động, số liệu và điều kiện làm đổi nghĩa như "được cho là". Không kết thúc bằng từ nối, không thêm dấu ba chấm, không đổi cỡ chữ. Chỉ rút gọn trên poster.
- Dòng cuối chỉ có một từ, một từ ghép bị tách đôi giữa hai dòng (`SỰ / CỐ`), hoặc các dòng dài ngắn quá lệch: ngắt lại bằng `|` theo cụm nghĩa.

Sau đó mở từng PNG ra xem, vì script không nhìn được ảnh. Cần sửa khi:

- Chữ hoặc logo trong ảnh bị cắt, hoặc dính sát mép khung.
- Mặt người, sản phẩm bị cắt, hoặc nhãn che mất chi tiết chính.
- Ảnh mờ, vỡ sau khi phóng.
- Phần đệm lộ rõ: chữ bị lặp lại, vệt sọc.

### 5. Trả lời

Đưa đường dẫn thư mục và danh sách PNG theo thứ tự. Mỗi tấm ghi một dòng nguồn ảnh. Nêu ngắn gọn: ảnh nào đã đệm hoặc phóng, tiêu đề nào phải rút gọn so với nguyên văn, tiêu đề nào còn thiếu ảnh. Nhắc một câu rằng ảnh thuộc về các hãng để người dùng cân nhắc trước khi đăng. Không kể lại quá trình tìm.

## Ảnh và ô ảnh

Ô ảnh của khung rộng 1036px, cao 628px (tỉ lệ 1,65). Ảnh luôn phủ kín ô, phần thừa bị cắt. Ảnh 16:9 mất khoảng 3,6% mỗi bên. Script in ra khung cắt bao nhiêu khi căn giữa.

- Chủ thể hoặc chữ lệch về một phía: đặt `crop`.
- Chữ trong ảnh chạy sát cả hai mép trái phải: đặt `pad` là `bottom`, `top` hoặc `both`. Script nối thêm ảnh ở phía đó cho vừa tỉ lệ ô ảnh, nhờ vậy giữ trọn chiều ngang. Chọn phía ít chi tiết hơn. Mép dưới thường hợp nhất vì khung phủ một lớp tối và đặt nhãn ở đó.
  - `pad_mode: reflect` (mặc định) lật gương dải ảnh sát mép. Hợp với ảnh chụp, nền tối hoặc mờ.
  - `pad_mode: edge` kéo dài hàng điểm ảnh ngoài cùng. Hợp với nền phẳng một màu.
  - `pad_band` là chiều cao (px) của dải được lật, mặc định bằng phần cần nối. Dải đó có chữ thì thu nhỏ lại cho nằm ngoài dòng chữ, nếu không chữ sẽ bị lặp lại.
- Ảnh nhỏ: script tự phóng cho đủ khổ xuất 2160px và báo lại. Bản phóng từ 2 lần trở lên thường mờ thấy rõ, nên tìm ảnh lớn hơn trước khi chấp nhận.

Chỉ chuẩn bị ảnh cho vừa khung. Không ghép chữ, không chỉnh màu, không xóa chi tiết trong ảnh của hãng.
