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

## Unit test

Chỉ module event (`game/events/`) có unit test. Chạy ở thư mục gốc, sau khi đã kích hoạt môi trường ảo:

```bash
python -m unittest -v
```

GitHub cũng tự chạy các test này cho mỗi PR và mỗi lần có code mới vào `main` (`.github/workflows/test.yml`). Kết quả hiện ở dấu ✓/✗ cạnh commit và trong tab Actions.

## Chướng ngại vật

Chướng ngại vật và cách xếp chúng nằm trong `data/obstacles/`, sửa ở đó không cần đụng code.

**Thêm chướng ngại vật mới:** chép hình vào `assets/images/`, rồi thêm một dòng vào `data/obstacles/obstacles.json`:

```json
{"id": "cactus", "type": "ground", "frames": ["obstacle_cactus.png"]}
```

- `type`: `ground` (dưới đất) hoặc `air` (trên trời), chỉ để game biết vẽ ở đâu.
- `frames`: tên các file hình. Nhiều file thì thành hình động.

**Viết pattern** trong `data/obstacles/patterns.json`. Mỗi pattern là một đoạn chướng ngại vật xếp sẵn:

```json
{"name": "da roi ong", "obstacles": [["rock", 0], ["bee", 450, "head"]]}
```

- Dưới đất: `[id, x]`. Trên trời: `[id, x, độ cao]`, độ cao là `"low"` (bay thấp, phải nhảy) hoặc `"head"` (ngang đầu, phải cúi).
- `x` tính bằng px, đo từ chướng ngại vật đầu tiên của pattern. Tạm thời game bốc pattern ngẫu nhiên.

Viết sai thì game bỏ qua chỗ sai và in `Warning: ...` ra terminal, không bị văng.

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

## Nguồn hình ảnh

Hình lấy từ bộ [New Platformer Pack](https://kenney.nl/assets/new-platformer-pack) của Kenney (giấy phép CC0). Chi tiết xem [`assets/CREDITS.md`](assets/CREDITS.md).
