"""HID keyboard keycode helpers."""

MOD_NONE = 0x00
MOD_LEFT_CTRL = 0x01
MOD_LEFT_SHIFT = 0x02
MOD_LEFT_ALT = 0x04
MOD_LEFT_META = 0x08
MOD_RIGHT_CTRL = 0x10
MOD_RIGHT_SHIFT = 0x20
MOD_RIGHT_ALT = 0x40
MOD_RIGHT_META = 0x80

#键值编码
KEY_NONE = 0x00
KEY_A = 0x04
KEY_B = 0x05
KEY_C = 0x06
KEY_D = 0x07
KEY_E = 0x08
KEY_F = 0x09
KEY_G = 0x0A
KEY_H = 0x0B
KEY_I = 0x0C
KEY_J = 0x0D
KEY_K = 0x0E
KEY_L = 0x0F
KEY_M = 0x10
KEY_N = 0x11
KEY_O = 0x12
KEY_P = 0x13
KEY_Q = 0x14
KEY_R = 0x15
KEY_S = 0x16
KEY_T = 0x17
KEY_U = 0x18
KEY_V = 0x19
KEY_W = 0x1A
KEY_X = 0x1B
KEY_Y = 0x1C
KEY_Z = 0x1D
KEY_1 = 0x1E
KEY_2 = 0x1F
KEY_3 = 0x20
KEY_4 = 0x21
KEY_5 = 0x22
KEY_6 = 0x23
KEY_7 = 0x24
KEY_8 = 0x25
KEY_9 = 0x26
KEY_0 = 0x27
KEY_ENTER = 0x28
KEY_ESC = 0x29
KEY_BACKSPACE = 0x2A
KEY_TAB = 0x2B
KEY_SPACE = 0x2C
KEY_MINUS = 0x2D
KEY_EQUAL = 0x2E
KEY_LEFT_BRACKET = 0x2F
KEY_RIGHT_BRACKET = 0x30
KEY_BACKSLASH = 0x31
KEY_NON_US_HASH = 0x32
KEY_SEMICOLON = 0x33
KEY_APOSTROPHE = 0x34
KEY_GRAVE = 0x35
KEY_COMMA = 0x36
KEY_PERIOD = 0x37
KEY_SLASH = 0x38
KEY_CAPS_LOCK = 0x39
KEY_F1 = 0x3A
KEY_F2 = 0x3B
KEY_F3 = 0x3C
KEY_F4 = 0x3D
KEY_F5 = 0x3E
KEY_F6 = 0x3F
KEY_F7 = 0x40
KEY_F8 = 0x41
KEY_F9 = 0x42
KEY_F10 = 0x43
KEY_F11 = 0x44
KEY_F12 = 0x45
KEY_PRINT_SCREEN = 0x46
KEY_SCROLL_LOCK = 0x47
KEY_PAUSE = 0x48
KEY_INSERT = 0x49
KEY_HOME = 0x4A
KEY_PAGE_UP = 0x4B
KEY_DELETE = 0x4C
KEY_END = 0x4D
KEY_PAGE_DOWN = 0x4E
KEY_RIGHT = 0x4F
KEY_LEFT = 0x50
KEY_DOWN = 0x51
KEY_UP = 0x52
KEY_NUM_LOCK = 0x53
KEYPAD_SLASH = 0x54
KEYPAD_ASTERISK = 0x55
KEYPAD_MINUS = 0x56
KEYPAD_PLUS = 0x57
KEYPAD_ENTER = 0x58
KEYPAD_1 = 0x59
KEYPAD_2 = 0x5A
KEYPAD_3 = 0x5B
KEYPAD_4 = 0x5C
KEYPAD_5 = 0x5D
KEYPAD_6 = 0x5E
KEYPAD_7 = 0x5F
KEYPAD_8 = 0x60
KEYPAD_9 = 0x61
KEYPAD_0 = 0x62
KEYPAD_PERIOD = 0x63

#映射表表 用户按键映射为键值编码
#修饰键 + 键码 的格式
ASCII_TO_KEY = {
    "a": (MOD_NONE, KEY_A),
    "b": (MOD_NONE, KEY_B),
    "c": (MOD_NONE, KEY_C),
    "d": (MOD_NONE, KEY_D),
    "e": (MOD_NONE, KEY_E),
    "f": (MOD_NONE, KEY_F),
    "g": (MOD_NONE, KEY_G),
    "h": (MOD_NONE, KEY_H),
    "i": (MOD_NONE, KEY_I),
    "j": (MOD_NONE, KEY_J),
    "k": (MOD_NONE, KEY_K),
    "l": (MOD_NONE, KEY_L),
    "m": (MOD_NONE, KEY_M),
    "n": (MOD_NONE, KEY_N),
    "o": (MOD_NONE, KEY_O),
    "p": (MOD_NONE, KEY_P),
    "q": (MOD_NONE, KEY_Q),
    "r": (MOD_NONE, KEY_R),
    "s": (MOD_NONE, KEY_S),
    "t": (MOD_NONE, KEY_T),
    "u": (MOD_NONE, KEY_U),
    "v": (MOD_NONE, KEY_V),
    "w": (MOD_NONE, KEY_W),
    "x": (MOD_NONE, KEY_X),
    "y": (MOD_NONE, KEY_Y),
    "z": (MOD_NONE, KEY_Z),
    "A": (MOD_LEFT_SHIFT, KEY_A),
    "B": (MOD_LEFT_SHIFT, KEY_B),
    "C": (MOD_LEFT_SHIFT, KEY_C),
    "D": (MOD_LEFT_SHIFT, KEY_D),
    "E": (MOD_LEFT_SHIFT, KEY_E),
    "F": (MOD_LEFT_SHIFT, KEY_F),
    "G": (MOD_LEFT_SHIFT, KEY_G),
    "H": (MOD_LEFT_SHIFT, KEY_H),
    "I": (MOD_LEFT_SHIFT, KEY_I),
    "J": (MOD_LEFT_SHIFT, KEY_J),
    "K": (MOD_LEFT_SHIFT, KEY_K),
    "L": (MOD_LEFT_SHIFT, KEY_L),
    "M": (MOD_LEFT_SHIFT, KEY_M),
    "N": (MOD_LEFT_SHIFT, KEY_N),
    "O": (MOD_LEFT_SHIFT, KEY_O),
    "P": (MOD_LEFT_SHIFT, KEY_P),
    "Q": (MOD_LEFT_SHIFT, KEY_Q),
    "R": (MOD_LEFT_SHIFT, KEY_R),
    "S": (MOD_LEFT_SHIFT, KEY_S),
    "T": (MOD_LEFT_SHIFT, KEY_T),
    "U": (MOD_LEFT_SHIFT, KEY_U),
    "V": (MOD_LEFT_SHIFT, KEY_V),
    "W": (MOD_LEFT_SHIFT, KEY_W),
    "X": (MOD_LEFT_SHIFT, KEY_X),
    "Y": (MOD_LEFT_SHIFT, KEY_Y),
    "Z": (MOD_LEFT_SHIFT, KEY_Z),
    "1": (MOD_NONE, KEY_1),
    "2": (MOD_NONE, KEY_2),
    "3": (MOD_NONE, KEY_3),
    "4": (MOD_NONE, KEY_4),
    "5": (MOD_NONE, KEY_5),
    "6": (MOD_NONE, KEY_6),
    "7": (MOD_NONE, KEY_7),
    "8": (MOD_NONE, KEY_8),
    "9": (MOD_NONE, KEY_9),
    "0": (MOD_NONE, KEY_0),
    "\n": (MOD_NONE, KEY_ENTER),
    "\r": (MOD_NONE, KEY_ENTER),
    "\t": (MOD_NONE, KEY_TAB),
    " ": (MOD_NONE, KEY_SPACE),
    "-": (MOD_NONE, KEY_MINUS),
    "_": (MOD_LEFT_SHIFT, KEY_MINUS),
    "=": (MOD_NONE, KEY_EQUAL),
    "+": (MOD_LEFT_SHIFT, KEY_EQUAL),
    "[": (MOD_NONE, KEY_LEFT_BRACKET),
    "{": (MOD_LEFT_SHIFT, KEY_LEFT_BRACKET),
    "]": (MOD_NONE, KEY_RIGHT_BRACKET),
    "}": (MOD_LEFT_SHIFT, KEY_RIGHT_BRACKET),
    "\\": (MOD_NONE, KEY_BACKSLASH),
    "|": (MOD_LEFT_SHIFT, KEY_BACKSLASH),
    ";": (MOD_NONE, KEY_SEMICOLON),
    ":": (MOD_LEFT_SHIFT, KEY_SEMICOLON),
    "'": (MOD_NONE, KEY_APOSTROPHE),
    "\"": (MOD_LEFT_SHIFT, KEY_APOSTROPHE),
    "`": (MOD_NONE, KEY_GRAVE),
    "~": (MOD_LEFT_SHIFT, KEY_GRAVE),
    ",": (MOD_NONE, KEY_COMMA),
    "<": (MOD_LEFT_SHIFT, KEY_COMMA),
    ".": (MOD_NONE, KEY_PERIOD),
    ">": (MOD_LEFT_SHIFT, KEY_PERIOD),
    "/": (MOD_NONE, KEY_SLASH),
    "?": (MOD_LEFT_SHIFT, KEY_SLASH),
    "!": (MOD_LEFT_SHIFT, KEY_1),
    "@": (MOD_LEFT_SHIFT, KEY_2),
    "#": (MOD_LEFT_SHIFT, KEY_3),
    "$": (MOD_LEFT_SHIFT, KEY_4),
    "%": (MOD_LEFT_SHIFT, KEY_5),
    "^": (MOD_LEFT_SHIFT, KEY_6),
    "&": (MOD_LEFT_SHIFT, KEY_7),
    "*": (MOD_LEFT_SHIFT, KEY_8),
    "(": (MOD_LEFT_SHIFT, KEY_9),
    ")": (MOD_LEFT_SHIFT, KEY_0),
}

SPECIAL_KEYS = {
    "enter": (MOD_NONE, KEY_ENTER),
    "return": (MOD_NONE, KEY_ENTER),
    "esc": (MOD_NONE, KEY_ESC),
    "escape": (MOD_NONE, KEY_ESC),
    "backspace": (MOD_NONE, KEY_BACKSPACE),
    "tab": (MOD_NONE, KEY_TAB),
    "space": (MOD_NONE, KEY_SPACE),
    "left": (MOD_NONE, KEY_LEFT),
    "right": (MOD_NONE, KEY_RIGHT),
    "up": (MOD_NONE, KEY_UP),
    "down": (MOD_NONE, KEY_DOWN),
    "delete": (MOD_NONE, KEY_DELETE),
    "del": (MOD_NONE, KEY_DELETE),
    "insert": (MOD_NONE, KEY_INSERT),
    "ins": (MOD_NONE, KEY_INSERT),
    "home": (MOD_NONE, KEY_HOME),
    "end": (MOD_NONE, KEY_END),
    "pageup": (MOD_NONE, KEY_PAGE_UP),
    "pgup": (MOD_NONE, KEY_PAGE_UP),
    "pagedown": (MOD_NONE, KEY_PAGE_DOWN),
    "pgdown": (MOD_NONE, KEY_PAGE_DOWN),
    "capslock": (MOD_NONE, KEY_CAPS_LOCK),
    "printscreen": (MOD_NONE, KEY_PRINT_SCREEN),
    "prtsc": (MOD_NONE, KEY_PRINT_SCREEN),
    "scrolllock": (MOD_NONE, KEY_SCROLL_LOCK),
    "pause": (MOD_NONE, KEY_PAUSE),
    "break": (MOD_NONE, KEY_PAUSE),
    "numlock": (MOD_NONE, KEY_NUM_LOCK),
    "f1": (MOD_NONE, KEY_F1),
    "f2": (MOD_NONE, KEY_F2),
    "f3": (MOD_NONE, KEY_F3),
    "f4": (MOD_NONE, KEY_F4),
    "f5": (MOD_NONE, KEY_F5),
    "f6": (MOD_NONE, KEY_F6),
    "f7": (MOD_NONE, KEY_F7),
    "f8": (MOD_NONE, KEY_F8),
    "f9": (MOD_NONE, KEY_F9),
    "f10": (MOD_NONE, KEY_F10),
    "f11": (MOD_NONE, KEY_F11),
    "f12": (MOD_NONE, KEY_F12),
    #小键盘按键
    "kp_enter": (MOD_NONE, KEYPAD_ENTER),
    "kp_0": (MOD_NONE, KEYPAD_0),
    "kp_1": (MOD_NONE, KEYPAD_1),
    "kp_2": (MOD_NONE, KEYPAD_2),
    "kp_3": (MOD_NONE, KEYPAD_3),
    "kp_4": (MOD_NONE, KEYPAD_4),
    "kp_5": (MOD_NONE, KEYPAD_5),
    "kp_6": (MOD_NONE, KEYPAD_6),
    "kp_7": (MOD_NONE, KEYPAD_7),
    "kp_8": (MOD_NONE, KEYPAD_8),
    "kp_9": (MOD_NONE, KEYPAD_9),

    "ctrl": (MOD_LEFT_CTRL, KEY_NONE),
    "left_ctrl": (MOD_LEFT_CTRL, KEY_NONE),
    "right_ctrl": (MOD_RIGHT_CTRL, KEY_NONE),
    "shift": (MOD_LEFT_SHIFT, KEY_NONE),
    "left_shift": (MOD_LEFT_SHIFT, KEY_NONE),
    "right_shift": (MOD_RIGHT_SHIFT, KEY_NONE),
    "alt": (MOD_LEFT_ALT, KEY_NONE),
    "left_alt": (MOD_LEFT_ALT, KEY_NONE),
    "right_alt": (MOD_RIGHT_ALT, KEY_NONE),
    "win": (MOD_LEFT_META, KEY_NONE),
}

#单个字符 'a','b' encode_key('a') 输出：(0x00, 0x04)
def encode_char(char):
    """Convert a character into (modifier, keycode)."""
    if char not in ASCII_TO_KEY:
        raise KeyError("unsupported char: {!r}".format(char))
    return ASCII_TO_KEY[char]

#encode_key('enter')  # 输出：(0x00, 0x28) 
def encode_key(key):
    """Convert a single character or named key into (modifier, keycode)."""
    """判断是否为元组,例如0x02, 0x04就直接返回这个元组"""
    if isinstance(key, tuple) and len(key) == 2:
        return key
    
    """如果不是元组也不是字符串,类型错误"""
    if not isinstance(key, str):
        raise TypeError("key must be str or (modifier, keycode) tuple")
    """单字符串"""
    if len(key) == 1:
        return encode_char(key)
    """"去除空格和转小写"""
    normalized = key.strip().lower()
    if normalized in SPECIAL_KEYS:
        return SPECIAL_KEYS[normalized]
    raise KeyError("unsupported key: {!r}".format(key))
