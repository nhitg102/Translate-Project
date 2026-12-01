# UI Phase 3 — Thư + Backend

Giao diện dùng `src/ui/forms/translation_panel.ui` có 3 chế độ trong cùng panel.

- `shell/main_window.py`: khởi tạo các panel và kết nối UI/Backend.
- `translation/`: dịch văn bản và LanguageController dùng chung.
- `image/image_translation_controller.py`: chọn ảnh → OCR riêng → dịch → History.
- `document/document_translation_controller.py`: chọn file → dịch nền → Lưu; không ghi History.
- `history/` và `favorites/`: hai panel riêng cùng HistoryRepository Soft Delete.
- `screen/`: phím tắt toàn hệ thống, chụp vùng và kết quả nổi.
- `settings/`: lưu ngôn ngữ mặc định và phím tắt.
- `forms/`, `shared/`, `assets/`, `styles/`: tài nguyên và widget chung.

Không đặt thêm controller mới trực tiếp trong thư mục `src/ui/` gốc.
