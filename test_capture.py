import ctypes
from ctypes import wintypes
import time

user32 = ctypes.windll.user32

def enum_windows():
    windows = []
    def callback(hwnd, lParam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                windows.append((hwnd, title))
        return True

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return windows

if __name__ == "__main__":
    wins = enum_windows()
    for w in wins:
        print(f"HWND: {w[0]}, Title: {w[1]}")
