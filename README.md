# Translate-Project

Ứng dụng dịch Anh ↔ Việt trên Windows (Python 3.11 + PySide6).

**Bản hợp nhất 02/12/2026:** Frontend Phase 3 của Thư + Backend đã tổ chức lại.
Đọc [hướng dẫn gộp](docs/GOP_PHASE3_HUONG_DAN.md) trước khi chép vào máy đang có dữ liệu.

## Chức năng
- Dịch văn bản: `src/ui/translation/`, `src/core/`, `src/translator/`
- Dịch ảnh: `src/ui/image/`, OCR tại `src/ocr/`
- Dịch tài liệu DOCX/PDF/TXT: `src/ui/document/` và `src/document/`
- Chọn vùng màn hình bằng phím tắt: `src/ui/screen/`
- Lịch sử & yêu thích: `src/ui/history/`, `src/storage/`
- Cache: `src/cache/` và `src/storage/`

## Chạy ứng dụng (PowerShell, từ thư mục gốc)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env  # Điền API key trên máy của bạn
.\.venv\Scripts\python.exe -m src.main
```

Phần VietOCR tiếng Việt chạy trong môi trường riêng:

```powershell
py -3.11 -m venv .venv-vietocr
.\.venv-vietocr\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv-vietocr\Scripts\python.exe -m pip install -r requirements-vietocr.txt
```

Đọc `docs/CAU_TRUC_DU_AN.md` và `docs/GOP_PHASE3_HUONG_DAN.md` để biết vị trí từng phần,
các file đã di chuyển và hướng dẫn chuyển từ project cũ.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Chú ý dữ liệu
`.env`, `.git`, `.venv*` và `data/translator.db` không được đóng gói trong bản nguồn sạch.
Cần giữ lại từ thư mục project hiện tại, **không xóa database** nếu muốn giữ History/Cache.

**Quy tắc dữ liệu:** DOCX/PDF/TXT sau khi dịch chỉ lưu ra file người dùng chọn; không thêm nội dung tài liệu vào History.
