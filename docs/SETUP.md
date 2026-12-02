# Thiết lập môi trường cho TNT Translate

## Cách khuyên dùng: Launcher uv

Trên Windows 10/11 x64, giải nén source vào đường dẫn ngắn (ví dụ `C:\TP`) và nhấp đúp `TNT Translate.vbs`.
Launcher có thể tải Python 3.11 tự động và tạo 2 môi trường:

- `.venv`: giao diện PySide6, API dịch, RapidOCR, dịch tài liệu.
- `.venv-vietocr`: VietOCR, PyTorch CPU và các dependencies OCR tiếng Việt.

Xem chi tiết tại [LAUNCHER_UV.md](LAUNCHER_UV.md).

## Cách cài thủ công khi đã có Python 3.11

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
py -3.11 -m venv .venv-vietocr
.\.venv-vietocr\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv-vietocr\Scripts\python.exe -m pip install -r requirements-vietocr.txt
```

Khi môi trường đã cài:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.main
```

## Cấu hình

Tạo `.env` từ `.env.example`, nhập key Azure thật trên máy sử dụng. `.env` và `data/translator.db` phải được bỏ qua trong Git. Không được chia sẻ virtualenv, database cá nhân hoặc key Azure trong ZIP nguồn.

## Khắc phục lỗi

- `Repair-Environment.cmd`: chạy lại thiết lập bằng uv mà không xóa dữ liệu.
- Nếu Windows báo MAX_PATH khi cài PySide6, đặt project ngắn như `C:\TP`.
- Model OCR có thể cần tải dữ liệu riêng khi dùng lần đầu.
- Phiên bản thư viện có thể thay đổi do một số requirement chưa khóa version chính xác; để tái tạo bản môi trường đã chạy tốt, cần tạo lock/snapshot từ chính máy đó.
