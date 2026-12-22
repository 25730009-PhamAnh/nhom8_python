ref khủng game khủng long trên Chrome với lối chơi mới
1. Vẫn là khủng long chạy vượt chướng ngại vật giống bản original
1. Khi đụng chướng ngại vật sẽ phải giải bài tập tiếng anh trong thời gian quy định
1. trả lời đúng thì đi tiếp 
1. trả lời sai sẽ mất 1 tim (có 3 tim)

## Công nghệ

1. Ngôn ngữ: Python 3.14
1. Thư viện game: **pygame-ce** (`pip install pygame-ce`, trong code vẫn `import pygame`)
   1. Không dùng `pygame` bản gốc vì chưa có bản cài cho Python 3.14
   1. Có cân nhắc PyQt6 nhưng không chọn: nhảy, trọng lực, va chạm, game loop đều phải tự viết bằng QTimer/QGraphicsScene. Thầy cô không bắt buộc thư viện nào
1. Câu hỏi tiếng Anh: file `questions.json`, đọc bằng module `json` có sẵn
1. Hình ảnh & âm thanh: file local, nhóm cung cấp sau
   1. `assets/images/` (PNG nền trong suốt), `assets/sounds/` (WAV hoặc OGG), tên file cố định
   1. Thiếu file thì game vẽ khối màu thay hình và chạy không tiếng, không bị crash
1. Tổ chức code: OOP (Chương 08), chia module/package (Chương 06), xử lý ngoại lệ khi thiếu/hỏng file (Chương 07)
1. Làm nhóm: Git + GitHub (repo `nhom8_python`), `requirements.txt` để mọi người cài cùng phiên bản
