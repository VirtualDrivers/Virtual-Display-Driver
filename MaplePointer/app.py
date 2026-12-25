"""MaplePointer for Windows. A human selects the target locally on every launch."""
import ctypes as c
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import bridge
from engine import Pointer, Stopped

if sys.platform == "win32":
    import win32 as native
    import pad

INK, MUTED, BLUE, MINT, BG = "#152b40", "#50677e", "#265cc5", "#087569", "#f0f4f8"
FONT = "Microsoft YaHei UI"


def hotkey(stop, closed, events):
    # A separate thread owns the hotkey, even if a target stalls in PrintWindow.
    user = native.U
    if not user.RegisterHotKey(None, 733, 0x4003, 0x77):  # Ctrl+Alt+F8
        events.put(("hotkey", False))
        return
    events.put(("hotkey", True))
    try:
        msg = native.w.MSG()
        while not closed.wait(.025):
            if user.PeekMessageW(c.byref(msg), None, 0x312, 0x312, 1):
                stop()
    finally:
        user.UnregisterHotKey(None, 733)


class Panel:
    def __init__(self, root, mcp):
        self.root, self.mcp = root, mcp
        self.events = queue.Queue()
        self.closed = threading.Event()
        self.lock = threading.Lock()
        self.pointer = None
        self.lab = pad.Pad()
        self.busy, self.hot, self.holding = False, False, False
        self.generation = 0
        self.value, self.overlap, self.verified = 45, 0, 0
        self.photo = self.raw = self.frame = None
        self.points = []
        self.dim = self.origin = (0, 0)
        self.factor = 1
        self.mode = ""
        root.title("枫窗  /  MaplePointer    0.2")
        root.configure(bg=BG)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", lambda _: self.stop())
        root.option_add("*Font", (FONT, 10))
        root.option_add("*TCombobox*Listbox.font", (FONT, 10))
        self.line = tk.StringVar(value="点击「双鼠标测试」，随后按住并左右拖动左侧滑块。")
        self.keys = tk.StringVar(value="正在检查急停键")
        self.counter = tk.StringVar()
        self.label = tk.StringVar(value="02    AI 指针   /   等待选择")
        header = tk.Frame(root, bg=INK, padx=22, pady=14)
        header.pack(fill="x")
        self.txt(header, "枫窗   /   MaplePointer", "white", 16, True).pack(side="left")
        self.txt(header, "MCP  ·  本地授权" if mcp else "双指针实验室    /    01", "#94e7db", 10).pack(side="right")
        body = tk.Frame(root, bg=BG, padx=20, pady=16)
        body.pack()
        row = tk.Frame(body, bg=BG)
        row.pack(fill="x")
        self.btn(row, "双鼠标测试", self.demo, BLUE).pack(side="left")
        self.btn(row, "停止并撤销", self.stop, "#b63843").pack(side="left", padx=9)
        self.txt(row, self.keys, MUTED).pack(side="right")

        cards = tk.Frame(body, bg=BG)
        cards.pack(pady=14)
        for i, (name, width) in enumerate([("01    你的鼠标", 298), (self.label, 432)]):
            card = tk.Frame(cards, bg="white", padx=12, pady=12)
            card.grid(column=i, row=0, padx=(0 if not i else 12, 0))
            self.txt(card, name, INK, 11, True).pack(anchor="w", pady=(0, 10))
            canvas = tk.Canvas(card, width=width, height=280, bg="#e9f1fa", highlightthickness=0)
            canvas.pack()
            if i:
                self.preview = canvas
                canvas.bind("<Button-1>", self.mark)
            else:
                self.left = canvas
                canvas.bind("<Button-1>", self.slide)
                canvas.bind("<B1-Motion>", self.slide)
                canvas.bind("<ButtonRelease-1>", self.release)
        self.paint_left()
        self.blank()
        self.txt(body, self.counter, MINT, 10, True).pack(anchor="w")
        box = tk.Frame(body, bg="white", padx=12, pady=11)
        box.pack(fill="x", pady=(12, 8))
        r = tk.Frame(box, bg="white")
        r.pack(fill="x")
        self.combo = ttk.Combobox(r, width=38, state="readonly", font=(FONT, 10))
        self.combo.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=4)
        self.combo.bind("<<ComboboxSelected>>", lambda _: self.stop())
        self.btn(r, "刷新列表", self.refresh).pack(side="left", padx=(0, 8))
        self.btn(r, "授权选中窗口", self.authorize, MINT).pack(side="left")
        desc = ("授权后，MCP 客户端可以截图、移动、点击、拖拽。截图会传给客户端。"
                if mcp else "授权只供本地测试。请先在空白工程测试，目标程序仍有可能主动抢焦点。")
        self.txt(box, desc, MUTED, 9).pack(anchor="w", pady=(8, 0))
        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x", pady=(2, 7))
        for name, fn in [("重新截图", self.capture), ("执行选点", self.execute)]:
            self.btn(controls, name, fn).pack(side="left", padx=(0, 8))
        self.point_note = tk.StringVar(value="预览中选 1 点为单击，选 2 点为拖拽。第 3 次重新选点。")
        self.txt(controls, self.point_note, MUTED, 9).pack(side="left")
        self.flbar = tk.Frame(body, bg=BG)
        for key, label in (("playlist","编排"), ("rack","机架"), ("piano_roll","钢琴卷帘"), ("mixer","混音器")):
            self.btn(self.flbar, label, lambda view=key: self.fl_command(view)).pack(side="left", padx=(0, 4))
        self.txt(self.flbar, "轨道", MUTED, 9).pack(side="left", padx=4)
        self.track = ttk.Entry(self.flbar, width=12)
        self.track.insert(0, "Insert 1")
        self.track.pack(side="left", ipady=3)
        self.level = ttk.Entry(self.flbar, width=5)
        self.level.insert(0, "-6")
        self.level.pack(side="left", padx=(8,3), ipady=3)
        self.btn(self.flbar, "设置 dB", lambda: self.fl_command(None), MINT).pack(side="left")
        self.hint = tk.Label(body, textvariable=self.line, font=(FONT, 10), bg=BG, fg=INK, anchor="w",
                 justify="left", width=1, wraplength=750)
        self.hint.pack(fill="x", ipady=5)
        self.refresh(initial=True)
        self.line.set("先点「双鼠标测试」，再按住左侧滑块来回拖动。测试窗口可被遮挡，请勿最小化。")
        self.thread(hotkey, self.stop, self.closed, self.events)
        if mcp:
            self.thread(bridge.serve, self.current, self.closed.set)
        root.after(50, self.tick)

    @staticmethod
    def thread(fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def txt(self, parent, val, fg, size=10, bold=False):
        kw = {"textvariable": val} if isinstance(val, tk.Variable) else {"text": val}
        return tk.Label(parent, **kw, bg=parent["bg"], fg=fg, padx=0, pady=0,
                        font=(FONT, size, "bold" if bold else "normal"))

    def btn(self, parent, title, fn, color=INK):
        return tk.Button(parent, text=title, command=fn, relief="flat", cursor="hand2", bg=color,
                         fg="white", activebackground=BLUE, activeforeground="white",
                         font=(FONT, 10), padx=11, pady=5, bd=0)

    def paint_left(self):
        a = self.left
        a.delete("all")
        a.create_text(22, 38, text="HUMAN   /   01", anchor="w", fill=BLUE, font=("Segoe UI", 11, "bold"))
        a.create_text(22, 92, text="%d %%" % self.value, anchor="w", fill=INK, font=("Segoe UI", 29, "bold"))
        a.create_line(28, 164, 270, 164, fill="#c4d4e7", width=6)
        x = 28 + self.value * 2.42
        a.create_line(28, 164, x, 164, fill=BLUE, width=6)
        for n in range(11):
            k = 28 + n * 24.2
            a.create_line(k, 184, k, 190, fill="#8098ae")
        a.create_oval(x-11, 153, x+11, 175, fill=BLUE, outline="white", width=2)
        a.create_text(22, 234, anchor="w", text="正在拖动" if self.holding else "按住左键来回拖动",
                      fill=MUTED, font=(FONT, 11))

    def slide(self, event):
        self.holding = True
        self.value = max(0, min(100, round((event.x-28)/2.42)))
        with self.lock:
            p = self.pointer
        if p and self.mode == "demo" and p.down and event.type == tk.EventType.Motion:
            self.overlap += 1
        self.paint_left()

    def release(self, event):
        self.holding = False
        self.paint_left()

    def blank(self):
        if hasattr(self, "flbar"):
            self.flbar.pack_forget()
            self.point_note.set("预览中选 1 点为单击，选 2 点为拖拽。第 3 次重新选点。")
        self.preview.delete("all")
        self.preview.create_text(216, 140, text="尚未授权任何窗口", fill=MUTED, font=(FONT, 12))
        self.raw = self.photo = self.frame = None
        self.points = []

    def current(self):
        with self.lock:
            return self.pointer if self.mode == "target" else None

    def stop(self, clear=True):
        with self.lock:
            self.generation += 1
            if self.pointer:
                self.pointer.stop()
            self.pointer = None
            self.mode = ""
            if clear:
                self.events.put(("clear", self.generation))

    def close(self):
        p = self.pointer
        self.stop()
        self.closed.set()
        # Let an in-flight drag post its release before daemon threads exit.
        if p and p.down and p.lock.acquire(timeout=0.25):
            p.lock.release()
        self.lab.close()
        self.root.destroy()

    def refresh(self, initial=False):
        if not initial:
            self.stop()
        self.windows = [t for t in native.choices() if t.kind != pad.CLASS]
        self.combo["values"] = ["%s  ·  %s" % (t.title[:58], t.pid) for t in self.windows]
        self.combo.set("请选择已打开的目标窗口")

    def install(self, t, mode, gen, *, fl=False, visible_menu=False):
        with self.lock:
            if self.generation != gen:
                raise Stopped("已取消")
            self.pointer = Pointer(native.Windows(), t, fl_enabled=fl, visible_menu=visible_menu)
            self.mode = mode
            return self.pointer

    def start(self, job):
        if self.busy:
            self.line.set("前一个操作还在结束，请稍候。")
            return
        gen = self.generation
        self.busy = True

        def work():
            try:
                job(gen)
            except Exception as e:
                self.events.put(("failure", gen, str(e)))
            finally:
                self.events.put(("done",))
        self.thread(work)

    def demo(self, duration=1300):
        if self.busy:
            self.stop()
            return
        self.stop(clear=False)
        self.blank()
        self.verified = self.overlap = 0
        self.line.set("正在启动独立 Win32 测试窗口…")
        self.label.set("02    AI 指针   /   拖动测试")

        def run(gen):
            t = self.lab.open()
            ptr = self.install(t, "demo", gen)
            self.events.put(("message", gen, "请拖动左侧滑块。右侧是测试窗口预览，程序会核对每次拖动的终点。"))
            for n in range(8):
                token, size, data = ptr.capture()
                self.events.put(("image", gen, token, size, data))
                pad.sweep(ptr, duration, (token, size, data))
                self.events.put(("ack", gen, n+1))
            token, size, data = ptr.capture()
            self.events.put(("image", gen, token, size, data))
            self.events.put(("finish", gen))
        self.start(run)

    def authorize(self):
        k = self.combo.current()
        if k < 0 or self.busy:
            self.line.set("先停止当前测试，选择一个已打开的普通窗口。")
            return
        if not self.hot:
            self.line.set("急停键不可用，未授权。请释放 Ctrl+Alt+F8 后重启。")
            return
        t = self.windows[k]
        if not native.same(t) or native.title(t.hwnd) != t.title:
            self.line.set("窗口已改变，请刷新列表后重新确认。")
            return
        self.stop(clear=False)
        self.blank()
        fl = t.kind == "TFruityLoopsMainForm"
        gen = self.generation
        visible = False
        if fl:
            visible = messagebox.askyesnocancel(
                "授权 FL Studio · 实验功能",
                "是否允许音量菜单短暂置顶？\n\n"
                "否（推荐）　仅当系统隐藏 FL 窗口和菜单时允许调音量。\n"
                "是　允许当前桌面出现菜单，可能短暂遮挡你的窗口。\n"
                "取消　不授权。\n\n"
                "前两项均可截图、切换视图、点击步进格。使用默认快捷键、英文界面与 100% 缩放。请先在空工程测试。",
                parent=self.root, default=messagebox.NO)
            if (visible is None or gen != self.generation or not native.same(t)
                    or native.title(t.hwnd) != t.title):
                self.stop()
                return
        ptr = self.install(t, "target", gen, fl=fl, visible_menu=visible)
        if ptr.fl_enabled:
            self.point_note.set("FL · 在预览上点一步进格或推子中心，再选择相应操作。")
            self.flbar.pack(fill="x", before=self.hint, pady=(2,5))
        label = ("FL · 允许弹窗" if visible else "FL · 隐藏菜单保护") if fl else (
            "FL · 仅截图" if ptr.pointer_blocked else "已授权")
        self.label.set("02    " + label + "   /   " + t.title[:16])
        self.capture()

    def capture(self):
        ptr = self.current()
        if not ptr:
            self.line.set("请先授权目标窗口。")
            return

        def run(gen):
            self.events.put(("image", gen, *ptr.capture()))
            note = ("FL 支持步进格单击和视图切换。选推子中心并填写轨道原名后，可设置 -48 至 0 dB。" if ptr.fl_enabled
                    else "FL 附属窗口仅允许截图，请选择主窗口。" if ptr.pointer_blocked
                    else "截图 30 秒内有效，每张图只允许一次操作。请核对目标后选点。")
            self.events.put(("message", gen, note))
        self.start(run)

    def mark(self, event):
        ptr = self.current()
        if not ptr or (ptr.pointer_blocked and not ptr.fl_enabled) or not self.frame or self.busy:
            return
        x, y = ((event.x - self.origin[0])*self.factor, (event.y-self.origin[1])*self.factor)
        if 0 <= x < self.dim[0] and 0 <= y < self.dim[1]:
            if len(self.points) == 2 or ptr.fl_enabled:
                self.preview.delete("mark")
                self.points.clear()
            self.points.append((x, y))
            self.preview.create_oval(event.x-5, event.y-5, event.x+5, event.y+5,
                                     fill="#ee8439", outline="white", tags="mark")
            self.line.set(("FL 控件中心 " if ptr.fl_enabled else
                           "单击 " if len(self.points) == 1 else "拖拽 ") + str(self.points))

    def fl_command(self, view):
        ptr = self.current()
        if not ptr or not ptr.fl_enabled or self.busy or not self.frame or ptr.stopped.is_set():
            self.line.set("请先重新截图并确认窗口。")
            return
        if view:
            opts = dict(action="view", view=view)
        else:
            if len(self.points) != 1:
                self.line.set("请在截图上单击音量推子中心，只选一个点。")
                return
            try:
                db = float(self.level.get())
            except ValueError:
                self.line.set("请输入 -48 至 0 的数字，最多一位小数。")
                return
            if not -48 <= db <= 0 or round(db, 1) != db or not self.track.get().strip():
                self.line.set("请填写轨道原名和 -48 至 0 dB 的音量，最多一位小数。")
                return
            x, y = self.points[0]
            opts = dict(action="volume", x=x, y=y, track=self.track.get().strip(), db=db)
        key, self.frame = self.frame, None

        def run(gen):
            ptr.fl(key, **opts)
            self.events.put(("image", gen, *ptr.capture()))
            self.events.put(("message", gen, "界面已刷新。请核对目标轨道或视图是否符合预期。"))
        self.start(run)

    def execute(self):
        ptr = self.current()
        if ptr and ptr.pointer_blocked and (not ptr.fl_enabled or len(self.points) != 1):
            self.line.set("FL 不支持直接拖动。选中一个步进格后点「执行选点」，调音量请用「设置 dB」。")
            return
        if not ptr or ptr.stopped.is_set() or not self.points or not self.frame or self.busy:
            self.line.set("请先获取截图并在图中选点。")
            return
        key, pts = self.frame, self.points[:]
        self.frame = None

        def run(gen):
            if len(pts) == 1:
                ptr.act(key, "click", *pts[0])
            else:
                ptr.act(key, "drag", *pts[0], *pts[1], duration_ms=950)
            self.events.put(("image", gen, *ptr.capture()))
            self.events.put(("message", gen, "消息已发送，已重新截图。请对照实际界面确认效果。"))
        self.start(run)

    def picture(self, key, size, data):
        self.raw = tk.PhotoImage(data=data, format="png")
        self.dim, self.frame = size, key
        self.factor = max(1, (size[0]+431)//432, (size[1]+279)//280)
        self.photo = self.raw.subsample(self.factor) if self.factor > 1 else self.raw
        self.origin = ((432-self.photo.width())//2, (280-self.photo.height())//2)
        self.points.clear()
        self.preview.delete("all")
        self.preview.create_image(*self.origin, anchor="nw", image=self.photo)

    def tick(self):
        if self.closed.is_set():
            self.close()
            return
        while not self.events.empty():
            ev = self.events.get_nowait()
            tag = ev[0]
            if tag == "done":
                self.busy = False
            elif tag == "hotkey":
                self.hot = ev[1]
                self.keys.set("全局急停   Ctrl + Alt + F8" if self.hot else "急停注册失败  ·  只可测试")
            elif ev[1] != self.generation:
                continue
            elif tag == "clear":
                self.blank()
                self.label.set("02    AI 指针   /   已停止")
                self.line.set("已停止并撤销窗口授权。")
            elif tag == "failure":
                if self.pointer:
                    self.pointer.stop(ev[2])
                self.line.set("已停止 · " + ev[2])
                self.label.set("02    AI 指针   /   已停止")
                self.blank()
            elif tag == "image":
                self.picture(*ev[2:])
            elif tag == "ack":
                self.verified = ev[2]
            elif tag == "message":
                self.line.set(ev[2])
            elif tag == "finish":
                self.line.set("测试结束。左侧与右侧同时移动的事件数应大于 0；这只验证测试窗口。")
        p = self.pointer
        if p and p.stopped.is_set():
            self.line.set("已停止 · " + p.message)
            self.label.set("02    AI 指针   /   已停止")
        self.counter.set("接收端确认   %d / 8 次拖拽       ·       双方同时拖动期间，你的移动事件   %d" %
                         (self.verified, self.overlap))
        self.preview.delete("cursor")
        if p and p.pos and not p.stopped.is_set() and self.photo:
            x = self.origin[0]+p.pos[0]//self.factor
            y = self.origin[1]+p.pos[1]//self.factor
            self.preview.create_polygon(x,y,x+3,y+22,x+9,y+16,x+19,y+14,
                                        fill="#ff855c" if p.down else "#087569",
                                        outline="white", width=2, tags="cursor")
        self.root.after(35, self.tick)


def exercise_panel(root, panel):
    """Local Tk events only, with a real independent Win32 receiver."""
    deadline = time.monotonic() + 25
    started = False
    passed = []

    def exercise():
        nonlocal started
        if time.monotonic() >= deadline:
            panel.close()
            return
        if not started:
            panel.demo(duration=350)
            panel.left.event_generate("<ButtonPress-1>", x=80, y=164)
            started = True
        if panel.busy:
            x = 30 + int(time.monotonic() * 300) % 230
            panel.left.event_generate("<B1-Motion>", x=x, y=164, state=256)
            root.after(40, exercise)
            return
        panel.left.event_generate("<ButtonRelease-1>", x=80, y=164)
        if (panel.verified == 8 and panel.overlap > 0 and panel.photo is not None
                and not panel.holding and panel.current() is None):
            passed.append(panel.overlap)
        else:
            print("Panel test:", ascii(panel.line.get()), panel.verified, panel.overlap)
        panel.close()

    root.after(500, exercise)
    root.after(30000, panel.close)
    root.mainloop()
    if not passed:
        raise RuntimeError("Panel concurrent drag test failed")
    print("PASS: GUI preview, 8 verified drags,", passed[0], "overlapping synthetic Tk motion events")


def main():
    if sys.platform != "win32":
        raise SystemExit("MaplePointer requires Windows 10/11.")
    native.U.SetProcessDpiAwarenessContext(-4)
    if sys.argv[1:2] == ["--pad"]:
        pad.run_pad(int(sys.argv[2]))
    elif sys.argv[1:] == ["--self-test"]:
        pad.self_test()
    else:
        root = tk.Tk()
        root.tk.call("tk", "scaling", min(1.34, float(root.tk.call("tk", "scaling"))))
        panel = Panel(root, sys.argv[1:] == ["--mcp"])
        root.update_idletasks()
        width, height = root.winfo_reqwidth(), root.winfo_reqheight()
        x = max(0, root.winfo_screenwidth()-width-24)
        y = max(0, (root.winfo_screenheight()-height)//2-18)
        root.geometry("+%d+%d" % (x, y))
        if sys.argv[1:] == ["--ui-test"]:
            exercise_panel(root, panel)
        else:
            root.mainloop()


if __name__ == "__main__":
    main()
