import contextlib
import io
import unittest
from unittest.mock import patch

from tkey.macos import __main__ as main, menubar


class MainTest(unittest.TestCase):
    def test_check_permissions_is_false_by_default(self):
        self.assertFalse(main.parse_args([]).check_permissions)

    def test_check_permissions_flag_enables_check(self):
        self.assertTrue(main.parse_args(["--check-permissions"]).check_permissions)

    def assert_permission_check(self, permissions, exit_code, message):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch.object(target=main, attribute="check_permissions", return_value=permissions), patch.object(
            target=main.tap, attribute="run"
        ) as tap_run, patch.object(target=main.menubar, attribute="run") as menubar_run:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as error:
                    main.main(["--check-permissions"])
        self.assertEqual(first=error.exception.code, second=exit_code)
        self.assertEqual(first=stdout.getvalue(), second="ok\n" if exit_code == 0 else "")
        self.assertEqual(first=stderr.getvalue(), second=message)
        tap_run.assert_not_called()
        menubar_run.assert_not_called()

    def test_permission_check_exits_zero_when_both_permissions_pass(self):
        self.assert_permission_check(permissions=(True, True), exit_code=0, message="")

    def test_permission_check_exits_one_when_accessibility_is_missing(self):
        self.assert_permission_check(
            permissions=(False, True), exit_code=1, message="Missing Accessibility permission\n"
        )

    def test_permission_check_exits_one_when_input_monitoring_is_missing(self):
        self.assert_permission_check(
            permissions=(True, False), exit_code=1, message="Missing Input Monitoring permission\n"
        )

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

    def test_selftest_runtime_error_exits_one_without_traceback(self):
        stderr = io.StringIO()
        with patch.object(target=main.selftest, attribute="run", side_effect=RuntimeError("permissions required")):
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main.main(["--selftest"])
        self.assertEqual(first=error.exception.code, second=1)
        self.assertEqual(first=stderr.getvalue(), second="permissions required\n")
