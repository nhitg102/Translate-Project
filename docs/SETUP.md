# Thư viện & môi trường

Đọc `README.md` ở thư mục gốc trước. Danh sách thực tế nằm ở `requirements/`:

| File | Mục đích |
|---|---|
| `requirements.txt` (gốc) | Cài `.venv` chính: UI, Backend, màn hình, OCR tiếng Anh, tài liệu |
| `requirements-vietocr.txt` (gốc) | Cài `.venv-vietocr` sau torch CPU |
| `requirements/ui.txt` | PySide6 |
| `requirements/backend.txt` | requests, dotenv |
| `requirements/screen.txt` | MSS và OCR ảnh |
| `requirements/ocr.txt` | RapidOCR, ONNX, Pillow, NumPy |
| `requirements/document.txt` | python-docx, pypdf, PyMuPDF |
| `requirements/vietocr.txt` | VietOCR, torch, torchvision và OCR |

`sqlite3`, `ctypes`, `json`, `pathlib`, `threading`, `subprocess` là thư viện chuẩn Python.
Không cần `pip install` các thư viện đó.

## Cài đặt trên Windows

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

py -3.11 -m venv .venv-vietocr
.\.venv-vietocr\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv-vietocr\Scripts\python.exe -m pip install -r requirements-vietocr.txt
```

Danh sách này dựa trên source, không thay thế khóa phiên bản (`pip freeze`).
Nếu cần tái tạo chính xác môi trường trên máy đã chạy ổn:

```powershell
.\.venv\Scripts\python.exe -m pip freeze > docs/pip-freeze-main.txt
.\.venv-vietocr\Scripts\python.exe -m pip freeze > docs/pip-freeze-vietocr.txt
```

Không đưa `.env` hoặc API key vào tài liệu công khai.
