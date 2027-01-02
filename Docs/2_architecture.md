# Kiến trúc hệ thống

> Nhóm Ctrl S · Đồ án Lập trình Python · 2026-12-17
> Luật chơi chi tiết: `3_game_spec.md` · Ý tưởng ban đầu: `1_brainstorm.md`

## 1. Tổng quan

Đây là game chạy né chướng ngại vật trên máy tính. Khi đụng chướng ngại vật, người chơi phải trả lời một câu hỏi tiếng Anh thì mới được chơi tiếp. Game chạy hoàn toàn trên máy, không cần mạng và không có server.

Game gồm **3 module**:

1. **Game Core:** phần chơi và phần hiển thị.
2. **Quiz:** cung cấp câu hỏi và đáp án.
3. **Game Manager:** quản lý các chỉ số của game.

## 2. Công nghệ

| Hạng mục | Lựa chọn |
|---|---|
| Ngôn ngữ | Python 3 |
| Thư viện game | pygame-ce (vòng lặp game, vẽ, va chạm, âm thanh, bàn phím/chuột) |
| Câu hỏi | Lưu trong MySQL. Quiz Manager (Flask, SQLAlchemy) quản lý và cho game lấy qua API |
| Dữ liệu khác | File JSON (cấu hình game, chướng ngại vật, điểm cao) |
| Kiểm thử | `unittest` có sẵn của Python, hiện có cho module event và Quiz; GitHub Actions tự chạy cho mỗi PR và mỗi lần có code mới vào `main` |

## 3. Sơ đồ module

Bản vẽ: `so_do.drawio` (mở bằng draw.io).

```
┌────────────────────────────────────────┐
│               GAME CORE                │
│  nhảy, chướng ngại vật, va chạm,       │
│  đếm điểm, hiển thị tim / câu hỏi      │
└──────────┬──────────────────▲──────────┘
           │ CORE             │ MANAGER
           ▼                  │
┌────────────────────────────────────────┐
│               EVENT BUS                │
│              game/events/              │
└──────────┬──────────────────▲──────────┘
           │ CORE             │ MANAGER
           ▼                  │
┌────────────────────────────────────────┐  yêu cầu câu hỏi cấp B1   ┌─────────────────┐
│              GAME MANAGER              │ ────────────────────────► │      QUIZ       │
│                                        │ ◄──────────────────────── │                 │
└───────────────────┬────────────────────┘  câu hỏi + đáp án         └────────┬────────┘
                    │                                                         │
  điểm cao · cấp độ · mạng · tốc độ                                      bộ câu hỏi
       game config · pattern                                          (Quiz Manager API)
```

- **Game Core và Game Manager không gọi nhau** mà gửi event qua bus (`game/events/`). Game Core gửi lên `Channel.CORE`, Game Manager gửi lên `Channel.MANAGER`. Mỗi channel có hàng đợi và luồng riêng.
- **Game Core không gọi Quiz.** Game Manager gọi thẳng Quiz để lấy câu hỏi rồi gửi cho Game Core trong event `ShowQuiz`.
- **Quiz** không biết module nào khác, chỉ trả lời khi Game Manager hỏi. Game Manager không biết Game Core, chỉ nghe event trên `Channel.CORE` và gửi event lên `Channel.MANAGER`.
- Quiz và Game Manager **không vẽ gì lên màn hình và không dùng pygame**. Đây là hai module logic. Mọi thứ người chơi nhìn thấy đều nằm trong Game Core.

## 4. Các module

### 4.1. Game Core: logic chơi và hiển thị

**Nhiệm vụ**

- Chạy vòng lặp game, nhận phím và chuột.
- Logic chơi: nhân vật chạy, nhảy, cúi; sinh và di chuyển chướng ngại vật; phát hiện va chạm.
- Trong lúc hỏi: hiện bảng câu hỏi, đếm giờ, nhận đáp án người chơi chọn (phím 1–4 hoặc chuột) rồi so với đáp án đúng đi kèm câu hỏi.
- Hiển thị:
  - HUD gồm tim, điểm, cấp độ và điểm cao;
  - bảng câu hỏi;
  - màn hình bắt đầu và màn hình thua.
- Nạp hình, âm thanh, font. Thiếu file thì dùng đồ thay thế (khối xám, im lặng, font mặc định).

**Làm việc với module khác**

- Gửi **event** lên `Channel.CORE` mỗi khi có chuyện xảy ra trong lúc chơi.
- Nghe `Channel.MANAGER` và làm theo **game event** mà Game Manager báo lại, ví dụ đổi tốc độ hoặc chuyển sang màn hình thua.
- Khi nhận `ShowQuiz` từ Game Manager thì hiện câu hỏi đi kèm. Nhận `NoQuestions` thì về màn hình bắt đầu và báo lỗi.
- **Đếm điểm** theo quãng đường chạy được, rồi báo Game Manager (`ScoreChanged`) mỗi khi tròn 100 điểm và ngay lúc đụng chướng ngại vật.
- Game Core **không tự đổi** số tim, cấp độ, điểm cao hay tốc độ, và **không tự chọn** pattern hay câu hỏi. Nó giữ con số mới nhất nhận qua event để dùng và hiển thị.
- Handler của Game Core chạy trên luồng của channel `MANAGER`, không phải vòng lặp game: chỉ ghi lại số hoặc bật cờ, không gọi pygame.

### 4.2. Quiz: lấy câu hỏi và đáp án

**Nhiệm vụ**

- Lấy bộ câu hỏi và danh sách cấp từ API của Quiz Manager (`GET /api/questions`, `GET /api/levels`). Lấy lại ở mỗi lượt mới nên câu vừa sửa có hiệu lực từ lượt kế tiếp. Game không kết nối MySQL và không import `quiz_manager/`; địa chỉ server là khoá `quiz_server_url` trong game config.
- Cho biết các cấp đang có, kể cả cấp chưa có câu hỏi. Xếp theo bảng chữ cái, và coi đó là từ dễ tới khó.
- Khi được yêu cầu một cấp độ, trả về **một câu hỏi** gồm câu hỏi, 4 lựa chọn, đáp án đúng và chủ đề.
- Chọn câu hỏi theo luật:
  - chọn ngẫu nhiên;
  - không lặp lại câu đã hỏi trong cùng một lượt chơi;
  - cấp độ hết câu thì lấy câu ở cấp thấp hơn;
  - không có câu nào ở cấp đó trở xuống thì lấy câu ở cấp cao hơn gần nhất.

**Nhận vào**

- Cấp độ cần hỏi.
- Lệnh "bắt đầu lượt mới" để lấy lại câu hỏi và xoá danh sách câu đã hỏi.

Cả hai đều do Game Manager gọi.

**Trả ra**

- Danh sách cấp.
- Một câu hỏi kèm đáp án.
- Hoặc báo "không có câu hỏi hợp lệ" khi không lấy được từ Quiz Manager hoặc chưa có câu nào.

Quiz **không** đếm giờ, **không** chấm điểm và **không** trừ tim. Những việc đó thuộc về Game Core và Game Manager.

### 4.3. Game Manager: quản lý chỉ số

**Nhiệm vụ**

| Chỉ số | Game Manager làm gì |
|---|---|
| **Điểm cao** | Mỗi cấp một điểm cao. So điểm cuối lượt (Game Core đếm và báo) với kỷ lục của cấp đang chơi. Giữ điểm cao và đọc/ghi điểm cao vào file. |
| **Mạng** | Giữ số tim, trừ tim khi trả lời sai, đếm số lần va chạm. |
| **Trạng thái lượt** | Đang chạy, đang hỏi hoặc đã thua. Va chạm thì sang đang hỏi, trả lời đúng, hoặc sai mà còn tim, thì chạy tiếp, hết tim thì thua; `RunStarted` đặt lại từ đầu, trừ điểm cao. Event tới sai thời điểm không làm đổi số nào (ví dụ báo điểm khi đang hỏi). |
| **Tốc độ, cấp độ** | Cấp độ do người chơi chọn, Game Core gửi trong `RunStarted`, giữ nguyên cả lượt. Tốc độ tính theo điểm Game Core báo, như nhau ở mọi cấp, có giới hạn tối đa. Điểm báo theo mốc 100 nên số điểm mỗi nấc tốc độ nên là bội của 100. |
| **Game config** | Đọc mọi con số chỉnh được (số tim, tốc độ đầu, tốc độ tối đa, thời gian trả lời…) để cả game dùng chung. Game Core không đọc config mà nhận số nó cần qua event. |
| **Câu hỏi** | Lấy từ Quiz một câu ở cấp của lượt mỗi khi cần hỏi rồi gửi cho Game Core kèm thời gian trả lời. Lượt mới thì báo Quiz xoá danh sách câu đã hỏi. |
| **Pattern chướng ngại vật** | Chọn gửi pattern nào cho Game Core, gửi lúc nào, bao nhiêu cái, kể cả không gửi gì để người chơi chạy một đoạn trống. Chọn theo điểm, không phụ thuộc cấp độ: điểm đã tới mức nào thì bốc ngẫu nhiên trong các pattern của mức đó, chỉ tránh lặp lại cái vừa gửi. Game Manager giữ file `game/data/obstacles/patterns.json`. |

**Event nhận từ Game Core** (trên `Channel.CORE`)

- Bắt đầu lượt mới (`RunStarted`, kèm cấp người chơi đã chọn)
- Điểm (`ScoreChanged`): mỗi khi qua một mốc 100 điểm (số gửi có thể lố vài điểm, ví dụ 201), và mỗi lần đụng thì gửi ngay trước `PlayerHit`. Điểm đứng yên từ lúc đụng, nên nếu lượt kết thúc ở lần đụng đó thì đây là điểm cuối.
- Va chạm (`PlayerHit`)
- Trả lời đúng (`RightAnswer`)
- Trả lời sai (`WrongAnswer`, hết giờ cũng tính là sai)
- Xin pattern (`PatternRequested`): hàng đợi pattern của Core trống. Vẫn trống thì Core xin lại sau mỗi giây.

**Game event báo lại cho Game Core** (trên `Channel.MANAGER`). Tim, cấp độ, điểm cao: mỗi con số một event riêng.

- Số tim (`LivesChanged`, kèm số tim còn lại và số tim tối đa): gửi lúc bắt đầu lượt và mỗi lần mất tim.
- Danh sách cấp (`LevelListChanged`): gửi ngay khi Manager được tạo, và ở mỗi lượt mới sau khi Quiz đọc lại Quiz Manager. Core dùng cho hàng chọn cấp ở màn hình bắt đầu.
- Cấp độ (`LevelChanged`, kèm cấp của lượt): gửi lúc bắt đầu lượt.
- Điểm cao (`HighScoreChanged`, kèm cấp): gửi cho đủ các cấp ngay trước mỗi `LevelListChanged` (để màn hình bắt đầu có điểm cao), cho cấp đang chơi lúc bắt đầu lượt, và lúc thua nếu lượt đó phá kỷ lục. Giữa lượt thì không đổi.
- Tốc độ (`SpeedChanged`, kèm tốc độ mới, px/giây): gửi lúc bắt đầu lượt và mỗi lần đổi tốc độ.
- Số px mỗi điểm (`PixelsPerPointChanged`): gửi lúc bắt đầu lượt, để Game Core đếm điểm.
- Hiện câu hỏi (`ShowQuiz`, kèm câu hỏi, 4 đáp án, đáp án đúng, thời gian trả lời và số lần va chạm của lượt để hiện `Death #N`): gửi sau `PlayerHit` khi còn tim.
- Chạy tiếp (`RunResumed`): gửi sau `WrongAnswer` khi còn tim. Trả lời đúng thì Core tự chạy tiếp, không cần event này.
- Không có câu hỏi (`NoQuestions`): Quiz không có câu hợp lệ nào. Gửi ngay khi Manager được tạo, hoặc thay cho `ShowQuiz`.
- Hết tim, tức là thua (`GameOver`, kèm điểm cuối và có phá kỷ lục hay không): gửi sau `WrongAnswer` làm mất tim cuối cùng, thay cho `RunResumed`. Lượt phá kỷ lục thì gửi `HighScoreChanged` trước event này. Gửi ngay, trước việc chậm như ghi file điểm cao.
- Pattern (`PatternsAdded`): một hoặc nhiều object `Pattern`, mỗi cái có đủ chướng ngại vật và vị trí. Core xếp vào cuối hàng đợi, đúng thứ tự.

Game Core không hỏi thẳng Game Manager. Trừ điểm của lượt do Core tự đếm, giá trị nào Core cần hiển thị cũng tới bằng event, kể cả giá trị lúc bắt đầu lượt. Tên và dữ liệu từng event ghi trong `game/events/definitions.py`.

## 5. Luồng hoạt động

**Vòng lặp game:** mỗi khung hình (60 lần/giây), Game Core làm 3 việc theo thứ tự:

```
Nhận input (phím, chuột) ──► Cập nhật trạng thái ──► Vẽ lên màn hình
```

**Event:** mỗi channel có hàng đợi và luồng riêng, không nằm trong vòng lặp game. Thứ tự giữ đúng trong từng channel. Mọi mũi tên giữa Game Core và Game Manager bên dưới là event đi qua bus.

**Khi đang chạy**

```
Game Core đếm điểm ── tròn 100 điểm: ScoreChanged ──► Game Manager
          ◄── game event "đổi tốc độ" (nếu có) ──
```

**Pattern chướng ngại vật**

```
Game Core ── event "xin pattern" (hàng đợi trống; vẫn trống thì 1 giây sau xin lại) ──► Game Manager
          ◄── game event "pattern" (một hoặc nhiều, gửi lúc nào cũng được) ──
```

Hai bên không chờ nhau. Hàng đợi trống thì không có chướng ngại vật, nhân vật vẫn chạy. Pattern mới luôn cách pattern trước ít nhất một khoảng nghỉ, ghi trong `rest` của pattern trước.

**Khi va chạm**

```
Game Core phát hiện va chạm, dừng cảnh chơi
      │
      └── ScoreChanged, PlayerHit ──► Game Manager (nhớ điểm, đếm số lần va chạm)
                                           │
                                           └── hỏi Quiz một câu ở cấp của lượt, ví dụ "B1"
                                                 │
                                                 ├── có câu hỏi ──► ShowQuiz (kèm câu hỏi + đáp án) ──► Game Core
                                                 └── không có câu nào ──► NoQuestions ──► Game Core về màn hình bắt đầu, báo lỗi

Game Core nhận ShowQuiz
      │
      ▼
Game Core hiện bảng câu hỏi, đếm giờ, chờ người chơi chọn rồi so với đáp án
      │
      ├── Đúng ──► RightAnswer ──► Game Manager
      │            Game Core dọn chướng ngại vật rồi chạy tiếp
      │
      └── Sai / hết giờ ──► WrongAnswer ──► Game Manager (trừ một tim, gửi LivesChanged)
                                                 │
                                                 ├── còn tim ──► RunResumed ──► Game Core dọn chướng ngại vật rồi chạy tiếp
                                                 └── hết tim ──► GameOver ──► Game Core hiện màn hình thua
```

Chi tiết từng bước (thời gian, cách hiển thị đúng/sai, độ khó…) nằm trong `3_game_spec.md`.

## 6. Nguyên tắc thiết kế

1. **Game Core và Game Manager chỉ nói chuyện qua event.** Hai bên không import nhau, chỉ import `game/events/`. Channel và event định nghĩa ở một chỗ: `game/events/definitions.py`. Chỉ Game Manager gọi Quiz (gọi thẳng, không qua event); Quiz không gọi ngược lại module nào. Quiz và Game Core vì vậy làm và chạy thử được một mình.
2. **Mỗi dữ liệu có đúng một chủ.** Câu hỏi thuộc Quiz. Điểm của lượt đang chơi và cấp đang chọn ở màn hình bắt đầu thuộc Game Core. Điểm cao, cấp của lượt, mạng, tốc độ và config thuộc Game Manager. Bên không phải chủ chỉ giữ con số mới nhất nhận qua event để dùng, không tự đổi.
3. **Game Core báo chuyện, Game Manager quyết định kết quả.** Game Core báo điểm, Game Manager quyết định có tăng tốc hay phá kỷ lục không. Tương tự, Game Core báo "trả lời sai" chứ không tự trừ tim. Game Manager trừ tim và báo lại "mất tim" hay "hết tim".
4. **Phần hiển thị tách khỏi phần logic.** Chỉ Game Core dùng pygame. Quiz và Game Manager không dùng pygame, nên chạy thử được bằng một đoạn script nhỏ mà không cần mở cửa sổ game (vẫn phải bật Quiz Manager để có câu hỏi).
5. **Trao đổi bằng dữ liệu đơn giản.** Giữa các module chỉ truyền số, chữ, đúng/sai và dữ liệu gói thành object chỉ đọc: câu hỏi (câu hỏi, 4 lựa chọn, đáp án) và pattern (`Pattern`, `PatternItem` trong `definitions.py`).
6. **Dữ liệu tách khỏi code.** Câu hỏi nằm trong MySQL của Quiz Manager, các con số nằm trong game config. Thêm câu hỏi hay chỉnh độ khó không cần sửa code.
7. **Không bao giờ văng vì thiếu file.** Thiếu hình, âm thanh hoặc font thì dùng đồ thay thế. Không lấy được câu hỏi thì báo cho người chơi biết thay vì crash.
8. **Handler chạy trên luồng của channel.** Handler của Game Core chỉ ghi lại số hoặc bật cờ, không gọi pygame; vòng lặp game đọc lại khi cập nhật và vẽ. Module nghe từ hai channel trở lên phải tự khoá dữ liệu dùng chung. Bus theo kiểu fire and forget: handler tự bắt lỗi của mình; lỗi lọt ra thì bus chỉ in một dòng cảnh báo rồi chạy tiếp.
9. **Cả chương trình chỉ có một bus.** `EventBus` là singleton: gọi `EventBus()` ở đâu cũng nhận cùng một bus. `main.py` tạo bus rồi truyền vào các module qua constructor. Chỉ `main.py` được dừng bus.

## 7. Tổ chức mã nguồn

```
nhom8_python/
├── main.py          điểm khởi chạy
├── game/
│   ├── core/        Module 1 · Game Core
│   ├── quiz/        Module 2 · Quiz
│   ├── manager/     Module 3 · Game Manager
│   ├── events/      gửi và nhận event giữa các module
│   └── data/        game config, chướng ngại vật, điểm cao
├── quiz_manager/    trang web quản lý câu hỏi và API cho game lấy câu hỏi
│   └── database/    kết nối MySQL và các bảng
├── tests/           unit test
├── .github/         GitHub tự chạy unit test (workflows/test.yml)
└── assets/          hình, âm thanh, font
```

### Dữ liệu chướng ngại vật (`game/data/obstacles/`)

Thêm chướng ngại vật hay pattern mới chỉ cần sửa hai file JSON, không phải sửa code. File JSON không ghi được chú thích, nên cách viết ghi ở đây.

**Danh mục chướng ngại vật** `obstacles.json` (thuộc Game Core):

```json
[
  {"id": "cactus", "type": "ground", "frames": ["obstacle_cactus.png"]},
  {"id": "bee",    "type": "air",    "frames": ["obstacle_bee_1.png", "obstacle_bee_2.png"]}
]
```

- `id`: tên để pattern gọi tới, không trùng nhau.
- `type`: `ground` (đặt trên mặt đất) hoặc `air` (đặt ở độ cao ghi trong pattern). Loại chỉ quyết định chỗ vẽ, ngoài ra mọi chướng ngại vật xử lý giống nhau.
- `frames`: tên file hình trong `assets/images/`. Một file là hình đứng yên, nhiều file là hình động. Spec mục 10 yêu cầu chướng ngại vật bay có từ 2 khung trở lên; đây là yêu cầu cho người vẽ, code không kiểm tra.
- Thêm chướng ngại vật mới: chép hình vào `assets/images/`, thêm một dòng vào danh mục, rồi dùng `id` đó trong pattern.

**Pattern** `patterns.json` (thuộc Game Manager):

```json
[
  {"name": "hai xuong rong", "obstacles": [["cactus", 0], ["cactus", 380]]},
  {"name": "da roi ong", "min_score": 1500, "rest": 300, "obstacles": [["rock", 0], ["bee", 200, "head"]]}
]
```

- `name` chỉ để đọc cho dễ và để in cảnh báo; `obstacles` là danh sách chướng ngại vật của pattern.
- Chướng ngại vật dưới đất viết `[id, vị trí]`. Chướng ngại vật bay viết `[id, vị trí, độ cao]`, với độ cao là `"low"` (bay thấp, phải nhảy) hoặc `"head"` (ngang đầu, phải cúi).
- Vị trí tính bằng px ở tốc độ gốc, đo từ mép trái của chướng ngại vật đầu tiên. Khi nhân vật chạy nhanh hơn, game tự giãn khoảng cách theo tỉ lệ tốc độ, nên thời gian để né vẫn y như lúc thiết kế. Pattern có né kịp không thì người thiết kế tự chơi thử.
- `min_score` là số điểm bắt đầu gặp pattern, không ghi thì là 0. Các pattern cùng `min_score` là một mức. Lên mức mới thì game chỉ bốc pattern của mức đó.
- `rest` là khoảng nghỉ (px ở tốc độ gốc) từ chướng ngại vật cuối tới pattern kế tiếp, không ghi thì là 420.
- Các mức hiện có, mỗi mức 20 pattern. Hai chướng ngại vật cách nhau 48 px là một cụm sát nhau, né một lần:

| `min_score` | Khoảng cách trong pattern | Số chướng ngại vật | `rest` |
|---|---|---|---|
| 0 | 200–480 px | 1–3 | 420 |
| 500 | 200–300 px | 2–4 | 360 |
| 1500 | 150–220 px | 3–5 | 300 |
| 3000 | 120–180 px | 4–6 | 260 |
| 5000 | 90–150 px | 5–8 | 220 |

- Chạy càng nhanh thì càng đặt dày được. Khoảng 80 đến 160 px thường không né được khi dưới 500 điểm.
- Độ cao `head` tính từ hình nhân vật thật (giữa đỉnh đầu lúc cúi và lúc đứng), nên đổi hình nhân vật thì không phải sửa pattern.
- Khoá lạ trong một dòng được bỏ qua, để sau này thêm trường mới không phải đổi cách viết.

**File sai:** một dòng danh mục sai thì bỏ dòng đó; một pattern có chỗ sai thì bỏ cả pattern đó. Mỗi lần bỏ đều in một dòng cảnh báo ra stderr ghi rõ chỗ sai. File thiếu, hỏng, hoặc không còn gì hợp lệ thì dùng dữ liệu viết sẵn trong code. Năm loại chướng ngại vật có sẵn (`spikes`, `rock`, `bush`, `cactus`, `bee`) luôn dùng được, kể cả khi danh mục không ghi. Người chơi không thấy gì.

Riêng id không có trong danh mục, hoặc thiếu hay thừa độ cao, thì chỉ Game Core phát hiện được, vì Game Manager không đọc danh mục. Core bỏ pattern đó, in cảnh báo mỗi lần nhận rồi xin pattern khác, không thay bằng dữ liệu viết sẵn. Người chơi gặp một đoạn trống dài hơn bình thường.

## 8. Xử lý lỗi

Mọi chỗ đọc file hoặc gọi API đều bắt ngoại lệ và có phương án dự phòng:

- **Hình, âm thanh, font** (Game Core): dùng đồ thay thế.
- **Game config** (Game Manager): dùng giá trị mặc định.
- **Điểm cao** (Game Manager): coi như bằng 0.
- **Câu hỏi** (Quiz): Quiz Manager tắt khi đang mở game thì dùng tiếp các câu và các cấp đã lấy.

Chỉ có một lỗi làm người chơi không chơi được: Quiz không có câu hỏi hợp lệ nào, ví dụ chưa bật Quiz Manager lúc mở game. Khi đó Game Manager gửi `NoQuestions` và Game Core báo lỗi ở màn hình bắt đầu.

## 9. Các hướng đã cân nhắc

| Quyết định | Đã chọn | Không chọn | Lý do |
|---|---|---|---|
| Thư viện | pygame-ce | PyQt6 | pygame-ce có sẵn công cụ cho game 2D. PyQt6 hợp với ứng dụng dạng form, phải tự làm vòng lặp game và va chạm. `pygame` bản gốc chưa hỗ trợ Python 3.14. |
| Ai vẽ bảng câu hỏi | Game Core | Quiz | Mọi thứ trên màn hình nằm một chỗ thì giao diện đồng bộ, còn Quiz chỉ lo dữ liệu nên đơn giản và chạy thử được không cần pygame. |
| Ai giữ mạng, cấp độ, tốc độ, điểm cao | Game Manager | Rải rác trong Game Core | Gom về một chỗ thì luật trừ tim, tăng tốc, tính kỷ lục dễ đọc và dễ chỉnh. Game Core không phình to. |
| Ai đếm điểm | Game Core, tròn 100 điểm thì báo Game Manager | Game Manager cộng theo quãng đường Core báo mỗi khung hình | Điểm trên màn hình tăng mượt mà không phải gửi 60 event mỗi giây. Tốc độ tăng mỗi 100 điểm nên báo theo mốc 100 vẫn đúng lúc. |
| Ai gọi Quiz | Game Manager, rồi gửi câu hỏi trong `ShowQuiz` | Game Core gọi thẳng | Manager giữ cấp độ và quyết định hỏi, chạy tiếp hay thua nên chọn câu luôn một chỗ. Game Core chỉ làm việc với Game Manager. |
| Ai chấm đáp án | Game Core so với đáp án đi kèm câu hỏi | Quiz chấm | Quiz chỉ trả câu hỏi kèm đáp án, không cần biết người chơi đã chọn gì. Kết quả đúng/sai đi thẳng sang Game Manager. |
| Câu hỏi hiển thị ở đâu | Một chế độ bên trong màn hình chơi | Màn hình riêng | Cảnh chơi phải đứng yên phía sau bảng câu hỏi. |
