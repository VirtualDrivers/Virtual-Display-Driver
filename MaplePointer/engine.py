"""A virtual pointer has no OS cursor. Its coordinates belong to one client area."""
import secrets
import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    hwnd: int
    pid: int
    tid: int
    kind: str
    title: str


class Stopped(RuntimeError):
    pass


def point(x, y, size):
    if not all(type(n) is int for n in (x, y)) or not (0 <= x < size[0] and 0 <= y < size[1]):
        raise ValueError("坐标超出目标窗口客户区")
    return x, y


def path(start, end, steps):
    for n in range(1, steps + 1):
        yield tuple(round(a + (b - a) * n / steps) for a, b in zip(start, end))


class Pointer:
    """One local grant per target. Stop is irreversible; a new grant needs the user."""
    def __init__(self, native, target, clock=time.monotonic, wait=time.sleep):
        self.io, self.target = native, target
        self.clock, self.wait = clock, wait
        self.stopped = threading.Event()
        self.lock = threading.Lock()
        self.pos = None
        self.down = False
        self.message = "就绪"
        self.frame = None

    def stop(self, reason="已暂停"):
        self.message = reason
        self.stopped.set()

    def _check(self, size=None, before=None):
        if self.stopped.is_set():
            raise Stopped(self.message)
        current = self.io.check(self.target)
        if size is not None and current != size:
            raise Stopped("窗口尺寸变化，请重新选择")
        if before is not None and self.io.foreground() != before:
            raise Stopped("前台窗口变化，已中止")
        return current

    def capture(self):
        with self.lock:
            try:
                self.frame = None
                size = self._check()
                image = self.io.capture(self.target, size)
                self._check(size)
                key = secrets.token_hex(8)
                self.frame = (key, size, self.clock() + 30)
                return key, size, image
            except Exception as exc:
                self.stop(str(exc))
                raise

    def act(self, frame, kind, x, y, end_x=None, end_y=None, duration_ms=450):
        with self.lock:
            if not self.frame or self.frame[0] != frame or self.clock() >= self.frame[2]:
                raise Stopped("截图已失效，请重新截图")
            size = self.frame[1]
            start = point(x, y, size)
            if kind not in ("move", "click", "drag"):
                raise ValueError("只支持移动、单击、拖动")
            if kind == "drag":
                if type(duration_ms) is not int or not 80 <= duration_ms <= 4000:
                    raise ValueError("拖动时长需在 80 至 4000 毫秒之间")
                end = point(end_x, end_y, size)
            self.frame = None  # one action per screenshot, including failed attempts
            try:
                self._check(size)
                before = self.io.foreground()
                dest = self.io.hit(self.target, start)

                def emit(action, xy):
                    self._check(size, before)
                    self.io.post(self.target, dest, action, xy, self.down)
                    self.pos = xy

                emit("move", start)
                if kind != "move":
                    emit("down", start)
                    self.down = True
                    try:
                        if kind == "drag":
                            steps = max(2, round(duration_ms / 20))
                            for xy in path(start, end, steps):
                                self.wait(duration_ms / (1000 * steps))
                                emit("move", xy)
                        else:
                            self.wait(0.035)
                    finally:
                        # Even cancellation or a focus change needs a matching release.
                        # The native layer rejects a replaced/destroyed handle.
                        try:
                            self.io.post(self.target, dest, "up", self.pos, True)
                        finally:
                            self.down = False
                self.wait(0.05)
                self._check(size, before)
                self.message = "消息已发送，请检查目标是否响应"
                return self.pos
            except Exception as exc:
                self.stop(str(exc))
                raise
