import json
import io
import sys
import unittest
from unittest.mock import patch

import bridge
from engine import Pointer, Stopped, path


class Window:
    fg, size, valid = 20, (500, 300), True

    def __init__(self):
        self.sent = []

    def check(self, t):
        if not self.valid:
            raise Stopped("closed")
        return self.size

    def foreground(self):
        return self.fg

    def capture(self, t, size):
        return b"test-image"

    def hit(self, t, start):
        return "child"

    def post(self, t, child, act, xy, held):
        self.sent.append((child, act, xy, held))


class PointerTests(unittest.TestCase):
    def setUp(self):
        self.w = Window()
        self.time = 42.0
        self.p = Pointer(self.w, "target", lambda: self.time, lambda t: None)
        self.frame = self.p.capture()[0]

    def test_closed(self):
        self.w.valid = False
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "drag", 30, 40, 50, 60)
        self.assertEqual(self.w.sent, [])

    def test_drag(self):
        self.p.act(self.frame, "drag", 0, 0, 499, 299, 100)
        self.assertEqual([x[1] for x in self.w.sent], ["move", "down"] + ["move"]*5 + ["up"])
        self.assertTrue(all(x[0] == "child" for x in self.w.sent))
        self.assertEqual(self.w.sent[-1][2], (499, 299))
        self.assertFalse(self.p.down)

    def test_drag_backwards(self):
        self.assertEqual(list(path((90, 50), (0, 0), 2)), [(45, 25), (0, 0)])

    def test_revoke_in_flight(self):
        self.p.wait = lambda t: self.p.stop()
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "drag", 20, 30, 40, 50)
        self.assertEqual([x[1] for x in self.w.sent], ["move", "down", "up"])
        self.assertFalse(self.p.down)

    def test_focus_loss_releases(self):
        self.p.wait = lambda t: setattr(self.w, "fg", 99)
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "drag", 20, 30, 40, 50)
        self.assertEqual(self.w.sent[-1][1], "up")
        self.assertTrue(self.p.stopped.is_set())

    def test_no_foreground_methods(self):
        import ast
        from pathlib import Path
        forbidden = {"SetCursorPos", "SendInput", "SetForegroundWindow", "mouse_event",
                     "keybd_event", "SetFocus", "SetWindowsHookExW", "SetClipboardData"}
        for f in Path(__file__).resolve().parents[1].glob("*.py"):
            tree = ast.parse(f.read_text(encoding="utf8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, forbidden)
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertNotIn(node.value, forbidden)

    def test_invalid_values(self):
        for x in [-1, 500, 4.2, True, "0", None]:
            with self.assertRaises(ValueError):
                self.p.act(self.frame, "click", x, 0)
        with self.assertRaises(ValueError):
            self.p.act(self.frame, "drag", 0, 0, 499, 300)
        with self.assertRaises(ValueError):
            self.p.act(self.frame, "drag", 0, 0, 499, 299, 8000)
        self.assertFalse(self.w.sent)

    def test_resize(self):
        self.w.size = (512, 312)
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "click", 2, 1)
        self.assertFalse(self.w.sent)

    def test_frame_expiration(self):
        self.time += 31
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "click", 1, 1)
        self.assertFalse(self.w.sent)

    def test_reuse(self):
        self.p.act(self.frame, "click", 10, 30)
        with self.assertRaises(Stopped):
            self.p.act(self.frame, "click", 10, 30)
        self.assertEqual(len(self.w.sent), 3)

    def test_move(self):
        self.p.act(self.frame, "move", 41, 7)
        self.assertEqual(self.w.sent, [("child", "move", (41, 7), False)])

    def test_mcp_no_grant(self):
        for name, args in [("screenshot", {}), ("click", {"frame": self.frame, "x": 1, "y": 3})]:
            with self.assertRaises(Stopped):
                bridge.call(None, name, args)
        self.assertFalse(self.w.sent)

    def test_mcp_reject_arbitrary_target_and_extra_field(self):
        with self.assertRaises(ValueError):
            bridge.call(self.p, "screenshot", {"hwnd": 88})
        with self.assertRaises(ValueError):
            bridge.call(self.p, "click", {"x": 2, "y": 3, "frame": self.frame, "kind": "drag"})

    def test_mcp_image_and_drag(self):
        content = bridge.call(self.p, "screenshot", {})
        key = json.loads(content[0]["text"])["frame"]
        self.assertEqual(content[1]["mimeType"], "image/png")
        bridge.call(self.p, "drag", dict(x=25, y=0, end_x=155, end_y=123, frame=key, duration_ms=110))
        self.assertEqual(self.p.pos, (155, 123))

    def test_mcp_stdio(self):
        msgs = [{"jsonrpc": "2.0", "method": "initialize", "id": 0,
                 "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "method": "tools/list", "id": 1},
                {"jsonrpc": "2.0", "method": "tools/call", "id": 2,
                 "params": {"name": "screenshot", "arguments": {}}}]
        stdin = io.TextIOWrapper(io.BytesIO(("\n".join(map(json.dumps, msgs))+"\n").encode()))
        out = io.TextIOWrapper(io.BytesIO())
        with patch.object(sys, "stdin", stdin), patch.object(sys, "stdout", out):
            bridge.serve(lambda: None, lambda: None)
        r = [json.loads(line) for line in out.buffer.getvalue().splitlines()]
        self.assertEqual([v["id"] for v in r], [0, 1, 2])
        self.assertEqual(len(r[1]["result"]["tools"]), 6)
        self.assertTrue(r[2]["result"]["isError"])
