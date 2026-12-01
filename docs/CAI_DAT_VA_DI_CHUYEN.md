# Cách áp dụng bản sắp xếp thư mục (Windows)

## An toàn trước khi áp dụng
1. Đóng ứng dụng và VS Code terminal đang chạy Python.
2. Commit những thay đổi hiện tại lên **nhánh riêng** hoặc sao lưu toàn bộ thư mục project.
3. Sao lưu riêng `.env` và `data/translator.db` (cả `-wal`, `-shm` nếu có, khi ứng dụng đã đóng).
4. Giải nén bản mới vào **một thư mục khác** để kiểm tra trước. Không giải nén đè mù quáng
   lên một project đang có thay đổi mới hơn bản RAR đã gửi.

Bản ZIP này **không chứa** API key, SQLite cá nhân, virtualenv và `.git`.

## Các file đã di chuyển
| Cũ | Mới |
|---|---|
| `document_translation_dialog.py` (root) | `src/ui/document/document_translation_dialog.py` |
| `src/ui/ocr_image_dialog.py` | `src/ui/image/ocr_image_dialog.py` |
| `scripts/test_image_ocr.py` | `scripts/diagnostics/test_image_ocr.py` |
| `scripts/test_screen_ocr.py` | `scripts/diagnostics/test_screen_ocr.py` |
| `scripts/test_vietnamese_engine.py` | `scripts/diagnostics/test_vietnamese_engine.py` |
| `scripts/test_scripts/benchmark_*.py` | `scripts/benchmarks/` |
| `scripts/test_scripts/test_vietocr_*.py` | `scripts/experiments/` |
| `test_microsoft_translator.py` | `scripts/experiments/test_microsoft_translator_legacy.py` |
| `apply_patch.py`, `fix_document_button.py` | `tools/legacy_patches/` (KHÔNG chạy) |
| `requirements-*.txt` (theo nhóm) | `requirements/` |
| `HUONG_DAN_GD0.txt`, `DOC_TRUOC_KHI_CHEP.txt` | `docs/legacy/` |
| README giai đoạn đầu | `docs/legacy/README_GIAI_DOAN_DAU.md` |

`requirements.txt` và `requirements-vietocr.txt` vẫn ở root làm điểm cài.
`src/services/vietocr_worker.py` **không đổi vị trí**, vì được ba luồng gọi trực tiếp.
`src/ui/shell/main_window.py` đã nối nút Tài liệu để mở dialog mới.

## Chạy thử trong thư mục mới
Khi thử bản mới, tạo môi trường `.venv`, `.venv-vietocr` theo `README.md`
hoặc dùng cùng một thư mục project hiện tại sau khi kiểm tra và sao lưu.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.main
```

### Kiểm tra các nút
1. Văn bản → thử dịch Anh/Việt
2. Hình ảnh → mở cửa sổ OCR và chọn ảnh
3. Tài liệu → hiện hộp chọn DOCX/PDF/TXT
4. Lịch sử / Yêu thích → mở đúng danh sách
5. Ctrl+Shift+T → chọn vùng quét (Windows)

## Lệnh kiểm tra file nguồn đã đổi vị trí

```powershell
.\.venv\Scripts\python.exe -m scripts.diagnostics.test_image_ocr "C:\\anh.png"
.\.venv-vietocr\Scripts\python.exe -m scripts.diagnostics.test_vietnamese_engine
```

Không chạy những script trong `tools/legacy_patches` để tránh thêm code trùng lần nữa.
