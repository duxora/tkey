import contextlib
import io
import unittest
from unittest.mock import MagicMock, patch

from tkey.macos import __main__ as main, selftest


class SelftestTest(unittest.TestCase):
    def test_tap_install_permission_error_includes_terminal_hint(self):
        appkit = MagicMock()
        quartz = MagicMock()
        with patch.object(target=selftest.subprocess, attribute="run") as probe, patch.dict(
            "sys.modules", {"AppKit": appkit, "Quartz": quartz}
        ), patch.object(target=selftest.tap, attribute="install", side_effect=RuntimeError("permission denied")):
            probe.return_value.returncode = 1
            probe.return_value.stdout = ""
            with self.assertRaises(RuntimeError) as error:
                selftest.run()
        self.assertEqual(str(error.exception),
                         "grant Accessibility and Input Monitoring to the app running this command "
                         "(your terminal), then retry")
        quartz.CFMachPortInvalidate.assert_not_called()
        appkit.NSWindow.alloc.return_value.initWithContentRect_styleMask_backing_defer_.return_value.close.assert_called_once_with()

    def test_vni_key_plan_preserves_order_without_shift(self):
        self.assertEqual(first=selftest.plan_keys("tie61ng"), second=[
            (17, False), (34, False), (14, False), (22, False),
            (18, False), (45, False), (5, False)])

    def test_uppercase_letter_requires_shift(self):
        self.assertEqual(first=selftest.plan_keys("A"), second=[(0, True)])

    def test_at_symbol_requires_shift_two(self):
        self.assertEqual(first=selftest.plan_keys("@"), second=[(19, True)])

    def test_unknown_character_is_rejected(self):
        with self.assertRaises(ValueError):
            selftest.plan_keys("é")

    def test_parent_process_does_not_refuse_before_importing_pyobjc(self):
        output = io.StringIO()
        with patch.object(target=selftest.os, attribute="getppid", return_value=202), patch.object(
            target=selftest.subprocess, attribute="run"
        ) as probe, patch.dict("sys.modules", {"AppKit": None}):
            probe.return_value.returncode = 0
            probe.return_value.stdout = "202\n"
            with contextlib.redirect_stdout(output), self.assertRaises(ModuleNotFoundError):
                selftest.run()
        self.assertNotIn(member="Stop the other tkey.macos process", container=output.getvalue())

    def test_unrelated_process_refuses_before_importing_pyobjc(self):
        output = io.StringIO()
        with patch.object(target=selftest.os, attribute="getpid", return_value=101), patch.object(
            target=selftest.os, attribute="getppid", return_value=202
        ), patch.object(target=selftest.subprocess, attribute="run") as probe:
            probe.return_value.returncode = 0
            probe.return_value.stdout = "101\n202\n303\n"
            with contextlib.redirect_stdout(output):
                self.assertFalse(selftest.run())
        self.assertIn(member="Stop the other tkey.macos process", container=output.getvalue())

    def test_selftest_is_disabled_by_default(self):
        self.assertFalse(main.parse_args([]).selftest)

    def test_selftest_flag_enables_selftest(self):
        self.assertTrue(main.parse_args(["--selftest"]).selftest)

    def test_selftest_result_sets_exit_status_without_normal_startup(self):
        for result, code in ((False, 1), (True, 0)):
            with self.subTest(result=result), patch.object(
                target=selftest, attribute="run", return_value=result
            ) as run, patch.object(target=main.tap, attribute="run") as normal, patch.object(
                target=main.menubar, attribute="run"
            ) as menu:
                with self.assertRaises(SystemExit) as error:
                    main.main(["--selftest"])
                self.assertEqual(first=error.exception.code, second=code)
                run.assert_called_once_with(method="vni")
                normal.assert_not_called()
                menu.assert_not_called()
