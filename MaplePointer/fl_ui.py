"""Small FL Studio GUI actions. No device, MIDI connection or global keyboard events."""
import ctypes as c
import time

from engine import Stopped, Target
from win32 import U, H, I, L, ENUM, R, api, check, identity, title, relative, same, w

api(U, "EnumChildWindows", I, H, ENUM, L)
api(U, "GetAsyncKeyState", c.c_short, I)
dwm = c.WinDLL("dwmapi")
api(dwm, "DwmGetWindowAttribute", c.c_long, H, w.DWORD, c.c_void_p, w.DWORD)


def hidden_by_shell(t, popup=False):
    # A popup may inherit the cloak of its shell-hidden owner. Fail closed on error.
    flags = w.DWORD()
    return (dwm.DwmGetWindowAttribute(t.hwnd, 14, c.byref(flags), c.sizeof(flags)) == 0
            and bool(flags.value & (6 if popup else 2)))


def windows(t, parent=None):
    result = []

    @ENUM
    def add(h, _):
        if U.IsWindowVisible(h):
            pid, tid, kind = identity(h)
            if pid == t.pid and tid == t.tid:
                result.append(Target(h, pid, tid, kind, title(h), True))
        return 1

    if parent:
        U.EnumChildWindows(parent.hwnd, add, 0)
    else:
        check(U.EnumWindows(add, 0))
    return result


def send(dst, msg, wp, lp):
    if not same(dst):
        raise Stopped("FL 控件已改变")
    check(U.PostMessageW(dst.hwnd, msg, wp, lp))


def key(dst, vk, scan, char=None):
    lp = (scan << 16) | 1
    send(dst, 0x100, vk, lp)
    try:
        if char:
            send(dst, 0x102, ord(char), lp)
        time.sleep(.035)
    finally:
        if same(dst):
            send(dst, 0x101, vk, lp | 0xc0000000)


def unchanged(t, foreground, size, stopped, allow_modal=False):
    if stopped.is_set() or U.GetForegroundWindow() != foreground or not same(t):
        raise Stopped("已停止或前台窗口变化")
    if not U.IsWindowVisible(t.hwnd) or U.IsIconic(t.hwnd):
        raise Stopped("FL 已隐藏或最小化")
    if not allow_modal and not U.IsWindowEnabled(t.hwnd):
        raise Stopped("FL 正在等待对话框")
    r = R()
    check(U.GetClientRect(t.hwnd, c.byref(r)))
    if size != (r.right, r.bottom):
        raise Stopped("FL 窗口尺寸变化")
    if any(U.GetAsyncKeyState(v) & 0x8000 for v in (16, 17, 18, 91, 92)):
        raise Stopped("检测到修饰键，停止发送快捷键")


def toggle_view(t, n, guard):
    if n not in (5, 6, 7, 9):
        raise ValueError("不支持的 FL 视图")
    guard()
    key(t, 0x6f+n, 0x3a+n)
    time.sleep(.25)
    guard()


def panel(t, dst, expected):
    if dst.kind != "TVectorPanel" or dst.tid != t.tid:
        return False
    h = U.GetAncestor(dst.hwnd, 1)
    return bool(h and identity(h) == (t.pid, t.tid, expected))


def find_popup(t, previous, kind, guard, timeout=.65):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        guard()
        matches = [v for v in windows(t) if v.kind == kind and v.hwnd not in previous]
        if len(matches) == 1:
            return matches[0]
        if matches:
            break
        time.sleep(.012)
    raise Stopped("没有找到唯一的新 FL 窗口，操作已取消")


def enter_db(t, dst, xy, value, track, guard, allow_visible):
    if not panel(t, dst, 'TFXForm'):
        raise Stopped("请点击 FL 混音器的音量推子中心")
    if not allow_visible and not hidden_by_shell(t):
        raise Stopped("菜单可能在当前桌面显示。请将 FL 移到其他虚拟桌面，或在本地明确允许弹窗。")
    previous = {v.hwnd for v in windows(t)}
    menu = form = None
    try:
        guard()
        pt = relative(t.hwnd, dst.hwnd, xy)
        lp = ((pt.y & 65535) << 16) | (pt.x & 65535)
        send(dst, 0x200, 0, lp)
        time.sleep(.05)
        guard()
        send(dst, 0x204, 2, lp)
        try:
            time.sleep(.035)
        finally:
            send(dst, 0x205, 0, lp)
        menu = find_popup(t, previous, 'TQuickPopupMenuWindow', guard)
        time.sleep(.08)
        guard()
        if not allow_visible and not hidden_by_shell(menu, popup=True):
            raise Stopped("FL 菜单可能可见，停止本次操作")
        if not U.IsWindowVisible(menu.hwnd) or not U.IsWindowEnabled(menu.hwnd):
            raise Stopped("FL 菜单已变化")
        key(menu, ord("T"), 0x14, "t")
        form = find_popup(t, previous, 'TNameEditForm', guard)
        time.sleep(.08)
        guard()
        if not allow_visible and not hidden_by_shell(form, popup=True):
            raise Stopped("数值输入框可能可见，操作已中止")
        expected = "Value for " + track + " - Volume"
        if title(form.hwnd) != expected:
            raise Stopped("轨道名或控件与授权不符，请核对英文界面及轨道名称")
        edits = [v for v in windows(t, form) if v.kind == 'TQuickEdit']
        if len(edits) != 1:
            raise Stopped("找不到唯一的音量输入框")
        edit = edits[0]

        def verify():
            guard()
            if not allow_visible and not hidden_by_shell(form, popup=True):
                raise Stopped("音量输入框已显示，请检查 FL")
            if (not same(form) or not same(edit) or not U.IsWindowVisible(edit.hwnd)
                    or not U.IsWindowEnabled(edit.hwnd) or title(form.hwnd) != expected
                    or U.GetAncestor(edit.hwnd, 2) != form.hwnd):
                raise Stopped("数值输入框已变化")
        for char in value:
            verify()
            send(edit, 0x102, ord(char), 1)
            time.sleep(.025)
        time.sleep(.08)
        verify()
        key(edit, 13, 0x1c)
        time.sleep(.3)
        if U.IsWindowVisible(form.hwnd):
            raise Stopped("FL 未确认数值，请查看窗口")
    finally:
        for window in (form, menu):
            if window and same(window) and U.IsWindowVisible(window.hwnd) and U.IsWindowEnabled(window.hwnd):
                key(window, 27, 1)
                time.sleep(.04)
    time.sleep(.20)
