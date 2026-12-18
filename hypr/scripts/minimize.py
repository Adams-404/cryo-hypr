#!/usr/bin/env python3
import json
import os
import subprocess
import sys

ICON_MAP = {
    "brave": "",
    "chrome": "",
    "firefox": "",
    "kitty": "",
    "alacritty": "",
    "foot": "",
    "vlc": "󰕼",
    "nautilus": "",
    "org.gnome.nautilus": "",
    "code": "󰨞",
    "spotify": "",
    "discord": "",
}


def hyprctl_json(cmd):
    out = subprocess.check_output(["hyprctl", cmd, "-j"], text=True)
    return json.loads(out)


def get_minimized():
    clients = hyprctl_json("clients")
    return [c for c in clients if c.get("workspace", {}).get("name") == "special:minimized"]


def icon_for(cls):
    low = (cls or "").lower()
    for k, icon in ICON_MAP.items():
        if k in low:
            return icon
    return ""


def signal_waybar():
    subprocess.run(["pkill", "-SIGRTMIN+9", "waybar"], stderr=subprocess.DEVNULL)


def minimize_active():
    subprocess.run(
        ["hyprctl", "eval", 'hl.dispatch(hl.dsp.window.move({ workspace = "special:minimized" }))'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    signal_waybar()


def restore_window(address=None):
    minimized = get_minimized()
    if not minimized:
        signal_waybar()
        return

    if address is None:
        if len(minimized) == 1:
            target = minimized[0]
        else:
            # Let user pick if multiple windows are minimized
            lines = []
            for c in minimized:
                ic = icon_for(c.get("class", ""))
                title = (c.get("title") or c.get("class") or "Window")[:48]
                lines.append(f"{ic}  {title}  [{c['address']}]")
            proc = subprocess.run(
                ["wofi", "--dmenu", "--prompt", "Restore minimized window...", "--width", "460", "--height", "260"],
                input="\n".join(lines),
                text=True,
                capture_output=True,
            )
            chosen = proc.stdout.strip()
            if not chosen or "[" not in chosen:
                return
            addr = chosen.rsplit("[", 1)[-1].rstrip("]")
            target = next((c for c in minimized if c["address"] == addr), minimized[0])
    else:
        target = next((c for c in minimized if c["address"] == address), minimized[0])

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


def print_status():
    minimized = get_minimized()
    if not minimized:
        print(json.dumps({"text": "", "tooltip": "", "class": "empty"}))
        return
    icons = " ".join(icon_for(c.get("class", "")) for c in minimized)
    titles = "\n".join(f"• {c.get('title') or c.get('class')}" for c in minimized)
    print(
        json.dumps(
            {
                "text": icons,
                "tooltip": f"Minimized (click to restore):\n{titles}",
                "class": "has-minimized",
            }
        )
    )


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    if action == "minimize":
        minimize_active()
    elif action == "restore":
        restore_window(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print_status()
