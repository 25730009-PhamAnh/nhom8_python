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
| `Space` | Bắt đầu (ở màn hình bắt đầu), nhảy (giữ lâu nhảy cao hơn), chơi lại (ở màn hình thua) |
| `↑` | Nhảy (giữ lâu nhảy cao hơn) |
| `↓` | Giữ khi đang chạy: cúi. Bấm khi đang trên không: rơi nhanh |
| `1` – `4` hoặc click | Chọn đáp án khi đang hiện bảng câu hỏi |
| `Esc` | Đang chơi, đang trả lời câu hỏi hoặc ở màn hình thua: về màn hình bắt đầu. Ở màn hình bắt đầu: thoát |
| Nút đóng cửa sổ | Thoát |

Đụng chướng ngại vật thì phải trả lời một câu hỏi tiếng Anh trong 20 giây. Đúng thì đếm 3‑2‑1 rồi chạy tiếp. Sai hoặc hết giờ thì mất một tim và phải trả lời câu khác. Hết tim thì sang màn hình thua.

## Unit test

Chỉ module event (`game/events/`) có unit test. Chạy ở thư mục gốc, sau khi đã kích hoạt môi trường ảo:

```bash
python -m unittest -v
```

GitHub cũng tự chạy các test này cho mỗi PR và mỗi lần có code mới vào `main` (`.github/workflows/test.yml`). Kết quả hiện ở dấu ✓/✗ cạnh commit và trong tab Actions.

## Cấu trúc thư mục

```
nhom8_python/
├── main.py          điểm khởi chạy
├── game/
│   ├── core/        Module 1 · Game Core (#2)
│   ├── quiz/        Module 2 · Quiz (#3)
│   ├── manager/     Module 3 · Game Manager (#4)
│   └── events/      gửi và nhận event giữa các module (#24)
├── tests/           unit test (hiện chỉ module event)
├── .github/         GitHub tự chạy unit test (workflows/test.yml)
├── data/            bộ câu hỏi, game config, điểm cao
└── assets/          hình, âm thanh, font
    ├── images/
    ├── sounds/
    └── fonts/
```

## Nguồn hình ảnh và font

Hình lấy từ bộ [New Platformer Pack](https://kenney.nl/assets/new-platformer-pack) của Kenney (giấy phép CC0). Font là [Pixelify Sans](https://github.com/googlefonts/Pixelify-Sans) (giấy phép SIL OFL 1.1). Chi tiết xem [`assets/CREDITS.md`](assets/CREDITS.md).
