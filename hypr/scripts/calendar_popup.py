#!/usr/bin/env python3
import os
import re
import signal
import sys
from datetime import date

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

PID_FILE = os.path.expanduser("~/.cache/calendar_popup.pid")
COLORS_CSS = os.path.expanduser("~/.config/waybar/colors.css")


def toggle_existing():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                pid = int(f.read().strip())
            if pid != os.getpid():
                os.kill(pid, signal.SIGTERM)
                return True
        except (ValueError, ProcessLookupError, PermissionError):
            pass
        try:
            os.remove(PID_FILE)
        except OSError:
            pass
    return False


def load_theme_colors():
    defaults = {
        "bg_color": "rgba(26, 27, 38, 0.78)",
        "accent_color": "#7aa2f7",
        "accent_alpha": "rgba(122, 162, 247, 0.22)",
        "border_color": "rgba(122, 162, 247, 0.55)",
        "text_color": "#c0caf5",
        "text_muted": "#787c99",
    }
    if not os.path.exists(COLORS_CSS):
        return defaults
    try:
        with open(COLORS_CSS, "r") as f:
            content = f.read()
        for key in defaults:
            m = re.search(rf"@define-color\s+{key}\s+([^;]+);", content)
            if m:
                defaults[key] = m.group(1).strip()
    except OSError:
        pass
    return defaults


class CalendarPopup(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.closing = False
        self.anim_step = 0
        self.anim_total = 12
        self.start_margin = 8
        self.target_margin = 54

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "calendar-popup")
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, self.start_margin)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)

        self.set_decorated(False)
        self.set_resizable(False)
        self.set_app_paintable(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        self.set_opacity(0.0)
        self.apply_css()
        self.build_ui()

        self.connect("key-press-event", self.on_key_press)
        self.connect("focus-out-event", self.on_focus_out)
        self.connect("destroy", self.cleanup)

        signal.signal(signal.SIGTERM, lambda *_: self.animate_close())

        self.show_all()
        GLib.timeout_add(14, self.animate_open_step)

    def apply_css(self):
        c = load_theme_colors()
        css = f"""
        window {{
            background-color: transparent;
        }}
        .cal-card {{
            background-color: {c['bg_color']};
            border: 1px solid {c['border_color']};
            border-radius: 16px;
            padding: 14px 16px;
            color: {c['text_color']};
            font-family: "JetBrains Mono", sans-serif;
        }}
        .cal-today-title {{
            color: {c['accent_color']};
            font-size: 15px;
            font-weight: 800;
        }}
        .cal-sub-title {{
            color: {c['text_muted']};
            font-size: 11px;
            font-weight: 600;
            margin-bottom: 8px;
        }}
        .cal-nav-btn {{
            background-color: {c['accent_alpha']};
            color: {c['text_color']};
            border: 1px solid {c['border_color']};
            border-radius: 8px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 700;
        }}
        .cal-nav-btn:hover {{
            background-color: {c['accent_color']};
            color: #1a1b26;
        }}
        calendar {{
            background-color: transparent;
            color: {c['text_color']};
            border: none;
            font-size: 12px;
            padding: 4px;
        }}
        calendar:selected {{
            background-color: {c['accent_color']};
            color: #1a1b26;
            border-radius: 8px;
            font-weight: 800;
        }}
        calendar.header {{
            color: {c['accent_color']};
            font-weight: 700;
        }}
        calendar.button {{
            color: {c['accent_color']};
        }}
        calendar.highlight {{
            color: {c['accent_color']};
            font-weight: 700;
        }}
        calendar:indeterminate {{
            color: {c['text_muted']};
        }}
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def build_ui(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.get_style_context().add_class("cal-card")

        today = date.today()
        header = Gtk.Label(label=today.strftime("%A, %B %d, %Y"))
        header.set_xalign(0.0)
        header.get_style_context().add_class("cal-today-title")
        card.pack_start(header, False, False, 0)

        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        prev_btn = Gtk.Button(label="‹ Prev")
        today_btn = Gtk.Button(label="Today")
        next_btn = Gtk.Button(label="Next ›")
        for b in (prev_btn, today_btn, next_btn):
            b.get_style_context().add_class("cal-nav-btn")
            b.set_can_focus(False)
        nav.pack_start(prev_btn, True, True, 0)
        nav.pack_start(today_btn, True, True, 0)
        nav.pack_start(next_btn, True, True, 0)
        card.pack_start(nav, False, False, 4)

        self.cal = Gtk.Calendar()
        self.cal.set_display_options(
            Gtk.CalendarDisplayOptions.SHOW_HEADING
            | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES
            | Gtk.CalendarDisplayOptions.SHOW_WEEK_NUMBERS
        )
        card.pack_start(self.cal, True, True, 0)

        prev_btn.connect("clicked", lambda *_: self.shift_month(-1))
        next_btn.connect("clicked", lambda *_: self.shift_month(1))
        today_btn.connect("clicked", lambda *_: self.jump_today())

        self.add(card)

    def shift_month(self, delta):
        year, month, day = self.cal.get_date()
        month += delta
        if month < 0:
            month = 11
            year -= 1
        elif month > 11:
            month = 0
            year += 1
        self.cal.select_month(month, year)

    def jump_today(self):
        t = date.today()
        self.cal.select_month(t.month - 1, t.year)
        self.cal.select_day(t.day)

    def animate_open_step(self):
        if self.closing:
            return False
        self.anim_step += 1
        t = min(1.0, self.anim_step / self.anim_total)
        # easeOutCubic
        eased = 1.0 - (1.0 - t) ** 3
        margin = int(self.start_margin + (self.target_margin - self.start_margin) * eased)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, margin)
        self.set_opacity(eased)
        return self.anim_step < self.anim_total

    def animate_close(self):
        if self.closing:
            return
        self.closing = True
        self.anim_step = 0
        GLib.timeout_add(12, self.animate_close_step)

    def animate_close_step(self):
        self.anim_step += 1
        t = min(1.0, self.anim_step / 8)
        eased = 1.0 - t
        margin = int(self.start_margin + (self.target_margin - self.start_margin) * eased)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, margin)
        self.set_opacity(eased)
        if self.anim_step >= 8:
            Gtk.main_quit()
            return False
        return True

    def on_key_press(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.animate_close()
            return True
        return False

    def on_focus_out(self, _widget, _event):
        if self.anim_step >= 4:
            self.animate_close()
        return False

    def cleanup(self, *_args):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
        except OSError:
            pass


def main():
    if toggle_existing():
        return
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))
    CalendarPopup()
    Gtk.main()


if __name__ == "__main__":
    main()
