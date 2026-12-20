import unittest
from tkey.engine import Engine


def typed(keys, method="vni", **kw):
    e = Engine(method, **kw)
    out = ""
    for k in keys:
        out = e.backspace() if k == "\b" else e.feed(k)
    return out


VNI = {
    "tie61ng": "tiếng", "tieng61": "tiếng", "hoa2": "hòa", "hoa2n": "hoàn",
    "thuy3": "thủy", "qua1": "quá", "gia2": "già", "gi2": "gì",
    "nguoi72": "người", "ruou75": "rượu", "mua7": "mưa", "huu74": "hữu",
    "d9uong72": "đường", "duong972": "đường", "a11": "a1", "a66": "a6",
    "Vie65t": "Việt", "VIE65T": "VIỆT", "abc1": "abc1", "toi6": "tôi",
    "a8n": "ăn", "nghie6ng": "nghiêng", "quye61t": "quyết",
    "nguye64n": "nguyễn", "hoa2n\b": "hòa", "khuyu3": "khuỷu",
    "ngoai5": "ngoại", "cu3a": "của", "mi1a": "mía", "lu7a3": "lửa",
    "tuan61": "tuấn", "a10": "a", "d99": "d9", "user1": "user1",
    "2025": "2025", "h2o": "h2o", "uo7ng": "ương", "quo7": "quơ",
    "giu1p": "giúp", "tie6ng1": "tiếng", "vie6t5": "việt", "thuo73": "thuở",
    "huo7": "huơ", "huo7ng": "hương", "ca1cbon": "cácbon", "thuc4": "thuc4",
    "khoeo": "khoeo", "d9a8k1": "đắk", "gie6ng1": "giếng", "toa1n": "toán", "a1\b\bb": "b",
}
TELEX = {
    "tieesng": "tiếng", "nguwowif": "người", "dduowngf": "đường",
    "hoawjc": "hoặc", "muwa": "mưa", "w": "ư", "ww": "w", "tw": "tư",
    "ass": "as", "aaa": "aa", "quaans": "quấn", "vieejt": "việt",
    "Vieejt": "Việt", "awn": "ăn", "ddi": "đi", "truwowngf": "trường",
    "uwowng": "ương", "hoaf": "hòa", "str": "str", "khoeo": "khoeo",
    "ngoero": "ngoẻo", "khoaof": "khoào", "thuowr": "thuở", "huowng": "hương",
}


class EngineTest(unittest.TestCase):
    def test_vni(self):
        for keys, want in VNI.items():
            with self.subTest(keys=keys):
                self.assertEqual(typed(keys), want)

    def test_telex(self):
        for keys, want in TELEX.items():
            with self.subTest(keys=keys):
                self.assertEqual(typed(keys, "telex"), want)

    def test_new_style(self):
        self.assertEqual(typed("thuy3", new_style=True), "thuỷ")
        self.assertEqual(typed("hoa2", new_style=True), "hoà")


class GeneratedFiles(unittest.TestCase):
    def test_xkb_folder_matches_the_charmap(self):
        import pathlib
        from tkey import charmap
        root = pathlib.Path(__file__).resolve().parent.parent / "xkb"
        self.assertEqual((root / "symbols" / "tkey").read_text(), charmap.xkb_symbols())
        self.assertEqual((root / "rules" / "evdev").read_text(), charmap.XKB_RULES)


if __name__ == "__main__":
    unittest.main()
