"""Regenerate the documentation screenshots.

Windows only, and needs Pillow (``pip install pillow``). Run from anywhere:

    python tools/screenshots.py

The images are captured with the Win32 ``PrintWindow`` API, which renders only
the application window - never the desktop or windows behind it - and then
cropped to the client area. A plain screen grab can leak whatever happens to be
on screen, so do not replace this with one.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if sys.platform != "win32":
    raise SystemExit("This script currently supports Windows only.")

try:
    from PIL import Image
except ImportError:
    raise SystemExit("Pillow is required: python -m pip install pillow")

from combinator import i18n  # noqa: E402
from combinator.core import LinearSpec, Mode  # noqa: E402
from combinator.gui.app import CombinatorApp  # noqa: E402
from combinator.gui.cartesian import CartesianDialog  # noqa: E402
from combinator.gui.multi_input import MultiInputDialog  # noqa: E402
from combinator.gui.preview import PreviewDialog  # noqa: E402

OUT = ROOT / "docs" / "screenshots"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


user32.GetWindowDC.restype = wintypes.HDC
user32.GetWindowDC.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleBitmap.restype = wintypes.HANDLE
gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.restype = wintypes.HANDLE
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
gdi32.GetDIBits.argtypes = [
    wintypes.HDC,
    wintypes.HANDLE,
    wintypes.UINT,
    wintypes.UINT,
    ctypes.c_void_p,
    ctypes.POINTER(BITMAPINFO),
    wintypes.UINT,
]
gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
gdi32.DeleteDC.argtypes = [wintypes.HDC]


def capture_window(widget) -> Image.Image:
    """Render *widget* into an image, ignoring whatever is on screen."""
    handle = widget.winfo_id()
    parent = user32.GetParent(handle)
    hwnd = parent or handle

    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width = rect.right - rect.left
    height = rect.bottom - rect.top

    client = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(client))
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    crop = (
        origin.x - rect.left,
        origin.y - rect.top,
        origin.x - rect.left + client.right,
        origin.y - rect.top + client.bottom,
    )

    window_dc = user32.GetWindowDC(hwnd)
    memory_dc = gdi32.CreateCompatibleDC(window_dc)
    bitmap = gdi32.CreateCompatibleBitmap(window_dc, width, height)
    gdi32.SelectObject(memory_dc, bitmap)
    try:
        if not user32.PrintWindow(hwnd, memory_dc, 2):  # PW_RENDERFULLCONTENT
            raise RuntimeError("PrintWindow failed")

        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height  # top-down
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = 0  # BI_RGB

        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(
            memory_dc, bitmap, 0, height, buffer, ctypes.byref(info), 0
        )
        return Image.frombuffer(
            "RGB", (width, height), buffer, "raw", "BGRX", 0, 1
        ).crop(crop)
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(hwnd, window_dc)


def save(widget, name: str) -> None:
    widget.update_idletasks()
    widget.update()
    image = capture_window(widget)
    image.save(OUT / name)
    print(f"{name}: {image.size[0]}x{image.size[1]}")


def make_app() -> CombinatorApp:
    app = CombinatorApp()
    app.elements = ["a", "e", "i", "o", "u"]
    app._refresh_elements()
    app.max_var.set(5)
    app.output_var.set("Combinator.txt")
    app.update()
    return app


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    i18n.setup("en")
    app = make_app()
    save(app, "main-en.png")

    app.destroy()
    i18n.setup("de")
    app = make_app()
    save(app, "main-de.png")

    i18n.setup("en")
    app.destroy()
    app = make_app()

    preview = PreviewDialog(
        app, LinearSpec(tuple(app.elements), Mode.ARRANGE_REPEAT, 1, 5)
    )
    save(preview, "preview.png")
    preview.destroy()

    cartesian = CartesianDialog(app)
    cartesian.left_elements = ["red", "green", "blue"]
    cartesian.left_path_var.set("colors.txt")
    cartesian.right_elements = ["S", "M", "L"]
    cartesian.right_path_var.set("sizes.txt")
    cartesian.output_var.set("products.txt")
    cartesian._update_preview()
    save(cartesian, "cartesian.png")
    cartesian.destroy()

    multi = MultiInputDialog(app)
    multi.text.insert("end", "abcdefghijklmnopqrstuvwxyzÄÖÜäöüß")
    save(multi, "multi-input.png")
    multi.destroy()

    app.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
