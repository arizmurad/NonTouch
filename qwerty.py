"""US QWERTY geometry shared by the display and finger mapping."""
ROWS = [
    ["Esc","Ctrl+A","Ctrl+C","Ctrl+V","Ctrl+X","Ctrl+Z","Ctrl+S","Alt+Tab","Del","Home","End","PgUp","PgDn"],
    [*"`1234567890-=", "Sil"],
    ["Tab", *"qwertyuiop[]", "\\"],
    ["Caps", *"asdfghjkl;'", "Enter"],
    ["Shift", *"zxcvbnm,./", "Shift"],
    ["Ctrl", "Win", "Alt", "Boşluq", "Yaz", "Fn", "←", "↑", "↓", "→"],
]
WIDTHS = [
    [1]+[1.25]*6+[1.5]+[1]*5,
    [1]*13 + [2],
    [1.5] + [1]*12 + [1.5],
    [1.75] + [1]*11 + [2.25],
    [2.25] + [1]*10 + [2.75],
    [1.25, 1.25, 1.25, 5, 1.25, 1, 1, 1, 1, 1],
]
EXTRA = dict(zip(ROWS[1][:-1], [*"əöüğçışİ", "Esc", "Del", "Home", "End", "Çıxış"]))
EXTRA.update({"[": "PgUp", "]": "PgDn"})
SHIFTED = dict(zip("`1234567890-=[]\\;',./", '~!@#$%^&*()_+{}|:"<>?'))
OPTIONS = ("#1", "#2", "#3")
ROWS.insert(0, list(OPTIONS))
WIDTHS.insert(0, [5, 5, 5])


def keys(row):
    start = 0
    for key, width in zip(ROWS[row], WIDTHS[row], strict=True):
        yield key, start, width
        start += width


def locate(x, y):
    row = max(0, min(len(ROWS)-1, int(y*len(ROWS))))
    for key, start, width in keys(row):
        if x*15 < start+width:
            return key
    return ROWS[row][-1]
