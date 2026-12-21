LETTERS = dict(zip(
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17,
     31, 32, 34, 35, 37, 38, 40, 45, 46),
    "asdfhgzxcvbqwerytouipljknm",
))
DIGITS = dict(zip((18, 19, 20, 21, 22, 23, 25, 26, 28, 29), "1234659780"))
DELETE = 51
BREAK_KEYCODES = frozenset({49, 36, 48, 53, 123, 124, 125, 126, 117, 115, 119, 116, 121})


def char_for(keycode, shift, caps):
    if keycode in LETTERS:
        ch = LETTERS[keycode]
        return ch.upper() if shift != caps else ch
    return None if shift else DIGITS.get(keycode)
