# Báo cáo dọn dẹp Translate-Project(7).rar

## Phạm vi và nguyên tắc

- Giữ nguyên toàn bộ source `src/`, UI `.ui`, icon, QSS, requirements, launcher uv, tests và scripts đo hiệu năng cần cho nhóm.
- Không chuyển vị trí các module đang được import.
- Không sửa logic Backend/UI. Dọn danh mục source và tài liệu lỗi thời.
- **Không** đưa file cá nhân và credentials vào bản ZIP mới.
- RAR gốc vẫn nguyên vẹn để khôi phục nếu cần.

## File nhạy cảm đã loại khỏi bản ZIP chia sẻ

| File | Lý do |
|---|---|
| `.env` | API key và cấu hình riêng, tuyệt đối không push |
| `data/translator.db` | History/Favorites/Cache người dùng |
| `data/translator.db-wal`, `data/translator.db-shm` | SQLite runtime, phải giữ cùng DB cũ nếu cần khôi phục |

## Các mục đã dọn

- **91 file** cache Python `.pyc` có sẵn trong RAR gốc đã được loại. Trong lúc chạy test tại máy rà soát phát sinh thêm 47 file cache khác; tất cả cũng không có trong bản ZIP.
- Dọn tài liệu cũ `docs/legacy/`, các thực nghiệm `scripts/experiments/`, installer hotkey cũ, file nhắc `.gitignore`, hướng dẫn launcher cũ và hướng dẫn gộp Phase 3 đã lỗi thời.
- Chuyển `README_UV_LAUNCHER.md` → `docs/LAUNCHER_UV.md`.
- Viết lại `README.md`, `.gitignore`, `docs/SETUP.md`, `docs/CAI_DAT_VA_DI_CHUYEN.md`, `docs/CAU_TRUC_DU_AN.md`.

### Danh sách file cũ không phải cache được bỏ khỏi bản sạch

| Đường dẫn cũ | Lý do |
|---|---|
| `GITIGNORE_THEM.txt` | Danh sách bổ sung gitignore trùng lặp |
| `README_CAI_DAT.txt` | Hướng dẫn launcher cũ yêu cầu Python đã cài; đã thay bằng uv |
| `docs/GOP_PHASE3_HUONG_DAN.md` | Hướng dẫn gộp bản cũ có tham chiếu không còn chính xác |
| `docs/legacy/DOC_TRUOC_KHI_CHEP.txt` | Tài liệu cũ (có trong RAR gốc) |
| `docs/legacy/HUONG_DAN_GD0.txt` | Tài liệu cũ (có trong RAR gốc) |
| `docs/legacy/README_GIAI_DOAN_DAU.md` | Tài liệu cũ (có trong RAR gốc) |
| `docs/legacy/THU_VIEN_VA_CAI_DAT_CU.md` | Tài liệu cũ (có trong RAR gốc) |
| `install_patch.py` | Installer bản vá hotkey cũ, không phải launcher chính |
| `scripts/experiments/__init__.py` | Script thực nghiệm cũ; đã có tests/ và scripts/benchmarks/ |
| `scripts/experiments/test_microsoft_translator_legacy.py` | Script thực nghiệm cũ; đã có tests/ và scripts/benchmarks/ |
| `scripts/experiments/test_vietocr_batch.py` | Script thực nghiệm cũ; đã có tests/ và scripts/benchmarks/ |
| `scripts/experiments/test_vietocr_full_image.py` | Script thực nghiệm cũ; đã có tests/ và scripts/benchmarks/ |
| `scripts/experiments/test_vietocr_line.py` | Script thực nghiệm cũ; đã có tests/ và scripts/benchmarks/ |

## Đã giữ lại để tránh mất chức năng

- `src/` đầy đủ (OCRModelManager, hotkey parser, History, Favorites, Document, Microsoft Translator).
- `tests/` để chạy kiểm thử.
- `scripts/benchmarks/` và `scripts/diagnostics/` vì vẫn hữu ích cho OCR.
- `tools/launcher/` và các file `.cmd`, `.vbs` chạy icon.
- `.env.example`, `data/.gitkeep` thay thế các file riêng tư.

## Kiểm tra

- Chạy unit tests trên Linux với biến môi trường `MICROSOFT_TRANSLATOR_KEY` giả: **101 tests, 94 đạt, 7 bỏ qua do thiếu UI Qt**.
- Môi trường hiện tại không có PySide6/VietOCR thực trên Windows, nên **chưa xác nhận chạy toàn bộ UI và cài `uv` lần đầu**.
- Không có API key, database cá nhân, cache Python hoặc virtualenv trong bản ZIP sạch.

## Cảnh báo

Đừng xóa project cũ nếu chưa chép `.env`/History/Cache cần giữ. Xem [hướng dẫn thay source](CAI_DAT_VA_DI_CHUYEN.md).
