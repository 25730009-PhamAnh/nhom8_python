"""Unit test cho module event (`game/events/`).

Chạy ở thư mục gốc của repo: `python -m unittest -v`.
Chỉ module event có unit test (Anh quyết định); Game Core kiểm tra bằng cách chạy game.
"""

import contextlib
import io
import subprocess
import sys
import threading
import time
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

from game.events import Channel, EventBus

ROOT = Path(__file__).resolve().parent.parent

# Chờ tối đa chừng này giây cho việc chạy trên luồng khác, để test không bị treo mãi
WAIT = 2.0


@dataclass(frozen=True)
class Ping:
    n: int


@dataclass(frozen=True)
class Pong:
    n: int


class SubPing(Ping):
    """Class con của Ping: bus so đúng loại nên không coi là Ping."""


def bus_threads() -> set[threading.Thread]:
    """Các luồng của bus đang chạy (mọi bus)."""
    return {t for t in threading.enumerate() if t.name.startswith("event-bus-")}


class EventBusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = EventBus()
        self.addCleanup(self.bus.stop)
        self.got: list[tuple[str, int]] = []
        self.threads_before = bus_threads()

    def new_threads(self) -> set[str]:
        """Tên các luồng của bus mới xuất hiện từ đầu test."""
        return {t.name for t in bus_threads() - self.threads_before}

    def ping_handler(self, tag: str):
        """Handler nhận Ping, ghi lại (tag, n)."""

        def handler(event: Ping) -> None:
            self.got.append((tag, event.n))

        return handler

    def pong_handler(self, tag: str):
        """Handler nhận Pong, ghi lại (tag, n)."""

        def handler(event: Pong) -> None:
            self.got.append((tag, event.n))

        return handler

    # --- Module độc lập ---

    def test_module_is_pure_python(self) -> None:
        code = (
            "import sys, game.events; "
            "print(sorted(m for m in sys.modules "
            "if m.startswith(('pygame', 'game.core', 'game.manager', 'game.quiz'))))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "[]")

    # --- Singleton: cả chương trình chỉ có một bus ---

    def test_every_call_returns_the_same_bus(self) -> None:
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        # Lỡ module nào tự gọi EventBus() sau đó thì vẫn là bus chung, handler cũ còn nguyên
        other = EventBus()
        self.assertIs(other, self.bus)
        other.send(Channel.CORE, Ping(1))
        self.bus.stop()
        self.assertEqual(self.got, [("a", 1)])

    def test_threads_creating_the_bus_at_once_get_one_bus(self) -> None:
        self.bus.stop()  # chưa có bus nào: các luồng dưới đây cùng tranh nhau tạo
        # Cho việc tạo bus chậm lại, để các luồng chắc chắn chen nhau lúc bus đang được tạo
        real_setup = EventBus._setup

        def slow_setup(bus: EventBus) -> None:
            time.sleep(0.05)
            real_setup(bus)

        patcher = mock.patch.object(EventBus, "_setup", slow_setup)
        patcher.start()
        self.addCleanup(patcher.stop)
        barrier = threading.Barrier(20)
        buses: list[EventBus] = []

        def create() -> None:
            barrier.wait()
            buses.append(EventBus())

        threads = [threading.Thread(target=create) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(WAIT)
        self.addCleanup(buses[0].stop)
        self.assertEqual(len(buses), 20)
        self.assertEqual(len({id(b) for b in buses}), 1)

    def test_new_bus_after_stop(self) -> None:
        old = self.bus
        old.stop()
        new = EventBus()
        self.addCleanup(new.stop)
        self.assertIsNot(new, old)
        self.assertIs(EventBus(), new)
        old.stop()  # dừng lại bus cũ không đụng tới bus mới
        self.assertIs(EventBus(), new)
        new.listen(Channel.CORE, self.ping_handler("a"))
        new.send(Channel.CORE, Ping(1))
        new.stop()
        self.assertEqual(self.got, [("a", 1)])

    # --- Channel tạo khi cần ---

    def test_channel_is_created_on_first_listen_or_send(self) -> None:
        self.assertEqual(self.new_threads(), set())
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        self.assertEqual(self.new_threads(), {"event-bus-core"})
        # Chưa ai nghe MANAGER: channel vẫn được tạo, còn event bị bỏ
        self.bus.send(Channel.MANAGER, Ping(1))
        self.assertEqual(self.new_threads(), {"event-bus-core", "event-bus-manager"})

    # --- Thứ tự và lọc theo loại ---

    def test_order_per_channel_and_every_handler_in_registration_order(self) -> None:
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        self.bus.listen(Channel.CORE, self.ping_handler("b"))
        self.bus.listen(Channel.MANAGER, self.ping_handler("m"))
        for i in range(300):
            self.bus.send(Channel.CORE, Ping(i))
            self.bus.send(Channel.MANAGER, Ping(i))
        self.bus.stop()
        core = [x for x in self.got if x[0] != "m"]
        manager = [x for x in self.got if x[0] == "m"]
        self.assertEqual(core, [x for i in range(300) for x in (("a", i), ("b", i))])
        self.assertEqual(manager, [("m", i) for i in range(300)])

    def test_handler_gets_only_its_event_type_on_its_channel(self) -> None:
        self.bus.listen(Channel.CORE, self.ping_handler("ping"))
        self.bus.listen(Channel.CORE, self.pong_handler("pong"))
        self.bus.send(Channel.CORE, Pong(1))
        self.bus.send(Channel.CORE, Ping(2))
        self.bus.send(Channel.MANAGER, Ping(3))  # không ai nghe Ping trên MANAGER
        self.bus.send(Channel.CORE, SubPing(4))  # class con không phải Ping
        self.bus.stop()
        self.assertEqual(self.got, [("pong", 1), ("ping", 2)])

    def test_same_handler_registered_twice_counts_once(self) -> None:
        got = self.got

        class Hud:
            # Chú thích kiểu dạng chuỗi cũng đọc được
            def on_ping(self, event: "Ping") -> None:
                got.append(("hud", event.n))

        handler = self.ping_handler("f")
        hud = Hud()
        for h in (handler, handler, hud.on_ping, hud.on_ping):
            self.bus.listen(Channel.CORE, h)
        self.bus.send(Channel.CORE, Ping(1))
        self.bus.stop()
        self.assertEqual(self.got, [("f", 1), ("hud", 1)])

    # --- Bất đồng bộ ---

    def test_send_returns_at_once_and_handler_runs_on_channel_thread(self) -> None:
        release = threading.Event()
        names: list[str] = []

        def slow(event: Ping) -> None:
            release.wait(WAIT)
            names.append(threading.current_thread().name)

        self.bus.listen(Channel.CORE, slow)
        start = time.perf_counter()
        self.bus.send(Channel.CORE, Ping(1))
        elapsed = time.perf_counter() - start
        release.set()
        self.bus.stop()
        self.assertLess(elapsed, 0.05)
        self.assertEqual(names, ["event-bus-core"])

    def test_event_without_listener_is_dropped(self) -> None:
        self.bus.send(Channel.CORE, Ping(0))
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        self.bus.send(Channel.CORE, Ping(1))
        self.bus.stop()
        self.assertEqual(self.got, [("a", 1)])

    def test_handlers_are_fixed_when_the_event_is_sent(self) -> None:
        gate = threading.Event()

        def blocker(event: Pong) -> None:
            gate.wait(WAIT)

        self.bus.listen(Channel.CORE, blocker)
        self.bus.send(Channel.CORE, Pong(0))  # giữ luồng CORE bận
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        self.bus.send(Channel.CORE, Ping(1))
        self.bus.listen(Channel.CORE, self.ping_handler("b"))  # đăng ký sau Ping(1)
        self.bus.send(Channel.CORE, Ping(2))
        gate.set()
        self.bus.stop()
        self.assertEqual(self.got, [("a", 1), ("a", 2), ("b", 2)])

    def test_event_sent_from_a_handler_goes_to_the_end_of_the_queue(self) -> None:
        done = threading.Event()

        def relay(event: Ping) -> None:
            self.got.append(("ping", event.n))
            self.bus.send(Channel.CORE, Pong(event.n))

        def on_pong(event: Pong) -> None:
            self.got.append(("pong", event.n))
            if event.n == 2:
                done.set()

        self.bus.listen(Channel.CORE, relay)
        self.bus.listen(Channel.CORE, on_pong)
        self.bus.send(Channel.CORE, Ping(1))
        self.bus.send(Channel.CORE, Ping(2))
        self.assertTrue(done.wait(WAIT))
        self.assertEqual(self.got, [("ping", 1), ("ping", 2), ("pong", 1), ("pong", 2)])

    def test_stuck_channel_does_not_block_the_other_channel(self) -> None:
        gate = threading.Event()
        manager_got = threading.Event()

        def stuck(event: Ping) -> None:
            gate.wait(WAIT)

        def on_manager(event: Ping) -> None:
            manager_got.set()

        self.bus.listen(Channel.CORE, stuck)
        self.bus.listen(Channel.MANAGER, on_manager)
        self.bus.send(Channel.CORE, Ping(0))
        self.bus.send(Channel.MANAGER, Ping(1))
        try:
            self.assertTrue(manager_got.wait(WAIT))
        finally:
            gate.set()

    # --- Gửi qua gửi lại mãi không làm treo ---

    def assert_stop_is_quick_while(self, count: list[int]) -> None:
        deadline = time.monotonic() + WAIT
        while count[0] < 100 and time.monotonic() < deadline:
            time.sleep(0.01)
        start = time.perf_counter()
        self.bus.stop()
        elapsed = time.perf_counter() - start
        self.assertGreaterEqual(count[0], 100)
        self.assertLess(elapsed, 1.5)
        self.assertEqual(self.new_threads(), set())

    def test_ping_pong_on_one_channel_does_not_block_stop(self) -> None:
        count = [0]

        def ping(event: Ping) -> None:
            count[0] += 1
            self.bus.send(Channel.CORE, Ping(event.n + 1))

        self.bus.listen(Channel.CORE, ping)
        self.bus.send(Channel.CORE, Ping(0))
        self.assert_stop_is_quick_while(count)

    def test_ping_pong_between_channels_does_not_block_stop(self) -> None:
        count = [0]

        def manager_side(event: Ping) -> None:  # nghe CORE, trả lời lên MANAGER
            count[0] += 1
            self.bus.send(Channel.MANAGER, Pong(event.n + 1))

        def core_side(event: Pong) -> None:  # nghe MANAGER, gửi lại lên CORE
            self.bus.send(Channel.CORE, Ping(event.n + 1))

        self.bus.listen(Channel.CORE, manager_side)
        self.bus.listen(Channel.MANAGER, core_side)
        self.bus.send(Channel.CORE, Ping(0))
        self.assert_stop_is_quick_while(count)

    # --- Handler lỗi: fire and forget, bus báo một dòng ---

    def run_with_failing_handler(self, fail) -> list[str]:
        """Handler đầu lỗi ở Ping(1); trả về các dòng bus in ra stderr."""

        def failing(event: Ping) -> None:
            if event.n == 1:
                fail()

        self.bus.listen(Channel.CORE, failing)
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            for i in range(3):
                self.bus.send(Channel.CORE, Ping(i))
            self.bus.stop()
        self.assertEqual(self.got, [("a", 0), ("a", 1), ("a", 2)])
        return err.getvalue().splitlines()

    def test_handler_error_prints_one_warning_and_others_still_receive(self) -> None:
        def fail() -> None:
            raise ValueError("boom")

        lines = self.run_with_failing_handler(fail)
        self.assertEqual(len(lines), 1)
        self.assertRegex(
            lines[0],
            r"^Warning: event handler \S+failing failed on Ping: ValueError: boom \(test_events\.py:\d+\)$",
        )

    def test_handler_sys_exit_does_not_kill_the_channel(self) -> None:
        lines = self.run_with_failing_handler(lambda: sys.exit(0))
        self.assertEqual(len(lines), 1)
        self.assertIn("failed on Ping: SystemExit: 0", lines[0])

    # --- Gửi và đăng ký sai thì báo lỗi ngay ---

    def test_listen_rejects_bad_handlers(self) -> None:
        def no_hint(event): ...
        def two(event: Ping, extra: int) -> None: ...
        def kw_only(*, event: Ping) -> None: ...
        def union(event: Ping | Pong) -> None: ...
        def not_event(event: int) -> None: ...
        def missing(event: "Nope") -> None: ...  # noqa: F821

        bad = {
            "lambda": lambda e: None,
            "no annotation": no_hint,
            "two parameters": two,
            "keyword-only": kw_only,
            "union": union,
            "not an event": not_event,
            "missing name": missing,
        }
        for name, handler in bad.items():
            with self.subTest(name), self.assertRaises(TypeError):
                self.bus.listen(Channel.CORE, handler)
        with self.assertRaises(TypeError):
            self.bus.listen("core", self.ping_handler("a"))
        self.assertEqual(self.new_threads(), set())

    def test_send_rejects_bad_input(self) -> None:
        bad = {
            "string channel": ("core", Ping(1)),
            "event class": (Channel.CORE, Ping),
            "dict": (Channel.CORE, {"n": 1}),
            "number": (Channel.CORE, 5),
        }
        for name, (channel, event) in bad.items():
            with self.subTest(name), self.assertRaises(TypeError):
                self.bus.send(channel, event)
        self.assertEqual(self.new_threads(), set())

    # --- Dừng bus ---

    def test_send_after_stop_is_dropped_and_opens_no_channel(self) -> None:
        self.bus.listen(Channel.CORE, self.ping_handler("a"))
        self.bus.stop()
        self.bus.stop()  # gọi hai lần không lỗi
        self.bus.send(Channel.CORE, Ping(1))
        self.bus.send(Channel.MANAGER, Ping(2))
        self.bus.listen(Channel.MANAGER, self.ping_handler("m"))
        self.assertEqual(self.got, [])
        self.assertEqual(self.new_threads(), set())

    def test_stop_waits_at_most_the_timeout_for_a_hung_handler(self) -> None:
        started = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)  # chạy trước bus.stop của setUp

        def hung(event: Ping) -> None:
            started.set()
            release.wait(5)

        self.bus.listen(Channel.CORE, hung)
        self.bus.send(Channel.CORE, Ping(0))
        self.assertTrue(started.wait(WAIT))
        start = time.perf_counter()
        self.bus.stop(timeout=0.2)
        self.assertLess(time.perf_counter() - start, 0.5)
        # Luồng nền (daemon) không giữ chương trình lại khi thoát game
        self.assertTrue(all(t.daemon for t in bus_threads() - self.threads_before))

    def test_with_block_delivers_waiting_events_then_stops(self) -> None:
        with EventBus() as bus:
            self.assertIs(bus, self.bus)
            bus.listen(Channel.CORE, self.ping_handler("a"))
            for i in range(50):
                bus.send(Channel.CORE, Ping(i))
        self.assertEqual(self.got, [("a", i) for i in range(50)])
        self.assertEqual(self.new_threads(), set())


if __name__ == "__main__":
    unittest.main()
