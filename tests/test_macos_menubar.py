import unittest
from unittest.mock import Mock, patch

from tkey.macos.menubar import MethodChooser
from tkey.macos.session import Session


class MethodChooserTest(unittest.TestCase):
    def test_choosing_vni_switches_checks_and_preserves_other_preferences(self):
        session = Session(method="telex")
        items = {"telex": Mock(), "vni": Mock()}
        save = Mock()
        chooser = MethodChooser(session=session, save=save, items=items)
        with patch(target="tkey.macos.menubar.prefs.load",
                   return_value={"other": 7, "new_style": True}):
            chooser.choose("vni")
        self.assertEqual(first=session.engine.method, second="vni")
        self.assertEqual(first=items["vni"].state, second=1)
        self.assertEqual(first=items["telex"].state, second=0)
        save.assert_called_once_with({"other": 7, "new_style": True, "method": "vni"})

    def test_style_toggle_updates_check_and_preserves_method_and_other_keys(self):
        session = Session(method="telex")
        style_item = Mock()
        values = {"method": "telex", "other": 7}
        save = Mock(side_effect=lambda updated: values.update(updated))
        chooser = MethodChooser(session=session, save=save,
                                items={"telex": Mock(), "vni": Mock()},
                                style_item=style_item)
        self.assertEqual(first=style_item.state, second=0)
        with patch(target="tkey.macos.menubar.prefs.load",
                   side_effect=lambda: values.copy()):
            for on, expected in ((True, "hoà"), (False, "hòa")):
                session.engine.feed("b")
                chooser.toggle_new_style()
                self.assertEqual(first=session.engine.render(), second="")
                self.assertEqual(first=style_item.state, second=int(on))
                save.assert_called_with({"method": "telex", "other": 7,
                                         "new_style": on})
                for char in "hoaf":
                    session.engine.feed(char)
                self.assertEqual(first=session.engine.render(), second=expected)

    def test_choosing_active_method_preserves_composition_and_does_not_save(self):
        session = Session(method="telex")
        session.engine.feed("a")
        save = Mock()
        items = {"telex": Mock(), "vni": Mock()}
        chooser = MethodChooser(session=session, save=save, items=items)
        chooser.choose("telex")
        chooser.choose("telex")
        self.assertEqual(first=session.engine.render(), second="a")
        self.assertEqual(first=items["telex"].state, second=1)
        self.assertEqual(first=items["vni"].state, second=0)
        save.assert_not_called()
