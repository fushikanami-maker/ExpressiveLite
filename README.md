# ExpressiveLite

Bàn phím tiếng Việt cho Android — phiên bản **rất nhẹ** lấy cảm hứng từ dự án
[Expressive-Keyboard](https://github.com/fushikanami-maker/Expressive-Keyboard),
được viết lại hoàn toàn bằng Kotlin thuần (không Compose, không AndroidX, không
thư viện ngoài) để đạt độ nhỏ, nhanh và ổn định tối đa.

Lõi bộ gõ kế thừa engine Telex + VNI đã kiểm thử của VietKey (26 case test
mirror Python pass), bổ sung trải nghiệm gõ kiểu **Laban Key / GBoard**.

## Vì sao nhẹ?

| | Expressive Keyboard (gốc) | ExpressiveLite |
| --- | --- | --- |
| UI | Jetpack Compose + Material3 Expressive | Canvas vẽ thuần, không XML |
| Dependencies | nhiều (material, plugin JS...) | **0** (chỉ Kotlin stdlib) |
| Ngôn ngữ | 90+ layout | Tiếng Việt + Anh (QWERTY) |
| Quyền | Internet, mic, vibration | **Vibration** duy nhất |
| Kích thước APK | ~30–60MB | **~2–3MB** |

Bị cắt bỏ vì nặng/lỗi dễ phát sinh: Compose + hiệu ứng MaterialShapes,
plugin JavaScript, glide typing, 90+ layout, emoji engine, voice input,
tự động cập nhật. Giữ lại những gì người dùng gõ tiếng Việt thật sự cần.

## Tính năng

**Bộ gõ**
- Telex + VNI, đổi nhanh bằng phím `T/V` trên bàn phím
- Vị trí dấu chuẩn hiện đại (hoà, thuý), dấu tự nhảy khi gõ thêm phụ âm
  (`luâ` + `t` → `luật`, `mo` + `j` + `t` → `một`)
- Quý (`qu` + `i` → `y`), được (`dduowcj`), đường (`dduoowngf`)
- Backspace phục hồi từng bước kiểu Laban: `chào` → `chao` → `cha`
- Phím `VI/EN`: bật tắt gõ tiếng Việt, gõ tiếng Anh không bị biến đổi

**Trải nghiệm (kiểu Laban Key / GBoard)**
- Thanh gợi ý 3 từ song ngữ Việt–Anh (từ điển nhúng ~400 từ, không mạng)
- Học từ người dùng: từ bạn hay dùng sẽ được ưu tiên gợi ý (tối đa 200 từ,
  lưu cục bộ, xoá được trong Cài đặt)
- Giữ phím `a e o u d i y` → dải dấu chọn trực tiếp (`a→ăâáàảãạ...`)
- Tự viết hoa đầu câu; space 2 lần → dấu chấm
- Hàng số tuỳ chọn, shift, mode số, phím cứng Enter/Backspace

**Tuỳ biến**
- 6 theme: Tối, AMOLED, Sáng, Navy, Pastel, Rừng
- Cao phím 34–64dp, rung (điều chỉnh ms), âm thanh nhấn phím

**Quyền riêng tư**
- Không Internet, không đọc danh bạ/bộ nhớ/vị trí — app **không thể** gửi
  dữ liệu đi đâu, thiết kế từ Manifest (privacy by design)

## Build

Yêu cầu JDK 17 + Android SDK 34 + Gradle 8.4+.

```bash
git clone <repo> && cd ExpressiveLite
echo "sdk.dir=/path/to/android-sdk" > local.properties
gradle assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

Hoặc push lên GitHub — workflow `.github/workflows/build.yml` tự build APK
(tab Actions → artifact `expressivelite-apk`), không cần cài gì trên máy.

## Cài đặt & dùng

1. Cài APK, mở app **ExpressiveLite**
2. Nhấn "Mở cài đặt bàn phím hệ thống" → bật ExpressiveLite → OK
3. Mở ô nhập chữ → chọn bàn phím ExpressiveLite
4. Gõ `chaof` → **chào**; phím `T/V` đổi Telex/VNI; phím `VI/EN` tắt tiếng Việt

## Kiểm thử engine

Logic bộ gõ có bản mirror Python kèm bộ test (chạy không cần Android):

```bash
python3 scripts/expressivelite_mirror.py   # 26 passed, 0 failed
```

Các case: telex/vni đầy đủ dấu, âm kép (đường, được), vị trí dấu chuẩn
(hoà/thuý), dấu nhảy theo phụ âm cuối (luật), qu→quỹ, nâng vần ô/một,
phục hồi backspace nhiều bước.

## Giới hạn

- Từ điển gợi ý nhúng là danh sách tần suất cao (~400 từ), không phải bộ
  dự đoán NGram — đủ gọn cho app 2–3MB
- Vần `cuộc/giết` cần gõ cặp `oo`: `ddcuooccs` (giới hạn chung của Telex
  không từ điển, giống unikey mặc định)
- Không hổ trợ layout khác QWERTY

## Cấu trúc mã nguồn

```
app/src/main/java/com/expressivelite/ime/
├── ExpressiveIME.kt     # InputMethodService: buffer, gợi ý, tự viết hoa
├── LiteEngine.kt        # Telex + VNI, phục hồi từ gốc (thuần logic)
├── KeyboardView.kt      # Vẽ Canvas: phím, thanh gợi ý, dải dấu giữ phím
├── Dictionary.kt        # Từ điển VI/EN nhúng + thuật toán gợi ý
├── Theme.kt             # 6 theme màu
├── Prefs.kt             # SharedPreferences + từ đã học
└── SettingsActivity.kt  # Cài đặt dựng bằng code, không XML layout
```

License: MIT.
