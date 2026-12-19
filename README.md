# nhom8_python
Đồ án Lập trình Python — Nhóm Ctrl S

**English Dash** — game chạy né chướng ngại vật, đụng chướng ngại vật thì phải trả lời câu hỏi tiếng Anh mới được chơi tiếp.

## Yêu cầu

- Python 3 (3.14+)
- Thư viện: `pygame-ce` (ghi trong `requirements.txt`, trong code vẫn `import pygame`)

## Cài đặt

Tạo môi trường ảo `.venv` trong thư mục repo rồi cài thư viện.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows**

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Nếu dùng PowerShell mà bị báo lỗi `running scripts is disabled on this system` ở bước `activate`, chạy lệnh sau một lần rồi thử lại:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Chạy

Mỗi lần mở terminal mới phải kích hoạt lại môi trường ảo rồi mới chạy game.

**macOS / Linux**

```bash
source .venv/bin/activate
python main.py
```

**Windows**

```bat
.venv\Scripts\activate
python main.py
```

**Điều khiển**

| Phím | Tác dụng |
|---|---|
| `Space` / `↑` | Nhảy (giữ lâu nhảy cao hơn) |
| `↓` | Giữ khi đang chạy: cúi. Bấm khi đang trên không: rơi nhanh |
| `Esc` hoặc nút đóng cửa sổ | Thoát |

## Cấu trúc thư mục

```
nhom8_python/
├── main.py          điểm khởi chạy
├── game/
│   ├── core/        Module 1 · Game Core (#2)
│   ├── quiz/        Module 2 · Quiz (#3)
│   └── manager/     Module 3 · Game Manager (#4)
├── data/            bộ câu hỏi, game config, điểm cao
└── assets/          hình, âm thanh, font
    ├── images/
    ├── sounds/
    └── fonts/
```

## Hình ảnh

Game nạp hình trong `assets/images/` theo tên file:

| File | Dùng cho |
|---|---|
| `player_run_1.png`, `player_run_2.png`, … | Các khung nhân vật chạy |
| `player_jump.png` | Nhân vật đang nhảy |
| `player_duck_1.png`, `player_duck_2.png`, … | Các khung nhân vật cúi |
| `ground.png` | Một ô mặt đất, game lát ngang cho kín màn hình |

- Game dùng hình đúng cỡ của file, không tự phóng to thu nhỏ. Nhân vật nên cao khoảng 70 px; hình cúi thấp và rộng hơn hình chạy.
- Dùng PNG nền trong suốt.
- Các khung đánh số phải bắt đầu từ `_1` và liền nhau. Muốn thêm khung thì đặt tên tiếp `_3`, `_4`…, không cần sửa code. Game dừng nạp ở số đầu tiên bị thiếu.
- Thiếu `player_jump.png`, `ground.png` hoặc khung `_1` của một tư thế thì game vẽ hình xám thay cho cả phần đó.
- Hình hiện tại là hình tạm, xem nguồn ở [`assets/CREDITS.md`](assets/CREDITS.md).
