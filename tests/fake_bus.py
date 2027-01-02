"""Bus giả cho test: chạy ngay trên luồng đang gọi, nên test không phải chờ."""

import typing
from collections.abc import Callable

from game.events import Channel


class FakeBus:
    """`send` chỉ ghi lại event vào `sent`; muốn handler nhận event thì gọi `deliver`."""

    def __init__(self) -> None:
        self.sent: list[object] = []
        self._handlers: list[tuple[type, Callable]] = []

    def listen(self, channel: Channel, handler: Callable) -> None:
        """Nhớ handler theo loại event ghi ở chú thích kiểu của tham số, như EventBus thật."""
        hints = typing.get_type_hints(handler)
        hints.pop("return", None)
        (event_type,) = hints.values()
        self._handlers.append((event_type, handler))

    def send(self, channel: Channel, event: object) -> None:
        self.sent.append(event)

    def deliver(self, event: object) -> None:
        """Gọi mọi handler nghe loại event này."""
        for event_type, handler in self._handlers:
            if type(event) is event_type:
                handler(event)
