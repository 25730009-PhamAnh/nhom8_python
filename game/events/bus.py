"""EventBus: gửi và nhận event theo channel. Mỗi channel có hàng đợi và luồng riêng, tạo lúc dùng lần đầu."""

import dataclasses
import inspect
import os
import queue
import sys
import threading
import time
import traceback
import typing
from typing import Any, Callable

from game.events.definitions import Channel

Handler = Callable[[Any], None]

# Số giây tối đa `stop()` chờ các luồng đưa nốt event
STOP_TIMEOUT = 1.0


def _check_channel(channel: object) -> None:
    """Ném TypeError nếu channel không phải `Channel` (ví dụ gõ chuỗi "core")."""
    if not isinstance(channel, Channel):
        raise TypeError(f"channel must be a Channel, got {channel!r}")


def _event_type(handler: Handler) -> type:
    """Loại event mà handler xử lý, đọc từ chú thích kiểu của tham số duy nhất."""
    name = getattr(handler, "__qualname__", repr(handler))
    message = (
        f"handler {name} must take exactly one parameter annotated with an event class, "
        "e.g. (event: LivesChanged)"
    )
    try:
        params = list(inspect.signature(handler).parameters.values())
        hints = typing.get_type_hints(handler)
    except Exception as exc:
        # Ví dụ chú thích dạng chuỗi trỏ tới tên không có (NameError)
        raise TypeError(message) from exc
    if len(params) != 1 or params[0].kind not in (
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
    ):
        raise TypeError(message)
    hint = hints.get(params[0].name)
    # `A | B` hay `int` đều không phải một class event
    if not isinstance(hint, type) or not dataclasses.is_dataclass(hint):
        raise TypeError(message)
    return hint


class EventBus:
    """Bus chung của cả game, là singleton: gọi `EventBus()` ở đâu cũng nhận cùng một bus.

    Chỉ `main.py` được dừng bus: module khác không dùng `with EventBus()` và không gọi `stop()`.
    Sau `stop()`, lần gọi `EventBus()` tiếp theo tạo một bus mới.
    """

    _instance: "EventBus | None" = None
    _instance_lock = threading.Lock()

    def __new__(cls) -> "EventBus":
        # Không dùng __init__: Python gọi nó sau mỗi lần EventBus() nên sẽ xoá sạch bus đang chạy
        with cls._instance_lock:
            if cls._instance is None:
                bus = super().__new__(cls)
                bus._setup()
                cls._instance = bus
            return cls._instance

    def _setup(self) -> None:
        """Khởi tạo bus mới; chỉ chạy một lần cho mỗi bus."""
        self._queues: dict[Channel, queue.Queue] = {}
        self._threads: dict[Channel, threading.Thread] = {}
        self._handlers: dict[tuple[Channel, type], list[Handler]] = {}
        self._lock = threading.Lock()
        self._stopped = False

    def _open_channel(self, channel: Channel) -> queue.Queue | None:
        """Hàng đợi của channel, chưa có thì tạo; None nếu bus đã dừng. Chỉ gọi khi đang giữ lock."""
        if self._stopped:
            return None
        q = self._queues.get(channel)
        if q is None:
            q = queue.Queue()
            thread = threading.Thread(
                target=self._run,
                args=(q,),
                name=f"event-bus-{channel.name.lower()}",
                daemon=True,
            )
            self._queues[channel] = q
            self._threads[channel] = thread
            thread.start()
        return q

    def listen(self, channel: Channel, handler: Handler) -> None:
        """Đăng ký handler cho loại event ghi ở chú thích kiểu của nó, ví dụ `(event: LivesChanged)`.

        Handler chạy trên luồng của channel nên không được gọi pygame.
        Module nghe từ hai channel trở lên phải tự khoá dữ liệu dùng chung.
        """
        _check_channel(channel)
        event_type = _event_type(handler)
        with self._lock:
            self._open_channel(channel)
            handlers = self._handlers.setdefault((channel, event_type), [])
            # Đăng ký trùng chỉ tính một lần
            if handler not in handlers:
                handlers.append(handler)

    def send(self, channel: Channel, event: object) -> None:
        """Bỏ event vào hàng đợi của channel rồi trả về ngay, không chờ handler."""
        _check_channel(channel)
        if not dataclasses.is_dataclass(event) or isinstance(event, type):
            raise TypeError(f"send() needs an event object such as LivesChanged(lives=2, max_lives=3), got {event!r}")
        with self._lock:
            q = self._open_channel(channel)
            if q is None:
                return  # bus đã dừng: bỏ event
            # Chốt danh sách handler ngay lúc gửi: handler đăng ký sau không nhận event này
            handlers = tuple(self._handlers.get((channel, type(event)), ()))
        if not handlers:
            return  # không ai nghe: bỏ event
        try:
            q.put((handlers, event))
        except queue.ShutDown:
            return  # stop() vừa chen vào giữa: bỏ event

    def _run(self, q: queue.Queue) -> None:
        """Luồng của một channel: lấy event ra đúng thứ tự và gọi từng handler."""
        while True:
            try:
                handlers, event = q.get()
            except queue.ShutDown:
                return  # đã stop() và hàng đợi đã rỗng
            for handler in handlers:
                try:
                    handler(event)
                except BaseException as exc:
                    # Bắt lỗi để luồng không chết và các handler sau vẫn nhận event. Bắt cả SystemExit:
                    # sys.exit() trong handler không thoát được game mà chỉ làm chết luồng của channel
                    name = getattr(handler, "__qualname__", repr(handler))
                    frame = traceback.extract_tb(exc.__traceback__)[-1]
                    print(
                        f"Warning: event handler {name} failed on {type(event).__name__}: "
                        f"{type(exc).__name__}: {exc} ({os.path.basename(frame.filename)}:{frame.lineno})",
                        file=sys.stderr,
                    )

    def stop(self, timeout: float = STOP_TIMEOUT) -> None:
        """Đưa nốt các event đang chờ rồi dừng các luồng, chờ tổng cộng tối đa `timeout` giây. Chỉ `main.py` gọi."""
        with EventBus._instance_lock:
            # Dừng lại một bus cũ thì không được xoá bus mới đang là singleton
            if EventBus._instance is self:
                EventBus._instance = None
        with self._lock:
            self._stopped = True
            queues = list(self._queues.values())
            threads = list(self._threads.values())
        for q in queues:
            # Event đang chờ vẫn được đưa hết, event gửi sau đó bị bỏ
            q.shutdown()
        deadline = time.monotonic() + timeout
        for thread in threads:
            if thread is not threading.current_thread():
                thread.join(max(0.0, deadline - time.monotonic()))

    def __enter__(self) -> "EventBus":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.stop()
