#!/usr/bin/env python3

import os
import shutil

os.environ.setdefault("GDK_BACKEND", "x11")

import math
import queue
import subprocess
import sys
import threading
import time

import csv
import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango, PangoCairo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gpu_monitor
import settings_gui_model as model
from dropdown import Dropdown

CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
CONFIG_DIR = os.path.join(CONFIG_HOME, "nvidia-overlay")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.conf")
APP_DIR = os.environ.get("NVIDIA_OVERLAY_APP_DIR") or os.path.join(SCRIPT_DIR, "app")
INSTALLER = os.path.join(APP_DIR, "install.sh")
LOG_FILE = os.path.join(os.environ.get("TMPDIR") or "/tmp", "nvidia-overlay-gui.log")

DATA_HOME = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
ICON_CANDIDATES = [
    os.path.join(DATA_HOME, "icons", "hicolor", "128x128", "apps", "nvidia-overlay.png"),
    os.path.join(DATA_HOME, "icons", "hicolor", "scalable", "apps", "nvidia-overlay.svg"),
    os.path.join(SCRIPT_DIR, "nvidia-overlay.png"),
]

TEXT = {
    "en": {
        "window_title": "NVIDIA-overlay settings",
        "window_saved": "NVIDIA-overlay settings - saved",
        "header_title": "NVIDIA-overlay",
        "header_subtitle": "Performance HUD settings",
        "tab_display": "Display",
        "tab_statistics": "Statistics",
        "tab_appearance": "Appearance",
        "tab_power": "Power",
        "position": "Position",
        "monitor": "Monitor",
        "style": "Style",
        "preset": "Preset",
        "desktop_overlay": "Overlay over whole desktop / all apps (optional, always on top)",
        "show_labels": "Show labels (FPS, GPU, CPU, ...)",
        "show_separators": "Show separators (|) between groups when labels are off",
        "language": "Language",
        "profile": "Profile",
        "profile_default": "Default",
        "profile_load": "Load",
        "profile_save": "Save as...",
        "profile_delete": "Delete",
        "profile_name": "Profile name",
        "profile_loaded": "Profile loaded; press Save to apply.",
        "profile_saved": "Profile saved: {name}",
        "profile_deleted": "Profile deleted: {name}",
        "profile_invalid": "Use only letters, digits, dots, dashes and underscores.",
        "export_settings": "Export...",
        "import_settings": "Import...",
        "settings_imported": "Settings imported; press Save to apply.",
        "settings_exported": "Settings exported to {path}",
        "settings_error": "Could not read or write the settings file.",
        "ok": "OK",
        "cancel": "Cancel",
        "style_clean": "Clean (small, transparent, white)",
        "style_nvidia": "NVIDIA App (colored on dark bar)",
        "preset_nvidia": "NVIDIA App",
        "preset_minimal": "Minimal",
        "preset_full": "Full",
        "preset_fps": "FPS only",
        "preset_custom": "Custom",
        "language_en": "English",
        "language_nl": "Nederlands",
        "color": "Accent color (NVIDIA style)",
        "bg_color": "Background color",
        "bg_alpha": "Background opacity (0-100)",
        "text_color": "Text color",
        "round_corners": "Corner radius (0-20)",
        "outline_thickness": "Text outline thickness (NVIDIA style)",
        "power_limit": "Power limit (%)",
        "temp_limit": "Max GPU temperature (°C, 0 = off)",
        "power_info": "Default {default} W; {pct}% = {target} W",
        "power_info_setup": "Power control is not set up yet; on NixOS enable services.nvidia-overlay.powerControl and run sudo nixos-rebuild switch, then sudo nvidia-overlay --power-setup.",
        "hud_order": "HUD order (blocks)",
        "order_up": "Up",
        "order_down": "Down",
        "order_group_fps": "FPS",
        "order_group_frametime_graph": "Frametime graph",
        "order_group_gpu": "GPU",
        "order_group_vram": "VRAM",
        "order_group_cpu": "CPU",
        "order_group_ram": "RAM",
        "font_size": "Font size (8-64)",
        "offset_x": "Horizontal distance from edge (px)",
        "offset_y": "Vertical distance from edge (px)",
        "gpu_label": "GPU name in HUD",
        "gpu_pci": "GPU PCI address (optional)",
        "status_error_pci": "The GPU PCI address may only contain hex digits, ':' and '.'.",
        "toggle_overlay": "Toggle HUD",
        "status_toggled": "Overlay toggled.",
        "status_toggle_error": "Could not toggle the overlay.",
        "preview": "Live preview",
        "save": "Save",
        "defaults": "Defaults",
        "open_config": "Open config folder",
        "close": "Close",
        "status_ready": "Change settings and press Save.",
        "status_saved": "Saved and applied.",
        "status_saving": "Saving and applying...",
        "status_defaults": "Defaults loaded; press Save to apply.",
        "status_error_metrics": "Select at least one statistic.",
        "status_error_color": "The accent color must be 6 hex digits, for example 76B900.",
        "status_error_font": "The font size must be a number between 8 and 64.",
        "status_error_offsets": "The distances must be numbers between 0 and 5000 pixels.",
        "status_error_save": "Could not save the settings file.",
        "status_error_apply": "Applying the settings failed. See the log file:",
        "status_error_config": "Could not open the config folder.",
        "monitor_primary": "Primary monitor",
        "monitor_number": "Monitor {number} ({width}x{height})",
        "monitor_number_only": "Monitor {number}",
        "position_top_left": "top left",
        "position_top_right": "top right",
        "position_bottom_left": "bottom left",
        "position_bottom_right": "bottom right",
        "position_top_center": "top center",
        "position_bottom_center": "bottom center",
        "tab_monitor": "GPU Monitor",
        "monitor_card_gpu": "GPU usage",
        "monitor_card_vram": "VRAM",
        "monitor_card_temp": "Temperature",
        "monitor_card_power": "Power",
        "monitor_card_fan": "Fan speed",
        "monitor_card_clock": "GPU clock",
        "monitor_card_cpu": "CPU usage",
        "monitor_card_ram": "RAM",
        "monitor_graph_gpu": "GPU usage (%)",
        "monitor_graph_vram": "VRAM usage (%)",
        "monitor_graph_temp": "Temperature (°C)",
        "monitor_graph_power": "Power (W)",
        "monitor_graph_fan": "Fan speed (%)",
        "monitor_graph_fan_rpm": "Fan speed (RPM)",
        "monitor_graph_vram_clock": "VRAM clock (MHz)",
        "monitor_graph_clock": "GPU clock (MHz)",
        "monitor_graph_cpu": "CPU usage (%)",
        "monitor_graph_ram": "RAM usage (%)",
        "monitor_processes": "GPU processes",
        "monitor_pid": "PID",
        "monitor_type": "Type",
        "monitor_process": "Process",
        "monitor_sm": "GPU %",
        "monitor_mem": "MEM %",
        "monitor_process_vram": "VRAM",
        "monitor_refresh": "Refresh (s)",
        "monitor_export": "Export CSV",
        "monitor_exported": "GPU history exported to {path}",
        "monitor_export_failed": "Could not export the GPU history.",
        "monitor_save": "Save",
        "monitor_cancel": "Cancel",
        "mini_open_settings": "Open settings",
        "mini_always_on_top": "Always on top",
        "monitor_no_processes": "No GPU processes found",
        "monitor_pause": "Pause",
        "monitor_resume": "Resume",
        "monitor_reset": "Reset graphs",
        "monitor_copy": "Copy stats",
        "monitor_copied": "GPU statistics copied to clipboard.",
        "monitor_graphs_reset": "Graphs reset.",
        "monitor_waiting": "Waiting for GPU data...",
        "monitor_no_gpu": "No NVIDIA GPU data available",
        "metric_labels": {
            "fps": "FPS",
            "fps_1pct": "1% low FPS",
            "fps_avg": "Average FPS",
            "fps_01": "0.1% low FPS",
            "frametime": "Frametime (ms)",
            "frametime_graph": "Frametime graph",
            "gpu_usage": "GPU usage (%)",
            "gpu_temp": "GPU temperature",
            "gpu_clock": "GPU clock (MHz)",
            "gpu_mem_clock": "VRAM clock (MHz)",
            "gpu_power": "GPU power (W)",
            "gpu_power_limit": "GPU power limit (W)",
            "gpu_fan": "GPU fan (%)",
            "vram": "VRAM usage",
            "cpu_usage": "CPU usage (%)",
            "cpu_temp": "CPU temperature",
            "cpu_clock": "CPU clock (MHz)",
            "ram": "RAM usage",
        },
        "preview_labels": {
            "fps": "FPS",
            "fps_1pct": "1%",
            "fps_avg": "Avg FPS",
            "fps_01": "0.1%",
            "frametime": "Frametime",
            "frametime_graph": "",
            "gpu_usage": "GPU",
            "gpu_temp": "GPU Temp",
            "gpu_clock": "GPU Clock",
            "gpu_mem_clock": "VRAM Clock",
            "gpu_power": "GPU Power",
            "gpu_power_limit": "GPU Power Limit",
            "gpu_fan": "GPU Fan",
            "vram": "VRAM",
            "cpu_usage": "CPU",
            "cpu_temp": "CPU Temp",
            "cpu_clock": "CPU Clock",
            "ram": "RAM",
        },
    },
    "nl": {
        "window_title": "NVIDIA-overlay instellingen",
        "window_saved": "NVIDIA-overlay instellingen - opgeslagen",
        "header_title": "NVIDIA-overlay",
        "header_subtitle": "Prestatie-HUD-instellingen",
        "tab_display": "Weergave",
        "tab_statistics": "Statistieken",
        "tab_appearance": "Uiterlijk",
        "tab_power": "Vermogen",
        "position": "Positie",
        "monitor": "Monitor",
        "style": "Stijl",
        "preset": "Voorinstelling",
        "desktop_overlay": "Overlay over het hele bureaublad / alle apps (optioneel, altijd bovenop)",
        "show_labels": "Labels tonen (FPS, GPU, CPU, ...)",
        "show_separators": "Scheidingstekens (|) tussen groepen tonen zonder labels",
        "language": "Taal",
        "profile": "Profiel",
        "profile_default": "Standaard",
        "profile_load": "Laden",
        "profile_save": "Opslaan als...",
        "profile_delete": "Verwijderen",
        "profile_name": "Profielnaam",
        "profile_loaded": "Profiel geladen; druk op Opslaan om toe te passen.",
        "profile_saved": "Profiel opgeslagen: {name}",
        "profile_deleted": "Profiel verwijderd: {name}",
        "profile_invalid": "Gebruik alleen letters, cijfers, punten, streepjes en liggende streepjes.",
        "export_settings": "Exporteren...",
        "import_settings": "Importeren...",
        "settings_imported": "Instellingen geïmporteerd; druk op Opslaan om toe te passen.",
        "settings_exported": "Instellingen geëxporteerd naar {path}",
        "settings_error": "Kon het instellingenbestand niet lezen of schrijven.",
        "ok": "OK",
        "cancel": "Annuleren",
        "style_clean": "Clean (klein, transparant, wit)",
        "style_nvidia": "NVIDIA App (gekleurd op donkere balk)",
        "preset_nvidia": "NVIDIA App",
        "preset_minimal": "Minimaal",
        "preset_full": "Volledig",
        "preset_fps": "Alleen FPS",
        "preset_custom": "Aangepast",
        "language_en": "English",
        "language_nl": "Nederlands",
        "color": "Accentkleur (NVIDIA-stijl)",
        "bg_color": "Achtergrondkleur",
        "bg_alpha": "Achtergronddekking (0-100)",
        "text_color": "Tekstkleur",
        "round_corners": "Hoekradius (0-20)",
        "outline_thickness": "Tekstrandikte (NVIDIA-stijl)",
        "power_limit": "Powerlimiet (%)",
        "temp_limit": "Max GPU-temperatuur (°C, 0 = uit)",
        "power_info": "Standaard {default} W; {pct}% = {target} W",
        "power_info_setup": "Powerbesturing is nog niet ingesteld; zet op NixOS services.nvidia-overlay.powerControl aan en voer sudo nixos-rebuild switch uit, daarna sudo nvidia-overlay --power-setup.",
        "font_size": "Lettergrootte (8-64)",
        "offset_x": "Horizontale afstand tot rand (px)",
        "offset_y": "Verticale afstand tot rand (px)",
        "gpu_label": "GPU-naam in HUD",
        "gpu_pci": "GPU PCI-adres (optioneel)",
        "status_error_pci": "Het GPU PCI-adres mag alleen hexadecimale tekens, ':' en '.' bevatten.",
        "toggle_overlay": "HUD aan/uit",
        "status_toggled": "Overlay aan/uit gezet.",
        "status_toggle_error": "Kon de overlay niet aan/uit zetten.",
        "preview": "Live voorbeeld",
        "save": "Opslaan",
        "defaults": "Standaardwaarden",
        "open_config": "Configuratiemap openen",
        "close": "Sluiten",
        "status_ready": "Pas instellingen aan en druk op Opslaan.",
        "status_saved": "Opgeslagen en toegepast.",
        "status_saving": "Opslaan en toepassen...",
        "status_defaults": "Standaardwaarden geladen; druk op Opslaan om toe te passen.",
        "status_error_metrics": "Selecteer minstens één statistiek.",
        "status_error_color": "De accentkleur moet 6 hexadecimale tekens zijn, bijvoorbeeld 76B900.",
        "status_error_font": "De lettergrootte moet een getal tussen 8 en 64 zijn.",
        "status_error_offsets": "De afstanden moeten getallen tussen 0 en 5000 pixels zijn.",
        "status_error_save": "Kon het instellingenbestand niet opslaan.",
        "status_error_apply": "Toepassen van de instellingen is mislukt. Zie het logbestand:",
        "status_error_config": "Kon de configuratiemap niet openen.",
        "monitor_primary": "Primaire monitor",
        "monitor_number": "Monitor {number} ({width}x{height})",
        "monitor_number_only": "Monitor {number}",
        "position_top_left": "linksboven",
        "position_top_right": "rechtsboven",
        "position_bottom_left": "linksonder",
        "position_bottom_right": "rechtsonder",
        "position_top_center": "boven midden",
        "position_bottom_center": "onder midden",
        "tab_monitor": "GPU-monitor",
        "monitor_card_gpu": "GPU-gebruik",
        "monitor_card_vram": "VRAM",
        "monitor_card_temp": "Temperatuur",
        "monitor_card_power": "Vermogen",
        "monitor_card_fan": "Fansnelheid",
        "monitor_card_clock": "GPU-klok",
        "monitor_card_cpu": "CPU-gebruik",
        "monitor_card_ram": "RAM",
        "monitor_graph_gpu": "GPU-gebruik (%)",
        "monitor_graph_vram": "VRAM-gebruik (%)",
        "monitor_graph_temp": "Temperatuur (°C)",
        "monitor_graph_power": "Vermogen (W)",
        "monitor_graph_fan": "Fansnelheid (%)",
        "monitor_graph_fan_rpm": "Fansnelheid (RPM)",
        "monitor_graph_vram_clock": "VRAM-klok (MHz)",
        "monitor_graph_clock": "GPU-klok (MHz)",
        "monitor_graph_cpu": "CPU-gebruik (%)",
        "monitor_graph_ram": "RAM-gebruik (%)",
        "monitor_processes": "GPU-processen",
        "monitor_pid": "PID",
        "monitor_type": "Type",
        "monitor_process": "Proces",
        "monitor_sm": "GPU %",
        "monitor_mem": "MEM %",
        "monitor_process_vram": "VRAM",
        "monitor_refresh": "Vernieuwen (s)",
        "monitor_export": "CSV exporteren",
        "monitor_exported": "GPU-geschiedenis geëxporteerd naar {path}",
        "monitor_export_failed": "Kon de GPU-geschiedenis niet exporteren.",
        "monitor_save": "Opslaan",
        "monitor_cancel": "Annuleren",
        "mini_open_settings": "Instellingen openen",
        "mini_always_on_top": "Altijd bovenop",
        "monitor_no_processes": "Geen GPU-processen gevonden",
        "monitor_pause": "Pauzeren",
        "monitor_resume": "Hervatten",
        "monitor_reset": "Grafieken wissen",
        "monitor_copy": "Statistieken kopiëren",
        "monitor_copied": "GPU-statistieken gekopieerd naar klembord.",
        "monitor_graphs_reset": "Grafieken gewist.",
        "monitor_waiting": "Wachten op GPU-gegevens...",
        "monitor_no_gpu": "Geen NVIDIA-GPU-gegevens beschikbaar",
        "metric_labels": {
            "fps": "FPS",
            "fps_1pct": "1% low FPS",
            "fps_avg": "Average FPS",
            "fps_01": "0.1% low FPS",
            "frametime": "Frametime (ms)",
            "frametime_graph": "Frametime-grafiek",
            "gpu_usage": "GPU-gebruik (%)",
            "gpu_temp": "GPU-temperatuur",
            "gpu_clock": "GPU-kloksnelheid (MHz)",
            "gpu_mem_clock": "VRAM-kloksnelheid (MHz)",
            "gpu_power": "GPU-vermogen (W)",
            "gpu_power_limit": "GPU-vermogenlimiet (W)",
            "gpu_fan": "GPU-fan (%)",
            "vram": "VRAM-gebruik",
            "cpu_usage": "CPU-gebruik (%)",
            "cpu_temp": "CPU-temperatuur",
            "cpu_clock": "CPU-kloksnelheid (MHz)",
            "ram": "RAM-gebruik",
        },
        "preview_labels": {
            "fps": "FPS",
            "fps_1pct": "1%",
            "fps_avg": "Avg FPS",
            "fps_01": "0.1%",
            "frametime": "Frametime",
            "frametime_graph": "",
            "gpu_usage": "GPU",
            "gpu_temp": "GPU Temp",
            "gpu_clock": "GPU Clock",
            "gpu_mem_clock": "VRAM Clock",
            "gpu_power": "GPU Power",
            "gpu_power_limit": "GPU Power Limit",
            "gpu_fan": "GPU Fan",
            "vram": "VRAM",
            "cpu_usage": "CPU",
            "cpu_temp": "CPU Temp",
            "cpu_clock": "CPU Clock",
            "ram": "RAM",
        },
    },
}

SAMPLE_VALUES = {
    "fps": "60",
    "fps_1pct": "54",
    "fps_avg": "60",
    "fps_01": "48",
    "frametime": "16.7ms",
    "frametime_graph": "16.7ms",
    "gpu_usage": "38%",
    "gpu_temp": "56\u00b0C",
    "gpu_clock": "1470MHz",
    "gpu_mem_clock": "7000MHz",
    "gpu_power": "24.0W",
    "gpu_power_limit": "70W",
    "gpu_fan": "51%",
    "vram": "3.2GiB",
    "cpu_usage": "26%",
    "cpu_temp": "47\u00b0C",
    "cpu_clock": "4100MHz",
    "ram": "7.4GiB",
}


def metric_group(metric):
    return model.metric_group(metric)


def rounded_rect(cr, x, y, width, height, radius):
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -1.5708, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, 1.5708)
    cr.arc(x + radius, y + height - radius, radius, 1.5708, 3.1416)
    cr.arc(x + radius, y + radius, radius, 3.1416, 4.7124)
    cr.close_path()


def find_icon():
    for path in ICON_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


def list_monitors():
    result = []
    display = Gdk.Display.get_default()
    if display is None:
        return result
    try:
        count = display.get_n_monitors()
    except Exception:
        count = 0
    for index in range(count):
        try:
            monitor = display.get_monitor(index)
            geometry = monitor.get_geometry()
            result.append((index, geometry.width, geometry.height))
        except Exception:
            result.append((index, 0, 0))
    return result


def rgba_to_hex(rgba):
    return f"{int(round(rgba.red * 255)):02X}{int(round(rgba.green * 255)):02X}{int(round(rgba.blue * 255)):02X}"


def hex_to_rgb(color):
    value = color.lstrip("#")
    try:
        return tuple(int(value[index:index + 2], 16) / 255.0 for index in (0, 2, 4))
    except (ValueError, IndexError):
        return (0.46, 0.73, 0.0)


class GraphCard(Gtk.Box):
    def __init__(self, key, title, color, unit, fixed_max=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.key = key
        self.color = hex_to_rgb(color)
        self.unit = unit
        self.fixed_max = fixed_max
        self.samples = []
        self.max_points = 120
        self.get_style_context().add_class("graph-card")
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.title_label = Gtk.Label(xalign=0)
        self.title_label.set_text(title)
        self.value_label = Gtk.Label(xalign=1)
        self.value_label.set_text("--")
        header.pack_start(self.title_label, True, True, 0)
        header.pack_end(self.value_label, False, False, 0)
        self.pack_start(header, False, False, 0)
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(-1, 78)
        self.area.connect("draw", self.on_draw)
        self.pack_start(self.area, True, True, 0)

    def format_value(self, value):
        if value is None:
            return "N/A"
        if self.unit == "%":
            return f"{value:.0f}%"
        if self.unit == "\u00b0C":
            return f"{value:.0f} \u00b0C"
        if self.unit == "W":
            return f"{value:.1f} W"
        if self.unit == "MHz":
            return f"{value:.0f} MHz"
        if self.unit == "RPM":
            return f"{value:.0f} RPM"
        return f"{value:.1f} {self.unit}".strip()

    def add_sample(self, value):
        self.samples.append(value)
        if len(self.samples) > self.max_points:
            self.samples = self.samples[-self.max_points:]
        self.value_label.set_text(self.format_value(value))
        self.area.queue_draw()

    def clear(self):
        self.samples = []
        self.value_label.set_text("--")
        self.area.queue_draw()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        if width <= 4 or height <= 4:
            return False
        rounded_rect(cr, 1, 1, width - 2, height - 2, 5)
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.10)
        cr.fill()
        x0, x1 = 6.0, width - 6.0
        y0, y1 = 6.0, height - 6.0
        cr.set_line_width(1)
        for frac in (0.25, 0.5, 0.75):
            y = y0 + (y1 - y0) * frac
            cr.set_source_rgba(1, 1, 1, 0.07)
            cr.move_to(x0, y)
            cr.line_to(x1, y)
            cr.stroke()
        values = [value for value in self.samples if value is not None]
        if not values:
            return False
        if self.fixed_max is not None:
            max_value = float(self.fixed_max)
        else:
            raw_max = max(values)
            if raw_max <= 0:
                max_value = 1.0
            else:
                if self.unit == "\u00b0C":
                    raw_max = max(100.0, raw_max)
                max_value = raw_max * 1.12
                if max_value >= 100:
                    step = 10.0
                elif max_value >= 20:
                    step = 5.0
                else:
                    step = 1.0
                max_value = math.ceil(max_value / step) * step
        if max_value <= 0:
            max_value = 1.0
        total_points = self.max_points
        start = total_points - len(self.samples)
        points = []
        for index, value in enumerate(self.samples):
            if value is None:
                points.append(None)
                continue
            x = x0 + (x1 - x0) * (start + index) / max(1, total_points - 1)
            y = y1 - (y1 - y0) * max(0.0, min(1.0, value / max_value))
            points.append((x, y))
        red, green, blue = self.color
        fill_started = False
        for point in points:
            if point is None:
                continue
            if not fill_started:
                cr.move_to(point[0], y1)
                cr.line_to(point[0], point[1])
                fill_started = True
            else:
                cr.line_to(point[0], point[1])
        last_point = next((point for point in reversed(points) if point is not None), None)
        if fill_started and last_point is not None:
            cr.line_to(last_point[0], y1)
            cr.close_path()
            cr.set_source_rgba(red, green, blue, 0.16)
            cr.fill()
        cr.set_source_rgba(red, green, blue, 1.0)
        cr.set_line_width(1.8)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        line_started = False
        for point in points:
            if point is None:
                line_started = False
                continue
            if not line_started:
                cr.move_to(point[0], point[1])
                line_started = True
            else:
                cr.line_to(point[0], point[1])
        cr.stroke()
        if last_point is not None:
            cr.arc(last_point[0], last_point[1], 2.4, 0, 6.2832)
            cr.set_source_rgba(red, green, blue, 1.0)
            cr.fill()
        return False


class SettingsWindow(Gtk.Window):
    def __init__(self):
        Gdk.set_program_class("nvidia-overlay-settings")
        GLib.set_prgname("nvidia-overlay-settings")
        super().__init__(title="NVIDIA-overlay settings")
        self.settings = model.parse_settings(SETTINGS_FILE)
        self.language = self.settings["LANGUAGE"]
        self.default_power_limit = None
        try:
            gpu_data = gpu_monitor.query_gpu(self.settings.get("GPU_PCI", ""))
            gpu_data = gpu_data or {}
            self.default_power_limit = gpu_data.get("default_power_limit") or gpu_data.get("power_limit")
        except Exception:
            self.default_power_limit = None
        self.status_key = "status_ready"
        self.status_kwargs = {}
        self.applying = False
        self.updating = False
        self.metric_checks = {}
        self.metric_order = []
        self.order_list = None
        self.label_widgets = {}
        self.tabs = {}
        self.monitor_options = []
        self.position_options = []
        self.previous_style = self.settings.get("STYLE", "clean")
        self.monitor_cards = {}
        self.graph_cards = {}
        self.monitor_columns = []
        self.monitor_thread = None
        self.monitor_stop = None
        self.monitor_queue = queue.Queue()
        self.monitor_paused = False
        self.monitor_started = False
        self.monitor_latest = {}
        self.monitor_store = None
        self.monitor_timer_id = None
        self.monitor_interval = 1.0
        self.pause_button = None
        self.monitor_reset_button = None
        self.monitor_copy_button = None
        self.monitor_export_button = None
        self.monitor_info_label = None
        self.refresh_spin = None
        self.profile_combo = None
        self.profile_load_button = None
        self.profile_save_button = None
        self.profile_delete_button = None
        self.export_button = None
        self.import_button = None
        self.toggle_button = None

        self.set_default_size(1020, 760)
        self.set_border_width(0)
        settings = Gtk.Settings.get_default()
        if settings is not None:
            settings.set_property("gtk-application-prefer-dark-theme", True)
        icon = find_icon()
        if icon:
            try:
                self.set_icon_from_file(icon)
            except Exception:
                pass
        self.connect("delete-event", self.on_delete)
        self.connect("destroy", self.on_window_destroy)
        self.get_style_context().add_class("nvo-settings")

        css = Gtk.CssProvider()
        css.load_from_data(b"""
window.nvo-settings { background-color: #0d1218; color: #e8eef5; }
window.nvo-settings label { color: #dbe5f0; }
.nvo-root { background-color: #0d1218; }
.nvo-header { background-color: #121922; border: 1px solid #213042; border-radius: 14px; padding: 10px 14px; }
window.nvo-settings .nvo-header-title { font-size: 18px; font-weight: 800; color: #ffffff; }
window.nvo-settings .nvo-header-subtitle { font-size: 12px; color: #90a1b5; }
window.nvo-settings .nvo-header-badge { background-color: #76b900; color: #0c1300; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 800; }
.nvo-page { background-color: #0d1218; }
.nvo-card { background-color: #131b25; border: 1px solid #223043; border-radius: 14px; padding: 12px; }
window.nvo-settings .nvo-label { color: #b9c7d8; }
window.nvo-settings .nvo-muted { color: #8b9bb0; font-size: 12px; }
window.nvo-settings .nvo-monitor-info { color: #dbe5f0; }
.nvo-preview-box { background-color: #0a0f15; border: 1px solid #223043; border-radius: 14px; }
window.nvo-settings .nvo-preview-title { color: #e8eef5; font-weight: 700; }
window.nvo-settings .nvo-status { color: #8b9bb0; font-size: 12px; }
.nvo-order-row { background-color: #0f1620; border: 1px solid #223043; border-radius: 8px; padding: 2px 6px; }
.nvo-order-row button { padding: 2px 10px; font-size: 11px; }
notebook { background-color: transparent; }
notebook > header { background-color: #111821; border: 1px solid #223043; border-radius: 12px; padding: 4px; }
notebook > header tab { background-color: transparent; background-image: none; border: none; box-shadow: none; color: #9aacc1; padding: 6px 14px; margin: 0 2px; border-radius: 8px; min-height: 0; }
notebook > header tab:hover { background-color: #1a2532; color: #e8eef5; }
notebook > header tab:checked { background-color: #233520; color: #c8f27a; box-shadow: inset 0 -2px 0 #76b900; }
notebook > stack { background-color: transparent; }
button { background-image: none; background-color: #1a2430; color: #e8eef5; border: 1px solid #2b3a4d; border-radius: 8px; padding: 6px 12px; box-shadow: none; text-shadow: none; min-height: 0; }
button:hover { background-color: #223042; border-color: #3b4e66; }
button:active { background-color: #131c26; }
button:disabled { background-color: #131a22; border-color: #1d2936; color: #5d6d80; }
button.suggested-action { background-color: #76b900; background-image: none; border-color: #8bd200; color: #0b1200; font-weight: 700; }
button.suggested-action:hover { background-color: #86d000; }
button.nvo-ghost { background-color: transparent; border-color: transparent; color: #9aacc1; }
button.nvo-ghost:hover { background-color: #1a2532; color: #e8eef5; }
entry, spinbutton, menubutton, combobox button { background-image: none; background-color: #0b1118; color: #e8eef5; border: 1px solid #2a394b; border-radius: 8px; box-shadow: none; min-height: 0; }
entry:focus, spinbutton:focus, menubutton:focus { border-color: #76b900; }
spinbutton entry { border: none; background-color: transparent; padding: 0; }
spinbutton button { background-color: transparent; border: none; padding: 0 6px; min-width: 20px; }
checkbutton { color: #d6e0ea; padding: 2px 4px; }
checkbutton check { background-image: none; background-color: #0b1118; border: 1px solid #33465c; border-radius: 5px; color: #76b900; }
checkbutton check:checked { background-color: #76b900; border-color: #76b900; color: #0b1200; }
colorbutton button { padding: 3px; }
popover { background-color: #131b25; border: 1px solid #2a394b; border-radius: 10px; }
popover list { background-color: transparent; color: #e8eef5; }
popover list row { padding: 2px 4px; border-radius: 6px; }
popover list row:hover, popover list row:selected { background-color: #223042; }
list { background-color: transparent; color: #e8eef5; }
treeview { background-color: #0f1620; color: #e8eef5; }
treeview:selected { background-color: #223042; }
.monitor-card { background-color: #131b25; border: 1px solid #223043; border-radius: 12px; padding: 12px; }
.graph-card { background-color: #0f1620; border: 1px solid #1e2b3b; border-radius: 12px; padding: 10px; }
.mini-card { background-color: #131b25; border: 1px solid #223043; border-radius: 10px; padding: 8px; }
""")
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        outer.set_border_width(12)
        outer.get_style_context().add_class("nvo-root")
        self.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header.get_style_context().add_class("nvo-header")
        if icon:
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(icon, 44, 44)
                header_icon = Gtk.Image.new_from_pixbuf(pixbuf)
                header.pack_start(header_icon, False, False, 0)
            except Exception:
                pass
        header_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        self.header_title = Gtk.Label(label="NVIDIA-overlay", xalign=0)
        self.header_title.get_style_context().add_class("nvo-header-title")
        self.header_subtitle = Gtk.Label(label="", xalign=0)
        self.header_subtitle.get_style_context().add_class("nvo-header-subtitle")
        header_text.pack_start(self.header_title, False, False, 0)
        header_text.pack_start(self.header_subtitle, False, False, 0)
        header.pack_start(header_text, True, True, 0)
        self.header_badge = Gtk.Label(label="HUD")
        self.header_badge.get_style_context().add_class("nvo-header-badge")
        self.header_badge.set_valign(Gtk.Align.CENTER)
        header.pack_end(self.header_badge, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.notebook = Gtk.Notebook()
        outer.pack_start(self.notebook, True, True, 0)

        self.build_display_page()
        self.build_statistics_page()
        self.build_appearance_page()
        self.build_power_page()
        self.build_monitor_page()

        preview_frame = Gtk.Frame()
        preview_frame.set_shadow_type(Gtk.ShadowType.NONE)
        self.preview_frame = preview_frame
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        preview_box.set_border_width(8)
        preview_box.get_style_context().add_class("nvo-preview-box")
        preview_title = Gtk.Label()
        preview_title.set_xalign(0)
        preview_title.set_markup("<b></b>")
        preview_title.get_style_context().add_class("nvo-preview-title")
        self.preview_title = preview_title
        self.preview_area = Gtk.DrawingArea()
        self.preview_area.set_size_request(-1, 78)
        self.preview_area.connect("draw", self.on_preview_draw)
        preview_box.pack_start(preview_title, False, False, 0)
        preview_box.pack_start(self.preview_area, True, True, 0)
        preview_frame.add(preview_box)
        outer.pack_start(preview_frame, False, False, 0)
        self.notebook.connect("switch-page", self.on_notebook_switch)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        buttons.get_style_context().add_class("nvo-action-bar")
        self.open_button = Gtk.Button()
        self.open_button.connect("clicked", self.on_open_config)
        buttons.pack_start(self.open_button, False, False, 0)
        self.defaults_button = Gtk.Button()
        self.defaults_button.connect("clicked", self.on_defaults)
        buttons.pack_start(self.defaults_button, False, False, 0)
        self.toggle_button = Gtk.Button()
        self.toggle_button.connect("clicked", self.on_toggle_overlay)
        buttons.pack_start(self.toggle_button, False, False, 0)
        self.export_button = Gtk.Button()
        self.export_button.connect("clicked", self.on_export_settings)
        buttons.pack_start(self.export_button, False, False, 0)
        self.import_button = Gtk.Button()
        self.import_button.connect("clicked", self.on_import_settings)
        buttons.pack_start(self.import_button, False, False, 0)
        spacer = Gtk.Box()
        buttons.pack_start(spacer, True, True, 0)
        self.close_button = Gtk.Button()
        self.close_button.get_style_context().add_class("nvo-ghost")
        self.close_button.connect("clicked", self.on_close)
        buttons.pack_start(self.close_button, False, False, 0)
        self.save_button = Gtk.Button()
        self.save_button.set_receives_default(True)
        self.save_button.get_style_context().add_class("suggested-action")
        self.save_button.connect("clicked", self.on_save)
        buttons.pack_end(self.save_button, False, False, 0)
        outer.pack_start(buttons, False, False, 0)

        self.status_label = Gtk.Label()
        self.status_label.set_xalign(0)
        self.status_label.set_line_wrap(True)
        self.status_label.get_style_context().add_class("nvo-status")
        outer.pack_start(self.status_label, False, False, 0)

        self.populate_from_settings(self.settings)
        self.refresh_profiles()
        self.retranslate()
        self.update_preview()
        self.monitor_timer_id = GLib.timeout_add(250, self.poll_monitor)

    def t(self, key, **kwargs):
        table = TEXT.get(self.language, TEXT["en"])
        value = table.get(key, TEXT["en"].get(key, key))
        if kwargs:
            try:
                return value.format(**kwargs)
            except Exception:
                return value
        return value

    def make_label(self, key):
        label = Gtk.Label()
        label.set_xalign(0)
        label.get_style_context().add_class("nvo-label")
        self.label_widgets[key] = label
        return label

    def add_card_page(self, key, content, title):
        content.set_border_width(0)
        content.get_style_context().add_class("nvo-card")
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.get_style_context().add_class("nvo-page")
        page.set_border_width(8)
        page.pack_start(content, True, True, 0)
        self.tabs[key] = page
        self.notebook.append_page(page, Gtk.Label(label=title))

    def build_display_page(self):
        grid = Gtk.Grid()
        grid.set_border_width(0)
        grid.set_row_spacing(8)
        grid.set_column_spacing(12)

        row = 0
        grid.attach(self.make_label("position"), 0, row, 1, 1)
        self.position_combo = Dropdown()
        self.position_combo.connect("changed", self.on_position_changed)
        grid.attach(self.position_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("monitor"), 0, row, 1, 1)
        self.monitor_combo = Dropdown()
        self.monitor_combo.connect("changed", self.on_simple_changed)
        grid.attach(self.monitor_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("style"), 0, row, 1, 1)
        self.style_combo = Dropdown()
        self.style_combo.connect("changed", self.on_style_changed)
        grid.attach(self.style_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("preset"), 0, row, 1, 1)
        self.preset_combo = Dropdown()
        self.preset_combo.connect("changed", self.on_preset_changed)
        grid.attach(self.preset_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("language"), 0, row, 1, 1)
        self.language_combo = Dropdown()
        self.language_combo.connect("changed", self.on_language_changed)
        grid.attach(self.language_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("profile"), 0, row, 1, 1)
        profile_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.profile_combo = Dropdown()
        profile_box.pack_start(self.profile_combo, True, True, 0)
        self.profile_load_button = Gtk.Button()
        self.profile_load_button.connect("clicked", self.on_load_profile)
        profile_box.pack_start(self.profile_load_button, False, False, 0)
        self.profile_save_button = Gtk.Button()
        self.profile_save_button.connect("clicked", self.on_save_profile)
        profile_box.pack_start(self.profile_save_button, False, False, 0)
        self.profile_delete_button = Gtk.Button()
        self.profile_delete_button.connect("clicked", self.on_delete_profile)
        profile_box.pack_start(self.profile_delete_button, False, False, 0)
        grid.attach(profile_box, 1, row, 1, 1)
        row += 1

        self.desktop_check = Gtk.CheckButton()
        self.desktop_check.connect("toggled", self.on_simple_changed)
        grid.attach(self.desktop_check, 0, row, 2, 1)
        self.label_widgets["desktop_overlay"] = self.desktop_check
        row += 1

        self.labels_check = Gtk.CheckButton()
        self.labels_check.connect("toggled", self.on_labels_changed)
        grid.attach(self.labels_check, 0, row, 2, 1)
        self.label_widgets["show_labels"] = self.labels_check
        row += 1

        self.separators_check = Gtk.CheckButton()
        self.separators_check.connect("toggled", self.on_simple_changed)
        grid.attach(self.separators_check, 0, row, 2, 1)
        self.label_widgets["show_separators"] = self.separators_check

        self.add_card_page("display", grid, "Display")

    def build_statistics_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(0)
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(24)
        for index, metric in enumerate(model.ALL_METRICS):
            check = Gtk.CheckButton()
            check.connect("toggled", self.on_metric_toggled, metric)
            self.metric_checks[metric] = check
            grid.attach(check, index // 8, index % 8, 1, 1)
        box.pack_start(grid, False, False, 0)
        order_title = Gtk.Label()
        order_title.set_xalign(0)
        order_title.set_margin_top(10)
        self.label_widgets["hud_order"] = order_title
        box.pack_start(order_title, False, False, 0)
        self.order_list = Gtk.ListBox()
        self.order_list.set_selection_mode(Gtk.SelectionMode.NONE)
        box.pack_start(self.order_list, False, False, 0)
        self.add_card_page("statistics", box, "Statistics")

    def build_appearance_page(self):
        grid = Gtk.Grid()
        grid.set_border_width(0)
        grid.set_row_spacing(8)
        grid.set_column_spacing(12)

        row = 0
        grid.attach(self.make_label("color"), 0, row, 1, 1)
        self.color_button = Gtk.ColorButton()
        self.color_button.connect("color-set", self.on_color_set)
        grid.attach(self.color_button, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("bg_color"), 0, row, 1, 1)
        self.bg_color_button = Gtk.ColorButton()
        self.bg_color_button.connect("color-set", self.on_color_set)
        grid.attach(self.bg_color_button, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("bg_alpha"), 0, row, 1, 1)
        self.bg_alpha_spin = Gtk.SpinButton.new_with_range(0, 100, 1)
        self.bg_alpha_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.bg_alpha_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("text_color"), 0, row, 1, 1)
        self.text_color_button = Gtk.ColorButton()
        self.text_color_button.connect("color-set", self.on_color_set)
        grid.attach(self.text_color_button, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("round_corners"), 0, row, 1, 1)
        self.round_spin = Gtk.SpinButton.new_with_range(0, 20, 1)
        self.round_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.round_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("outline_thickness"), 0, row, 1, 1)
        self.outline_spin = Gtk.SpinButton.new_with_range(0, 5, 0.5)
        self.outline_spin.set_digits(1)
        self.outline_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.outline_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("font_size"), 0, row, 1, 1)
        self.font_spin = Gtk.SpinButton.new_with_range(8, 64, 1)
        self.font_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.font_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("offset_x"), 0, row, 1, 1)
        self.offset_x_spin = Gtk.SpinButton.new_with_range(0, 5000, 1)
        self.offset_x_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.offset_x_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("offset_y"), 0, row, 1, 1)
        self.offset_y_spin = Gtk.SpinButton.new_with_range(0, 5000, 1)
        self.offset_y_spin.connect("value-changed", self.on_spin_changed)
        grid.attach(self.offset_y_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("gpu_label"), 0, row, 1, 1)
        self.gpu_entry = Gtk.Entry()
        self.gpu_entry.connect("changed", self.on_simple_changed)
        grid.attach(self.gpu_entry, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("gpu_pci"), 0, row, 1, 1)
        self.gpu_pci_entry = Gtk.Entry()
        self.gpu_pci_entry.connect("changed", self.on_simple_changed)
        grid.attach(self.gpu_pci_entry, 1, row, 1, 1)

        self.add_card_page("appearance", grid, "Appearance")

    def build_power_page(self):
        grid = Gtk.Grid()
        grid.set_border_width(0)
        grid.set_row_spacing(8)
        grid.set_column_spacing(12)

        row = 0
        grid.attach(self.make_label("power_limit"), 0, row, 1, 1)
        self.power_limit_spin = Gtk.SpinButton.new_with_range(50, 100, 1)
        self.power_limit_spin.connect("value-changed", self.on_power_changed)
        grid.attach(self.power_limit_spin, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("temp_limit"), 0, row, 1, 1)
        self.temp_limit_spin = Gtk.SpinButton.new_with_range(0, 100, 1)
        self.temp_limit_spin.connect("value-changed", self.on_power_changed)
        grid.attach(self.temp_limit_spin, 1, row, 1, 1)
        row += 1

        self.power_info_label = Gtk.Label(xalign=0)
        self.power_info_label.set_line_wrap(True)
        self.power_info_label.get_style_context().add_class("nvo-muted")
        grid.attach(self.power_info_label, 0, row, 2, 1)

        self.add_card_page("power", grid, "Power")

    def build_monitor_page(self):
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_border_width(10)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.monitor_info_label = Gtk.Label(xalign=0)
        self.monitor_info_label.set_line_wrap(True)
        self.monitor_info_label.get_style_context().add_class("nvo-monitor-info")
        self.monitor_info_label.set_text(self.t("monitor_waiting"))
        toolbar.pack_start(self.monitor_info_label, True, True, 0)
        refresh_label = Gtk.Label()
        self.label_widgets["monitor_refresh"] = refresh_label
        toolbar.pack_start(refresh_label, False, False, 0)
        self.refresh_spin = Gtk.SpinButton.new_with_range(1, 10, 1)
        self.refresh_spin.set_value(1)
        self.refresh_spin.connect("value-changed", self.on_refresh_changed)
        toolbar.pack_start(self.refresh_spin, False, False, 0)
        self.monitor_export_button = Gtk.Button()
        self.monitor_export_button.connect("clicked", self.on_export_csv)
        toolbar.pack_end(self.monitor_export_button, False, False, 0)
        self.monitor_copy_button = Gtk.Button()
        self.monitor_copy_button.connect("clicked", self.on_copy_stats)
        toolbar.pack_end(self.monitor_copy_button, False, False, 0)
        self.monitor_reset_button = Gtk.Button()
        self.monitor_reset_button.connect("clicked", self.on_reset_graphs)
        toolbar.pack_end(self.monitor_reset_button, False, False, 0)
        self.pause_button = Gtk.Button()
        self.pause_button.connect("clicked", self.on_toggle_monitor_pause)
        toolbar.pack_end(self.pause_button, False, False, 0)
        box.pack_start(toolbar, False, False, 0)

        cards = Gtk.Grid()
        cards.set_column_spacing(10)
        cards.set_row_spacing(10)
        cards.set_column_homogeneous(True)
        card_specs = [
            ("gpu", "monitor_card_gpu"),
            ("vram", "monitor_card_vram"),
            ("temp", "monitor_card_temp"),
            ("power", "monitor_card_power"),
            ("fan", "monitor_card_fan"),
            ("clock", "monitor_card_clock"),
            ("cpu", "monitor_card_cpu"),
            ("ram", "monitor_card_ram"),
        ]
        for index, (key, label_key) in enumerate(card_specs):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            card.get_style_context().add_class("monitor-card")
            title = Gtk.Label(xalign=0)
            self.label_widgets[label_key] = title
            value = Gtk.Label(xalign=0)
            value.set_markup('<span size="x-large" weight="bold">--</span>')
            sub = Gtk.Label(xalign=0)
            sub.set_text("")
            card.pack_start(title, False, False, 0)
            card.pack_start(value, False, False, 0)
            card.pack_start(sub, False, False, 0)
            cards.attach(card, index % 4, index // 4, 1, 1)
            self.monitor_cards[key] = (value, sub)
        box.pack_start(cards, False, False, 0)

        graphs = Gtk.Grid()
        graphs.set_column_spacing(10)
        graphs.set_row_spacing(10)
        graphs.set_column_homogeneous(True)
        graph_specs = [
            ("gpu", "monitor_graph_gpu", "#76B900", "%", 100),
            ("vram", "monitor_graph_vram", "#3b82f6", "%", 100),
            ("temp", "monitor_graph_temp", "#f59e0b", "\u00b0C", None),
            ("power", "monitor_graph_power", "#a855f7", "W", None),
            ("fan", "monitor_graph_fan", "#06b6d4", "%", 100),
            ("fan_rpm", "monitor_graph_fan_rpm", "#14b8a6", "RPM", None),
            ("clock", "monitor_graph_clock", "#10b981", "MHz", None),
            ("vram_clock", "monitor_graph_vram_clock", "#22c55e", "MHz", None),
            ("cpu", "monitor_graph_cpu", "#ef4444", "%", 100),
            ("ram", "monitor_graph_ram", "#8b5cf6", "%", 100),
        ]
        for index, (key, title_key, color, unit, fixed_max) in enumerate(graph_specs):
            card = GraphCard(key, self.t(title_key), color, unit, fixed_max)
            card.set_hexpand(True)
            self.label_widgets[title_key] = card.title_label
            graphs.attach(card, index % 2, index // 2, 1, 1)
            self.graph_cards[key] = card
        box.pack_start(graphs, False, False, 0)

        processes_title = Gtk.Label(xalign=0)
        self.label_widgets["monitor_processes"] = processes_title
        box.pack_start(processes_title, False, False, 0)

        self.monitor_store = Gtk.ListStore(str, str, str, str, str, str)
        tree = Gtk.TreeView(model=self.monitor_store)
        columns = [
            ("monitor_pid", 0, 70),
            ("monitor_type", 1, 60),
            ("monitor_process", 2, 320),
            ("monitor_sm", 3, 70),
            ("monitor_mem", 4, 70),
            ("monitor_process_vram", 5, 90),
        ]
        for key, column_index, width in columns:
            renderer = Gtk.CellRendererText()
            column = Gtk.TreeViewColumn(self.t(key), renderer, text=column_index)
            column.set_resizable(True)
            column.set_min_width(width)
            tree.append_column(column)
            self.monitor_columns.append((column, key))
        process_scroll = Gtk.ScrolledWindow()
        process_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        process_scroll.set_min_content_height(170)
        process_scroll.add(tree)
        box.pack_start(process_scroll, False, False, 0)

        scroll.add(box)
        self.tabs["monitor"] = scroll
        self.notebook.append_page(scroll, Gtk.Label(label=self.t("tab_monitor")))

    def on_notebook_switch(self, notebook, page, page_num):
        frame = getattr(self, "preview_frame", None)
        if page is self.tabs.get("monitor"):
            if frame is not None:
                frame.hide()
            if not self.monitor_paused:
                self.start_monitor()
        elif frame is not None:
            frame.show()

    def start_monitor(self):
        if self.monitor_thread is not None and self.monitor_thread.is_alive():
            return
        self.monitor_started = True
        self.monitor_stop = threading.Event()
        self.monitor_thread = threading.Thread(
            target=self.monitor_worker, args=(self.monitor_stop,), daemon=True
        )
        self.monitor_thread.start()

    def monitor_worker(self, stop_event):
        cpu_sampler = gpu_monitor.CpuSampler()
        last_gpu = {}
        processes = []
        last_process_time = 0.0
        while not stop_event.is_set():
            started = time.time()
            try:
                pci = self.settings.get("GPU_PCI", "")
                gpu = gpu_monitor.query_gpu(pci)
                if gpu:
                    last_gpu = gpu
                if started - last_process_time >= 2.0:
                    processes = gpu_monitor.sample_processes()
                    last_process_time = time.time()
                sample = {}
                sample.update(last_gpu)
                sample.update(cpu_sampler.collect())
                sample["processes"] = processes
                sample["timestamp"] = time.time()
                while not self.monitor_queue.empty():
                    try:
                        self.monitor_queue.get_nowait()
                    except queue.Empty:
                        break
                self.monitor_queue.put(sample)
            except Exception:
                pass
            elapsed = time.time() - started
            stop_event.wait(max(0.2, self.monitor_interval - elapsed))

    def poll_monitor(self):
        latest = None
        while True:
            try:
                latest = self.monitor_queue.get_nowait()
            except queue.Empty:
                break
        if latest is not None and not self.monitor_paused:
            self.update_monitor(latest)
        return True

    def format_metric(self, value, decimals, suffix):
        if value is None:
            return "N/A"
        if decimals == 0:
            return f"{value:.0f}{suffix}"
        return f"{value:.{decimals}f}{suffix}"

    def set_monitor_card(self, key, value, sub=""):
        value_label, sub_label = self.monitor_cards[key]
        escaped = GLib.markup_escape_text(str(value))
        value_label.set_markup(f'<span size="x-large" weight="bold">{escaped}</span>')
        sub_label.set_text(str(sub))

    def update_monitor(self, sample):
        self.monitor_latest = sample
        gpu_name = sample.get("name", "")
        driver = sample.get("driver", "")
        pci = sample.get("pci", "")
        if gpu_name:
            parts = [gpu_name]
            if driver:
                parts.append(f"driver {driver}")
            if pci:
                parts.append(f"PCI {pci}")
            self.monitor_info_label.set_text("  \u00b7  ".join(parts))
        else:
            self.monitor_info_label.set_text(self.t("monitor_no_gpu"))

        self.set_monitor_card("gpu", self.format_metric(sample.get("gpu_util"), 0, "%"), gpu_name)
        vram_used = sample.get("vram_used_mib")
        vram_total = sample.get("vram_total_mib")
        vram_sub = ""
        if vram_used is not None and vram_total is not None:
            vram_sub = f"{vram_used / 1024.0:.1f} / {vram_total / 1024.0:.1f} GiB"
        self.set_monitor_card("vram", self.format_metric(sample.get("vram_pct"), 0, "%"), vram_sub)
        temp_parts = []
        if sample.get("temp_memory") is not None:
            temp_parts.append(f"memory {sample.get('temp_memory'):.0f} \u00b0C")
        if sample.get("temp_limit") is not None:
            temp_parts.append(f"limit {sample.get('temp_limit'):.0f} \u00b0C")
        if not temp_parts:
            temp_parts.append("GPU")
        self.set_monitor_card("temp", self.format_metric(sample.get("temp"), 0, " \u00b0C"), "  \u00b7  ".join(temp_parts))
        power_sub = ""
        if sample.get("power_limit") is not None:
            power_sub = f"limit {sample.get('power_limit'):.0f} W"
        self.set_monitor_card("power", self.format_metric(sample.get("power"), 1, " W"), power_sub)
        fan_rpm = sample.get("fan_rpm")
        self.set_monitor_card(
            "fan",
            self.format_metric(sample.get("fan"), 0, " %"),
            f"{fan_rpm:.0f} RPM" if fan_rpm is not None else "GPU fan",
        )
        clock_sub = ""
        if sample.get("clock_memory") is not None:
            clock_sub = f"VRAM {sample.get('clock_memory'):.0f} MHz"
        self.set_monitor_card("clock", self.format_metric(sample.get("clock_graphics"), 0, " MHz"), clock_sub)
        cpu_sub_parts = []
        if sample.get("cpu_temp") is not None:
            cpu_sub_parts.append(f"{sample.get('cpu_temp'):.0f} \u00b0C")
        if sample.get("cpu_clock") is not None:
            cpu_sub_parts.append(f"{sample.get('cpu_clock'):.0f} MHz")
        self.set_monitor_card("cpu", self.format_metric(sample.get("cpu_usage"), 0, " %"), "  \u00b7  ".join(cpu_sub_parts))
        ram_sub = ""
        if sample.get("ram_used_gib") is not None and sample.get("ram_total_gib") is not None:
            ram_sub = f"{sample.get('ram_used_gib'):.1f} / {sample.get('ram_total_gib'):.1f} GiB"
        self.set_monitor_card("ram", self.format_metric(sample.get("ram_pct"), 0, " %"), ram_sub)

        graph_values = {
            "gpu": sample.get("gpu_util"),
            "vram": sample.get("vram_pct"),
            "temp": sample.get("temp"),
            "power": sample.get("power"),
            "fan": sample.get("fan"),
            "fan_rpm": fan_rpm,
            "clock": sample.get("clock_graphics"),
            "vram_clock": sample.get("clock_memory"),
            "cpu": sample.get("cpu_usage"),
            "ram": sample.get("ram_pct"),
        }
        for key, value in graph_values.items():
            if key in self.graph_cards:
                self.graph_cards[key].add_sample(value)

        store = self.monitor_store
        if store is not None:
            store.clear()
            processes = sample.get("processes") or []
            for process in processes:
                sm = process.get("sm")
                mem = process.get("mem")
                vram = process.get("vram_mib")
                if vram is None:
                    vram_text = "-"
                elif vram >= 1024:
                    vram_text = f"{vram / 1024.0:.1f} GiB"
                else:
                    vram_text = f"{vram:.0f} MiB"
                store.append(
                    [
                        process.get("pid", ""),
                        process.get("type", ""),
                        process.get("command", ""),
                        "-" if sm is None else f"{sm:.0f}%",
                        "-" if mem is None else f"{mem:.0f}%",
                        vram_text,
                    ]
                )
            if not processes:
                store.append(["", "", self.t("monitor_no_processes"), "", "", ""])

    def on_toggle_monitor_pause(self, button):
        self.monitor_paused = not self.monitor_paused
        if self.monitor_paused:
            if self.monitor_stop is not None:
                self.monitor_stop.set()
        else:
            self.start_monitor()
        self.pause_button.set_label(self.t("monitor_resume") if self.monitor_paused else self.t("monitor_pause"))

    def on_reset_graphs(self, button):
        for card in self.graph_cards.values():
            card.clear()
        self.set_status("monitor_graphs_reset")

    def on_copy_stats(self, button):
        sample = self.monitor_latest
        lines = [
            self.monitor_info_label.get_text() if self.monitor_info_label is not None else "",
            f"GPU usage: {self.format_metric(sample.get('gpu_util'), 0, '%')}",
            f"VRAM: {self.format_metric(sample.get('vram_pct'), 0, '%')} ({self.format_metric(sample.get('vram_used_mib'), 0, ' MiB')} / {self.format_metric(sample.get('vram_total_mib'), 0, ' MiB')})",
            f"Temperature: {self.format_metric(sample.get('temp'), 0, ' \u00b0C')}",
            f"Power: {self.format_metric(sample.get('power'), 1, ' W')} / {self.format_metric(sample.get('power_limit'), 0, ' W')}",
            f"Fan: {self.format_metric(sample.get('fan'), 0, ' %')} ({self.format_metric(sample.get('fan_rpm'), 0, ' RPM')})",
            f"GPU clock: {self.format_metric(sample.get('clock_graphics'), 0, ' MHz')}",
            f"VRAM clock: {self.format_metric(sample.get('clock_memory'), 0, ' MHz')}",
            f"CPU usage: {self.format_metric(sample.get('cpu_usage'), 0, '%')}",
            f"CPU temperature: {self.format_metric(sample.get('cpu_temp'), 0, ' \u00b0C')}",
            f"RAM: {self.format_metric(sample.get('ram_pct'), 0, '%')}",
        ]
        processes = sample.get("processes") or []
        if processes:
            lines.append("GPU processes:")
            for process in processes:
                sm = "-" if process.get("sm") is None else f"{process.get('sm'):.0f}%"
                mem = "-" if process.get("mem") is None else f"{process.get('mem'):.0f}%"
                vram = process.get("vram_mib")
                vram_text = "-" if vram is None else f"{vram:.0f} MiB"
                lines.append(f"  {process.get('pid')}  {process.get('type')}  {sm}  {mem}  {vram_text}  {process.get('command')}")
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text("\n".join(lines), -1)
        clipboard.store()
        self.set_status("monitor_copied")

    def on_refresh_changed(self, spin):
        self.monitor_interval = float(spin.get_value())

    def on_export_csv(self, button):
        dialog = Gtk.FileChooserDialog(
            title=self.t("monitor_export"),
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(
            self.t("monitor_cancel"),
            Gtk.ResponseType.CANCEL,
            self.t("monitor_save"),
            Gtk.ResponseType.ACCEPT,
        )
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name(f"nvidia-overlay-gpu-{time.strftime('%Y%m%d-%H%M%S')}.csv")
        response = dialog.run()
        filename = dialog.get_filename()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT or not filename:
            return
        if not filename.lower().endswith(".csv"):
            filename += ".csv"
        if self.export_history_csv(filename):
            self.set_status("monitor_exported", path=filename)
        else:
            self.set_status("monitor_export_failed")

    def export_history_csv(self, filename):
        columns = [
            ("gpu", "gpu_util"),
            ("vram", "vram_pct"),
            ("temp", "temp"),
            ("power", "power"),
            ("fan", "fan"),
            ("fan_rpm", "fan_rpm"),
            ("clock", "clock_graphics"),
            ("vram_clock", "clock_memory"),
            ("cpu", "cpu_usage"),
            ("ram", "ram_pct"),
        ]
        try:
            max_len = max(
                (len(self.graph_cards[key].samples) for key, _ in columns if key in self.graph_cards),
                default=0,
            )
            with open(filename, "w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow([key for key, _ in columns])
                for index in range(max_len):
                    row = []
                    for key, _field in columns:
                        card = self.graph_cards.get(key)
                        value = None
                        if card is not None:
                            offset = max_len - len(card.samples)
                            sample_index = index - offset
                            if 0 <= sample_index < len(card.samples):
                                value = card.samples[sample_index]
                        row.append("" if value is None else f"{value:.2f}")
                    writer.writerow(row)
            return True
        except OSError:
            return False

    def on_window_destroy(self, widget):
        if self.monitor_stop is not None:
            self.monitor_stop.set()
        if self.monitor_timer_id is not None:
            GLib.source_remove(self.monitor_timer_id)
            self.monitor_timer_id = None

    def position_items(self):
        items = []
        for position in model.POSITIONS:
            key = "position_" + position.replace("-", "_")
            items.append((position, self.t(key)))
        return items

    def populate_from_settings(self, settings):
        self.updating = True
        self.language = settings.get("LANGUAGE", "en")
        self.rebuild_combos()
        self.select_combo_id(self.position_combo, settings["POSITION"], self.position_options)
        self.select_monitor(settings["MONITOR"])
        self.select_combo_id(self.style_combo, settings["STYLE"], [("clean", "style_clean"), ("nvidia", "style_nvidia")])
        self.select_combo_id(self.preset_combo, settings["PRESET"], [(name, "preset_" + name) for name in model.PRESET_ORDER])
        self.select_combo_id(self.language_combo, settings["LANGUAGE"], [("en", "language_en"), ("nl", "language_nl")])
        self.desktop_check.set_active(settings["DESKTOP_OVERLAY"] == "1")
        self.labels_check.set_active(settings["SHOW_LABELS"] == "1")
        self.separators_check.set_active(settings["SHOW_SEPARATORS"] == "1")
        self.separators_check.set_sensitive(settings["SHOW_LABELS"] != "1")
        ordered_metrics = settings["METRICS"].split()
        metrics = set(ordered_metrics)
        self.metric_order = []
        for metric in ordered_metrics:
            if metric in metrics and metric not in self.metric_order:
                self.metric_order.append(metric)
        for metric in model.ALL_METRICS:
            if metric in metrics and metric not in self.metric_order:
                self.metric_order.append(metric)
        for metric, check in self.metric_checks.items():
            check.set_active(metric in metrics)
        self.update_order_list()
        rgba = Gdk.RGBA()
        rgba.parse("#" + settings["ACCENT"])
        self.color_button.set_rgba(rgba)
        rgba.parse("#" + settings["BACKGROUND_COLOR"])
        self.bg_color_button.set_rgba(rgba)
        rgba.parse("#" + settings["TEXT_COLOR"])
        self.text_color_button.set_rgba(rgba)
        alpha = settings.get("BACKGROUND_ALPHA", "auto")
        if not str(alpha).isdigit():
            alpha = 0 if settings["STYLE"] == "clean" else 55
        self.bg_alpha_spin.set_value(int(alpha))
        self.round_spin.set_value(int(settings["ROUND_CORNERS"]))
        self.outline_spin.set_value(float(settings["OUTLINE_THICKNESS"]))
        self.power_limit_spin.set_value(int(settings["POWER_LIMIT_PCT"]))
        self.temp_limit_spin.set_value(int(settings["TEMP_LIMIT_C"]))
        self.font_spin.set_value(int(settings["FONT_SIZE"]))
        self.offset_x_spin.set_value(int(settings["OFFSET_X"]))
        self.offset_y_spin.set_value(int(settings["OFFSET_Y"]))
        self.gpu_entry.set_text(settings.get("GPU_LABEL", ""))
        self.gpu_pci_entry.set_text(settings.get("GPU_PCI", ""))
        self.color_button.set_sensitive(settings["STYLE"] == "nvidia")
        self.previous_style = settings["STYLE"]
        self.updating = False

    def rebuild_combos(self):
        self.position_options = self.position_items()
        self.position_combo.remove_all()
        for value, label in self.position_options:
            self.position_combo.append(value, label)

        self.monitor_options = [("primary", self.t("monitor_primary"))]
        for index, width, height in list_monitors():
            if width and height:
                label = self.t("monitor_number", number=index + 1, width=width, height=height)
            else:
                label = self.t("monitor_number_only", number=index + 1)
            self.monitor_options.append((str(index), label))
        self.monitor_combo.remove_all()
        for value, label in self.monitor_options:
            self.monitor_combo.append(value, label)

        self.style_combo.remove_all()
        self.style_combo.append("clean", self.t("style_clean"))
        self.style_combo.append("nvidia", self.t("style_nvidia"))

        self.preset_combo.remove_all()
        for name in model.PRESET_ORDER:
            self.preset_combo.append(name, self.t("preset_" + name))

        self.language_combo.remove_all()
        self.language_combo.append("en", self.t("language_en"))
        self.language_combo.append("nl", self.t("language_nl"))

    def select_combo_id(self, combo, wanted, options):
        values = [value for value, _ in options]
        if wanted not in values:
            if options:
                combo.set_active_id(options[0][0])
            return
        combo.set_active_id(wanted)

    def select_monitor(self, monitor):
        values = [value for value, _ in self.monitor_options]
        if monitor not in values:
            self.monitor_combo.append(monitor, self.t("monitor_number_only", number=int(monitor) + 1) if monitor.isdigit() else monitor)
            values.append(monitor)
        self.monitor_combo.set_active_id(monitor)

    def retranslate(self):
        saved = self.status_key == "status_saved"
        self.set_title(self.t("window_saved") if saved else self.t("window_title"))
        self.header_title.set_text(self.t("header_title"))
        self.header_subtitle.set_text(self.t("header_subtitle"))
        self.notebook.set_tab_label_text(self.tabs["display"], self.t("tab_display"))
        self.notebook.set_tab_label_text(self.tabs["statistics"], self.t("tab_statistics"))
        self.notebook.set_tab_label_text(self.tabs["appearance"], self.t("tab_appearance"))
        self.notebook.set_tab_label_text(self.tabs["power"], self.t("tab_power"))
        self.notebook.set_tab_label_text(self.tabs["monitor"], self.t("tab_monitor"))
        for column, key in self.monitor_columns:
            column.set_title(self.t(key))
        if self.pause_button is not None:
            self.pause_button.set_label(self.t("monitor_resume") if self.monitor_paused else self.t("monitor_pause"))
        if self.monitor_reset_button is not None:
            self.monitor_reset_button.set_label(self.t("monitor_reset"))
        if self.monitor_copy_button is not None:
            self.monitor_copy_button.set_label(self.t("monitor_copy"))
        if self.monitor_export_button is not None:
            self.monitor_export_button.set_label(self.t("monitor_export"))
        if self.toggle_button is not None:
            self.toggle_button.set_label(self.t("toggle_overlay"))
        if self.profile_load_button is not None:
            self.profile_load_button.set_label(self.t("profile_load"))
            self.profile_save_button.set_label(self.t("profile_save"))
            self.profile_delete_button.set_label(self.t("profile_delete"))
            self.export_button.set_label(self.t("export_settings"))
            self.import_button.set_label(self.t("import_settings"))
            self.refresh_profiles(self.active_id(self.profile_combo))
        if self.monitor_info_label is not None and not self.monitor_latest:
            self.monitor_info_label.set_text(self.t("monitor_waiting"))
        labels = TEXT.get(self.language, TEXT["en"])["metric_labels"]
        for key, widget in self.label_widgets.items():
            if key in labels:
                widget.set_label(labels[key])
            elif isinstance(widget, Gtk.CheckButton):
                widget.set_label(self.t(key))
            else:
                widget.set_text(self.t(key))
        for metric, check in self.metric_checks.items():
            check.set_label(labels[metric])
        self.update_order_list()
        self.preview_title.set_markup("<b>" + GLib.markup_escape_text(self.t("preview")) + "</b>")
        self.save_button.set_label(self.t("save"))
        self.defaults_button.set_label(self.t("defaults"))
        self.open_button.set_label(self.t("open_config"))
        self.close_button.set_label(self.t("close"))
        current = self.current_settings()
        self.updating = True
        self.rebuild_combos()
        self.select_combo_id(self.position_combo, current["POSITION"], self.position_options)
        self.select_monitor(current["MONITOR"])
        self.select_combo_id(self.style_combo, current["STYLE"], [("clean", "style_clean"), ("nvidia", "style_nvidia")])
        self.select_combo_id(self.preset_combo, current["PRESET"], [(name, "preset_" + name) for name in model.PRESET_ORDER])
        self.select_combo_id(self.language_combo, current["LANGUAGE"], [("en", "language_en"), ("nl", "language_nl")])
        self.color_button.set_sensitive(current["STYLE"] == "nvidia")
        self.updating = False
        self.update_power_info()
        self.update_status_label()

    def update_status_label(self):
        text = self.t(self.status_key, **self.status_kwargs)
        self.status_label.set_text(text)

    def set_status(self, key, **kwargs):
        self.status_key = key
        self.status_kwargs = kwargs
        self.update_status_label()

    def active_id(self, combo):
        value = combo.get_active_id()
        return value if value is not None else ""

    def current_metrics(self):
        active = {metric for metric, check in self.metric_checks.items() if check.get_active()}
        ordered = [metric for metric in self.metric_order if metric in active]
        for metric in model.ALL_METRICS:
            if metric in active and metric not in ordered:
                ordered.append(metric)
        return ordered

    def current_groups(self):
        return model.groups_in_order(self.current_metrics())

    def update_order_list(self):
        if self.order_list is None:
            return
        for child in self.order_list.get_children():
            self.order_list.remove(child)
        groups = self.current_groups()
        for index, group in enumerate(groups):
            row = Gtk.ListBoxRow()
            row.set_activatable(False)
            row.set_selectable(False)
            row.get_style_context().add_class("nvo-order-row")
            row.set_margin_top(1)
            row.set_margin_bottom(1)
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.set_border_width(1)
            label = Gtk.Label(label=self.t("order_group_" + group), xalign=0)
            box.pack_start(label, True, True, 0)
            up = Gtk.Button(label=self.t("order_up"))
            up.set_sensitive(index > 0)
            up.connect("clicked", lambda _button, group=group: self.move_group(group, -1))
            box.pack_start(up, False, False, 0)
            down = Gtk.Button(label=self.t("order_down"))
            down.set_sensitive(index < len(groups) - 1)
            down.connect("clicked", lambda _button, group=group: self.move_group(group, 1))
            box.pack_start(down, False, False, 0)
            row.add(box)
            self.order_list.add(row)
        self.order_list.show_all()

    def update_preset_for_metrics(self, metrics):
        preset = model.preset_for_metrics(metrics) if metrics else "custom"
        self.updating = True
        self.preset_combo.set_active_id(preset)
        self.updating = False

    def move_group(self, group, delta):
        groups = self.current_groups()
        if group not in groups:
            return
        index = groups.index(group)
        new_index = index + delta
        if new_index < 0 or new_index >= len(groups):
            return
        groups[index], groups[new_index] = groups[new_index], groups[index]
        metrics = self.current_metrics()
        reordered = []
        for item in groups:
            for metric in metrics:
                if model.metric_group(metric) == item:
                    reordered.append(metric)
        self.metric_order = reordered
        self.update_preset_for_metrics(reordered)
        self.update_order_list()
        self.update_preview()

    def current_settings(self):
        accent = rgba_to_hex(self.color_button.get_rgba())
        background_color = rgba_to_hex(self.bg_color_button.get_rgba())
        text_color = rgba_to_hex(self.text_color_button.get_rgba())
        settings = dict(self.settings)
        settings.update(
            {
                "LANGUAGE": self.active_id(self.language_combo) or "en",
                "POSITION": self.active_id(self.position_combo) or "top-left",
                "MONITOR": self.active_id(self.monitor_combo) or "primary",
                "STYLE": self.active_id(self.style_combo) or "clean",
                "PRESET": self.active_id(self.preset_combo) or "custom",
                "DESKTOP_OVERLAY": "1" if self.desktop_check.get_active() else "0",
                "SHOW_LABELS": "1" if self.labels_check.get_active() else "0",
                "SHOW_SEPARATORS": "1" if self.separators_check.get_active() else "0",
                "METRICS": " ".join(self.current_metrics()),
                "ACCENT": accent,
                "BACKGROUND_COLOR": background_color,
                "BACKGROUND_ALPHA": str(int(self.bg_alpha_spin.get_value())),
                "TEXT_COLOR": text_color,
                "ROUND_CORNERS": str(int(self.round_spin.get_value())),
                "OUTLINE_THICKNESS": f"{float(self.outline_spin.get_value()):.1f}",
                "POWER_LIMIT_PCT": str(int(self.power_limit_spin.get_value())),
                "TEMP_LIMIT_C": str(int(self.temp_limit_spin.get_value())),
                "FONT_SIZE": str(int(self.font_spin.get_value())),
                "OFFSET_X": str(int(self.offset_x_spin.get_value())),
                "OFFSET_Y": str(int(self.offset_y_spin.get_value())),
                "GPU_LABEL": self.gpu_entry.get_text().strip(),
                "GPU_PCI": self.gpu_pci_entry.get_text().strip(),
            }
        )
        return settings

    def profiles_dir(self):
        return os.path.join(CONFIG_DIR, "profiles")

    def list_profile_names(self):
        try:
            names = []
            for entry in sorted(os.listdir(self.profiles_dir())):
                if entry.endswith(".conf") and os.path.isfile(os.path.join(self.profiles_dir(), entry)):
                    names.append(entry[:-5])
            return names
        except OSError:
            return []

    def refresh_profiles(self, select=None):
        if self.profile_combo is None:
            return
        previous = select if select is not None else self.active_id(self.profile_combo)
        self.profile_combo.remove_all()
        self.profile_combo.append("", self.t("profile_default"))
        names = self.list_profile_names()
        for name in names:
            self.profile_combo.append(name, name)
        if previous and previous in names:
            self.profile_combo.set_active_id(previous)
        else:
            self.profile_combo.set_active(0)

    def ask_profile_name(self):
        dialog = Gtk.Dialog(title=self.t("profile_name"), transient_for=self, modal=True)
        dialog.add_buttons(self.t("cancel"), Gtk.ResponseType.CANCEL, self.t("ok"), Gtk.ResponseType.OK)
        entry = Gtk.Entry()
        entry.set_activates_default(True)
        dialog.get_content_area().set_border_width(12)
        dialog.get_content_area().pack_start(Gtk.Label(label=self.t("profile_name"), xalign=0), False, False, 6)
        dialog.get_content_area().pack_start(entry, False, False, 0)
        dialog.set_default_response(Gtk.ResponseType.OK)
        dialog.show_all()
        response = dialog.run()
        name = entry.get_text().strip()
        dialog.destroy()
        if response != Gtk.ResponseType.OK:
            return None
        if not name or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for char in name):
            self.set_status("profile_invalid")
            return None
        return name

    def on_load_profile(self, button):
        name = self.active_id(self.profile_combo)
        if not name:
            self.set_status("profile_loaded")
            return
        path = os.path.join(self.profiles_dir(), name + ".conf")
        if not os.path.isfile(path):
            self.set_status("settings_error")
            return
        loaded = model.parse_settings(path)
        loaded["GPU_PCI"] = self.settings.get("GPU_PCI", loaded.get("GPU_PCI", ""))
        if not loaded.get("GPU_LABEL"):
            loaded["GPU_LABEL"] = self.settings.get("GPU_LABEL", "")
        self.settings = loaded
        self.populate_from_settings(loaded)
        self.update_preview()
        self.set_status("profile_loaded")

    def on_save_profile(self, button):
        name = self.ask_profile_name()
        if not name:
            return
        path = os.path.join(self.profiles_dir(), name + ".conf")
        try:
            model.save_settings(path, self.current_settings())
        except OSError:
            self.set_status("settings_error")
            return
        self.refresh_profiles(name)
        self.set_status("profile_saved", name=name)

    def on_delete_profile(self, button):
        name = self.active_id(self.profile_combo)
        if not name:
            return
        path = os.path.join(self.profiles_dir(), name + ".conf")
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            self.set_status("settings_error")
            return
        self.refresh_profiles()
        self.set_status("profile_deleted", name=name)

    def on_export_settings(self, button):
        dialog = Gtk.FileChooserDialog(
            title=self.t("export_settings"),
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(self.t("cancel"), Gtk.ResponseType.CANCEL, self.t("ok"), Gtk.ResponseType.ACCEPT)
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name("nvidia-overlay-settings.conf")
        response = dialog.run()
        filename = dialog.get_filename()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT or not filename:
            return
        try:
            with open(filename, "w", encoding="utf-8") as handle:
                handle.write(model.render_settings(self.current_settings()))
        except OSError:
            self.set_status("settings_error")
            return
        self.set_status("settings_exported", path=filename)

    def on_import_settings(self, button):
        dialog = Gtk.FileChooserDialog(
            title=self.t("import_settings"),
            transient_for=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(self.t("cancel"), Gtk.ResponseType.CANCEL, self.t("ok"), Gtk.ResponseType.ACCEPT)
        response = dialog.run()
        filename = dialog.get_filename()
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT or not filename:
            return
        try:
            with open(filename, "r", encoding="utf-8") as handle:
                content = handle.read()
            tmp_path = os.path.join(os.environ.get("TMPDIR") or "/tmp", f"nvidia-overlay-import-{os.getpid()}.conf")
            with open(tmp_path, "w", encoding="utf-8") as handle:
                handle.write(content)
            imported = model.parse_settings(tmp_path)
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        except OSError:
            self.set_status("settings_error")
            return
        imported["GPU_PCI"] = self.settings.get("GPU_PCI", imported.get("GPU_PCI", ""))
        self.settings = imported
        self.populate_from_settings(imported)
        self.refresh_profiles()
        self.update_preview()
        self.set_status("settings_imported")

    def on_position_changed(self, combo):
        self.update_preview()

    def on_style_changed(self, combo):
        if self.updating:
            return
        style = self.active_id(self.style_combo)
        GLib.idle_add(self.apply_style_change, style)

    def apply_style_change(self, style):
        previous = getattr(self, "previous_style", style)
        if previous != style:
            alpha = int(self.bg_alpha_spin.get_value())
            if previous == "clean" and style == "nvidia" and alpha == 0:
                self.bg_alpha_spin.set_value(55)
            elif previous == "nvidia" and style == "clean" and alpha == 55:
                self.bg_alpha_spin.set_value(0)
        self.previous_style = style
        self.color_button.set_sensitive(style == "nvidia")
        self.update_preview()
        return False

    def on_preset_changed(self, combo):
        if self.updating:
            return
        preset = self.active_id(self.preset_combo)
        if preset in model.PRESETS:
            GLib.idle_add(self.apply_preset_change, preset)

    def apply_preset_change(self, preset):
        wanted = set(model.PRESETS.get(preset, ()))
        self.updating = True
        for metric, check in self.metric_checks.items():
            check.set_active(metric in wanted)
        self.metric_order = list(model.PRESETS.get(preset, ()))
        self.updating = False
        self.update_order_list()
        self.update_preview()
        return False

    def on_metric_toggled(self, check, metric):
        if self.updating:
            return
        GLib.idle_add(self.apply_metric_change)

    def apply_metric_change(self):
        metrics = self.current_metrics()
        self.metric_order = list(metrics)
        self.update_preset_for_metrics(metrics)
        self.update_order_list()
        self.update_preview()
        return False

    def on_labels_changed(self, check):
        self.separators_check.set_sensitive(not check.get_active())
        self.update_preview()

    def on_language_changed(self, combo):
        if self.updating:
            return
        language = self.active_id(self.language_combo) or "en"
        if language == self.language:
            return
        self.language = language
        GLib.idle_add(self.apply_language_change)

    def apply_language_change(self):
        was_updating = self.updating
        self.updating = True
        self.retranslate()
        self.updating = was_updating
        self.update_preview()
        return False

    def on_color_set(self, button):
        self.update_preview()

    def on_spin_changed(self, spin):
        self.update_preview()

    def on_power_changed(self, spin):
        self.update_power_info()

    def update_power_info(self):
        if self.power_limit_spin is None or self.temp_limit_spin is None:
            return
        pct = int(self.power_limit_spin.get_value())
        temp = int(self.temp_limit_spin.get_value())
        text = ""
        if self.default_power_limit:
            target = int(self.default_power_limit * pct / 100.0 + 0.5)
            text = self.t("power_info", default=f"{self.default_power_limit:.0f}", pct=pct, target=target)
        helper_available = os.path.isfile("/etc/nvidia-overlay/gpu-power-helper") or shutil.which("nvidia-overlay-power-helper") is not None
        if (pct < 100 or temp > 0) and not helper_available:
            extra = self.t("power_info_setup")
            text = (text + "\n" if text else "") + extra
        self.power_info_label.set_text(text)

    def on_simple_changed(self, widget):
        self.update_preview()

    def preview_markup(self):
        settings = self.current_settings()
        metrics = settings["METRICS"].split()
        labels = TEXT.get(self.language, TEXT["en"])["preview_labels"]
        show_labels = settings["SHOW_LABELS"] == "1"
        show_separators = settings["SHOW_SEPARATORS"] == "1"
        style = settings["STYLE"]
        accent = "#" + settings["ACCENT"]
        text_color = "#" + settings["TEXT_COLOR"]
        items = []
        plain_items = []
        last_group = None
        for metric in metrics:
            label = labels.get(metric, metric)
            if not label:
                continue
            value = SAMPLE_VALUES.get(metric, "N/A")
            if style == "clean":
                color = text_color
                weight = "bold"
            else:
                if metric in ("fps", "fps_1pct", "frametime", "frametime_graph", "vram") or metric.startswith("gpu"):
                    color = accent
                else:
                    color = text_color
                weight = "normal"
            label_esc = GLib.markup_escape_text(label)
            value_esc = GLib.markup_escape_text(value)
            if show_labels:
                items.append(
                    f'<span foreground="{color}" weight="normal">{label_esc}</span> '
                    f'<span foreground="{text_color}" weight="{weight}">{value_esc}</span>'
                )
                plain_items.append(
                    f'<span weight="normal">{label_esc}</span> '
                    f'<span weight="{weight}">{value_esc}</span>'
                )
            else:
                group = metric_group(metric)
                if show_separators and last_group is not None and group != last_group:
                    items.append(f'<span foreground="{text_color}" weight="normal">|</span>')
                    plain_items.append('<span weight="normal">|</span>')
                items.append(f'<span foreground="{text_color}" weight="{weight}">{value_esc}</span>')
                plain_items.append(f'<span weight="{weight}">{value_esc}</span>')
                last_group = group
        return "  ".join(items), "  ".join(plain_items), settings

    def on_preview_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        rounded_rect(cr, 0.5, 0.5, width - 1, height - 1, 8)
        cr.set_source_rgba(0.10, 0.11, 0.13, 1.0)
        cr.fill()
        rounded_rect(cr, 0.5, 0.5, width - 1, height - 1, 8)
        cr.set_source_rgba(0.35, 0.38, 0.42, 1.0)
        cr.set_line_width(1)
        cr.stroke()
        markup, plain_markup, settings = self.preview_markup()
        if not markup:
            return False
        style = settings["STYLE"]
        alpha = max(0, min(100, int(settings["BACKGROUND_ALPHA"]))) / 100.0
        ctx = widget.get_pango_context()
        font_size = max(7, min(12, round(int(settings["FONT_SIZE"]) * 0.55)))
        max_text_width = max(40, width - 24)
        layout = None
        while font_size >= 6:
            layout = Pango.Layout.new(ctx)
            layout.set_font_description(Pango.FontDescription(f"DejaVu Sans {font_size}"))
            layout.set_markup(markup, -1)
            text_width, text_height = layout.get_pixel_size()
            if text_width <= max_text_width:
                break
            font_size -= 1
        if layout is None:
            return False
        text_width, text_height = layout.get_pixel_size()
        pad_x = 8 if (style == "nvidia" or alpha > 0) else 3
        pad_y = 5 if (style == "nvidia" or alpha > 0) else 3
        bar_width = min(width - 8, text_width + pad_x * 2)
        bar_height = text_height + pad_y * 2
        offset_x = min(max(int(settings["OFFSET_X"]), 0), 250) * 0.08
        offset_y = min(max(int(settings["OFFSET_Y"]), 0), 250) * 0.08
        offset_x = min(offset_x, max(0, (width - bar_width) / 2 - 4))
        offset_y = min(offset_y, max(0, (height - bar_height) / 2 - 4))
        position = settings["POSITION"]
        if position == "top-left":
            x = 4 + offset_x
            y = 4 + offset_y
        elif position == "top-right":
            x = width - bar_width - 4 - offset_x
            y = 4 + offset_y
        elif position == "bottom-left":
            x = 4 + offset_x
            y = height - bar_height - 4 - offset_y
        elif position == "bottom-right":
            x = width - bar_width - 4 - offset_x
            y = height - bar_height - 4 - offset_y
        elif position == "top-center":
            x = (width - bar_width) / 2
            y = 4 + offset_y
        else:
            x = (width - bar_width) / 2
            y = height - bar_height - 4 - offset_y
        if alpha > 0:
            radius = min(float(settings["ROUND_CORNERS"]), bar_height / 2.0)
            bg_red, bg_green, bg_blue = hex_to_rgb("#" + settings["BACKGROUND_COLOR"])
            rounded_rect(cr, x, y, bar_width, bar_height, radius)
            cr.set_source_rgba(bg_red, bg_green, bg_blue, alpha)
            cr.fill()
        text_x = x + pad_x
        text_y = y + pad_y
        outline = float(settings["OUTLINE_THICKNESS"])
        if style == "clean" or outline > 0:
            plain = Pango.Layout.new(ctx)
            plain.set_font_description(Pango.FontDescription(f"DejaVu Sans {font_size}"))
            plain.set_markup(plain_markup, -1)
            cr.set_source_rgba(0, 0, 0, 0.9)
            shadow = 1
            if style == "nvidia" and outline > 1.5:
                shadow = 2
            for dx, dy in ((shadow, shadow), (-shadow, shadow), (shadow, -shadow), (-shadow, -shadow)):
                cr.move_to(text_x + dx, text_y + dy)
                PangoCairo.show_layout(cr, plain)
        cr.move_to(text_x, text_y)
        PangoCairo.show_layout(cr, layout)
        return False

    def update_preview(self):
        self.preview_area.queue_draw()

    def on_toggle_overlay(self, button):
        toggle = os.path.join(SCRIPT_DIR, "toggle.sh")
        if not os.path.isfile(toggle):
            self.set_status("status_toggle_error")
            return
        try:
            subprocess.Popen([toggle], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.set_status("status_toggled")
        except OSError:
            self.set_status("status_toggle_error")

    def on_defaults(self):
        defaults = model.default_settings()
        current = self.current_settings()
        defaults["LANGUAGE"] = current["LANGUAGE"]
        defaults["GPU_PCI"] = current.get("GPU_PCI", "")
        defaults["GPU_LABEL"] = current.get("GPU_LABEL", "")
        self.populate_from_settings(defaults)
        self.set_status("status_defaults")
        self.update_preview()

    def on_open_config(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            uri = GLib.filename_to_uri(CONFIG_DIR, None)
            Gtk.show_uri_on_window(self, uri, Gdk.CURRENT_TIME)
            self.set_status("status_ready")
        except Exception:
            self.set_status("status_error_config")

    def on_close(self, button):
        if not self.applying:
            self.destroy()

    def on_delete(self, widget, event):
        if self.applying:
            return True
        return False

    def on_save(self, button):
        if self.applying:
            return
        settings = self.current_settings()
        metrics = settings["METRICS"].split()
        if not metrics:
            self.set_status("status_error_metrics")
            return
        if len(settings["ACCENT"]) != 6 or any(ch not in "0123456789ABCDEFabcdef" for ch in settings["ACCENT"]):
            self.set_status("status_error_color")
            return
        try:
            font_size = int(settings["FONT_SIZE"])
            offset_x = int(settings["OFFSET_X"])
            offset_y = int(settings["OFFSET_Y"])
        except ValueError:
            self.set_status("status_error_font")
            return
        if font_size < 8 or font_size > 64:
            self.set_status("status_error_font")
            return
        if offset_x < 0 or offset_x > 5000 or offset_y < 0 or offset_y > 5000:
            self.set_status("status_error_offsets")
            return
        pci = settings.get("GPU_PCI", "")
        if pci and any(ch not in "0123456789abcdefABCDEF:." for ch in pci):
            self.set_status("status_error_pci")
            return
        normalized = model.normalize_settings(settings)
        try:
            saved = model.save_settings(SETTINGS_FILE, normalized)
        except OSError:
            self.set_status("status_error_save")
            return
        self.settings = saved
        self.apply_settings()

    def apply_settings(self):
        if not os.path.isfile(INSTALLER):
            self.set_status("status_error_apply", **{"log": LOG_FILE})
            return
        self.applying = True
        self.save_button.set_sensitive(False)
        self.set_status("status_saving")
        try:
            log_handle = open(LOG_FILE, "w", encoding="utf-8")
        except OSError:
            log_handle = subprocess.DEVNULL
        try:
            self.process = subprocess.Popen(
                [INSTALLER, "--apply"],
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                cwd=APP_DIR,
            )
        except OSError:
            self.applying = False
            self.save_button.set_sensitive(True)
            self.set_status("status_error_apply", **{"log": LOG_FILE})
            return
        if log_handle is not subprocess.DEVNULL:
            log_handle.close()
        GLib.timeout_add(150, self.poll_apply)

    def poll_apply(self):
        code = self.process.poll()
        if code is None:
            return True
        self.applying = False
        self.save_button.set_sensitive(True)
        if code == 0:
            self.status_key = "status_saved"
            self.status_kwargs = {}
            self.set_title(self.t("window_saved"))
            self.update_status_label()
            self.settings = model.parse_settings(SETTINGS_FILE)
        else:
            detail = self.t("status_error_apply") + "\n" + LOG_FILE
            try:
                with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as handle:
                    tail = handle.read().strip().splitlines()[-6:]
                if tail:
                    detail += "\n" + "\n".join(tail)
            except OSError:
                pass
            self.status_label.set_text(detail)
        return False


class MiniMonitorWindow(Gtk.Window):
    def __init__(self):
        Gdk.set_program_class("nvidia-overlay-monitor")
        GLib.set_prgname("nvidia-overlay-monitor")
        super().__init__(title="NVIDIA-overlay mini monitor")
        self.settings = model.parse_settings(SETTINGS_FILE)
        self.language = self.settings["LANGUAGE"]
        self.default_power_limit = None
        try:
            gpu_data = gpu_monitor.query_gpu(self.settings.get("GPU_PCI", ""))
            gpu_data = gpu_data or {}
            self.default_power_limit = gpu_data.get("default_power_limit") or gpu_data.get("power_limit")
        except Exception:
            self.default_power_limit = None
        self.monitor_latest = {}
        self.monitor_queue = queue.Queue()
        self.monitor_stop = threading.Event()
        self.monitor_interval = 1.0
        self.timer_id = None
        self.cards = {}
        self.graphs = {}
        self.set_default_size(520, 360)
        self.set_border_width(10)
        icon = find_icon()
        if icon:
            try:
                self.set_icon_from_file(icon)
            except Exception:
                pass
        css = Gtk.CssProvider()
        css.load_from_data(b".mini-card { background-color: rgba(128,128,128,0.10); border-radius: 8px; padding: 8px; }\n")
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(outer)
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.info_label = Gtk.Label(xalign=0)
        self.info_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.info_label.set_text(self.t("monitor_waiting"))
        top.pack_start(self.info_label, True, True, 0)
        self.keep_check = Gtk.CheckButton(label=self.t("mini_always_on_top"))
        self.keep_check.set_active(True)
        self.keep_check.connect("toggled", self.on_keep_above)
        top.pack_end(self.keep_check, False, False, 0)
        outer.pack_start(top, False, False, 0)
        grid = Gtk.Grid()
        grid.set_column_spacing(8)
        grid.set_row_spacing(8)
        grid.set_column_homogeneous(True)
        card_specs = [
            ("gpu", "monitor_card_gpu"),
            ("temp", "monitor_card_temp"),
            ("fan", "monitor_card_fan"),
            ("power", "monitor_card_power"),
            ("vram", "monitor_card_vram"),
            ("clock", "monitor_card_clock"),
            ("cpu", "monitor_card_cpu"),
            ("ram", "monitor_card_ram"),
        ]
        for index, (key, label_key) in enumerate(card_specs):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            card.get_style_context().add_class("mini-card")
            title = Gtk.Label(xalign=0)
            title.set_text(self.t(label_key))
            value = Gtk.Label(xalign=0)
            value.set_markup('<span size="large" weight="bold">--</span>')
            sub = Gtk.Label(xalign=0)
            sub.set_text("")
            card.pack_start(title, False, False, 0)
            card.pack_start(value, False, False, 0)
            card.pack_start(sub, False, False, 0)
            grid.attach(card, index % 4, index // 4, 1, 1)
            self.cards[key] = (value, sub)
        outer.pack_start(grid, False, False, 0)
        graphs = Gtk.Grid()
        graphs.set_column_spacing(8)
        graphs.set_column_homogeneous(True)
        for index, (key, title_key, color, unit, fixed_max) in enumerate(
            [
                ("gpu", "monitor_graph_gpu", "#76B900", "%", 100),
                ("temp", "monitor_graph_temp", "#f59e0b", "\u00b0C", None),
            ]
        ):
            card = GraphCard(key, self.t(title_key), color, unit, fixed_max)
            card.area.set_size_request(-1, 52)
            graphs.attach(card, index, 0, 1, 1)
            self.graphs[key] = card
        outer.pack_start(graphs, False, False, 0)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.toggle_button = Gtk.Button(label=self.t("toggle_overlay"))
        self.toggle_button.connect("clicked", self.on_toggle_overlay)
        buttons.pack_start(self.toggle_button, False, False, 0)
        open_button = Gtk.Button(label=self.t("mini_open_settings"))
        open_button.connect("clicked", self.on_open_settings)
        buttons.pack_end(open_button, False, False, 0)
        outer.pack_start(buttons, False, False, 0)
        self.connect("destroy", self.on_destroy)
        self.set_keep_above(True)
        self.timer_id = GLib.timeout_add(250, self.poll)
        self.worker = threading.Thread(target=self.sample_loop, daemon=True)
        self.worker.start()

    def t(self, key, **kwargs):
        table = TEXT.get(self.language, TEXT["en"])
        value = table.get(key, TEXT["en"].get(key, key))
        if kwargs:
            try:
                return value.format(**kwargs)
            except Exception:
                return value
        return value

    def sample_loop(self):
        cpu = gpu_monitor.CpuSampler()
        last_gpu = {}
        while not self.monitor_stop.is_set():
            started = time.time()
            try:
                gpu = gpu_monitor.query_gpu(self.settings.get("GPU_PCI", ""))
                if gpu:
                    last_gpu = gpu
                sample = {}
                sample.update(last_gpu)
                sample.update(cpu.collect())
                while not self.monitor_queue.empty():
                    try:
                        self.monitor_queue.get_nowait()
                    except queue.Empty:
                        break
                self.monitor_queue.put(sample)
            except Exception:
                pass
            elapsed = time.time() - started
            self.monitor_stop.wait(max(0.2, self.monitor_interval - elapsed))

    def poll(self):
        latest = None
        while True:
            try:
                latest = self.monitor_queue.get_nowait()
            except queue.Empty:
                break
        if latest is not None:
            self.update_sample(latest)
        return True

    def set_card(self, key, value, sub=""):
        value_label, sub_label = self.cards[key]
        escaped = GLib.markup_escape_text(str(value))
        value_label.set_markup(f'<span size="large" weight="bold">{escaped}</span>')
        sub_label.set_text(str(sub))

    def format_metric(self, value, decimals, suffix):
        if value is None:
            return "N/A"
        if decimals == 0:
            return f"{value:.0f}{suffix}"
        return f"{value:.{decimals}f}{suffix}"

    def update_sample(self, sample):
        self.monitor_latest = sample
        name = sample.get("name", "")
        driver = sample.get("driver", "")
        if name:
            self.info_label.set_text(f"{name}  \u00b7  driver {driver}" if driver else name)
        else:
            self.info_label.set_text(self.t("monitor_no_gpu"))
        self.set_card("gpu", self.format_metric(sample.get("gpu_util"), 0, "%"))
        self.set_card("temp", self.format_metric(sample.get("temp"), 0, " \u00b0C"))
        fan_rpm = sample.get("fan_rpm")
        self.set_card("fan", self.format_metric(sample.get("fan"), 0, "%"), f"{fan_rpm:.0f} RPM" if fan_rpm is not None else "")
        self.set_card("power", self.format_metric(sample.get("power"), 1, " W"))
        vram_used = sample.get("vram_used_mib")
        vram_total = sample.get("vram_total_mib")
        vram_sub = f"{vram_used / 1024.0:.1f}/{vram_total / 1024.0:.1f} GiB" if vram_used is not None and vram_total is not None else ""
        self.set_card("vram", self.format_metric(sample.get("vram_pct"), 0, "%"), vram_sub)
        self.set_card("clock", self.format_metric(sample.get("clock_graphics"), 0, " MHz"))
        self.set_card("cpu", self.format_metric(sample.get("cpu_usage"), 0, "%"), f"{sample.get('cpu_temp'):.0f} \u00b0C" if sample.get("cpu_temp") is not None else "")
        ram_sub = f"{sample.get('ram_used_gib'):.1f}/{sample.get('ram_total_gib'):.1f} GiB" if sample.get("ram_used_gib") is not None and sample.get("ram_total_gib") is not None else ""
        self.set_card("ram", self.format_metric(sample.get("ram_pct"), 0, "%"), ram_sub)
        self.graphs["gpu"].add_sample(sample.get("gpu_util"))
        self.graphs["temp"].add_sample(sample.get("temp"))

    def on_keep_above(self, check):
        self.set_keep_above(check.get_active())

    def on_toggle_overlay(self, button):
        toggle = os.path.join(SCRIPT_DIR, "toggle.sh")
        if os.path.isfile(toggle):
            try:
                subprocess.Popen([toggle], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass

    def on_open_settings(self, button):
        script = os.path.join(SCRIPT_DIR, "settings-gui.sh")
        if os.path.isfile(script):
            try:
                subprocess.Popen([script, "--monitor"])
            except OSError:
                pass

    def on_destroy(self, widget):
        self.monitor_stop.set()
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
            self.timer_id = None


def main():
    start_monitor = "--monitor" in sys.argv[1:]
    start_mini = "--mini" in sys.argv[1:]
    args = [arg for arg in sys.argv[1:] if arg not in ("--monitor", "--mini")]
    Gtk.init(args)
    if start_mini:
        window = MiniMonitorWindow()
        window.show_all()
        Gtk.main()
        return 0
    window = SettingsWindow()
    window.show_all()
    window.color_button.set_sensitive(window.active_id(window.style_combo) == "nvidia")
    if start_monitor:
        page_num = window.notebook.page_num(window.tabs["monitor"])
        window.notebook.set_current_page(page_num)
        window.preview_frame.hide()
        window.start_monitor()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
