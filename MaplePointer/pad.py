"""Independent Win32 receiver for T01-T03. No AI, VDD or MIDI device required."""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import secrets
import sys
import time

from engine import Pointer, Stopped
from win32 import U, G, H, W, L, I, P, R, api, check, choices, same, Windows

CLASS = "MaplePointer.Fader.1"
WIDTH, HEIGHT, LEFT, RIGHT, Y = 432, 280, 48, 384, 164
QUERY = 0x8000 + 37
TITLE = "MaplePointer   /   AI  ·  Win32  ·  "
PROC = c.WINFUNCTYPE(L, H, w.UINT, W, L)
K = c.WinDLL("kernel32", use_last_error=True)


class WndClass(c.Structure):
    _fields_ = [("style", w.UINT), ("proc", PROC), ("extra", I), ("extra2", I),
                ("inst", H), ("icon", H), ("cursor", H), ("bg", H),
                ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]


class Paint(c.Structure):
    _fields_ = [("dc", H), ("erase", I), ("rect", R), ("restore", I),
                ("update", I), ("reserved", c.c_byte * 32)]


api(K, "GetModuleHandleW", H, w.LPCWSTR)
api(U, "RegisterClassW", w.ATOM, c.POINTER(WndClass))
api(U, "CreateWindowExW", H, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
    I, I, I, I, H, H, H, H)
api(U, "DefWindowProcW", L, H, w.UINT, W, L)
api(U, "ShowWindow", I, H, I)
api(U, "UpdateWindow", I, H)
api(U, "BeginPaint", H, H, c.POINTER(Paint))
api(U, "EndPaint", I, H, c.POINTER(Paint))
api(U, "InvalidateRect", I, H, c.POINTER(R), I)
api(U, "DestroyWindow", I, H)
api(U, "PostQuitMessage", None, I)
api(U, "GetMessageW", I, c.POINTER(w.MSG), H, w.UINT, w.UINT)
api(U, "TranslateMessage", I, c.POINTER(w.MSG))
api(U, "DispatchMessageW", L, c.POINTER(w.MSG))
api(U, "FillRect", I, H, c.POINTER(R), H)
api(U, "AdjustWindowRectEx", I, c.POINTER(R), w.DWORD, I, w.DWORD)
api(U, "SetTimer", W, H, W, w.UINT, H)
api(U, "SendMessageTimeoutW", L, H, w.UINT, W, L, w.UINT, w.UINT, c.POINTER(W))
api(U, "LoadCursorW", H, H, H)
api(G, "CreateSolidBrush", H, w.DWORD)
api(G, "SetTextColor", w.DWORD, H, w.DWORD)
api(G, "SetBkMode", I, H, I)
api(G, "TextOutW", I, H, I, I, w.LPCWSTR, I)
api(G, "CreateFontW", H, I, I, I, I, I, *([w.DWORD] * 8), w.LPCWSTR)
api(K, "OpenProcess", H, w.DWORD, I, w.DWORD)
api(K, "WaitForSingleObject", w.DWORD, H, w.DWORD)
api(K, "CloseHandle", I, H)


def draw(dc, pos, down, count, moves):
    def col(rgb):
        return ((rgb & 255) << 16) | (rgb & 0xff00) | (rgb >> 16)

    def box(x, y, width, height, color):
        b = G.CreateSolidBrush(col(color))
        U.FillRect(dc, c.byref(R(x, y, x+width, y+height)), b)
        G.DeleteObject(b)

    def label(x, y, text, size, color):
        f = G.CreateFontW(-size, 0, 0, 0, 600, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
        old = G.SelectObject(dc, f)
        G.SetBkMode(dc, 1)
        G.SetTextColor(dc, col(color))
        G.TextOutW(dc, x, y, text, len(text))
        G.SelectObject(dc, old)
        G.DeleteObject(f)

    box(0, 0, WIDTH, HEIGHT, 0x132435)
    label(36, 28, "02    /    AI   •   WIN32", 16, 0x71DACC)
    label(38, 58, "%d %%" % round((pos-LEFT)*100/(RIGHT-LEFT)), 44, 0xFAFCFF)
    label(304, 78, "DRAG" if down else "IDLE", 17, 0x71DACC)
    box(LEFT, Y-3, RIGHT-LEFT, 6, 0x3B5367)
    box(LEFT, Y-3, pos-LEFT, 6, 0x71DACC)
    for x in range(LEFT, RIGHT+1, 28):
        box(x, Y+20, 1, 6, 0x7190AA)
    box(pos-8, Y-16, 16, 32, 0x71DACC)
    box(pos-1, Y-8, 2, 16, 0x132435)
    label(38, 224, "Releases   %d        Drag moves   %d" % (count, moves), 16, 0xBCD3E4)


def run_pad(parent):
    owner = check(K.OpenProcess(0x00100000, False, parent))  # SYNCHRONIZE only
    state = [LEFT, 0, 0, 0]  # position, held, complete presses, moves while held

    @PROC
    def proc(h, msg, wp, lp):
        if msg == QUERY:
            return state[wp] if wp < len(state) else 0
        if msg == 0xf:
            p = Paint()
            dc = U.BeginPaint(h, c.byref(p))
            try:
                draw(dc, *state)
            finally:
                U.EndPaint(h, c.byref(p))
            return 0
        if msg in (0x317, 0x318):  # WM_PRINT, WM_PRINTCLIENT
            draw(wp, *state)
            return 0
        if msg in (0x200, 0x201, 0x202):
            x, y = lp & 65535, (lp >> 16) & 65535
            if msg == 0x201 and LEFT-10 <= x <= RIGHT+10 and abs(y-Y) <= 20:
                state[1] = 1
            if state[1]:
                if msg == 0x200 and wp & 1:
                    state[3] += 1
                if msg == 0x202:
                    state[1] = 0
                    state[2] += 1
                state[0] = min(RIGHT, max(LEFT, x))
                U.InvalidateRect(h, None, False)
            return 0
        if msg == 0x113 and K.WaitForSingleObject(owner, 0) != 258:
            U.DestroyWindow(h)
            return 0
        if msg == 2:
            U.PostQuitMessage(0)
            return 0
        return U.DefWindowProcW(h, msg, wp, lp)

    instance = K.GetModuleHandleW(None)
    wc = WndClass(0, proc, 0, 0, instance, None, U.LoadCursorW(None, 32512),
                  None, None, CLASS)
    check(U.RegisterClassW(c.byref(wc)))
    style, ex = 0x00C80000, 0x08000080  # caption + system menu, no activate, tool window
    r = R(0, 0, WIDTH, HEIGHT)
    check(U.AdjustWindowRectEx(c.byref(r), style, False, ex))
    h = check(U.CreateWindowExW(ex, CLASS, TITLE + os.environ.get("MAPLE_PAD_ID", ""),
                                style, 32, 44, r.right-r.left, r.bottom-r.top,
                                None, None, instance, None))
    U.ShowWindow(h, 4)
    U.UpdateWindow(h)
    G.GdiFlush()
    U.SetTimer(h, 1, 1000, None)
    message = w.MSG()
    while U.GetMessageW(c.byref(message), None, 0, 0) > 0:
        U.TranslateMessage(c.byref(message))
        U.DispatchMessageW(c.byref(message))
    K.CloseHandle(owner)


def query(target, index):
    if not same(target) or target.kind != CLASS:
        raise Stopped("测试窗口已关闭")
    result = W()
    check(U.SendMessageTimeoutW(target.hwnd, QUERY, index, 0, 2, 700, c.byref(result)))
    return result.value


class Pad:
    def __init__(self):
        self.process = None
        self.target = None

    def open(self):
        if self.target and same(self.target) and self.process.poll() is None:
            return self.target
        self.close()
        cmd = [sys.executable]
        if not getattr(sys, "frozen", False):
            cmd.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"))
        cmd.extend(["--pad", str(os.getpid())])
        # A one-file bootloader can run Python under a different PID from Popen.
        # The worker belongs to this instance; share its runtime and use a per-launch
        # window identifier. Pin the actual receiver HWND/PID/TID after discovery.
        key = secrets.token_hex(6)
        env = dict(os.environ, MAPLE_PAD_ID=key)
        self.process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        creationflags=subprocess.CREATE_NO_WINDOW, env=env)
        for _ in range(200):
            for t in choices():
                if t.kind == CLASS and t.title == TITLE + key:
                    self.target = t
                    # Wait for the receiver to dispatch before requesting pixels.
                    query(t, 0)
                    return t
            if self.process.poll() is not None:
                break
            time.sleep(0.05)
        self.close()
        raise Stopped("无法创建独立测试窗口")

    def close(self):
        if self.process and self.process.poll() is None:
            if self.target and same(self.target):
                U.PostMessageW(self.target.hwnd, 0x10, 0, 0)
            try:
                self.process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                self.process.terminate()
        self.process = self.target = None


def sweep(pointer, duration=1300, snapshot=None):
    t = pointer.target
    initial_up, initial_move = query(t, 2), query(t, 3)
    start, end = (LEFT, RIGHT) if query(t, 0) < WIDTH // 2 else (RIGHT, LEFT)
    key, size, image = snapshot or pointer.capture()
    if size != (WIDTH, HEIGHT) or not image.startswith(b"\x89PNG"):
        raise Stopped("测试窗口截图或尺寸异常")
    pointer.act(key, "drag", start, Y, end, Y, duration)
    for _ in range(30):
        if query(t, 2) == initial_up + 1:
            break
        time.sleep(0.02)
    if (query(t, 0) != end or query(t, 1) or query(t, 2) != initial_up+1
            or query(t, 3) < initial_move+2):
        raise Stopped("接收端没有确认完整拖拽")
    return end


def self_test():
    pad = Pad()
    try:
        target = pad.open()

        class Lab(Windows):
            def foreground(self):
                # Only in the owned receiver test, for noninteractive CI desktops.
                return super().foreground() or -1

        io = Lab()
        fg = io.foreground()
        ptr = Pointer(io, target)
        key, _, _ = ptr.capture()
        ptr.act(key, "click", LEFT, Y)
        time.sleep(0.1)
        if query(target, 2) != 1:
            raise RuntimeError("click was not acknowledged")
        for _ in range(2):
            sweep(ptr, 260)
        if io.foreground() != fg or query(target, 2) != 3:
            raise RuntimeError("unexpected foreground or message count")
        print("PASS: cross-process capture, click, two verified drags and foreground check")
    finally:
        pad.close()
