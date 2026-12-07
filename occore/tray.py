"""System tray icon (optional). Needs pystray + Pillow (apt: python3-pystray); without
them `available` is False and the app behaves as before."""
import os
import queue
import threading

# On X11 the plain (XEmbed) tray backend shows in every panel, including LXQt's; the
# AppIndicator backend pystray prefers needs a separate StatusNotifier host.
if os.environ.get("XDG_SESSION_TYPE") == "x11":
    os.environ.setdefault("PYSTRAY_BACKEND", "xorg")

try:
    import pystray
    from PIL import Image, ImageDraw
except Exception:  # ImportError, or a backend that cannot start
    pystray = None


def _icon_image():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, 61, 61), radius=10, fill="#101418", outline="#7CFC9A", width=3)
    d.line((14, 22, 28, 32, 14, 42), fill="#7CFC9A", width=5)   # ">"
    d.line((32, 44, 50, 44), fill="#e0b040", width=5)           # "_"
    return img


def _xorg_icon_class():
    """pystray's plain X11 backend never asks X for mouse events and has no menu, so
    clicks on the icon are lost. This adds the missing event mask, left click = default
    action, right click = report the pointer position (the Tk side draws the menu)."""
    from pystray import _xorg
    import Xlib.X

    class XIcon(_xorg.Icon):
        on_menu = None

        def _create_window(self):
            window = super()._create_window()
            window.change_attributes(event_mask=Xlib.X.ExposureMask | Xlib.X.StructureNotifyMask
                                     | Xlib.X.ButtonPressMask)
            self._display.flush()
            return window

        def _on_button_press(self, event):
            if event.detail == 1:
                self.on_menu and self.on_menu("show")
            elif event.detail == 3:
                self.on_menu and self.on_menu(("menu", event.root_x, event.root_y))

    return XIcon


class Tray:
    """Events ("toggle", "show", "quit", ("menu", x, y)) arrive on .events; the Tk side polls it, because pystray
    calls back on its own thread and Tk must only be touched from the main thread."""

    def __init__(self):
        self.events = queue.SimpleQueue()
        self.icon = None
        self.available = False
        if pystray is None:
            return
        try:
            menu = pystray.Menu(
                pystray.MenuItem("Show / hide", lambda *_: self.events.put("toggle"), default=True),
                pystray.MenuItem("Quit", lambda *_: self.events.put("quit")))
            cls = pystray.Icon
            if os.environ.get("PYSTRAY_BACKEND") == "xorg":
                cls = _xorg_icon_class()
            self.icon = cls("overlayconsole", _icon_image(), "OverlayConsole", menu)
            self.icon.on_menu = self.events.put   # only the patched X11 icon uses this
            threading.Thread(target=self.icon.run, daemon=True).start()  # daemon: never blocks exit
            self.available = True
        except Exception:
            self.icon = None

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
