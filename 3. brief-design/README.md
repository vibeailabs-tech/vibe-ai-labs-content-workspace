# 3. brief-design

Skill `design-brief` và brandkit mà skill đọc.

```
3. brief-design/
├── skill/        ← skill design-brief (SKILL.md + scripts/)
├── brandkit/     ← Vibe AI Labs Design Team Kit (poster) v1.0
└── .claude/skills/design-brief → ../../skill   (để Claude Code nhận ra skill)
```

## Cách dùng

1. Từ gốc workspace, skill đã được nối sẵn qua `.devin/skills/design-brief` và brandkit qua symlink `brandkit`. Muốn dùng riêng thư mục này thì mở Claude Code tại `3. brief-design/`.
2. Gõ yêu cầu thiết kế, ví dụ: "làm poster giới thiệu dịch vụ chatbot cho Facebook". Skill sẽ đọc `brandkit/`, hỏi lại phần còn thiếu, rồi trả design brief.
3. Đổi brandkit: xóa nội dung `brandkit/` và dán brandkit mới vào (giữ nguyên cấu trúc thư mục của brandkit).

PDF: cần `pdftotext` (`brew install poppler`); nếu chưa có, skill dùng `skill/scripts/pdf_text.swift` (macOS).
