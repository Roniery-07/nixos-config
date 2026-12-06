#!/usr/bin/env python3
"""Waybar-styled GTK3 Layer-Shell audio popup for Hyprland + PipeWire."""

import json
import os
import signal
import subprocess
import sys

# Clear LD_PRELOAD immediately so child commands (pactl, hyprctl) don't inherit it.
# libgtk-layer-shell.so is already preloaded into this Python process.
os.environ.pop("LD_PRELOAD", None)

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango

POPUP_WIDTH = 340
BAR_OFFSET_TOP = 42  # Waybar: 6px margin-top + 28px height + 2px border + 6px gap
EDGE_PADDING = 10

PID_FILE = os.path.join(
    os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-audio-popup.pid"
)

CSS = """
window.audio-backdrop {
    background-color: transparent;
}

.audio-card {
    background-color: rgba(20, 22, 27, 0.96);
    color: #e6dfd3;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    padding: 12px;
    font-family: "JetBrainsMono Nerd Font", "Font Awesome 6 Free", sans-serif;
    font-size: 12px;
}

.tab-bar {
    background-color: rgba(255, 255, 255, 0.05);
    border-radius: 7px;
    padding: 3px;
}

.tab-btn {
    background-image: none;
    background-color: transparent;
    color: rgba(230, 223, 211, 0.55);
    border: none;
    border-radius: 5px;
    box-shadow: none;
    padding: 5px 8px;
    font-size: 11px;
    font-weight: 600;
    transition: background-color 150ms ease, color 150ms ease;
}

.tab-btn:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: #e6dfd3;
}

.tab-btn.active {
    background-color: rgba(125, 207, 255, 0.16);
    color: #7dcfff;
}

.section-title {
    color: rgba(230, 223, 211, 0.45);
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.8px;
    margin-top: 2px;
}

.volume-box {
    background-color: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 8px;
    padding: 8px 10px;
}

.mute-btn {
    background-image: none;
    background-color: transparent;
    color: #7dcfff;
    border: none;
    border-radius: 6px;
    box-shadow: none;
    padding: 4px 7px;
    min-width: 28px;
    min-height: 28px;
    font-size: 14px;
    transition: background-color 150ms ease, color 150ms ease;
}

.mute-btn:hover {
    background-color: rgba(255, 255, 255, 0.08);
}

.mute-btn.muted {
    color: #f7768e;
}

.vol-percent {
    color: #e6dfd3;
    font-size: 11px;
    font-weight: 600;
    min-width: 34px;
}

.vol-percent.muted {
    color: rgba(230, 223, 211, 0.40);
}

scale.vol-slider {
    padding: 6px 2px;
}

scale.vol-slider trough {
    background-color: rgba(255, 255, 255, 0.12);
    border-radius: 999px;
    min-height: 5px;
    border: none;
}

scale.vol-slider highlight {
    background-color: #7dcfff;
    border-radius: 999px;
    min-height: 5px;
    border: none;
}

scale.vol-slider.muted highlight {
    background-color: rgba(247, 118, 142, 0.65);
}

scale.vol-slider slider {
    background-image: none;
    background-color: #e6dfd3;
    border: 2px solid #7dcfff;
    border-radius: 999px;
    min-width: 12px;
    min-height: 12px;
    margin: -5px 0;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
}

scale.vol-slider.muted slider {
    border-color: #f7768e;
    background-color: rgba(230, 223, 211, 0.7);
}

.device-btn {
    background-image: none;
    background-color: transparent;
    color: rgba(230, 223, 211, 0.80);
    border: 1px solid transparent;
    border-radius: 7px;
    box-shadow: none;
    padding: 7px 10px;
    font-size: 11px;
    transition: background-color 150ms ease, color 150ms ease;
}

.device-btn:hover {
    background-color: rgba(255, 255, 255, 0.08);
    color: #e6dfd3;
}

.device-btn.active {
    background-color: rgba(125, 207, 255, 0.12);
    border-color: rgba(125, 207, 255, 0.28);
    color: #e6dfd3;
}

.device-dot {
    color: rgba(230, 223, 211, 0.25);
    font-size: 11px;
}

.device-btn.active .device-dot {
    color: #7dcfff;
}

.device-icon {
    color: rgba(230, 223, 211, 0.60);
    font-size: 13px;
    min-width: 16px;
}

.device-btn.active .device-icon {
    color: #7dcfff;
}

.app-row {
    background-color: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 8px;
    padding: 8px 10px;
}

.app-name {
    color: #e6dfd3;
    font-size: 11px;
    font-weight: 600;
}

.app-media {
    color: rgba(230, 223, 211, 0.45);
    font-size: 10px;
}

.empty-label {
    color: rgba(230, 223, 211, 0.45);
    font-size: 11px;
    padding: 18px 8px;
}

scrolledwindow {
    background-color: transparent;
}
"""


def toggle_existing_instance() -> bool:
    """If another popup instance is running, terminate it and return True."""
    if not os.path.exists(PID_FILE):
        return False
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            old_pid = int(f.read().strip())
        cmdline_path = f"/proc/{old_pid}/cmdline"
        if os.path.exists(cmdline_path):
            with open(cmdline_path, "rb") as f:
                cmdline = f.read().decode("utf-8", errors="ignore")
            if "audio-popup.py" in cmdline:
                os.kill(old_pid, signal.SIGTERM)
                try:
                    os.remove(PID_FILE)
                except OSError:
                    pass
                return True
    except (ValueError, ProcessLookupError, PermissionError, OSError):
        pass
    try:
        os.remove(PID_FILE)
    except OSError:
        pass
    return False


def write_pid() -> None:
    try:
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def remove_pid() -> None:
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass


def run_cmd(args: list[str]) -> str:
    try:
        res = subprocess.run(
            args, capture_output=True, text=True, timeout=2, check=False
        )
        return res.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return ""


def run_cmd_async(args: list[str]) -> None:
    try:
        subprocess.Popen(
            args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except OSError:
        pass


def pactl_json(*args: str):
    out = run_cmd(["pactl", "--format=json", *args])
    if not out:
        return []
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return []


def parse_volume(vol_obj) -> int:
    if not isinstance(vol_obj, dict) or not vol_obj:
        return 0
    vals = []
    for ch in vol_obj.values():
        if isinstance(ch, dict) and "value_percent" in ch:
            raw = str(ch["value_percent"]).strip().rstrip("%")
            try:
                vals.append(int(raw))
            except ValueError:
                pass
    if not vals:
        return 0
    return max(0, min(100, round(sum(vals) / len(vals))))


def sink_icon(sink: dict) -> str:
    haystack = " ".join(
        [
            str(sink.get("name", "")),
            str(sink.get("description", "")),
            str(sink.get("active_port", "")),
        ]
    ).lower()
    if "bluez" in haystack or "bluetooth" in haystack:
        return "󰂯"
    if "headset" in haystack:
        return "󰋎"
    if "headphone" in haystack:
        return ""
    if "hdmi" in haystack or "displayport" in haystack:
        return "󰍹"
    return ""


def volume_icon(vol: int, muted: bool, is_input: bool = False) -> str:
    if is_input:
        return "" if muted else ""
    if muted or vol == 0:
        return "󰝟"
    if vol < 35:
        return ""
    if vol < 70:
        return ""
    return ""


def get_popup_x() -> int | None:
    """Calculate horizontal offset to center popup below cursor on active Hyprland monitor."""
    cursor_raw = run_cmd(["hyprctl", "-j", "cursorpos"])
    monitors_raw = run_cmd(["hyprctl", "-j", "monitors"])
    if not cursor_raw or not monitors_raw:
        return None
    try:
        cursor = json.loads(cursor_raw)
        monitors = json.loads(monitors_raw)
        cx = float(cursor["x"])
        cy = float(cursor["y"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None

    target = None
    for mon in monitors:
        scale = float(mon.get("scale", 1.0)) or 1.0
        transform = int(mon.get("transform", 0))
        mw = float(mon["height"] if transform in (1, 3) else mon["width"]) / scale
        mh = float(mon["width"] if transform in (1, 3) else mon["height"]) / scale
        mx = float(mon.get("x", 0))
        my = float(mon.get("y", 0))
        if mx <= cx <= mx + mw and my <= cy <= my + mh:
            target = (mx, mw)
            break

    if target is None:
        for mon in monitors:
            if mon.get("focused"):
                scale = float(mon.get("scale", 1.0)) or 1.0
                transform = int(mon.get("transform", 0))
                mw = float(mon["height"] if transform in (1, 3) else mon["width"]) / scale
                target = (float(mon.get("x", 0)), mw)
                break

    if target is None:
        return None

    mx, mw = target
    rel_x = cx - mx
    desired = int(rel_x - POPUP_WIDTH / 2)
    max_x = max(EDGE_PADDING, int(mw - POPUP_WIDTH - EDGE_PADDING))
    return max(EDGE_PADDING, min(desired, max_x))


class AudioPopup(Gtk.Window):
    def __init__(self, initial_tab: str = "output") -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._updating = False
        self._pending_timers: dict[str, int] = {}
        self._pending_values: dict[str, int] = {}
        self._active_tab = (
            initial_tab if initial_tab in ("output", "input", "apps") else "output"
        )

        self._setup_layer_shell()
        self._setup_css()
        self._build_ui()
        self._switch_tab(self._active_tab)

    def _setup_layer_shell(self) -> None:
        self.set_decorated(False)
        self.set_resizable(False)
        self.get_style_context().add_class("audio-backdrop")

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "waybar-audio-popup")
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)

        for edge in (
            GtkLayerShell.Edge.TOP,
            GtkLayerShell.Edge.BOTTOM,
            GtkLayerShell.Edge.LEFT,
            GtkLayerShell.Edge.RIGHT,
        ):
            GtkLayerShell.set_anchor(self, edge, True)

        self.connect("key-press-event", self._on_key_press)
        self.connect("destroy", lambda *_: Gtk.main_quit())

    def _setup_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _build_ui(self) -> None:
        backdrop = Gtk.EventBox()
        backdrop.set_visible_window(False)
        backdrop.connect("button-press-event", self._on_backdrop_click)
        self.add(backdrop)

        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        backdrop.add(container)

        card_ev = Gtk.EventBox()
        card_ev.set_visible_window(False)
        card_ev.set_valign(Gtk.Align.START)
        card_ev.set_margin_top(BAR_OFFSET_TOP)

        popup_x = get_popup_x()
        if popup_x is not None:
            card_ev.set_halign(Gtk.Align.START)
            card_ev.set_margin_start(popup_x)
        else:
            card_ev.set_halign(Gtk.Align.END)
            card_ev.set_margin_end(100)

        card_ev.connect("button-press-event", lambda *_: True)
        container.pack_start(card_ev, False, False, 0)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.set_size_request(POPUP_WIDTH, -1)
        card.get_style_context().add_class("audio-card")
        card_ev.add(card)

        # Tab bar
        tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        tab_bar.set_homogeneous(True)
        tab_bar.get_style_context().add_class("tab-bar")
        card.pack_start(tab_bar, False, False, 0)

        self._tab_buttons: dict[str, Gtk.Button] = {}
        for key, label in (
            ("output", "  Output"),
            ("input", "  Input"),
            ("apps", "󰓃  Apps"),
        ):
            btn = Gtk.Button(label=label)
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.set_can_focus(False)
            btn.get_style_context().add_class("tab-btn")
            btn.connect("clicked", lambda _b, k=key: self._switch_tab(k))
            tab_bar.pack_start(btn, True, True, 0)
            self._tab_buttons[key] = btn

        # Dynamic content area
        self._content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.pack_start(self._content_box, True, True, 0)

    def _on_backdrop_click(self, _widget, _event) -> bool:
        self.close()
        return True

    def _on_key_press(self, _widget, event) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.close()
            return True
        if event.keyval == Gdk.KEY_1:
            self._switch_tab("output")
            return True
        if event.keyval == Gdk.KEY_2:
            self._switch_tab("input")
            return True
        if event.keyval == Gdk.KEY_3:
            self._switch_tab("apps")
            return True
        return False

    def _switch_tab(self, tab: str) -> None:
        self._active_tab = tab
        for key, btn in self._tab_buttons.items():
            ctx = btn.get_style_context()
            if key == tab:
                ctx.add_class("active")
            else:
                ctx.remove_class("active")
        self._refresh_content()

    def _clear_content(self) -> None:
        for child in self._content_box.get_children():
            self._content_box.remove(child)

    def _schedule_volume(self, timer_key: str, cmd_builder, value: int) -> None:
        self._pending_values[timer_key] = value
        if timer_key in self._pending_timers:
            return

        def _flush() -> bool:
            self._pending_timers.pop(timer_key, None)
            val = self._pending_values.pop(timer_key, None)
            if val is not None:
                run_cmd_async(cmd_builder(val))
            return False

        self._pending_timers[timer_key] = GLib.timeout_add(25, _flush)

    def _build_volume_control(
        self,
        vol: int,
        muted: bool,
        is_input: bool,
        timer_key: str,
        on_set_vol,
        on_toggle_mute,
    ) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.get_style_context().add_class("volume-box")

        mute_btn = Gtk.Button(label=volume_icon(vol, muted, is_input))
        mute_btn.set_relief(Gtk.ReliefStyle.NONE)
        mute_btn.set_can_focus(False)
        mute_btn.get_style_context().add_class("mute-btn")
        if muted:
            mute_btn.get_style_context().add_class("muted")

        slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        slider.set_draw_value(False)
        slider.set_hexpand(True)
        slider.get_style_context().add_class("vol-slider")
        if muted:
            slider.get_style_context().add_class("muted")

        pct_lbl = Gtk.Label(label=f"{vol}%")
        pct_lbl.set_xalign(1.0)
        pct_lbl.get_style_context().add_class("vol-percent")
        if muted:
            pct_lbl.get_style_context().add_class("muted")

        self._updating = True
        slider.set_value(vol)
        self._updating = False

        state = {"muted": muted}

        def _on_slider_change(scale: Gtk.Scale) -> None:
            if self._updating:
                return
            v = int(round(scale.get_value()))
            pct_lbl.set_text(f"{v}%")
            mute_btn.set_label(volume_icon(v, state["muted"], is_input))
            self._schedule_volume(timer_key, on_set_vol, v)

        def _on_mute_click(_btn: Gtk.Button) -> None:
            state["muted"] = not state["muted"]
            on_toggle_mute()
            v = int(round(slider.get_value()))
            mute_btn.set_label(volume_icon(v, state["muted"], is_input))
            for widget in (mute_btn, slider, pct_lbl):
                ctx = widget.get_style_context()
                if state["muted"]:
                    ctx.add_class("muted")
                else:
                    ctx.remove_class("muted")

        slider.connect("value-changed", _on_slider_change)
        mute_btn.connect("clicked", _on_mute_click)

        row.pack_start(mute_btn, False, False, 0)
        row.pack_start(slider, True, True, 0)
        row.pack_start(pct_lbl, False, False, 0)
        return row

    def _build_device_list(
        self, devices: list[dict], default_name: str, is_input: bool
    ) -> Gtk.Widget:
        list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        if not devices:
            empty = Gtk.Label(label="No devices found")
            empty.get_style_context().add_class("empty-label")
            list_box.pack_start(empty, False, False, 0)
            return list_box

        for dev in devices:
            name = dev.get("name", "")
            desc = (
                dev.get("description")
                or dev.get("properties", {}).get("node.description")
                or name
            )
            is_default = name == default_name

            btn = Gtk.Button()
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.set_can_focus(False)
            btn.get_style_context().add_class("device-btn")
            if is_default:
                btn.get_style_context().add_class("active")

            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            btn.add(inner)

            icon_lbl = Gtk.Label(label="" if is_input else sink_icon(dev))
            icon_lbl.get_style_context().add_class("device-icon")
            inner.pack_start(icon_lbl, False, False, 0)

            name_lbl = Gtk.Label(label=desc)
            name_lbl.set_xalign(0.0)
            name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            name_lbl.set_max_width_chars(30)
            inner.pack_start(name_lbl, True, True, 0)

            dot_lbl = Gtk.Label(label="●" if is_default else "○")
            dot_lbl.get_style_context().add_class("device-dot")
            inner.pack_end(dot_lbl, False, False, 0)

            def _on_select(_b, target_name=name):
                if is_input:
                    run_cmd(["pactl", "set-default-source", target_name])
                else:
                    run_cmd(["pactl", "set-default-sink", target_name])
                    for si in pactl_json("list", "sink-inputs"):
                        idx = si.get("index")
                        if idx is not None:
                            run_cmd(
                                ["pactl", "move-sink-input", str(idx), target_name]
                            )
                self._refresh_content()

            btn.connect("clicked", _on_select)
            list_box.pack_start(btn, False, False, 0)

        if len(devices) > 5:
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.set_max_content_height(190)
            scroll.set_propagate_natural_height(True)
            scroll.add(list_box)
            return scroll
        return list_box

    def _refresh_content(self) -> None:
        self._clear_content()

        if self._active_tab == "output":
            sinks = pactl_json("list", "sinks")
            default_sink = run_cmd(["pactl", "get-default-sink"])
            current = next(
                (s for s in sinks if s.get("name") == default_sink),
                sinks[0] if sinks else None,
            )

            vol = parse_volume(current.get("volume")) if current else 0
            muted = bool(current.get("mute", False)) if current else False

            self._content_box.pack_start(
                self._build_volume_control(
                    vol=vol,
                    muted=muted,
                    is_input=False,
                    timer_key="default-sink",
                    on_set_vol=lambda v: [
                        "pactl",
                        "set-sink-volume",
                        "@DEFAULT_SINK@",
                        f"{v}%",
                    ],
                    on_toggle_mute=lambda: run_cmd_async(
                        ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]
                    ),
                ),
                False,
                False,
                0,
            )

            hdr = Gtk.Label(label="OUTPUT DEVICES")
            hdr.set_xalign(0.0)
            hdr.get_style_context().add_class("section-title")
            self._content_box.pack_start(hdr, False, False, 0)

            self._content_box.pack_start(
                self._build_device_list(sinks, default_sink, is_input=False),
                False,
                False,
                0,
            )

        elif self._active_tab == "input":
            all_sources = pactl_json("list", "sources")
            sources = [
                s
                for s in all_sources
                if not str(s.get("name", "")).endswith(".monitor")
                and s.get("properties", {}).get("device.class") != "monitor"
            ]
            default_source = run_cmd(["pactl", "get-default-source"])
            current = next(
                (s for s in sources if s.get("name") == default_source),
                sources[0] if sources else None,
            )

            vol = parse_volume(current.get("volume")) if current else 0
            muted = bool(current.get("mute", False)) if current else False

            self._content_box.pack_start(
                self._build_volume_control(
                    vol=vol,
                    muted=muted,
                    is_input=True,
                    timer_key="default-source",
                    on_set_vol=lambda v: [
                        "pactl",
                        "set-source-volume",
                        "@DEFAULT_SOURCE@",
                        f"{v}%",
                    ],
                    on_toggle_mute=lambda: run_cmd_async(
                        ["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"]
                    ),
                ),
                False,
                False,
                0,
            )

            hdr = Gtk.Label(label="INPUT DEVICES")
            hdr.set_xalign(0.0)
            hdr.get_style_context().add_class("section-title")
            self._content_box.pack_start(hdr, False, False, 0)

            self._content_box.pack_start(
                self._build_device_list(sources, default_source, is_input=True),
                False,
                False,
                0,
            )

        else:  # apps
            inputs = pactl_json("list", "sink-inputs")
            if not inputs:
                empty = Gtk.Label(label="No active audio streams")
                empty.get_style_context().add_class("empty-label")
                self._content_box.pack_start(empty, False, False, 0)
            else:
                apps_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
                for si in inputs:
                    idx = si.get("index")
                    if idx is None:
                        continue
                    props = si.get("properties", {})
                    app_name = (
                        props.get("application.name")
                        or props.get("node.name")
                        or f"Stream #{idx}"
                    )
                    media_name = props.get("media.name", "")
                    vol = parse_volume(si.get("volume"))
                    muted = bool(si.get("mute", False))

                    row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                    row.get_style_context().add_class("app-row")

                    title_box = Gtk.Box(
                        orientation=Gtk.Orientation.HORIZONTAL, spacing=6
                    )
                    app_lbl = Gtk.Label(label=app_name)
                    app_lbl.set_xalign(0.0)
                    app_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                    app_lbl.get_style_context().add_class("app-name")
                    title_box.pack_start(app_lbl, False, False, 0)

                    if media_name and media_name.lower() != app_name.lower():
                        med_lbl = Gtk.Label(label=f"· {media_name}")
                        med_lbl.set_xalign(0.0)
                        med_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                        med_lbl.get_style_context().add_class("app-media")
                        title_box.pack_start(med_lbl, True, True, 0)

                    row.pack_start(title_box, False, False, 0)

                    ctrl = self._build_volume_control(
                        vol=vol,
                        muted=muted,
                        is_input=False,
                        timer_key=f"sink-input-{idx}",
                        on_set_vol=lambda v, i=idx: [
                            "pactl",
                            "set-sink-input-volume",
                            str(i),
                            f"{v}%",
                        ],
                        on_toggle_mute=lambda i=idx: run_cmd_async(
                            ["pactl", "set-sink-input-mute", str(i), "toggle"]
                        ),
                    )
                    ctrl.get_style_context().remove_class("volume-box")
                    row.pack_start(ctrl, False, False, 0)

                    apps_box.pack_start(row, False, False, 0)

                if len(inputs) > 4:
                    scroll = Gtk.ScrolledWindow()
                    scroll.set_policy(
                        Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC
                    )
                    scroll.set_max_content_height(260)
                    scroll.set_propagate_natural_height(True)
                    scroll.add(apps_box)
                    self._content_box.pack_start(scroll, False, False, 0)
                else:
                    self._content_box.pack_start(apps_box, False, False, 0)

        self._content_box.show_all()


def main() -> None:
    if toggle_existing_instance():
        return

    write_pid()
    initial_tab = sys.argv[1].lower() if len(sys.argv) > 1 else "output"

    win = AudioPopup(initial_tab=initial_tab)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, win.close)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, win.close)

    try:
        win.show_all()
        Gtk.main()
    finally:
        remove_pid()


if __name__ == "__main__":
    main()
