# Đặc tả game (luật chơi)

> Nhóm Ctrl S · Đồ án Lập trình Python · 2026-12-14
> Kiến trúc: `2_architecture.md` · Bố cục bảng câu hỏi: `quiz_mockup.png` (chỉ lấy bố cục, không lấy màu)

Ký hiệu: *(đề xuất)* = Claude đề xuất, nhóm chưa phản đối, đổi được. Không ghi gì = nhóm đã quyết định.

## 1. Tóm tắt

Nhân vật tự chạy, người chơi nhảy hoặc cúi để né chướng ngại vật. Đụng chướng ngại vật thì phải trả lời câu hỏi tiếng Anh trắc nghiệm. Trả lời đúng thì chạy tiếp; sai thì mất 1 tim rồi cũng chạy tiếp. Có 3 tim, hết tim thì thua. Người chơi chọn cấp tiếng Anh trước khi chạy, câu hỏi lấy theo cấp đó. Chạy càng xa, tốc độ càng nhanh.

## 2. Màn hình

```
StartScreen ──SPACE──► PlayScreen ──hết tim──► GameOverScreen
     ▲                       │                    │       │
     └──────────ESC──────────┴─────────ESC────────┘       └──SPACE──► PlayScreen (lượt mới)
```

**Màn hình bắt đầu:** cấp đang chọn có khung, `BEST` là điểm cao nhất của cấp đó. Mở game thì đang chọn cấp đầu tiên (A1); game nhớ cấp vừa chọn cho tới khi tắt. Các cấp lấy từ Quiz Manager; nhiều hơn 9 cấp thì hàng này cuộn theo cấp đang chọn.
```
            English Dash
      <  A1   A2  [B1]  B2   C1  >
              BEST 3250
        PRESS SPACE TO START
```

**Màn hình chơi:**
```
♥ ♥ ♡                             LV B1   BEST 3250   SCORE 2340


     [nhân vật]                [chướng ngại vật]
──────────────────────────────────────────────────────────────
```

**Bảng câu hỏi** (hiện đè lên màn hình chơi đang đứng yên, phía sau phủ một lớp xám mờ):
```
─────────────────────────────────────────────
           DIDN'T SEE THAT COMING?
    Death #2 · Answer correctly to keep your heart
          [GRAMMAR]  [B1]      ♥ ♥ ♡
  ██████████████████████░░░░░░░░░░  14 s

   Excuse me, ____ I borrow your pen?

   [1] will               [2] am
   [3] may                [4] must
─────────────────────────────────────────────
```

**Màn hình thua:** `GAME OVER`, điểm lượt này, điểm cao nhất của cấp vừa chơi (ví dụ `BEST B1 3250`), `NEW BEST!` nếu phá kỷ lục, dòng `PRESS SPACE TO PLAY AGAIN`. Space chơi lại cùng cấp, muốn đổi cấp thì bấm Esc. 0,5 giây đầu Space chưa có tác dụng, để một cú bấm nhảy hơi trễ không bị tính là chơi lại; hết 0,5 giây mới hiện dòng này.

## 3. Điều khiển

| Phím | Tác dụng |
|---|---|
| ← → | Chọn cấp ở màn hình bắt đầu; tới cấp đầu hoặc cấp cuối thì dừng |
| Space | Bắt đầu, nhảy (giữ lâu nhảy cao hơn), chơi lại |
| ↑ | Nhảy (giữ lâu nhảy cao hơn) |
| ↓ | Giữ khi đang chạy: cúi *(đề xuất)*. Bấm khi đang trên không: rơi nhanh |
| 1 – 4 | Chọn đáp án |
| Click chuột vào ô đáp án | Chọn đáp án *(đề xuất)* |
| Esc | Đang chơi / đang ở màn thua → về màn hình bắt đầu; đang ở màn hình bắt đầu → thoát |

## 4. Lúc đang chạy

- Nhân vật tự chạy; tốc độ tăng dần theo điểm.
- Chỉ nhảy được khi đang đứng trên đất.
- Có 2 loại chướng ngại vật:
  - **Dưới đất** — phải nhảy qua.
  - **Bay** *(đề xuất)* — phải cúi hoặc nhảy qua tùy độ cao. Xuất hiện từ đầu lượt, ở mọi cấp.
- Chướng ngại vật xuất hiện ngẫu nhiên. Điểm càng cao thì càng dày: các mốc 500, 1500, 3000 và 5000 điểm chuyển sang bộ khó hơn. Từ 1500 điểm phải biết thả Space sớm để nhảy thấp và bấm ↓ để xuống đất nhanh.

## 5. Va chạm và câu hỏi

Đây là phần riêng của game.

```
           va chạm
RUNNING ───────────► QUIZ ──đúng──► RUNNING
                     │
                     ├── sai, còn tim ──► RUNNING (mất 1 tim)
                     │
                     └── sai, hết tim ──► GameOverScreen
```

**Khi va chạm**
1. Mọi thứ đứng yên, điểm ngừng tăng.
2. Số lần va chạm của lượt chơi tăng 1 (hiện là `Death #N`).
3. Hiện một câu hỏi ở **cấp đã chọn**.

**Khi trả lời**
- Mỗi câu có **20 giây** *(đề xuất)*. Thanh thời gian ngắn dần, 5 giây cuối thì nhấp nháy *(đề xuất)*.
- Chọn bằng phím 1–4 (hoặc click). Rê chuột lên ô nào thì ô đó viền đậm.
- **Hết giờ tính là trả lời sai** *(đề xuất)*.
- Đang hiện kết quả thì các lần bấm phím sau đó không có tác dụng.

**Trả lời đúng**
1. Ô đáp án đảo màu (nền đậm, chữ sáng), hiện `CORRECT!`, khoảng 1 giây *(đề xuất)*.
2. Chướng ngại vật vừa đụng biến mất, dọn trống một đoạn phía trước, nhân vật về lại mặt đất *(đề xuất)*.
3. Chạy tiếp ngay, không đếm ngược.

**Trả lời sai (hoặc hết giờ)**
1. Mất 1 tim ngay lập tức.
2. Ô vừa chọn nhấp nháy kèm dấu X; ô đáp án đúng đảo màu để người chơi biết đáp án, khoảng 1,5 giây *(đề xuất)*.
3. Còn tim → **chạy tiếp ngay** như khi trả lời đúng (chướng ngại vật biến mất, phía trước có một đoạn trống). Không phải trả lời câu khác.
4. Hết tim → sang màn hình thua.

## 6. Tim và thua

- Bắt đầu mỗi lượt với 3 tim. Không có cách nào hồi tim.
- Chỉ mất tim khi trả lời sai hoặc hết giờ (va chạm không trực tiếp làm mất tim).
- Hết tim thì thua; nếu điểm cao hơn kỷ lục của cấp đang chơi thì lưu lại.

## 7. Điểm và độ khó

- Điểm = quãng đường đã chạy. Đứng yên khi đang trả lời câu hỏi.
- Các cấp lấy từ Quiz Manager, xếp theo tên từ dễ tới khó. Ban đầu có 5 cấp: `A1`, `A2`, `B1`, `B2`, `C1`. Người chơi chọn trước khi bắt đầu, cấp giữ nguyên cả lượt và chỉ quyết định câu hỏi.
- Phần chạy và né như nhau ở mọi cấp: cùng chướng ngại vật, cùng cách tăng tốc và tăng độ dày theo điểm.
- Tốc độ chạy tăng dần theo điểm, có giới hạn tối đa. Với config mặc định thì tới 6000 điểm là nhanh nhất.

## 8. Câu hỏi

**Dạng câu hỏi:** trắc nghiệm 4 đáp án, đúng 1 đáp án.

**Mỗi câu gồm:**

| Thông tin | Ý nghĩa | Ví dụ |
|---|---|---|
| Loại | Hiện thành nhãn trên bảng | `GRAMMAR`, `VOCABULARY` |
| Cấp độ | Một trong các cấp của Quiz Manager | `B1` |
| Câu hỏi | Có thể có chỗ trống `___` | `Excuse me, ___ I borrow your pen for a moment?` |
| 4 đáp án | | `will`, `am`, `may`, `must` |
| Đáp án đúng | Số thứ tự 1–4 | `3` |

**Cách chọn câu** *(đề xuất)*
- Lấy câu ngẫu nhiên ở cấp đã chọn.
- Không lặp lại câu đã hỏi trong cùng một lượt chơi.
- Cấp đó hết câu → lấy ở cấp thấp hơn gần nhất. Hết sạch → cho lặp lại.
- Không có câu nào ở cấp đó trở xuống → lấy ở cấp cao hơn gần nhất. Ngoài trường hợp này, không bao giờ lấy câu ở cấp cao hơn.

**Ngân hàng câu hỏi ban đầu** *(đề xuất)*: Claude soạn khoảng 100 câu (20 câu × 5 cấp), gồm 2 loại GRAMMAR và VOCABULARY. Nhóm kiểm tra lại đáp án và bổ sung.

## 9. Điểm cao

- Mỗi cấp có một điểm cao nhất riêng. Lưu trên máy, tắt game mở lại vẫn còn.
- Hiện ở màn hình bắt đầu, góc màn hình chơi và màn hình thua.

## 10. Hình ảnh và âm thanh

**Phong cách:** đơn sắc (trắng – xám – đen), pixel tối giản. Nhân vật và chướng ngại vật do nhóm tự thiết kế, không dùng hình của Chrome Dino.

**Chữ trong game:** toàn bộ bằng tiếng Anh, vì font pixel thường không có dấu tiếng Việt và đây là game học tiếng Anh. Font pixel: Pixelify Sans (giấy phép SIL OFL 1.1), file `assets/fonts/pixel.ttf`.

**Hình cần có**

| Hình | Ghi chú |
|---|---|
| Nhân vật chạy | ≥ 2 khung hình |
| Nhân vật nhảy | 1 hình |
| Nhân vật cúi | ≥ 2 khung hình |
| Nhân vật lúc va chạm | Không bắt buộc |
| Chướng ngại vật dưới đất | Nhiều kiểu, game chọn ngẫu nhiên |
| Chướng ngại vật bay | ≥ 2 khung hình |
| Tim đầy, tim rỗng | |
| Mặt đất, mây | Không bắt buộc |

**Âm thanh cần có:** nhảy, va chạm, trả lời đúng, trả lời sai, thua.

**Khi chưa có file:** game vẫn chơi được bình thường. Hình được thay bằng khối xám, âm thanh thì im lặng, font thì dùng font mặc định.

## 11. Tình huống lỗi người chơi có thể thấy

| Tình huống | Người chơi thấy |
|---|---|
| Mở game mà không lấy được câu hỏi từ Quiz Manager, hoặc không có câu hợp lệ nào | Màn hình bắt đầu hiện thông báo lỗi thay cho hàng chọn cấp, không vào chơi được |
| Quiz Manager tắt khi đang mở game | Không thấy gì, chơi tiếp với các câu đã lấy |
| Cấp đang chọn bị xoá hoặc đổi tên trong Quiz Manager | Lần sau về màn hình bắt đầu thì đang chọn cấp đầu tiên |
| Thiếu hình / âm thanh / font | Khối xám / im lặng / font mặc định |
| File điểm cao bị thiếu hoặc hỏng | Điểm cao nhất của mọi cấp về 0; chỉ sai ở một cấp thì riêng cấp đó về 0 |
