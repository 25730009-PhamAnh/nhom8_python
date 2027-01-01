"""Chạy ứng dụng bằng lệnh: python -m quiz_manager"""

from .app import create_app

if __name__ == "__main__":
    app = create_app()
    print("Quiz Manager đang chạy tại: http://127.0.0.1:5001")
    app.run(host="127.0.0.1", port=5001, debug=False)
