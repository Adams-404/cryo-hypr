#!/usr/bin/env python3
import json
import subprocess
import sys

ICON_MAP = {
    "brave": "",
    "chrome": "",
    "chromium": "",
    "firefox": "",
    "zen": "",
    "kitty": "",
    "alacritty": "",
    "foot": "",
    "wezterm": "",
    "ghostty": "󰊠",
    "vlc": "󰕼",
    "mpv": "",
    "nautilus": "",
    "thunar": "",
    "dolphin": "",
    "code": "󰨞",
    "cursor": "󰨞",
    "spotify": "",
    "discord": "",
    "vesktop": "",
    "slack": "",
    "telegram": "",
    "obs": "",
    "gimp": "",
    "pavucontrol": "",
    "obsidian": "󰠮",
    "steam": "",
}


def hyprctl_json(cmd):
    out = subprocess.check_output(["hyprctl", cmd, "-j"], text=True)
    return json.loads(out)


def get_minimized():
    clients = hyprctl_json("clients")
    items = [c for c in clients if c.get("workspace", {}).get("name") == "special:minimized"]
    items.sort(key=lambda c: c.get("address", ""))
    return items


def icon_for(cls):
    low = (cls or "").lower()
    for k, icon in ICON_MAP.items():
        if k in low:
            return icon
    return ""


def signal_waybar():
    subprocess.run(["pkill", "-SIGRTMIN+9", "waybar"], stderr=subprocess.DEVNULL)


def minimize_active():
    try:
        active = hyprctl_json("activewindow")
        addr = active.get("address")
    except Exception:
        addr = None
    if not addr:
        return
    subprocess.run(
        ["hyprctl", "eval", f'hl.dispatch(hl.dsp.window.move({{ address = "{addr}", workspace = "special:minimized" }}))'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    signal_waybar()


def restore_window(arg=None):
    minimized = get_minimized()
    if not minimized:
        signal_waybar()
        return

    target = None
    if arg is not None and arg.isdigit():
        idx = int(arg)
        if 0 <= idx < len(minimized):
            target = minimized[idx]
    elif arg is not None:
        target = next((c for c in minimized if c["address"] == arg), None)

    if target is None:
        target = minimized[0]

    active_ws = hyprctl_json("activeworkspace")["id"]
    addr = target["address"]
    subprocess.run(
        [
            "hyprctl",
            "eval",
            f'hl.dispatch(hl.dsp.window.move({{ address = "{addr}", workspace = {active_ws} }}))',
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["hyprctl", "eval", f'hl.dispatch(hl.dsp.focus({{ address = "{addr}" }}))'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    signal_waybar()


def print_status(slot=None):
    minimized = get_minimized()
    if slot is not None:
        idx = int(slot)
        if idx < len(minimized):
            c = minimized[idx]
            ic = icon_for(c.get("class", ""))
            title = c.get("title") or c.get("class") or "Window"
            print(json.dumps({"text": ic, "tooltip": f"{title}\nClick to restore", "class": "has-minimized"}))
        else:
            print(json.dumps({"text": "", "tooltip": "", "class": "empty"}))
        return

    if not minimized:
        print(json.dumps({"text": "", "tooltip": "", "class": "empty"}))
        return
    icons = " ".join(icon_for(c.get("class", "")) for c in minimized)
    titles = "\n".join(f"• {c.get('title') or c.get('class')}" for c in minimized)
    print(json.dumps({"text": icons, "tooltip": f"Minimized (click to restore):\n{titles}", "class": "has-minimized"}))


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    if action == "minimize":
        minimize_active()
    elif action == "restore":
        restore_window(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print_status(sys.argv[2] if len(sys.argv) > 2 else None)
