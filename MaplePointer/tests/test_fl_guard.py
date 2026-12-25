"""Local FL grant, MCP restrictions and recognition of default controls."""
import json
import unittest
import zlib
from unittest.mock import Mock, patch

import app
import bridge
from engine import Pointer, Target, Stopped
from fl_controls import FADERS, STEPS, locate
from test_pointer import Window


FL = Target(1, 2, 3, "TFruityLoopsMainForm", "empty.flp")


class FLTests(unittest.TestCase):
    def setUp(self):
        self.sender = Window()
        self.sender.fl_action = Mock()
        self.p = Pointer(self.sender, FL, fl_enabled=True)
        self.args = dict(frame=self.p.capture()[0], x=22, y=40, track='Insert 1', db=-6)

    def test_no_input_before_local_grant(self):
        for target in (FL, Target(4, 2, 3, 'TFXForm', 'Mixer'), Target(2, 2, 3, 'TPlugin', 'Plugin', True)):
            p = Pointer(self.sender, target)
            info = json.loads(bridge.call(p, 'screenshot', {})[0]['text'])
            self.assertTrue(info['pointer_blocked'])
            self.assertNotIn('fl_controls', info)
            for kind in ('click', 'move', 'drag'):
                with self.assertRaises(Stopped):
                    p.act(p.capture()[0], kind, 1, 2, 3, 4)
                self.assertIsNone(p.frame)
            self.assertFalse(p.stopped.is_set())
            with self.assertRaises(Stopped):
                p.fl(p.capture()[0], 'view', view='mixer')
        self.assertEqual(self.sender.sent, [])
        self.sender.fl_action.assert_not_called()

    def test_even_granted_fl_never_raw_drags(self):
        for kind in ('move','drag'):
            with self.assertRaises(Stopped):
                self.p.act(self.p.capture()[0], kind, 1, 2, 3, 4)
        self.assertEqual(self.sender.sent, [])
        self.sender.fl_action.assert_not_called()

    def test_standard_click_uses_checked_step_action(self):
        self.p.act(self.args['frame'], 'click', 1, 2)
        self.assertEqual(self.sender.fl_action.call_args.args[3:5], ('step', (1,2)))
        self.assertEqual(self.sender.sent, [])

    def test_volume_limits(self):
        for db in (-49, 1, float('nan'), float('inf'), True, '-6', -1.37):
            with self.assertRaises(ValueError):
                bridge.call(self.p, 'fl_volume', dict(self.args, db=db, frame=self.p.capture()[0]))
        for track in ('',' ', 'a\nb', None, 'a'*101):
            with self.assertRaises(ValueError):
                bridge.call(self.p, 'fl_volume', dict(self.args, track=track, frame=self.p.capture()[0]))
        self.sender.fl_action.assert_not_called()

    def test_mcp_cannot_grant_visible_menu_or_choose_another_window(self):
        for name in ('visible_menu','fl_enabled','hwnd'):
            with self.assertRaises(ValueError):
                bridge.call(self.p, 'fl_volume', dict(self.args, **{name:True}))
        self.assertFalse(self.p.visible_menu)
        self.sender.fl_action.assert_not_called()

    def test_volume_uses_single_frame_and_numeric_text(self):
        bridge.call(self.p, 'fl_volume', self.args)
        self.assertEqual(self.sender.fl_action.call_args.args[3:],('volume',(22,40),'Insert 1','-6.0'))
        with self.assertRaises(Stopped):
            bridge.call(self.p, 'fl_volume', self.args)
        self.assertIsNone(self.p.fl_frame)

    def test_only_supported_views(self):
        with self.assertRaises(ValueError):
            self.p.fl(self.args['frame'], 'view', view='F12')
        bridge.call(self.p, 'fl_view', dict(frame=self.p.capture()[0], view='mixer'))
        self.assertEqual(self.sender.fl_action.call_args.args[-1], 9)

    def test_focus_and_revocation(self):
        self.sender.fl_action.side_effect = lambda *args: setattr(self.sender,'fg',99)
        with self.assertRaises(Stopped):
            bridge.call(self.p, 'fl_volume', self.args)
        self.assertTrue(self.p.stopped.is_set())
        with self.assertRaises(Stopped):
            self.p.capture()
        self.assertFalse(Pointer(self.sender, FL).fl_enabled)

    def test_dialog_default_and_revocation(self):
        for answer in (False, True, None, 'stop'):
            panel = Mock(windows=[FL], hot=True, busy=False, generation=1)
            panel.combo.current.return_value = 0

            def ask(*args, **kwargs):
                self.assertEqual(kwargs['default'], 'no')
                if answer == 'stop':
                    panel.generation += 1
                    return True
                return answer
            with patch.object(app, 'native', create=True) as native, \
                    patch.object(app.messagebox, 'askyesnocancel', side_effect=ask):
                native.title.return_value = FL.title
                app.Panel.authorize(panel)
            if answer in (None, 'stop'):
                panel.install.assert_not_called()
            else:
                panel.install.assert_called_once_with(FL, 'target', 1, fl=True, visible_menu=answer)

    def test_only_match_expected_control(self):
        for fader,ref in ((True,FADERS[0]),(False,STEPS[0])):
            raw = bytearray(40*121)
            for i,v in enumerate(ref):
                for x in range(15,22):
                    raw[121*(i+7)+3*x+2]=v
            png = bytes(37)+b'IDAT'+zlib.compress(raw)+bytes(16)
            y = 18 if fader else 14
            self.assertEqual(locate(png, (40,40), (18,y+2), fader), (18,y))
            for xy in ((0,0),(33,22),(39,39)):
                with self.assertRaises(Stopped):
                    locate(png,(40,40),xy,fader)
            with self.assertRaises(Stopped):
                locate(png,(40,40),(18,y),not fader)
