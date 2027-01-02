"""Unit test."""

import os

# Để test cần pygame chạy được trên máy không có màn hình và loa (GitHub Actions)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
