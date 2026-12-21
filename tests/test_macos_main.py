import contextlib
import io
import unittest
from unittest.mock import patch

from tkey.macos import __main__ as main, menubar


class MainTest(unittest.TestCase):
    def test_defaults_keep_vni_old_style_and_menubar(self):
        args = main.parse_args([])
        self.assertEqual(first=args.method, second="vni")
        self.assertFalse(args.new_style)
        self.assertFalse(args.no_menubar)

    def test_explicit_options_select_telex_new_style_and_no_menubar(self):
        args = main.parse_args(["--method", "telex", "--new-style", "--no-menubar"])
        self.assertEqual(first=args.method, second="telex")
        self.assertTrue(args.new_style)
        self.assertTrue(args.no_menubar)

    def test_invalid_method_exits(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main.parse_args(["--method", "invalid"])

    def test_title_tracks_enabled_state(self):
        self.assertEqual(first=menubar.title(True), second="VN")
        self.assertEqual(first=menubar.title(False), second="EN")

    def test_missing_rumps_falls_back_without_pyobjc(self):
        with patch.dict(in_dict="sys.modules", rumps=None), patch.object(target=main.tap, attribute="run") as run:
            main.main([])
        run.assert_called_once()
        self.assertTrue(run.call_args.args[0].enabled)

    def test_tap_runtime_error_exits_one_and_prints_message(self):
        stderr = io.StringIO()
        with patch.object(target=main.tap, attribute="run", side_effect=RuntimeError("permissions required")):
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main.main(["--no-menubar"])
        self.assertEqual(first=error.exception.code, second=1)
        self.assertEqual(first=stderr.getvalue(), second="permissions required\n")
