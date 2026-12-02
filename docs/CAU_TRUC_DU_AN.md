# Cấu trúc Translate-Project sau khi dọn

| Thư mục | Vai trò |
|---|---|
| `src/translator`, `src/core` | Microsoft Translator + TranslationManager |
| `src/cache`, `src/storage` | RAM/SQLite cache, History/Favorites, Soft Delete |
| `src/ocr`, `src/services` | RapidOCR / VietOCR và các pipeline/worker |
| `src/document`, `src/capture` | Dịch tài liệu, chụp màn hình |
| `src/ui/shell` | MainWindow, điều hướng |
| `src/ui/translation`, `src/ui/image`, `src/ui/document` | Các controller dịch |
| `src/ui/history`, `src/ui/favorites`, `src/ui/settings`, `src/ui/screen` | Các panel và hotkey |
| `src/ui/shared`, `src/ui/workers`, `src/ui/forms`, `src/ui/assets`, `src/ui/styles` | Thành phần dùng chung và tài nguyên Qt |
| `tests/` | Unit/integration tests, manual test scripts |
| `scripts/benchmarks`, `scripts/diagnostics` | Công cụ đo và kiểm thử dành cho nhóm phát triển |
| `requirements/` | Dependencies theo nhóm chức năng |
| `tools/launcher/` | uv launcher, sửa môi trường, shortcut icon |
| `docs/` | Hướng dẫn và báo cáo dọn file |
| `data/.gitkeep` | Giữ chỗ cho SQLite được tạo trên máy sử dụng |

## Nguyên tắc đã giữ nguyên

- Không di chuyển module trong `src/`: đường dẫn import, `parents[3]` và Qt resources cần giữ ổn định.
- Dịch tài liệu chỉ xuất file, không lưu nguyên văn tài liệu vào History.
- Favorites tồn tại độc lập với thao tác xóa History.
- Continuous real-time OCR nằm ngoài phạm vi hoàn thiện hiện tại.
