# Bản gộp UI Phase 3 + Backend — 02/12/2026

## Mục tiêu

- **UI chính:** dùng nhánh `feature-frontend-phase3` của Thư (MainWindow, ba chế độ dịch trong TranslationPanel, Settings, FavoritesPanel, icon/QSS).
- **Backend:** giữ code đã có trong bản `Translate-Project_SapXep_Gon_2026-12-01` (Microsoft Translator, Cache, SQLite, RapidOCR/VietOCR, PDF scan, DocumentTranslationService).
- **Lịch sử:** dùng HistoryRepository có `is_deleted`; xóa History không làm mất mục đã Yêu thích. FavoritesPanel riêng của Thư tải độc lập qua `list_favorites()`, không giới hạn 100.
- **Dịch ảnh:** OCR theo ngôn ngữ đang chọn; bản dịch thành công được lưu History (không lưu ảnh gốc).
- **Dịch tài liệu:** chọn DOCX/PDF/TXT → nút Dịch → xử lý nền → nút Lưu → chọn vị trí lưu. **Không lưu nội dung tài liệu vào History.** PDF scan dùng OCR worker của project.
- **Quét màn hình:** giữ hotkey và overlay của Thư, kết nối TranslationManager và History.

## Các file kết nối đã chỉnh

- `src/ui/shell/main_window.py`: định tuyến các chế độ; nối History/Favorites, Document, Image, Screen vào Backend và Settings.
- `src/ui/history/history_ui_controller.py`: kết nối hai panel riêng với SQLite; bảo vệ mục Favorites đã xóa ở History.
- `src/ui/image/image_translation_controller.py`: chuyển vào nhóm `image/`, sửa ROOT path, phát signal lưu History sau khi dịch ảnh thành công.
- `src/ui/document/document_translation_controller.py`: chuyển vào nhóm `document/`, thêm dịch file và lưu file thật.
- `src/storage/history_repository.py`: giữ bản có Soft Delete.
- `tests/test_project_layout.py` và `tests/test_history_ui_integration.py`: cập nhật theo bố cục mới.

## An toàn trước khi chạy

1. **Không chép đè vào project đang chạy.** Giải nén bản ZIP ra thư mục bên cạnh.
2. Tạo branch riêng trong Git trước khi gộp. Nếu muốn dùng ngay trên máy, sao lưu thư mục project cũ, đặc biệt `.git`, `.env`, `data/translator.db` và `settings` nếu có.
3. Source ZIP **không chứa** `.env` thật, SQLite của người dùng, `.git`, `.venv`, `.venv-vietocr`, bytecode hoặc font nhúng.
4. Các môi trường `.venv` và `.venv-vietocr` của Windows không nên copy từ máy khác. Cài theo `README.md` hoặc dùng môi trường đã cài trên máy khi đặt source ở đường dẫn dự án hiện tại.
5. File font tuỳ chọn không đi kèm bản gộp; UI tự dùng **Segoe UI** khi không có font Inter. Nếu cần đúng kiểu chữ Thư thiết kế, lấy font từ bản nguồn hợp pháp của nhóm và cài trên máy của nhóm.

## Chạy kiểm thử trên Windows

Mở PowerShell ở thư mục gốc **của bản gộp**:

```powershell
.\.venv\Scripts\python.exe -m tools.verify_structure
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.main
```

Nếu chưa có thư viện, cài `requirements.txt`; môi trường OCR riêng theo `requirements-vietocr.txt`.

**Thử UI theo thứ tự:**

1. **Text:** Anh → Việt, nhập `Hello` → Dịch → mở Lịch sử.
2. **Favorites:** đánh dấu sao trong History → chuyển sang Yêu thích → xóa mục ở History nhưng vẫn thấy trong Yêu thích → bỏ sao.
3. **Image:** chọn ảnh, chọn chiều dịch, OCR và dịch → History chỉ lưu text OCR + bản dịch.
4. **Document:** chọn TXT/DOCX/PDF → Dịch → Lưu file → kiểm tra file xuất ra, **không xuất hiện trong History**. Đặt nguồn và đích khác nhau để không ghi đè file gốc.
5. **Screen:** mở Notepad, dùng hotkey đã lưu trong Settings, kéo vùng chữ và xác nhận bản dịch nổi.
6. **Settings:** thử đổi hotkey; lưu và khởi động lại.

## Những giới hạn chưa xác nhận

- Backend unit tests và kiểm tra tĩnh chạy được trong môi trường kiểm thử Linux; **PySide6 không có sẵn** nên chưa kiểm chứng tương tác UI trên Windows.
- OCR VietOCR cần `.venv-vietocr`, model và các thư viện đúng phiên bản trên máy. Không cài lại PyTorch tuỳ tiện khi môi trường hiện tại đang chạy được.
- PDF có ảnh scan được OCR theo từng trang và xuất DOCX, **chưa giữ bố cục/ảnh** của PDF gốc.
- UI chưa có thanh tiến độ % chính xác cho tài liệu; trạng thái báo số đoạn đã dịch.
- Model OCR và cache chưa tối ưu thêm, theo ưu tiên “chạy được trước, tối ưu sau”.
