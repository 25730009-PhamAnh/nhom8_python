"""Chạy Quiz Manager tại http://127.0.0.1:5001."""

from quiz_manager.app import app


def main() -> None:
    app.run(host="127.0.0.1", port=5001, debug=False)


if __name__ == "__main__":
    main()
