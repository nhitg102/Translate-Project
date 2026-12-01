# THƯ VIỆN VÀ CÀI ĐẶT MÔI TRƯỜNG — Translate-Project

**Cập nhật:** 30/11/2026  
**Nguồn:** đối chiếu `Translate-Project(1).rar` đã gửi và các thay đổi OCR/UI/phím tắt màn hình trong quá trình phát triển.  
**Nền tảng:** Windows 10/11, Python 3.11 (môi trường nhóm đang sử dụng).

## 1. Danh sách requirements chuẩn

Giữ **các file requirements ở thư mục gốc project** vì pip cần đường dẫn `-r` tương ứng. Trong `docs/` chỉ để tài liệu giải thích và một file tương thích `docs/requirements.txt` cũ.

| File tại gốc | Chức năng | Môi trường cài |
|---|---|---|
| `requirements.txt` | Tổng hợp phụ thuộc chính: UI, Backend, OCR/screen | `.venv` |
| `requirements-ui.txt` | PySide6 và các gói Qt từ bản cũ | `.venv` |
| `requirements-backend.txt` | Azure Translator qua `requests` và `.env` | `.venv` |
| `requirements-ocr.txt` | RapidOCR, ONNX Runtime, Pillow, NumPy | `.venv`, `.venv-vietocr` |
| `requirements-screen.txt` | Chụp vùng màn hình bằng MSS + OCR | `.venv` |
| `requirements-vietocr.txt` | VietOCR + PyTorch + dependencies OCR | `.venv-vietocr` |
| `docs/requirements.txt` | Đường dẫn tương thích với bản tài liệu cũ, chỉ tham chiếu requirements của app chính | không cần dùng trực tiếp |

**Không cài `requirements.txt` và `requirements-vietocr.txt` vào chung một môi trường ở giai đoạn này:** ứng dụng PySide6 đang gọi OCR bằng một Python worker riêng (`.venv-vietocr`). Làm như vậy để không thay đổi môi trường GUI đang chạy.

## 2. Chi tiết các thư viện đã dùng

| Thư viện | Vai trò trong project | Ghi chú |
|---|---|---|
| `requests` | Gửi yêu cầu REST tới Microsoft Azure Translator | Không cần `azure-ai-translation-text` vì code hiện sử dụng `requests` |
| `python-dotenv` | Nạp khóa API và cấu hình từ `.env` | Không đưa `.env` vào Git |
| `PySide6` | Qt Widgets, Qt Core, tín hiệu, worker/QProcess, giao diện desktop | Gói nền tảng UI |
| `PySide6_Addons`, `PySide6_Essentials`, `shiboken6` | Các thành phần Qt trong môi trường hiện tại | Giữ phiên bản bản cũ |
| `PySide6_Pdf`, `PySide6_WebEngine` | Phụ thuộc Qt đã có trong `requirements-ui.txt` gốc | Giữ lại để không mất cấu hình cũ; không khẳng định module đang được sử dụng trực tiếp |
| `rapidocr` | OCR tiếng Anh Tiny và detection dòng chữ tiếng Việt | Cấu hình RapidOCR Tiny/Detection ở source |
| `onnxruntime` | Runtime CPU để chạy model RapidOCR `.onnx` | Không cần GPU |
| `vietocr` | Đọc chữ tiếng Việt đã cắt thành từng dòng | Dùng model `vgg_transformer` trong source |
| `torch` | Chạy mô hình VietOCR | Nên dùng CPU wheel cho máy không có CUDA |
| `torchvision` | Phụ thuộc xử lý hình ảnh trong môi trường VietOCR | Cài phiên bản tương thích với `torch` |
| `Pillow` | Mở ảnh, cắt ảnh, phóng ảnh, đảo màu | Module import là `PIL` |
| `numpy` | Mảng pixel khi capture/so sánh khung hình | Module import là `numpy` |
| `mss` | Chụp ảnh màn hình/vùng tọa độ | Dùng trong `src/capture` |

Các thứ **không cần cài từ pip**: `sqlite3` (cache/history), `ctypes` (Windows global hotkey), `threading`, `json`, `unittest`, `pathlib`, `subprocess`, `tempfile`. Đây là các module có sẵn trong Python.

**Chưa thêm** `fastapi`, `uvicorn`, `pytesseract`, `opencv-python`, `keyboard`, `pynput`, Google/Azure Python SDK: chưa thấy cần trực tiếp trong kiến trúc source đang dùng. `rapidocr` tự quản lý các thư viện phụ thuộc (chẳng hạn OpenCV headless) qua pip. Tránh cài cả `opencv-python` và `opencv-python-headless` nếu không cần GUI OpenCV.

## 3. Cài môi trường ứng dụng chính (.venv)

Mở PowerShell tại thư mục `C:\Users\Admin\Translate-Project`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.main
```

Lệnh `pip check` xác minh metadata các package; **không** thay thế kiểm thử giao diện thực tế.

## 4. Cài môi trường OCR tiếng Việt riêng (.venv-vietocr)

```powershell
py -3.11 -m venv .venv-vietocr
.\.venv-vietocr\Scripts\python.exe -m pip install --upgrade pip
# CPU wheels: torch và torchvision phải tương thích nhau
.\.venv-vietocr\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv-vietocr\Scripts\python.exe -m pip install -r requirements-vietocr.txt
.\.venv-vietocr\Scripts\python.exe -m pip check
.\.venv-vietocr\Scripts\python.exe -m scripts.test_vietnamese_engine
```

Nếu hai môi trường **đã chạy ổn trên máy m**, không cần xóa và cài lại. Chỉ cập nhật các file requirements để quản lý. Khi máy mới cài, model `vgg_transformer.pth` có thể được tải lần đầu; file model weights không được khai báo như package pip.

## 5. Lưu chính xác các phiên bản đã cài trên máy của m

Các file trong gói này giữ ràng buộc bản cũ ở nơi đã biết, nhưng **không giả định phiên bản cụ thể của `vietocr`, `torch`, `torchvision`, `Pillow`, `numpy`** vì trước đó không lưu `pip freeze` từ Windows của m. Để ghi lại *đúng mọi package, gồm phụ thuộc gián tiếp*, chạy:

```powershell
New-Item -ItemType Directory -Force .\docs | Out-Null
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding utf8 .\docs\pip-freeze-main.txt
.\.venv-vietocr\Scripts\python.exe -m pip freeze | Set-Content -Encoding utf8 .\docs\pip-freeze-vietocr.txt
```

- `requirements*.txt` ở gốc = **danh sách phụ thuộc dự án** để người khác cài theo từng nhóm tính năng.
- `docs/pip-freeze-main.txt`, `docs/pip-freeze-vietocr.txt` = **bản chụp phiên bản thực tế** trên máy m tại thời điểm chạy. Có thể thay đổi theo thời gian và không nên tùy tiện dùng để cài sang hệ điều hành khác.

Để xem nhanh phiên bản gói quan trọng:

```powershell
.\.venv\Scripts\python.exe -m pip show PySide6 requests python-dotenv rapidocr onnxruntime mss Pillow numpy
.\.venv-vietocr\Scripts\python.exe -m pip show vietocr torch torchvision rapidocr onnxruntime Pillow numpy
```

## 6. Lưu ý khi đưa vào Git và chia sẻ nhóm

- **Nên commit:** `requirements*.txt` ở gốc, `docs/THU_VIEN_VA_CAI_DAT.md`, tài liệu setup, `.env.example` (không có key thật).
- **Không commit:** `.venv/`, `.venv-vietocr/`, `.env`, model caches nặng, dữ liệu SQLite người dùng, file log có thể chứa thông tin nhạy cảm.
- Thêm `.venv-vietocr/` vào `.gitignore` vì bản cũ chỉ ignore `.venv`/`venv`.
- Bản `docs/requirements.txt` cũ mã hóa UTF-16 và chỉ liệt kê nhóm Qt; bản trong gói này đã đổi sang UTF-8 và tham chiếu về requirements gốc để tránh 2 danh sách cũ/mới bị lệch.

## 7. Kiểm tra sau khi đồng bộ requirements

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv-vietocr\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.main
```

Hiện chưa kiểm thử việc cài mới các requirements này ngay trên máy Windows của m; hãy dựa vào hai bản `pip freeze` và `pip check` để phát hiện lệch phiên bản nếu gặp lỗi. Trước khi chép ZIP, sao lưu các `requirements*.txt` cũ hoặc commit Git để dễ so sánh.
