"""Windows specifics. Of other windows, only positions are read, never contents."""
import ctypes
import os
from ctypes import wintypes

user32 = ctypes.WinDLL("user32")
dwmapi = ctypes.WinDLL("dwmapi")
EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.EnumWindows.argtypes = [EnumProc, wintypes.LPARAM]
for name in ("IsWindowVisible", "IsIconic", "IsZoomed", "GetWindowTextLengthW"):
    getattr(user32, name).argtypes = [wintypes.HWND]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
MonitorProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                 ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)


class MonitorInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, MonitorProc, wintypes.LPARAM]
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MonitorInfo)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                         ctypes.c_void_p, wintypes.DWORD]

GWL_EXSTYLE = -20
# tool windows, click-through overlays and never-focused popups are not furniture
SKIP_STYLES = 0x00000080 | 0x00000020 | 0x08000000
DWMWA_EXTENDED_FRAME_BOUNDS, DWMWA_CLOAKED = 9, 14
DESKTOP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


MENU_EVENTS = ("<Button-3>",)
IMAGES_SHOW = True  # canvas images render in the see-through window


def already_running():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    already_running.handle = kernel32.CreateMutexW(None, False, "crib-roy-cat")
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def before_tk():
    try:
        # 2 = per monitor: real pixel positions even when screens are scaled differently
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


def make_transparent(root):
    """Return the background color that will be see-through and click-through."""
    clear = "#ff00ff"
    root.attributes("-transparentcolor", clear)
    return clear


def ui_scale(root):
    return root.winfo_fpixels("1i") / 96


def screens():
    """(monitor, work area without the taskbar) for each screen, primary first."""
    found = []

    def visit(monitor, _dc, _rect, _):
        info = MonitorInfo(cbSize=ctypes.sizeof(MonitorInfo))
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            pair = tuple((r.left, r.top, r.right, r.bottom)
                         for r in (info.rcMonitor, info.rcWork))
            found.insert(0 if info.dwFlags & 1 else len(found), pair)
        return True

    user32.EnumDisplayMonitors(None, None, MonitorProc(visit), 0)
    return found


def _usable(hwnd):
    if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    if not user32.GetWindowTextLengthW(hwnd):
        return False
    if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & SKIP_STYLES:
        return False
    owner = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    if owner.value == os.getpid():
        return False
    cloaked = wintypes.DWORD()  # hidden on another virtual desktop, etc.
    dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
    if cloaked.value:
        return False
    name = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, name, 64)
    return name.value not in DESKTOP_CLASSES


def windows():
    """(window, left, top, right, bottom, maximized) for each, front first."""
    found = []

    def visit(hwnd, _):
        if _usable(hwnd):
            rect = wintypes.RECT()
            # the visible frame, without the invisible resize border
            if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                            ctypes.byref(rect), ctypes.sizeof(rect)) == 0:
                found.append((hwnd, rect.left, rect.top, rect.right, rect.bottom,
                              bool(user32.IsZoomed(hwnd))))
        return True

    user32.EnumWindows(EnumProc(visit), 0)
    return found
