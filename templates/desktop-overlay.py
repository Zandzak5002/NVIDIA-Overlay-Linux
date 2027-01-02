#!/usr/bin/env python3

import os

os.environ.setdefault("GDK_BACKEND", "x11")
os.environ.setdefault("DISPLAY", ":0")

import re
import signal
import subprocess
import sys
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
SETTINGS_FILE = os.path.join(CONFIG_HOME, "nvidia-overlay", "settings.conf")
RUNTIME_DIR = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
PIDFILE = os.path.join(RUNTIME_DIR, "nvidia-overlay-desktop.pid")

POSITIONS = ["top-left", "top-right", "bottom-left", "bottom-right", "top-center", "bottom-center"]

METRICS = [
    ("fps", "FPS"),
    ("fps_1pct", "1%"),
    ("fps_avg", "Avg FPS"),
    ("fps_01", "0.1%"),
    ("frametime", "Frametime"),
    ("frametime_graph", None),
    ("gpu_usage", "GPU"),
    ("gpu_temp", "GPU Temp"),
    ("gpu_clock", "GPU Clock"),
    ("gpu_mem_clock", "VRAM Clock"),
    ("gpu_power", "GPU Power"),
    ("gpu_power_limit", "GPU Power Limit"),
    ("gpu_fan", "GPU Fan"),
    ("vram", "VRAM"),
    ("cpu_usage", "CPU"),
    ("cpu_temp", "CPU Temp"),
    ("cpu_clock", "CPU Clock"),
    ("ram", "RAM"),
]

DEFAULTS = {
    "POSITION": "top-left",
    "STYLE": "clean",
    "DESKTOP_OVERLAY": "1",
    "MONITOR": "primary",
    "SHOW_LABELS": "1",
    "SHOW_SEPARATORS": "1",
    "METRICS": "fps fps_1pct gpu_usage gpu_temp gpu_clock gpu_mem_clock gpu_power gpu_fan vram cpu_usage cpu_temp cpu_clock ram",
    "GPU_PCI": "",
    "ACCENT": "76B900",
    "BACKGROUND_COLOR": "000000",
    "BACKGROUND_ALPHA": "auto",
    "TEXT_COLOR": "FFFFFF",
    "ROUND_CORNERS": "4",
    "OUTLINE_THICKNESS": "1.0",
    "FONT_SIZE": "20",
    "OFFSET_X": "12",
    "OFFSET_Y": "12",
}


def log(msg):
    try:
        sys.stderr.write(f"nvidia-overlay: {msg}\n")
        sys.stderr.flush()
    except Exception:
        pass


def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                m = re.match(r'^\s*([A-Z_]+)="([^"]*)"', line)
                if m:
                    s[m.group(1)] = m.group(2)
    except OSError:
        pass
    return s


def metric_list(value):
    valid = {metric for metric, _ in METRICS}
    ordered = []
    for token in value.replace(",", " ").split():
        if token in valid and token not in ordered:
            ordered.append(token)

    def add_dependency(dep, family):
        if dep in ordered:
            return
        index = next((i for i, metric in enumerate(ordered) if metric in family), len(ordered))
        ordered.insert(index, dep)

    gpu_family = {"gpu_usage", "gpu_temp", "gpu_clock", "gpu_mem_clock", "gpu_power", "gpu_power_limit", "gpu_fan", "vram"}
    fps_family = {"fps", "fps_1pct", "fps_avg", "fps_01", "frametime", "frametime_graph"}
    if "gpu_mem_clock" in ordered:
        add_dependency("vram", {"vram", "gpu_mem_clock"})
    if any(metric in gpu_family for metric in ordered):
        add_dependency("gpu_usage", gpu_family)
    if any(metric in fps_family for metric in ordered):
        add_dependency("fps", fps_family)
    if "frametime_graph" in ordered:
        add_dependency("frametime", {"frametime", "frametime_graph"})
    return ordered


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def metric_group(metric):
    if metric in ("fps", "fps_1pct", "fps_avg", "fps_01", "frametime"):
        return "fps"
    if metric == "frametime_graph":
        return "frametime_graph"
    if metric in ("gpu_usage", "gpu_temp", "gpu_clock", "gpu_mem_clock", "gpu_power", "gpu_power_limit", "gpu_fan"):
        return "gpu"
    if metric == "vram":
        return "vram"
    if metric in ("cpu_usage", "cpu_temp", "cpu_clock"):
        return "cpu"
    if metric == "ram":
        return "ram"
    return metric


def fmt(value, decimals, suffix):
    if value is None:
        return "N/A"
    if decimals == 0:
        return f"{int(round(value))}{suffix}"
    return f"{value:.{decimals}f}{suffix}"


class CpuSampler:
    def __init__(self):
        self.prev_total = None
        self.prev_idle = None
        self.temp_path = self._find_temp_path()

    @staticmethod
    def _find_temp_path():
        preferred = ("coretemp", "k10temp", "zenpower", "cpu_thermal")
        candidates = []
        try:
            for name in os.listdir("/sys/class/hwmon"):
                base = os.path.join("/sys/class/hwmon", name)
                try:
                    with open(os.path.join(base, "name"), "r") as f:
                        hw_name = f.read().strip()
                except OSError:
                    continue
                path = os.path.join(base, "temp1_input")
                if hw_name in preferred and os.path.exists(path):
                    candidates.append((preferred.index(hw_name), path))
                elif os.path.exists(path):
                    candidates.append((99, path))
        except OSError:
            pass
        candidates.sort()
        if candidates:
            return candidates[0][1]
        return None

    def usage_percent(self):
        try:
            with open("/proc/stat", "r") as f:
                parts = f.readline().split()
            nums = [int(x) for x in parts[1:]]
            idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
            total = sum(nums)
        except (OSError, ValueError):
            return None
        if self.prev_total is None:
            self.prev_total, self.prev_idle = total, idle
            return None
        d_total = total - self.prev_total
        d_idle = idle - self.prev_idle
        self.prev_total, self.prev_idle = total, idle
        if d_total <= 0:
            return None
        return max(0.0, min(100.0, 100.0 * (d_total - d_idle) / d_total))

    def clock_mhz(self):
        try:
            freqs = []
            with open("/proc/cpuinfo", "r") as f:
                for line in f:
                    if line.lower().startswith("cpu mhz"):
                        v = to_float(line.split(":", 1)[1].strip())
                        if v is not None:
                            freqs.append(v)
            if freqs:
                return sum(freqs) / len(freqs)
        except OSError:
            pass
        return None

    def temp_c(self):
        if not self.temp_path:
            return None
        try:
            with open(self.temp_path, "r") as f:
                return int(f.read().strip()) / 1000.0
        except (OSError, ValueError):
            return None

    @staticmethod
    def ram_used_gib():
        try:
            total = available = None
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        total = int(line.split()[1])
                    elif line.startswith("MemAvailable:"):
                        available = int(line.split()[1])
            if total is not None and available is not None:
                return (total - available) / (1024.0 * 1024.0)
        except (OSError, ValueError):
            pass
        return None


class GpuSampler:
    FIELDS = (
        "utilization.gpu,temperature.gpu,clocks.current.graphics,"
        "clocks.current.memory,power.draw,fan.speed,memory.used,memory.total"
    )

    def __init__(self, pci):
        self.pci = pci.strip() if pci else ""
        self._fan_rpm = None
        self._fan_rpm_time = 0.0

    def fan_rpm(self):
        now = time.time()
        if now - self._fan_rpm_time < 5.0:
            return self._fan_rpm
        self._fan_rpm_time = now
        try:
            result = subprocess.run(
                ["nvidia-settings", "-t", "-q", "GPUCurrentFanSpeedRPM"],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            if result.returncode == 0:
                match = re.search(r"([0-9]+(?:\.[0-9]+)?)", result.stdout)
                if match:
                    self._fan_rpm = float(match.group(1))
                    return self._fan_rpm
        except (OSError, subprocess.SubprocessError):
            pass
        self._fan_rpm = None
        return None

    def sample(self):
        cmd = ["nvidia-smi"]
        if self.pci and re.match(r"^[0-9a-fA-F:.]+$", self.pci):
            cmd += ["-i", self.pci]
        cmd += ["--query-gpu=" + self.FIELDS, "--format=csv,noheader,nounits"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            if res.returncode != 0 or not res.stdout.strip():
                if self.pci:
                    res = subprocess.run(cmd=cmd[:1] + cmd[3:], capture_output=True, text=True, timeout=2)
                if res.returncode != 0 or not res.stdout.strip():
                    return {}
            line = res.stdout.strip().splitlines()[0]
        except (OSError, subprocess.SubprocessError):
            return {}
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 8:
            return {}
        return {
            "usage": to_float(parts[0]),
            "temp": to_float(parts[1]),
            "clock": to_float(parts[2]),
            "mem_clock": to_float(parts[3]),
            "power": to_float(parts[4]),
            "fan": to_float(parts[5]),
            "fan_rpm": self.fan_rpm(),
            "vram_used": to_float(parts[6]),
            "vram_total": to_float(parts[7]),
        }


def mangohud_socket_active():
    try:
        with open("/proc/net/unix", "r") as f:
            return re.search(r"@mangohud-\d+", f.read()) is not None
    except OSError:
        return False


def rounded_rect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


class DesktopOverlay:
    def __init__(self, settings):
        self.settings = settings
        self.style = settings.get("STYLE", "clean")
        if self.style not in ("clean", "nvidia"):
            self.style = "clean"
        self.position = settings.get("POSITION", "top-left")
        if self.position not in POSITIONS:
            self.position = "top-left"
        self.metrics = metric_list(settings.get("METRICS", DEFAULTS["METRICS"]))
        self.accent = settings.get("ACCENT", "76B900").lstrip("#").upper()
        if not re.match(r"^[0-9A-F]{6}$", self.accent):
            self.accent = "76B900"
        self.background_color = settings.get("BACKGROUND_COLOR", "000000").lstrip("#").upper()
        if not re.match(r"^[0-9A-F]{6}$", self.background_color):
            self.background_color = "000000"
        self.text_color = settings.get("TEXT_COLOR", "FFFFFF").lstrip("#").upper()
        if not re.match(r"^[0-9A-F]{6}$", self.text_color):
            self.text_color = "FFFFFF"
        raw_alpha = str(settings.get("BACKGROUND_ALPHA", "auto")).strip()
        if raw_alpha.isdigit():
            self.background_alpha = max(0, min(100, int(raw_alpha))) / 100.0
        else:
            self.background_alpha = 0.0 if self.style == "clean" else 0.55
        try:
            self.round_corners = max(0, min(20, int(settings.get("ROUND_CORNERS", "4"))))
        except ValueError:
            self.round_corners = 4
        try:
            self.outline_thickness = max(0.0, min(5.0, float(settings.get("OUTLINE_THICKNESS", "1.0"))))
        except ValueError:
            self.outline_thickness = 1.0
        try:
            self.font_size = max(8, min(64, int(settings.get("FONT_SIZE", "20"))))
        except ValueError:
            self.font_size = 20
        try:
            self.offset_x = max(0, int(settings.get("OFFSET_X", "12")))
        except ValueError:
            self.offset_x = 12
        try:
            self.offset_y = max(0, int(settings.get("OFFSET_Y", "12")))
        except ValueError:
            self.offset_y = 12
        self.font_pt = max(9, round(self.font_size * 0.6))
        self.monitor_setting = settings.get("MONITOR", "primary")

        self.cpu = CpuSampler()
        self.gpu = GpuSampler(settings.get("GPU_PCI", ""))

        self.user_hidden = False
        self.shown = False
        self.markup_main = ""
        self.markup_plain = ""
        self.pad_x = 2
        self.pad_y = 2
        self.width = 10
        self.height = 10
        self.last_metrics = {}

        self.win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.win.set_title("NVIDIA-overlay")
        self.win.set_decorated(False)
        self.win.set_resizable(False)
        self.win.set_skip_taskbar_hint(True)
        self.win.set_skip_pager_hint(True)
        self.win.set_keep_above(True)
        self.win.set_accept_focus(False)
        self.win.set_focus_on_map(False)
        self.win.set_app_paintable(True)
        screen = self.win.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.win.set_visual(visual)

        css = Gtk.CssProvider()
        css.load_from_data(b"window, drawingarea { background-color: transparent; }")
        Gtk.StyleContext.add_provider_for_screen(
            screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.win.add(self.area)

        self.win.show_all()
        self.shown = True
        self.win.set_keep_above(True)

        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.on_toggle_signal)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.on_quit_signal)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.on_quit_signal)

        self.refresh()
        GLib.timeout_add(1000, self.tick)

    def on_toggle_signal(self):
        self.user_hidden = not self.user_hidden
        self.refresh_visibility()
        return True

    def on_quit_signal(self):
        try:
            with open(PIDFILE, "r") as f:
                if f.read().strip() == str(os.getpid()):
                    os.unlink(PIDFILE)
        except OSError:
            pass
        Gtk.main_quit()
        return False

    def collect_values(self):
        g = self.gpu.sample()
        v = {
            "fps": "N/A",
            "fps_1pct": "N/A",
            "fps_avg": "N/A",
            "fps_01": "N/A",
            "frametime": "N/A",
        }
        v["gpu_usage"] = fmt(g.get("usage"), 0, "%") if g else "N/A"
        v["gpu_temp"] = fmt(g.get("temp"), 0, "°C") if g else "N/A"
        v["gpu_clock"] = fmt(g.get("clock"), 0, "MHz") if g else "N/A"
        v["gpu_mem_clock"] = fmt(g.get("mem_clock"), 0, "MHz") if g else "N/A"
        v["gpu_power"] = fmt(g.get("power"), 1, "W") if g else "N/A"
        v["gpu_power_limit"] = fmt(g.get("power_limit"), 0, "W") if g else "N/A"
        if g:
            fan_pct = g.get("fan")
            fan_rpm = g.get("fan_rpm")
            if fan_pct is not None and fan_rpm is not None:
                v["gpu_fan"] = f"{fan_pct:.0f}% {fan_rpm:.0f}RPM"
            elif fan_pct is not None:
                v["gpu_fan"] = f"{fan_pct:.0f}%"
            elif fan_rpm is not None:
                v["gpu_fan"] = f"{fan_rpm:.0f}RPM"
            else:
                v["gpu_fan"] = "N/A"
        else:
            v["gpu_fan"] = "N/A"
        v["vram"] = fmt(g.get("vram_used") / 1024.0, 1, "GiB") if g and g.get("vram_used") is not None else "N/A"
        v["cpu_usage"] = fmt(self.cpu.usage_percent(), 0, "%")
        v["cpu_temp"] = fmt(self.cpu.temp_c(), 0, "°C")
        v["cpu_clock"] = fmt(self.cpu.clock_mhz(), 0, "MHz")
        v["ram"] = fmt(self.cpu.ram_used_gib(), 1, "GiB")
        return v

    def color_for(self, metric):
        text_hex = "#" + self.text_color
        if self.style == "clean":
            return text_hex
        if metric.startswith("gpu") or metric in ("vram", "fps", "fps_1pct", "fps_avg", "fps_01", "frametime"):
            return "#" + self.accent
        return text_hex

    def build_markup(self, values):
        main_items = []
        plain_items = []
        show_labels = self.settings.get("SHOW_LABELS", "1") != "0"
        show_separators = self.settings.get("SHOW_SEPARATORS", "1") != "0"
        text_hex = "#" + self.text_color
        last_group = None
        for metric in self.metrics:
            label = dict(METRICS).get(metric)
            if not label:
                continue
            value = values.get(metric, "N/A")
            label_esc = GLib.markup_escape_text(label)
            value_esc = GLib.markup_escape_text(str(value))
            color = self.color_for(metric)
            weight = "bold" if self.style == "clean" else "normal"
            font = f"DejaVu Sans {self.font_pt}"
            if show_labels:
                main_items.append(
                    f'<span font_desc="{font}" weight="normal" foreground="{color}">{label_esc}</span> '
                    f'<span font_desc="{font}" weight="{weight}" foreground="{text_hex}">{value_esc}</span>'
                )
                plain_items.append(
                    f'<span font_desc="{font}" weight="normal">{label_esc}</span> '
                    f'<span font_desc="{font}" weight="{weight}">{value_esc}</span>'
                )
            else:
                group = metric_group(metric)
                if show_separators and last_group is not None and group != last_group:
                    main_items.append(
                        f'<span font_desc="{font}" weight="normal" foreground="{text_hex}">|</span>'
                    )
                    plain_items.append(
                        f'<span font_desc="{font}" weight="normal">|</span>'
                    )
                main_items.append(
                    f'<span font_desc="{font}" weight="{weight}" foreground="{text_hex}">{value_esc}</span>'
                )
                plain_items.append(
                    f'<span font_desc="{font}" weight="{weight}">{value_esc}</span>'
                )
                last_group = group
        return "  ".join(main_items), "  ".join(plain_items)

    def measure_and_resize(self):
        ctx = self.area.get_pango_context()
        layout = Pango.Layout.new(ctx)
        layout.set_markup(self.markup_main, -1)
        text_w, text_h = layout.get_pixel_size()
        if self.style == "nvidia" or self.background_alpha > 0:
            self.pad_x, self.pad_y = 8, 4
        else:
            self.pad_x, self.pad_y = 2, 2
        extra = 2 if self.style == "clean" else 0
        self.width = max(1, text_w + self.pad_x * 2 + extra)
        self.height = max(1, text_h + self.pad_y * 2 + extra)
        self.area.set_size_request(self.width, self.height)
        self.win.resize(self.width, self.height)

    def monitor_geometry(self):
        display = Gdk.Display.get_default()
        if display is None:
            return 0, 0, 1920, 1080
        mon = None
        if self.monitor_setting.isdigit():
            try:
                mon = display.get_monitor(int(self.monitor_setting))
            except Exception:
                mon = None
        if mon is None:
            try:
                mon = display.get_primary_monitor()
            except Exception:
                mon = None
        if mon is None:
            mon = display.get_monitor(0)
        if mon is None:
            return 0, 0, 1920, 1080
        geo = mon.get_geometry()
        return geo.x, geo.y, geo.width, geo.height

    def place(self):
        mx, my, mw, mh = self.monitor_geometry()
        w, h = self.width, self.height
        ox, oy = self.offset_x, self.offset_y
        if self.position == "top-left":
            x, y = mx + ox, my + oy
        elif self.position == "top-right":
            x, y = mx + mw - w - ox, my + oy
        elif self.position == "bottom-left":
            x, y = mx + ox, my + mh - h - oy
        elif self.position == "bottom-right":
            x, y = mx + mw - w - ox, my + mh - h - oy
        elif self.position == "top-center":
            x, y = mx + (mw - w) // 2, my + oy
        else:
            x, y = mx + (mw - w) // 2, my + mh - h - oy
        self.win.move(int(x), int(y))
        self.apply_input_shape()

    def apply_input_shape(self):
        gw = self.win.get_window()
        if gw is not None:
            try:
                gw.input_shape_combine_region(cairo.Region(), 0, 0)
            except Exception:
                pass

    def refresh(self):
        if not (self.settings.get("DESKTOP_OVERLAY", "1") == "1"):
            self.refresh_visibility()
            return
        self.last_metrics = self.collect_values()
        self.markup_main, self.markup_plain = self.build_markup(self.last_metrics)
        if self.markup_main:
            self.measure_and_resize()
            self.area.queue_draw()
        self.refresh_visibility()

    def refresh_visibility(self):
        enabled = self.settings.get("DESKTOP_OVERLAY", "1") == "1"
        game_active = mangohud_socket_active()
        visible = enabled and (not self.user_hidden) and (not game_active)
        if visible:
            if not self.shown:
                self.win.show_all()
                self.shown = True
                self.win.set_keep_above(True)
                self.apply_input_shape()
            self.place()
        else:
            if self.shown:
                self.win.hide()
                self.shown = False

    def tick(self):
        self.refresh()
        return True

    def on_draw(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        if self.background_alpha > 0:
            radius = min(float(self.round_corners), (self.height - 1) / 2.0)
            bg_red = int(self.background_color[0:2], 16) / 255.0
            bg_green = int(self.background_color[2:4], 16) / 255.0
            bg_blue = int(self.background_color[4:6], 16) / 255.0
            rounded_rect(cr, 0.5, 0.5, self.width - 1, self.height - 1, radius)
            cr.set_source_rgba(bg_red, bg_green, bg_blue, self.background_alpha)
            cr.fill()

        ctx = widget.get_pango_context()
        if self.style == "clean" and self.markup_plain:
            shadow = Pango.Layout.new(ctx)
            shadow.set_markup(self.markup_plain, -1)
            cr.set_source_rgba(0, 0, 0, 0.9)
            for dx, dy in ((1.2, 1.2), (-1.2, 1.2), (1.2, -1.2), (-1.2, -1.2)):
                cr.move_to(self.pad_x + dx, self.pad_y + dy)
                PangoCairo.show_layout(cr, shadow)

        if self.markup_main:
            layout = Pango.Layout.new(ctx)
            layout.set_markup(self.markup_main, -1)
            cr.move_to(self.pad_x, self.pad_y)
            PangoCairo.show_layout(cr, layout)
        return False


def main():
    try:
        with open(PIDFILE, "r") as f:
            old_pid = int(f.read().strip())
        if old_pid != os.getpid() and old_pid > 1:
            try:
                os.kill(old_pid, 0)
                log(f"already running (pid {old_pid}); exiting.")
                return 0
            except OSError:
                pass
    except (OSError, ValueError):
        pass

    settings = load_settings()
    if settings.get("DESKTOP_OVERLAY", "1") != "1":
        log("DESKTOP_OVERLAY=0; nothing to do.")
        return 0

    try:
        with open(PIDFILE, "w") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass

    overlay = DesktopOverlay(settings)
    try:
        Gtk.main()
    finally:
        try:
            with open(PIDFILE, "r") as f:
                if f.read().strip() == str(os.getpid()):
                    os.unlink(PIDFILE)
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        log(f"error: {exc}")
        sys.exit(1)
