# Nguồn hình ảnh, âm thanh và font

Hình trong `assets/images/` hiện là **hình tạm** để chạy thử. Nhóm sẽ vẽ hình riêng và thay vào sau (giữ nguyên tên file; hình tim phải đúng 32×32 vì code không thu phóng).

- Bộ hình: **New Platformer Pack (1.1)** của Kenney (www.kenney.nl)
- Link: https://kenney.nl/assets/new-platformer-pack
- Giấy phép: Creative Commons Zero (CC0 1.0), http://creativecommons.org/publicdomain/zero/1.0/
  Được dùng cho mục đích cá nhân, học tập và thương mại, không bắt buộc ghi nguồn.

## Bảng ghép tên file

| File của nhóm | File trong bộ Kenney |
|---|---|
| `player_run_1.png` | `Sprites/Characters/Default/character_beige_walk_a.png` |
| `player_run_2.png` | `Sprites/Characters/Default/character_beige_walk_b.png` |
| `player_jump.png` | `Sprites/Characters/Default/character_beige_jump.png` |
| `player_duck_1.png` | `Sprites/Characters/Default/character_beige_duck.png` |
| `ground.png` | `Sprites/Tiles/Default/terrain_stone_block_top.png` |
| `obstacle_spikes.png` | `Sprites/Tiles/Default/spikes.png` |
| `obstacle_rock.png` | `Sprites/Tiles/Default/rock.png` |
| `obstacle_bush.png` | `Sprites/Tiles/Default/bush.png` |
| `obstacle_cactus.png` | `Sprites/Tiles/Default/cactus.png` |
| `obstacle_bee_1.png` | `Sprites/Enemies/Default/bee_a.png` |
| `obstacle_bee_2.png` | `Sprites/Enemies/Default/bee_b.png` |
| `heart_full.png` | `Sprites/Tiles/Default/hud_heart.png` |
| `heart_empty.png` | `Sprites/Tiles/Default/hud_heart_empty.png` |

Đã chỉnh so với bản gốc: 4 hình nhân vật được cắt bỏ viền trống theo một khung chung (để chân luôn ở cùng một chỗ) rồi thu nhỏ còn 75% (63×76); hình mặt đất thu nhỏ còn 48×48. Hình chướng ngại vật được cắt bỏ viền trống (2 hình ong cắt theo một khung chung để con ong không nhảy lên xuống khi vỗ cánh) rồi thu nhỏ còn 75%. 2 hình tim thu nhỏ từ 64×64 còn 32×32.

# Âm thanh

Âm thanh trong `assets/sounds/` cũng là **bản tạm**, lấy từ cùng bộ **New Platformer Pack (1.1)** của Kenney, giấy phép CC0 như trên. Thay bằng file khác thì giữ nguyên tên, đuôi `.ogg` hoặc `.wav` đều được (có cả hai thì game dùng `.ogg`).

| File của nhóm | Phát khi | File trong bộ Kenney |
|---|---|---|
| `jump.ogg` | Nhảy | `Sounds/sfx_jump.ogg` |
| `hit.ogg` | Đụng chướng ngại vật | `Sounds/sfx_bump.ogg` |
| `right.ogg` | Trả lời đúng | `Sounds/sfx_coin.ogg` |
| `wrong.ogg` | Trả lời sai hoặc hết giờ | `Sounds/sfx_hurt.ogg` |
| `level_up.ogg` | Lên cấp | `Sounds/sfx_magic.ogg` |
| `game_over.ogg` | Thua | `Sounds/sfx_disappear.ogg` |

Đã chỉnh so với bản gốc: chỉ đổi tên file. Âm lượng chung chỉnh ở `SOUND_VOLUME` trong `game/core/settings.py`.

# Font

`assets/fonts/pixel.ttf` là font **Pixelify Sans** (bản Regular), dùng cho mọi chữ trong game.

- Tác giả: Stefie Justprince, Copyright 2021 The Pixelify Sans Project Authors (https://github.com/eifetx/Pixelify-Sans)
- Lấy từ: `fonts/ttf/PixelifySans-Regular.ttf` trong https://github.com/googlefonts/Pixelify-Sans, commit `39df74aba80df8157546034b878e8be1eb565ced` (cùng commit mà Google Fonts dùng)
- Giấy phép: SIL Open Font License 1.1, toàn văn ở `assets/fonts/OFL.txt`. Được dùng, sửa và phát hành lại miễn phí, kể cả kèm trong phần mềm; khi phát hành lại phải để kèm giấy phép và không được bán riêng file font.

Đã chỉnh so với bản gốc: chỉ đổi tên file thành `pixel.ttf`, nội dung font giữ nguyên.
