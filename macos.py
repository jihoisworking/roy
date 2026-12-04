"""macOS specifics. Of other windows, only positions are read, never contents."""
import ctypes
import fcntl
import os
import platform
from ctypes import c_bool, c_double, c_int, c_long, c_uint32, c_void_p
from pathlib import Path

MENU_EVENTS = ("<Button-2>", "<Button-3>", "<Control-Button-1>")
# Tk 8.6 leaves canvas images blank in a see-through window, but draws rectangles
IMAGES_SHOW = False


def _load(name):
    return ctypes.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


cf = _load("CoreFoundation")
cg = _load("CoreGraphics")
_load("AppKit")
objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")


class Point(ctypes.Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


class Rect(ctypes.Structure):
    _fields_ = [("x", c_double), ("y", c_double), ("width", c_double), ("height", c_double)]


def _declare(function, result, *arguments):
    function.restype, function.argtypes = result, list(arguments)


_declare(cf.CFArrayGetCount, c_long, c_void_p)
_declare(cf.CFArrayGetValueAtIndex, c_void_p, c_void_p, c_long)
_declare(cf.CFDictionaryGetValue, c_void_p, c_void_p, c_void_p)
_declare(cf.CFNumberGetValue, c_bool, c_void_p, c_long, c_void_p)
_declare(cf.CFRelease, None, c_void_p)
_declare(cg.CGWindowListCopyWindowInfo, c_void_p, c_uint32, c_uint32)
_declare(cg.CGRectMakeWithDictionaryRepresentation, c_bool, c_void_p, ctypes.POINTER(Rect))
_declare(objc.objc_getClass, c_void_p, ctypes.c_char_p)
_declare(objc.sel_registerName, c_void_p, ctypes.c_char_p)

ON_SCREEN_ONLY, NO_DESKTOP_ELEMENTS = 1, 16
CF_NUMBER_DOUBLE = 13


def _key(name):
    return c_void_p.in_dll(cg, name)


def _number(info, name):
    value = c_double()
    item = cf.CFDictionaryGetValue(info, _key(name))
    if item:
        cf.CFNumberGetValue(item, CF_NUMBER_DOUBLE, ctypes.byref(value))
    return value.value


def _send(target, selector, result=c_void_p, *arguments):
    """Call an Objective-C method. `arguments` are (type, value) pairs."""
    name = "objc_msgSend"
    # Intel Macs return large structures through a different entry point
    if result is Rect and platform.machine() == "x86_64":
        name = "objc_msgSend_stret"
    types = [c_void_p, c_void_p] + [kind for kind, _ in arguments]
    function = ctypes.CFUNCTYPE(result, *types)((name, objc))
    return function(target, objc.sel_registerName(selector),
                    *[value for _, value in arguments])


def already_running():
    already_running.handle = open(Path.home() / ".roy.lock", "w")
    try:
        fcntl.flock(already_running.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    return False


def before_tk():
    pass


def make_transparent(root):
    root.attributes("-transparent", True)
    return "systemTransparent"


def ui_scale(root):
    return 1.0  # macOS already works in points and handles Retina itself


def screens():
    """(monitor, work area without menu bar and Dock) for each, main first."""
    array = _send(objc.objc_getClass(b"NSScreen"), b"screens")
    found, height = [], None
    for i in range(_send(array, b"count", c_long)):
        screen = _send(array, b"objectAtIndex:", c_void_p, (c_long, i))
        full = _send(screen, b"frame", Rect)
        height = height or full.height  # the first screen anchors both systems
        pair = []
        for r in (full, _send(screen, b"visibleFrame", Rect)):
            # AppKit measures upwards from the main screen's bottom, Tk downwards
            top = height - (r.y + r.height)
            pair.append((int(r.x), int(top), int(r.x + r.width), int(top + r.height)))
        found.append(tuple(pair))
    return found


def windows():
    """(window, left, top, right, bottom, maximized) for each, front first."""
    infos = cg.CGWindowListCopyWindowInfo(ON_SCREEN_ONLY | NO_DESKTOP_ELEMENTS, 0)
    if not infos:
        return []
    _declare(cg.CGMainDisplayID, c_uint32)
    _declare(cg.CGDisplayBounds, Rect, c_uint32)
    screen = cg.CGDisplayBounds(cg.CGMainDisplayID())
    found = []
    try:
        for i in range(cf.CFArrayGetCount(infos)):
            info = cf.CFArrayGetValueAtIndex(infos, i)
            # 0 is where ordinary app windows live, 3 is "always on top" ones
            if (_number(info, "kCGWindowLayer") not in (0, 3)
                    or _number(info, "kCGWindowOwnerPID") == os.getpid()
                    or _number(info, "kCGWindowAlpha") == 0):
                continue
            rect = Rect()
            bounds = cf.CFDictionaryGetValue(info, _key("kCGWindowBounds"))
            if not bounds or not cg.CGRectMakeWithDictionaryRepresentation(bounds, ctypes.byref(rect)):
                continue
            if rect.width < 100 or rect.height < 50:
                continue
            maximized = rect.width >= screen.width and rect.height >= screen.height * 0.85
            found.append((int(_number(info, "kCGWindowNumber")), int(rect.x), int(rect.y),
                          int(rect.x + rect.width), int(rect.y + rect.height), maximized))
    finally:
        cf.CFRelease(infos)
    return found
