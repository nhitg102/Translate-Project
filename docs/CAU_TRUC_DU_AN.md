# Sơ đồ Translate-Project sau khi gộp Phase 3

```text
Translate-Project/
├── src/
│   ├── cache/              # LRU, CacheManager
│   ├── capture/            # Chụp màn hình
│   ├── core/               # TranslationManager
│   ├── document/           # PDF/DOCX/TXT + PDF scan
│   ├── ocr/                # RapidOCR + VietOCR
│   ├── services/           # OCR workers, pipelines
│   ├── storage/            # SQLite history/favorites/cache
│   ├── translator/         # Microsoft Translator
│   └── ui/
│       ├── shell/          # MainWindow và sidebar
│       ├── translation/    # UI dịch text và chọn ngôn ngữ
│       ├── image/          # Controller dịch ảnh
│       ├── document/       # Controller dịch & lưu tài liệu
│       ├── favorites/      # FavoritesPanel riêng
│       ├── history/        # HistoryPanel + HistoryUIController
│       ├── screen/         # Phím tắt, chọn vùng, popup
│       ├── settings/       # SettingsPanel + SettingsStore
│       ├── forms/          # Qt Designer .ui
│       ├── assets/         # Icons, logos (không đóng kèm font)
│       ├── styles/         # QSS
│       ├── shared/         # Cards, list controllers, UI loader
│       ├── workers/        # TaskManager
│       └── animations/     # Animation helpers
├── tests/
├── scripts/
├── requirements/
├── docs/
└── tools/
```

## Quy tắc chức năng

- UI lấy ngôn ngữ nguồn/đích từ **LanguageController** chung.
- `Text`, `Image` và `Screen` có thể tạo một bản ghi **History**.
- `Document` chỉ **xuất file** tại nơi người dùng chọn, không ghi History.
- Xóa History không xóa Favorites; Favorites có danh sách riêng, không giới hạn 100 mục.
- Backend không gọi UI; controller UI gọi dịch vụ Backend qua TaskManager.

Đọc `docs/GOP_PHASE3_HUONG_DAN.md` để biết hướng dẫn chuyển bản source.
