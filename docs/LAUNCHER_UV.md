# TNT Translate — Launcher dùng uv, không cần cài Python trước

Bộ này **chỉ thay thế launcher**, không chép đè `src/`, `.env`, database hay requirements của bạn.

## 1. Cài vào dự án (Windows 10/11 x64)

1. Đóng TNT Translate / VS Code terminal đang chạy chương trình.
2. Giải nén ZIP vào thư mục tạm.
3. Chép **toàn bộ nội dung** vào **thư mục gốc** dự án `Translate-Project`, nơi có `src/`, `requirements.txt`, `requirements-vietocr.txt`.
4. Khi hỏi có thay các file launcher cũ không, chọn **Replace**. Không xóa `.venv`, `.venv-vietocr`, `.env`, `src/`, `data/`.
5. Nhấp đúp **`TNT Translate.vbs`** hoặc **`Launch-Translate.cmd`** (nếu `.vbs` bị Windows chặn).

### Lần đầu sẽ làm gì?

- Tải bản phát hành **uv 0.13.10** dành cho Windows x64 từ máy chủ phát hành chính thức Astral, xác minh SHA256; không chạy script tải từ Internet.
- Kiểm tra môi trường `.venv`, `.venv-vietocr`. Nếu đã có Python 3.11, **giữ nguyên**, không xóa.
- Nếu thiếu môi trường, dùng `uv venv --python 3.11` để tạo. `uv` **tự tải Python 3.11** nếu hệ thống chưa có (dùng chung interpreter được quản lý).
- Cài thư viện chính bằng `uv pip install --python .venv\Scripts\python.exe -r requirements.txt`.
- Cài thư viện VietOCR + **PyTorch bản CPU** bằng `uv pip install --python .venv-vietocr\Scripts\python.exe --torch-backend cpu -r requirements-vietocr.txt`.
- Kiểm tra các import chính, chỉ sau khi **toàn bộ cài đặt thành công** mới ghi `.launcher/setup-uv.json`.
- Tạo shortcut **TNT Translate** trên Desktop, mở app PySide6.

Lần sau, nhấp icon sẽ chạy `pythonw.exe` trực tiếp, **không hiện Terminal và không chạy lại uv/pip** nếu requirements không đổi. Khi các file requirements thay đổi, launcher sẽ tự mở cửa sổ cài bổ sung trước khi chạy.

### Nếu môi trường lỗi hoặc cần cập nhật thư viện

- Đóng ứng dụng.
- Nhấp đúp **`Repair-Environment.cmd`** để chạy lại quá trình cài mà **không xóa môi trường**.
- Nếu xuất hiện lỗi phiên bản Python sai trong môi trường cũ, **sao lưu/đổi tên môi trường đó** trước khi tạo mới. Bộ này không tự xóa môi trường người dùng.

## 2. Những điều cần biết

- **Không cần cài Python trước**, nhưng lần đầu cần Internet và có thể cần vài GB trống cho Python, PyTorch, PySide6, mô hình OCR và cache.
- `.env` **không bị ghi đè**. Nếu chưa tồn tại, launcher chỉ tạo từ `.env.example`, bạn tự điền API key Azure.
- **Không đưa `.env`, `.venv/`, `.venv-vietocr/` hoặc `.launcher/` lên GitHub**. Launcher tự thêm `.launcher/` vào `.gitignore` sẵn có.
- Trọng số model RapidOCR/VietOCR vẫn có thể cần tải lần đầu dùng; cài thư viện khác với tải model.
- Bộ này **không phải file `.exe` cài offline**: tải Python và thư viện ở lần đầu. Không chứa API key.
- Nếu Windows giới hạn MAX_PATH, nên đặt dự án ngắn như `C:\TP`.
- Phiên bản uv được cố định ở 0.13.10 để mã cài đặt có thể kiểm tra; có thể cập nhật bản uv trong script nếu cần.
- Nếu đã cài dependencies bằng pip từ trước và môi trường đang chạy tốt, uv sẽ tái sử dụng các gói tương thích, không xóa nguyên môi trường.

## 3. Các file launcher và chức năng

| File | Nhiệm vụ |
|---|---|
| `TNT Translate.vbs` | Bật launcher, chọn luồng setup hoặc luồng chạy nhanh |
| `Launch-Translate.cmd` | Gọi PowerShell có hiển thị log khi cần cài |
| `tools/launcher/Start-Translate.ps1` | Tải uv, kiểm tra, tạo 2 venv, cài thư viện, tạo state |
| `tools/launcher/run_app.pyw` | Chạy app không mở Terminal và kiểm tra requirements có thay đổi |
| `tools/launcher/Create-Desktop-Shortcut.ps1` | Tạo shortcut Desktop |
| `Repair-Environment.cmd` | Chủ động kiểm tra/cài lại dependencies |
| `tools/launcher/translate.ico` | Icon shortcut |

## 4. Nếu lỗi

Chạy `Launch-Translate.cmd` trực tiếp để xem lỗi. Với lỗi startup từ icon, xem `.launcher/logs/startup-error.log`.

**Giới hạn kiểm thử:** đã kiểm tra cú pháp Python và luồng xác minh trạng thái bằng test giả lập. Chưa kiểm thử download/cài Python, uv, PyTorch và PySide6 trên Windows thực tế.

Nguồn chính thức: https://docs.astral.sh/uv/getting-started/installation/ , https://docs.astral.sh/uv/concepts/python-versions/ , https://docs.astral.sh/uv/guides/integration/pytorch/
