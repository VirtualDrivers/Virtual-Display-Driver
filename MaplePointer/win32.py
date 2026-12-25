"""Win32 window-only backend. Does not synthesize global input or capture a desktop."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import replace
import os
import struct
import time
import zlib
from engine import Target, Stopped

U = c.WinDLL('user32', use_last_error=True)
G = c.WinDLL('gdi32', use_last_error=True)
H, I, W, L = w.HWND, c.c_int, c.c_size_t, c.c_ssize_t
P, R = w.POINT, w.RECT


def api(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, list(args)
    return fn


def check(result):
    if not result:
        raise c.WinError(c.get_last_error())
    return result


for name in ("IsWindow", "IsWindowVisible", "IsWindowEnabled", "IsIconic"):
    api(U, name, I, H)
api(U, "GetWindowTextW", I, H, w.LPWSTR, I)
api(U, "GetClassNameW", I, H, w.LPWSTR, I)
api(U, "GetWindowThreadProcessId", w.DWORD, H, c.POINTER(w.DWORD))
api(U, "GetClientRect", I, H, c.POINTER(R))
api(U, "GetForegroundWindow", H)
api(U, "GetAncestor", H, H, w.UINT)
api(U, "GetLastActivePopup", H, H)
api(U, "GetShellWindow", H)
api(U, "ChildWindowFromPointEx", H, H, P, w.UINT)
api(U, "ClientToScreen", I, H, c.POINTER(P))
api(U, "ScreenToClient", I, H, c.POINTER(P))
api(U, "PostMessageW", I, H, w.UINT, W, L)
api(U, "PrintWindow", I, H, H, w.UINT)
api(U, "SetProcessDpiAwarenessContext", I, H)
api(U, "RegisterHotKey", I, H, I, w.UINT, w.UINT)
api(U, "UnregisterHotKey", I, H, I)
api(U, "PeekMessageW", I, c.POINTER(w.MSG), H, w.UINT, w.UINT, w.UINT)
api(G, "CreateCompatibleDC", H, H)
api(G, "DeleteDC", I, H)
api(G, "CreateDIBSection", H, H, c.c_void_p, w.UINT, c.POINTER(c.c_void_p), H, w.DWORD)
api(G, "DeleteObject", I, H)
api(G, "SelectObject", H, H, H)
api(G, "GdiFlush", I)
ENUM = c.WINFUNCTYPE(I, H, L)
api(U, "EnumWindows", I, ENUM, L)


def identity(hwnd):
    pid = w.DWORD()
    tid = U.GetWindowThreadProcessId(hwnd, c.byref(pid))
    buf = c.create_unicode_buffer(256)
    U.GetClassNameW(hwnd, buf, len(buf))
    return pid.value, tid, buf.value


def title(hwnd):
    buf = c.create_unicode_buffer(512)
    U.GetWindowTextW(hwnd, buf, len(buf))
    return buf.value


def choices():
    targets = []
    fl_pids = set()

    @ENUM
    def collect(hwnd, _):
        pid, tid, kind = identity(hwnd)
        if kind == "TFruityLoopsMainForm":
            fl_pids.add(pid)
        if U.IsWindowVisible(hwnd) and not U.IsIconic(hwnd) and hwnd != U.GetShellWindow():
            name = title(hwnd)
            if (pid and pid != os.getpid() and name and kind not in
                    ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "#32768")):
                targets.append(Target(hwnd, pid, tid, kind, name))
        return 1

    check(U.EnumWindows(collect, 0))
    return [replace(t, fl_host=True) if t.pid in fl_pids else t for t in targets]


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(size, rgb):
    width, height = size
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    stride = width * 3
    raw = b"".join(b"\0" + rgb[i:i+stride] for i in range(0, len(rgb), stride))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 2)) + chunk(b"IEND", b""))


def same(t):
    return U.IsWindow(t.hwnd) and identity(t.hwnd) == (t.pid, t.tid, t.kind)


def relative(root, child, xy):
    p = P(*xy)
    if root != child:
        check(U.ClientToScreen(root, c.byref(p)))
        check(U.ScreenToClient(child, c.byref(p)))
    return p


class Windows:
    def foreground(self):
        return U.GetForegroundWindow() or 0

    def check(self, t):
        h = t.hwnd
        if not same(t):
            raise Stopped("目标窗口已关闭或被替换")
        if not U.IsWindowVisible(h) or U.IsIconic(h) or not U.IsWindowEnabled(h):
            raise Stopped("目标不可见、已最小化或正在等待对话框")
        popup = U.GetLastActivePopup(h)
        if popup and popup != h and U.IsWindowVisible(popup):
            raise Stopped("目标弹出新窗口，请重新选择")
        fg = self.foreground()
        if not fg or identity(fg)[0] == t.pid:
            raise Stopped("请把目标留在后台；主窗口或同进程窗口正在前台")
        rect = R()
        check(U.GetClientRect(h, c.byref(rect)))
        if not (0 < rect.right < 32768 and 0 < rect.bottom < 32768 and rect.right * rect.bottom <= 12000000):
            raise Stopped("窗口尺寸不支持")
        return rect.right, rect.bottom

    def hit(self, t, xy):
        h = t.hwnd
        for _ in range(24):
            # Skip invisible, disabled and transparent children.
            child = U.ChildWindowFromPointEx(h, relative(t.hwnd, h, xy), 1 | 2 | 4)
            if not child or child == h:
                break
            h = child
        pid, tid, kind = identity(h)
        if pid != t.pid or not tid:
            raise Stopped("控件属于其他进程，已拒绝")
        return Target(h, pid, tid, kind, "")

    def post(self, t, dest, action, xy, down):
        if not same(t) or not same(dest) or U.GetAncestor(dest.hwnd, 2) != t.hwnd:
            raise Stopped("目标控件已失效")
        p = relative(t.hwnd, dest.hwnd, xy)
        if not (-32768 <= p.x <= 32767 and -32768 <= p.y <= 32767):
            raise Stopped("目标坐标超出 Win32 消息范围")
        flags = int(action == "down" or (down and action == "move"))
        msg = {"move": 0x200, "down": 0x201, "up": 0x202}[action]
        check(U.PostMessageW(dest.hwnd, msg, flags, ((p.y & 65535) << 16) | (p.x & 65535)))

    def capture(self, t, size):
        # DWM can return success and a blank first frame for a newly mapped
        # window. Retry the same client area with the ordinary GDI paint path.
        # Never substitute a crop of the user's visible desktop.
        for delay, flags in ((0, 3), (0.08, 1), (0.12, 3)):
            if delay:
                time.sleep(delay)
            if self.check(t) != size:
                raise Stopped("截图时目标窗口尺寸改变")
            frame = self._capture_once(t, size, flags)
            if frame is not None:
                return frame
        raise Stopped("无法取得有效画面，已停止")

    def _capture_once(self, t, size, flags):
        width, height = size
        dc = check(G.CreateCompatibleDC(None))
        bitmap = old = None
        try:
            info = struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
            bits = c.c_void_p()
            bitmap = check(G.CreateDIBSection(dc, info, 0, c.byref(bits), None, 0))
            old = check(G.SelectObject(dc, bitmap))
            if not same(t) or not U.PrintWindow(t.hwnd, dc, flags):
                return None
            G.GdiFlush()
            data = c.string_at(bits, width * height * 4)
        finally:
            if old:
                G.SelectObject(dc, old)
            if bitmap:
                G.DeleteObject(bitmap)
            G.DeleteDC(dc)
        rgb = bytearray(width * height * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = data[2::4], data[1::4], data[0::4]
        if rgb.count(rgb[0]) == len(rgb):
            return None
        return png(size, rgb)

    def fl_action(self, pointer, size, before, action, xy=None, track=None, number=None):
        import fl_ui
        from fl_controls import locate
        t = pointer.target

        def guard():
            fl_ui.unchanged(t, before, size, pointer.stopped, allow_modal=(action == 'volume'))
            if action == 'volume' and not pointer.visible_menu and not fl_ui.hidden_by_shell(t):
                raise Stopped("FL 未被系统隐藏，已阻止音量菜单。可在其他桌面尝试或在本地允许弹窗。")

        guard()
        if action == 'view':
            fl_ui.toggle_view(t, number, guard)
            return
        fader = action == 'volume'
        dest = self.hit(t, xy)
        panel = 'TFXForm' if fader else 'TStepSeqForm'
        if not fl_ui.panel(t, dest, panel):
            raise Stopped("仅支持混音器音量推子和通道机架步进按钮")
        start = locate(pointer.fl_frame, size, xy, fader)
        fresh = self.capture(t, size)
        if locate(fresh, size, xy, fader) != start or self.hit(t, start) != dest:
            raise Stopped("控件已移动，请重新截图")
        guard()
        if fader:
            fl_ui.enter_db(t, dest, start, number, track, guard, pointer.visible_menu)
        else:
            self.post(t, dest, 'move', start, False)
            guard()
            self.post(t, dest, 'down', start, False)
            try:
                time.sleep(.035)
            finally:
                self.post(t, dest, 'up', start, True)
            time.sleep(.15)
        guard()
