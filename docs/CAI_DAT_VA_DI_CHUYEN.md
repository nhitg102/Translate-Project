# Áp dụng bản source đã dọn từ Translate-Project(7).rar

## 1. Không làm mất code hoặc dữ liệu hiện tại

1. Đóng TNT Translate và các cửa sổ đang dùng project.
2. Sao lưu repo/project cũ (bao gồm thư mục `.git`).
3. Sao lưu **riêng** file `.env` và thư mục `data/` nếu có History/Favorites/Cache muốn giữ. Nếu SQLite đang dùng WAL, đóng app trước khi sao lưu và giữ cả `.db`, `.db-wal`, `.db-shm` khi có.
4. Giải nén ZIP đã dọn **ra thư mục mới** để kiểm tra; không giải nén thẳng vào thư mục gốc rồi xóa toàn bộ phần cũ.

## 2. Nếu muốn chạy độc lập trong thư mục mới

- Có thể đặt tại `C:\TP`, rồi dùng `TNT Translate.vbs` để thiết lập bằng uv.
- Sao chép `.env` **từ bản cũ** sang thư mục mới nếu muốn sử dụng API key đã cấu hình; không chia sẻ file này. Hoặc tự tạo mới từ `.env.example`.
- Sao chép thư mục `data/` nếu muốn giữ History/Cache/Favorites; nếu không có dữ liệu thì ứng dụng tự tạo DB khi cần.
- Launcher sẽ tự tạo `.venv`, `.venv-vietocr` (không sao chép virtualenv từ máy khác).

## 3. Nếu muốn cập nhật vào Git repository hiện tại

1. `git status` để xem thay đổi chưa commit; sao lưu/commit ở nhánh riêng.
2. Tạo nhánh mới trước khi thay code, ví dụ `git switch -c chore/cleanup-phase3`.
3. **Chép nội dung source đã dọn** vào repository hiện tại. Giữ nguyên `.git`, `.env`, thư mục `data` và các môi trường ảo đang hoạt động.
4. Những file cũ không còn trong ZIP sẽ không tự biến mất chỉ vì m chép đè. So sánh rồi xóa phần dư thừa theo [danh sách dọn](DON_DEP_RAR7.md).
5. Dùng `git status` và `git diff --stat` để kiểm tra; đảm bảo không có `.env`, `translator.db`, `.launcher`, `.venv` được stage.
6. Chạy tests và mở app trên Windows trước khi commit, push và tạo PR.

## 4. Lưu ý

- File `install_patch.py` cũ của gói hotkey đã được bỏ; source đã tích hợp sửa hotkey trong `src/ui/screen/`.
- Các script `scripts/benchmarks/` và `scripts/diagnostics/` được giữ vì vẫn hữu ích khi kiểm thử OCR.
- `scripts/experiments/` và `docs/legacy/` đã được loại khỏi bản sạch; có thể tìm lại trong RAR gốc.
- Lần này **không sửa Backend, UI hoặc giải pháp lưu database**; chỉ dọn source, launcher và hướng dẫn.
