# nhom8_python
Đồ án Lập trình Python — Nhóm Ctrl S

**English Dash** — game chạy né chướng ngại vật, đụng chướng ngại vật thì phải trả lời câu hỏi tiếng Anh mới được chơi tiếp.

## Yêu cầu

- Python 3 (3.14+)
- MySQL chạy trên máy mình: Quiz Manager lưu câu hỏi ở đây
- Thư viện ghi trong `requirements.txt` (`pygame-ce` trong code vẫn `import pygame`)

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

## Khởi tạo database câu hỏi

Câu hỏi nằm trong MySQL. Chỉ Quiz Manager kết nối MySQL, còn game lấy câu hỏi từ API của Quiz Manager:

```
game ──HTTP──► Quiz Manager (127.0.0.1:5001) ──► MySQL
```

Mục này chỉ phải làm một lần trên mỗi máy, làm xong mới chơi được.

Cài MySQL Server và khởi động dịch vụ:

**macOS (Homebrew)**

```bash
brew install mysql
brew services start mysql
```

**Windows**

Tải và cài **MySQL Installer** từ [trang tải MySQL Community](https://dev.mysql.com/downloads/installer/). Chọn MySQL Server, đặt mật khẩu cho tài khoản `root` trong bước cấu hình và bảo đảm dịch vụ MySQL đang chạy. Nếu cần khởi động từ PowerShell, dùng tên service trên máy (thường là `MySQL80`):

```powershell
Start-Service MySQL80
```

Từ thư mục gốc repo, tạo file cấu hình riêng cho máy:

**macOS / Linux**

```bash
cp quiz_manager/database/connection.example.json quiz_manager/database/connection.json
```

**Windows PowerShell**

```powershell
Copy-Item quiz_manager/database/connection.example.json quiz_manager/database/connection.json
```

Sửa `quiz_manager/database/connection.json` để điền `host`, `port`, `user`, `password` và `database`. File cấu hình này nằm trong `.gitignore`, không commit mật khẩu lên Git.

Máy đã cài từ trước:

- Chuyển `data/database.json` thành `quiz_manager/database/connection.json`, nội dung giữ nguyên.
- Chạy lại `pip install -r requirements.txt` và file `quiz_manager/database/schema.sql` ở bước dưới.
- Điểm cao cũ không dùng tiếp được, vì giờ mỗi cấp có điểm cao riêng. Mọi cấp bắt đầu lại từ 0.
- Sau đó xoá thư mục `data/` cũ nếu còn.

Sau đó chạy file `quiz_manager/database/schema.sql` để tạo database và các bảng:

**macOS / Linux**

```bash
mysql -u root -p < quiz_manager/database/schema.sql
```

**Windows**

Mở file `quiz_manager/database/schema.sql` trong MySQL Workbench rồi chạy toàn bộ file.

File này tạo database `english_dash`, các bảng `levels`, `topics`, `questions` và thêm 100 câu hỏi, nên hãy giữ `database` là `english_dash` trong `quiz_manager/database/connection.json`. Chạy lại thì các câu đang có được giữ nguyên. Riêng câu gốc đã bị xoá, hoặc đã sửa phần câu hỏi trong Quiz Manager, sẽ được thêm lại.

Nếu máy đã có bảng `questions` tạo từ bản cũ (PR #78), tên cột đã đổi nên phải xóa bảng cũ rồi chạy lại `schema.sql`. Lệnh này xóa luôn các câu hỏi trong bảng cũ:

```sql
DROP TABLE english_dash.questions;
```

## Mở Quiz Manager

Sau khi đã kích hoạt môi trường ảo, cài `requirements.txt`, tạo `quiz_manager/database/connection.json` và chạy `quiz_manager/database/schema.sql`, bật Quiz Manager bằng lệnh:

```bash
python -m quiz_manager
```

Mở [http://127.0.0.1:5001](http://127.0.0.1:5001) trên máy đang chạy chương trình. Mọi thao tác nằm trên một trang, không phải tải lại:

- **Tìm và lọc:** gõ chữ hoặc chọn cấp độ, chủ đề là danh sách đổi ngay. Mỗi trang 10 câu.
- **Thêm câu hỏi**, **Sửa:** mở form ngay trên trang. Nhập sai thì lỗi hiện dưới ô đó, chữ đã gõ còn nguyên.
- **Xoá:** hỏi lại trước khi xoá.
- **Cấp độ & Chủ đề:** mở panel bên phải để thêm hoặc xoá. Cấp độ hay chủ đề còn câu hỏi đang dùng thì không xoá được.

Trang chỉ mở được trên máy đang chạy và không cần mạng. Nếu MySQL chưa sẵn sàng hoặc chưa có bảng, trang hiện cách sửa và nút **Thử lại**.

Game lấy câu hỏi từ `GET /api/questions` và danh sách cấp từ `GET /api/levels` của chương trình này, nên phải để nó chạy trong lúc chơi. Sửa câu hỏi xong thì lượt chơi kế tiếp dùng nội dung mới, không phải mở lại game.

Thêm, đổi tên hoặc xoá cấp thì màn hình bắt đầu của game cũng đổi theo. Game đọc danh sách cấp lúc mở và đầu mỗi lượt, nên nếu đang mở game thì phải vào một lượt rồi bấm `Esc`, hoặc mở lại game. Cần biết khi sửa cấp:

- Game xếp cấp từ dễ tới khó theo bảng chữ cái, nên đặt tên kiểu `A1`, `B2`, `C2`. Tên như `STARTER` sẽ bị xếp sau `C1`, thành cấp khó nhất.
- Cấp chưa có câu hỏi vẫn chọn được; game tạm lấy câu ở cấp thấp hơn gần nhất.
- Điểm cao lưu theo tên cấp, nên đổi tên cấp thì điểm cao của cấp đó bắt đầu lại từ 0.

## Chạy

Cần hai terminal: một cái chạy Quiz Manager (mục trên) và để nguyên, một cái chạy game. Mỗi lần mở terminal mới phải kích hoạt lại môi trường ảo.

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

Nếu màn hình bắt đầu hiện `CHECK QUIZ MANAGER AND RESTART` thì game chưa lấy được câu hỏi nào. Xem nguyên nhân ở dòng `Warning` trong terminal của game: thường là chưa bật Quiz Manager hoặc MySQL. Sửa xong thì mở lại game.

**Điều khiển**

| Phím | Tác dụng |
|---|---|
| `←` `→` | Chọn cấp độ (ở màn hình bắt đầu) |
| `Space` | Bắt đầu (ở màn hình bắt đầu), nhảy (giữ lâu nhảy cao hơn), chơi lại cùng cấp (ở màn hình thua) |
| `↑` | Nhảy (giữ lâu nhảy cao hơn) |
| `↓` | Giữ khi đang chạy: cúi. Bấm khi đang trên không: rơi nhanh |
| `1` – `4` hoặc click | Chọn đáp án khi đang hiện bảng câu hỏi |
| `Esc` | Đang chơi, đang trả lời câu hỏi hoặc ở màn hình thua: về màn hình bắt đầu. Ở màn hình bắt đầu: thoát |
| Nút đóng cửa sổ | Thoát |

Câu hỏi lấy theo cấp đã chọn, và cấp giữ nguyên cả lượt. Muốn đổi cấp thì bấm `Esc` về màn hình bắt đầu. Mỗi cấp có điểm cao riêng.

Đụng chướng ngại vật thì phải trả lời một câu hỏi tiếng Anh trong 20 giây. Đúng thì chạy tiếp ngay. Sai hoặc hết giờ thì mất một tim rồi chạy tiếp. Hết tim thì sang màn hình thua.

## Game Manager

`GameManager` (`game/manager/`) giữ tim, cấp độ, tốc độ và điểm cao, đồng thời chọn pattern chướng ngại vật và câu hỏi. Game Core không gọi Quiz: `GameManager` lấy câu hỏi rồi gửi qua event. Nó không cần pygame và chỉ nói chuyện với Game Core bằng event qua bus. Muốn có câu hỏi thì phải bật [Quiz Manager](#mở-quiz-manager) trước.

### Cách dùng

Tạo `GameManager(bus)` **sau** khi bên nhận đã `listen`, vì nó gửi các cấp và điểm cao ngay lúc được tạo, mà bus bỏ event khi chưa có ai nghe. Bus giữ `GameManager` nên không cần gán vào biến. Trong game, `main.py` đã làm sẵn việc này.

Đoạn sau chạy thử `GameManager` mà không mở cửa sổ game. Lưu thành một file `.py` ở thư mục gốc (đừng commit) rồi chạy:

```python
from game.events import Channel, EventBus
from game.events.definitions import LevelChanged, PlayerHit, RunStarted, ScoreChanged, ShowQuiz, SpeedChanged
from game.manager import GameManager


def on_level(event: LevelChanged) -> None:
    print(event)


def on_speed(event: SpeedChanged) -> None:
    print(event)


def on_quiz(event: ShowQuiz) -> None:
    print(f"ShowQuiz(death={event.death}, level={event.level!r})")  # event còn chở cả câu hỏi và đáp án


with EventBus() as bus:
    for handler in (on_level, on_speed, on_quiz):
        bus.listen(Channel.MANAGER, handler)
    GameManager(bus)
    bus.send(Channel.CORE, RunStarted("A1"))
    bus.send(Channel.CORE, ScoreChanged(1000))
    bus.send(Channel.CORE, PlayerHit())
    input("Nhấn Enter để thoát\n")  # chờ các luồng của bus gửi xong
```

Kết quả (dòng "Nhấn Enter để thoát" có thể hiện xen vào giữa):

```
LevelChanged(level='A1')
SpeedChanged(speed=360.0)
SpeedChanged(speed=480.0)
ShowQuiz(death=1, level='A1')
```

### Event

| Nhận từ Core (`Channel.CORE`) | Gửi lại (`Channel.MANAGER`) |
|---|---|
| *(lúc vừa tạo `GameManager`)* | `HighScoreChanged` cho từng cấp, `LevelListChanged`, thêm `NoQuestions` nếu Quiz không có câu nào |
| `RunStarted` kèm cấp đã chọn | `LivesChanged`, `LevelChanged`, `SpeedChanged`, `HighScoreChanged`, `PixelsPerPointChanged`. Đọc lại Quiz Manager xong thì gửi thêm `HighScoreChanged` cho từng cấp và `LevelListChanged` |
| `ScoreChanged` | `SpeedChanged` nếu đổi tốc độ |
| `PlayerHit` | `ShowQuiz` kèm câu hỏi ở cấp của lượt (Quiz không có câu nào thì `NoQuestions`). Không trừ tim |
| `WrongAnswer` | Trừ một tim: `LivesChanged`, rồi `RunResumed` nếu còn tim, lượt chạy tiếp. Hết tim thì `GameOver`, trước đó có `HighScoreChanged` nếu phá kỷ lục |
| `RightAnswer` | Không gửi gì, lượt chạy tiếp |
| `PatternRequested` | `PatternsAdded` |

Event tới sai thời điểm (ví dụ `ScoreChanged` khi đang trả lời câu hỏi) không làm đổi số nào. Dữ liệu của từng event ghi trong `game/events/definitions.py`.

### Chỉnh độ khó

Sửa `game/data/config.json` rồi mở lại game. Khoá thiếu hoặc sai thì game dùng giá trị mặc định; khoá sai còn in một dòng cảnh báo trong terminal.

| Khoá | Mặc định | Ý nghĩa |
|---|---|---|
| `lives` | 3 | Số tim mỗi lượt |
| `initial_speed` | 360 | Tốc độ đầu lượt (px/giây) |
| `max_speed` | 1080 | Tốc độ tối đa (px/giây) |
| `speed_step_points` | 100 | Cứ chừng này điểm thì tăng tốc một nấc, nên là bội của 100 |
| `speed_step_increase` | 12 | Mỗi nấc tăng bao nhiêu px/giây |
| `pixels_per_point` | 10 | Chạy bao nhiêu px thì được 1 điểm |
| `answer_time` | 20 | Thời gian trả lời mỗi câu (giây) |
| `quiz_server_url` | `http://127.0.0.1:5001` | Địa chỉ của Quiz Manager, nơi game lấy câu hỏi |
| `high_score_file` | `game/data/highscore.json` | File lưu điểm cao của từng cấp, tính từ thư mục gốc |

- **Đặt lại điểm cao:** tắt game rồi xoá `game/data/highscore.json`. File này mỗi máy một bản, không đưa lên git.
- **Thêm hoặc sửa pattern chướng ngại vật:** sửa `game/data/obstacles/patterns.json`. `min_score` là số điểm bắt đầu gặp pattern, `rest` là khoảng nghỉ sau nó. Cách viết xem [`Docs/2_architecture.md`](Docs/2_architecture.md) mục 7.

## Unit test

Có unit test cho module event (`game/events/`), quiz (`game/quiz/`), luật chọn cấp, điểm cao và trang Quiz Manager. Chạy ở thư mục gốc, sau khi đã kích hoạt môi trường ảo và cài `requirements.txt`. Test không mở cửa sổ game. Không cần bật Quiz Manager hay MySQL, vì test dùng server giả:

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
│   ├── events/      gửi và nhận event giữa các module (#24)
│   └── data/        game config, chướng ngại vật, điểm cao
├── quiz_manager/    trang web quản lý câu hỏi và API cho game lấy câu hỏi
│   ├── database/    kết nối MySQL và các bảng
│   ├── static/      CSS, JavaScript của trang; Bootstrap và jQuery trong vendor/
│   └── templates/   HTML của trang
├── tests/           unit test
├── .github/         GitHub tự chạy unit test (workflows/test.yml)
└── assets/          hình, âm thanh, font
    ├── images/
    ├── sounds/
    └── fonts/
```

## Nguồn hình ảnh, âm thanh, font và thư viện giao diện

Hình và âm thanh lấy từ bộ [New Platformer Pack](https://kenney.nl/assets/new-platformer-pack) của Kenney (giấy phép CC0). Font là [Pixelify Sans](https://github.com/googlefonts/Pixelify-Sans) (giấy phép SIL OFL 1.1). Chi tiết xem [`assets/CREDITS.md`](assets/CREDITS.md).

Trang Quiz Manager dùng Bootstrap, Bootstrap Icons và jQuery (giấy phép MIT), xem [`quiz_manager/static/vendor/LICENSES.md`](quiz_manager/static/vendor/LICENSES.md).
