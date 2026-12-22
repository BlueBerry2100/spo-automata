"""Палитра и оформление элементов Tkinter."""

import sys
import tkinter as tk
from tkinter import ttk


INK = "#17372d"
BORDER = "#c5ded2"
START_OUTLINE = "#1559ad"
SIDEBAR = "#e9f6ef"
PANEL = "#ffffff"
START = "#bde2fc"
ACTIVE = "#c7f3dd"
GREEN = "#18734c"
MUTED = "#4d6b60"


def rounded_pixels(fill, outline, backdrop):
    colors = [tuple(bytes.fromhex(color[1:])) for color in (fill, outline, backdrop)]
    pixels = []
    for y in range(17):
        row = []
        for x in range(17):
            coverage = [0, 0, 0]
            for dy in (.125, .375, .625, .875):
                for dx in (.125, .375, .625, .875):
                    px, py = x + dx, y + dy
                    corner_x = max(0, 7 - px, px - 10)
                    corner_y = max(0, 7 - py, py - 10)
                    distance = corner_x ** 2 + corner_y ** 2
                    coverage[0 if distance <= 36 else 1 if distance <= 49 else 2] += 1
            rgb = tuple(round(sum(weight * color[i] for weight, color in zip(coverage, colors)) / 16)
                        for i in range(3))
            row.append("#%02x%02x%02x" % rgb)
        pixels.append("{" + " ".join(row) + "}")
    return " ".join(pixels)


def configure_styles(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("Side.TFrame", background=SIDEBAR)
    style.configure("Title.TLabel", background=PANEL, foreground=INK,
                    font=("Segoe UI", 15, "bold"))
    style.configure("Side.TLabel", background=SIDEBAR, foreground=INK,
                    font=("Segoe UI", 10, "bold"))
    style.configure("Detail.TLabel", background=PANEL, foreground=MUTED,
                    font=("Segoe UI", 10))
    style.configure("Side.TRadiobutton", background=SIDEBAR,
                    foreground=INK, font=("Segoe UI", 10), padding=(0, 4))
    style.map("Side.TRadiobutton", background=[("active", SIDEBAR)])
    style.configure("Action.TButton", background=PANEL, foreground=GREEN,
                    bordercolor=BORDER, padding=(9, 8), font=("Segoe UI", 10, "bold"))
    style.map("Action.TButton", background=[("pressed", "#d5edde"), ("active", "#edf8f1")])
    style.configure("Build.TButton", background=GREEN, foreground="white",
                    bordercolor=GREEN, padding=(9, 8), font=("Segoe UI", 10, "bold"))
    style.map("Build.TButton", background=[("pressed", "#12563a"), ("active", "#24855b")])
    style.configure("Rounded.TEntry", foreground=INK, fieldbackground=PANEL,
                    padding=(9, 6))
    images = []
    for widget, normal, hover, outline, backdrop in (
        ("Action.TButton", PANEL, "#edf8f1", BORDER, PANEL),
        ("Sidebar.Action.TButton", PANEL, "#dff2e7", BORDER, SIDEBAR),
        ("Build.TButton", GREEN, "#24855b", GREEN, SIDEBAR),
        ("Rounded.TEntry", PANEL, PANEL, BORDER, SIDEBAR),
    ):
        round_style(root, style, images, widget, normal, hover, outline, backdrop)
    style.configure("Steps.Treeview", rowheight=29, background=PANEL,
                    fieldbackground=PANEL, foreground=INK, bordercolor=BORDER,
                    font=("Segoe UI", 10))
    style.configure("Steps.Treeview.Heading", background="#e1f0e8", foreground=INK,
                    font=("Segoe UI", 10, "bold"), padding=(4, 6))
    style.map("Steps.Treeview.Heading", background=[("active", "#e1f0e8")])
    return images


def round_style(root, style, images, widget, normal, hover, outline, backdrop):
    def rounded(fill):
        image = tk.PhotoImage(master=root, width=17, height=17)
        image.put(rounded_pixels(fill, outline, backdrop))
        images.append(image)
        return image

    name = widget.rsplit(".", 1)[0] + ".rounded"
    normal_image, hover_image = rounded(normal), rounded(hover)
    style.element_create(name, "image", normal_image, ("pressed", hover_image),
                         ("active", hover_image), ("focus", hover_image),
                         border=8, padding=0, sticky="nsew")
    if widget.endswith("TEntry"):
        content = ("Entry.padding", {"sticky": "nsew", "children": [
            ("Entry.textarea", {"sticky": "nsew"}),
        ]})
    else:
        content = ("Button.padding", {"sticky": "nsew", "children": [
            ("Button.label", {"sticky": "nsew"}),
        ]})
    style.layout(widget, [(name, {"sticky": "nsew"}), content])


def hide_caption_icon(window):
    if sys.platform != "win32":
        return None

    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
    user32.GetAncestor.restype = wintypes.HWND
    user32.CreateIcon.argtypes = (
        wintypes.HINSTANCE, ctypes.c_int, ctypes.c_int, wintypes.BYTE, wintypes.BYTE,
        ctypes.POINTER(wintypes.BYTE), ctypes.POINTER(wintypes.BYTE),
    )
    user32.CreateIcon.restype = wintypes.HICON
    user32.SendMessageW.argtypes = (
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    )
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.DestroyIcon.argtypes = (wintypes.HICON,)
    user32.DestroyIcon.restype = wintypes.BOOL

    window.update_idletasks()
    hwnd = user32.GetAncestor(window.winfo_id(), 2)  # GA_ROOT
    if not hwnd:
        return None
    # A monochrome AND mask of ones and XOR mask of zeros preserves the background.
    bitmap = wintypes.BYTE * 32
    icon = user32.CreateIcon(None, 16, 16, 1, 1, bitmap(*([255] * 32)), bitmap())
    if not icon:
        return None
    user32.SendMessageW(hwnd, 0x0080, 0, icon)  # WM_SETICON, ICON_SMALL
    return lambda: user32.DestroyIcon(icon)
