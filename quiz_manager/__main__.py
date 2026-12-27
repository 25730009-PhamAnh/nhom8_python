"""Điểm khởi chạy trang web quản lý câu hỏi: `python -m quiz_manager`."""

from quiz_manager.app import app

if __name__ == "__main__":
    # Dùng cổng 5001 (tránh cổng 5000 thường bị AirPlay trên macOS chiếm)
    # Chỉ lắng nghe trên 127.0.0.1 để không mở ra mạng ngoài
    app.run(host="127.0.0.1", port=5001, debug=True)
