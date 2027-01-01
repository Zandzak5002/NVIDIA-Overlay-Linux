#!/usr/bin/env python3

import os

os.environ.setdefault("GDK_BACKEND", "x11")

import subprocess
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import settings_gui_model as model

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
        "tab_display": "Display",
        "tab_statistics": "Statistics",
        "tab_appearance": "Appearance",
        "position": "Position",
        "monitor": "Monitor",
        "style": "Style",
        "preset": "Preset",
        "desktop_overlay": "Overlay over whole desktop / all apps (optional, always on top)",
        "show_labels": "Show labels (FPS, GPU, CPU, ...)",
        "show_separators": "Show separators (|) between groups when labels are off",
        "language": "Language",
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
        "font_size": "Font size (8-64)",
        "offset_x": "Horizontal distance from edge (px)",
        "offset_y": "Vertical distance from edge (px)",
        "gpu_label": "GPU name in HUD",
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
        "metric_labels": {
            "fps": "FPS",
            "fps_1pct": "1% low FPS",
            "frametime": "Frametime (ms)",
            "frametime_graph": "Frametime graph",
            "gpu_usage": "GPU usage (%)",
            "gpu_temp": "GPU temperature",
            "gpu_clock": "GPU clock (MHz)",
            "gpu_mem_clock": "VRAM clock (MHz)",
            "gpu_power": "GPU power (W)",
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
            "frametime": "Frametime",
            "frametime_graph": "",
            "gpu_usage": "GPU",
            "gpu_temp": "GPU Temp",
            "gpu_clock": "GPU Clock",
            "gpu_mem_clock": "VRAM Clock",
            "gpu_power": "GPU Power",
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
        "tab_display": "Weergave",
        "tab_statistics": "Statistieken",
        "tab_appearance": "Uiterlijk",
        "position": "Positie",
        "monitor": "Monitor",
        "style": "Stijl",
        "preset": "Voorinstelling",
        "desktop_overlay": "Overlay over het hele bureaublad / alle apps (optioneel, altijd bovenop)",
        "show_labels": "Labels tonen (FPS, GPU, CPU, ...)",
        "show_separators": "Scheidingstekens (|) tussen groepen tonen zonder labels",
        "language": "Taal",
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
        "font_size": "Lettergrootte (8-64)",
        "offset_x": "Horizontale afstand tot rand (px)",
        "offset_y": "Verticale afstand tot rand (px)",
        "gpu_label": "GPU-naam in HUD",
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
        "metric_labels": {
            "fps": "FPS",
            "fps_1pct": "1% low FPS",
            "frametime": "Frametime (ms)",
            "frametime_graph": "Frametime-grafiek",
            "gpu_usage": "GPU-gebruik (%)",
            "gpu_temp": "GPU-temperatuur",
            "gpu_clock": "GPU-kloksnelheid (MHz)",
            "gpu_mem_clock": "VRAM-kloksnelheid (MHz)",
            "gpu_power": "GPU-vermogen (W)",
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
            "frametime": "Frametime",
            "frametime_graph": "",
            "gpu_usage": "GPU",
            "gpu_temp": "GPU Temp",
            "gpu_clock": "GPU Clock",
            "gpu_mem_clock": "VRAM Clock",
            "gpu_power": "GPU Power",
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
    "frametime": "16.7ms",
    "frametime_graph": "16.7ms",
    "gpu_usage": "38%",
    "gpu_temp": "56\u00b0C",
    "gpu_clock": "1470MHz",
    "gpu_mem_clock": "7000MHz",
    "gpu_power": "24.0W",
    "gpu_fan": "51%",
    "vram": "3.2GiB",
    "cpu_usage": "26%",
    "cpu_temp": "47\u00b0C",
    "cpu_clock": "4100MHz",
    "ram": "7.4GiB",
}


def metric_group(metric):
    if metric in ("fps", "fps_1pct", "frametime", "frametime_graph"):
        return "fps"
    if metric in ("gpu_usage", "gpu_temp", "gpu_clock", "gpu_mem_clock", "gpu_power", "gpu_fan"):
        return "gpu"
    if metric == "vram":
        return "vram"
    if metric in ("cpu_usage", "cpu_temp", "cpu_clock"):
        return "cpu"
    if metric == "ram":
        return "ram"
    return metric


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


class SettingsWindow(Gtk.Window):
    def __init__(self):
        Gdk.set_program_class("nvidia-overlay-settings")
        GLib.set_prgname("nvidia-overlay-settings")
        super().__init__(title="NVIDIA-overlay settings")
        self.settings = model.parse_settings(SETTINGS_FILE)
        self.language = self.settings["LANGUAGE"]
        self.status_key = "status_ready"
        self.status_kwargs = {}
        self.applying = False
        self.updating = False
        self.metric_checks = {}
        self.label_widgets = {}
        self.tabs = {}
        self.monitor_options = []
        self.position_options = []

        self.set_default_size(780, 680)
        self.set_border_width(12)
        icon = find_icon()
        if icon:
            try:
                self.set_icon_from_file(icon)
            except Exception:
                pass
        self.connect("delete-event", self.on_delete)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(outer)

        self.notebook = Gtk.Notebook()
        outer.pack_start(self.notebook, True, True, 0)

        self.build_display_page()
        self.build_statistics_page()
        self.build_appearance_page()

        preview_frame = Gtk.Frame()
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        preview_box.set_border_width(8)
        preview_title = Gtk.Label()
        preview_title.set_xalign(0)
        preview_title.set_markup("<b></b>")
        self.preview_title = preview_title
        self.preview_area = Gtk.DrawingArea()
        self.preview_area.set_size_request(-1, 96)
        self.preview_area.connect("draw", self.on_preview_draw)
        preview_box.pack_start(preview_title, False, False, 0)
        preview_box.pack_start(self.preview_area, True, True, 0)
        preview_frame.add(preview_box)
        outer.pack_start(preview_frame, False, False, 0)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.open_button = Gtk.Button()
        self.open_button.connect("clicked", self.on_open_config)
        buttons.pack_start(self.open_button, False, False, 0)
        self.defaults_button = Gtk.Button()
        self.defaults_button.connect("clicked", self.on_defaults)
        buttons.pack_start(self.defaults_button, False, False, 0)
        spacer = Gtk.Box()
        buttons.pack_start(spacer, True, True, 0)
        self.close_button = Gtk.Button()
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
        outer.pack_start(self.status_label, False, False, 0)

        self.populate_from_settings(self.settings)
        self.retranslate()
        self.update_preview()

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
        self.label_widgets[key] = label
        return label

    def build_display_page(self):
        grid = Gtk.Grid()
        grid.set_border_width(14)
        grid.set_row_spacing(10)
        grid.set_column_spacing(12)

        row = 0
        grid.attach(self.make_label("position"), 0, row, 1, 1)
        self.position_combo = Gtk.ComboBoxText()
        self.position_combo.connect("changed", self.on_position_changed)
        grid.attach(self.position_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("monitor"), 0, row, 1, 1)
        self.monitor_combo = Gtk.ComboBoxText()
        self.monitor_combo.connect("changed", self.on_simple_changed)
        grid.attach(self.monitor_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("style"), 0, row, 1, 1)
        self.style_combo = Gtk.ComboBoxText()
        self.style_combo.connect("changed", self.on_style_changed)
        grid.attach(self.style_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("preset"), 0, row, 1, 1)
        self.preset_combo = Gtk.ComboBoxText()
        self.preset_combo.connect("changed", self.on_preset_changed)
        grid.attach(self.preset_combo, 1, row, 1, 1)
        row += 1

        grid.attach(self.make_label("language"), 0, row, 1, 1)
        self.language_combo = Gtk.ComboBoxText()
        self.language_combo.connect("changed", self.on_language_changed)
        grid.attach(self.language_combo, 1, row, 1, 1)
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

        self.tabs["display"] = grid
        self.notebook.append_page(grid, Gtk.Label(label="Display"))

    def build_statistics_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(14)
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(24)
        for index, metric in enumerate(model.ALL_METRICS):
            check = Gtk.CheckButton()
            check.connect("toggled", self.on_metric_toggled, metric)
            self.metric_checks[metric] = check
            grid.attach(check, index // 8, index % 8, 1, 1)
        box.pack_start(grid, False, False, 0)
        self.tabs["statistics"] = box
        self.notebook.append_page(box, Gtk.Label(label="Statistics"))

    def build_appearance_page(self):
        grid = Gtk.Grid()
        grid.set_border_width(14)
        grid.set_row_spacing(10)
        grid.set_column_spacing(12)

        row = 0
        grid.attach(self.make_label("color"), 0, row, 1, 1)
        self.color_button = Gtk.ColorButton()
        self.color_button.connect("color-set", self.on_color_set)
        grid.attach(self.color_button, 1, row, 1, 1)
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

        self.tabs["appearance"] = grid
        self.notebook.append_page(grid, Gtk.Label(label="Appearance"))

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
        metrics = set(settings["METRICS"].split())
        for metric, check in self.metric_checks.items():
            check.set_active(metric in metrics)
        rgba = Gdk.RGBA()
        rgba.parse("#" + settings["ACCENT"])
        self.color_button.set_rgba(rgba)
        self.font_spin.set_value(int(settings["FONT_SIZE"]))
        self.offset_x_spin.set_value(int(settings["OFFSET_X"]))
        self.offset_y_spin.set_value(int(settings["OFFSET_Y"]))
        self.gpu_entry.set_text(settings.get("GPU_LABEL", ""))
        self.color_button.set_sensitive(settings["STYLE"] == "nvidia")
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
        self.notebook.set_tab_label_text(self.tabs["display"], self.t("tab_display"))
        self.notebook.set_tab_label_text(self.tabs["statistics"], self.t("tab_statistics"))
        self.notebook.set_tab_label_text(self.tabs["appearance"], self.t("tab_appearance"))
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
        return [metric for metric in model.ALL_METRICS if self.metric_checks[metric].get_active()]

    def current_settings(self):
        rgba = self.color_button.get_rgba()
        red = int(round(rgba.red * 255))
        green = int(round(rgba.green * 255))
        blue = int(round(rgba.blue * 255))
        accent = f"{red:02X}{green:02X}{blue:02X}"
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
                "FONT_SIZE": str(int(self.font_spin.get_value())),
                "OFFSET_X": str(int(self.offset_x_spin.get_value())),
                "OFFSET_Y": str(int(self.offset_y_spin.get_value())),
                "GPU_LABEL": self.gpu_entry.get_text().strip(),
            }
        )
        return settings

    def on_position_changed(self, combo):
        self.update_preview()

    def on_style_changed(self, combo):
        style = self.active_id(self.style_combo)
        self.color_button.set_sensitive(style == "nvidia")
        self.update_preview()

    def on_preset_changed(self, combo):
        if self.updating:
            return
        preset = self.active_id(self.preset_combo)
        if preset in model.PRESETS:
            wanted = set(model.PRESETS[preset])
            self.updating = True
            for metric, check in self.metric_checks.items():
                check.set_active(metric in wanted)
            self.updating = False
        self.update_preview()

    def on_metric_toggled(self, check, metric):
        if self.updating:
            return
        metrics = self.current_metrics()
        preset = model.preset_for_metrics(metrics) if metrics else "custom"
        self.updating = True
        self.preset_combo.set_active_id(preset)
        self.updating = False
        self.update_preview()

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
        self.retranslate()
        self.update_preview()

    def on_color_set(self, button):
        self.update_preview()

    def on_spin_changed(self, spin):
        self.update_preview()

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
        items = []
        plain_items = []
        last_group = None
        for metric in metrics:
            label = labels.get(metric, metric)
            if not label:
                continue
            value = SAMPLE_VALUES.get(metric, "N/A")
            if style == "clean":
                color = "#FFFFFF"
                weight = "bold"
            else:
                if metric in ("fps", "fps_1pct", "frametime", "frametime_graph", "vram") or metric.startswith("gpu"):
                    color = accent
                else:
                    color = "#FFFFFF"
                weight = "normal"
            label_esc = GLib.markup_escape_text(label)
            value_esc = GLib.markup_escape_text(value)
            if show_labels:
                items.append(
                    f'<span foreground="{color}" weight="normal">{label_esc}</span> '
                    f'<span foreground="#FFFFFF" weight="{weight}">{value_esc}</span>'
                )
                plain_items.append(
                    f'<span weight="normal">{label_esc}</span> '
                    f'<span weight="{weight}">{value_esc}</span>'
                )
            else:
                group = metric_group(metric)
                if show_separators and last_group is not None and group != last_group:
                    items.append('<span foreground="#FFFFFF" weight="normal">|</span>')
                    plain_items.append('<span weight="normal">|</span>')
                items.append(f'<span foreground="#FFFFFF" weight="{weight}">{value_esc}</span>')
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
        pad_x = 8 if style == "nvidia" else 3
        pad_y = 5 if style == "nvidia" else 3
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
        if style == "nvidia":
            rounded_rect(cr, x, y, bar_width, bar_height, 4)
            cr.set_source_rgba(0, 0, 0, 0.55)
            cr.fill()
        text_x = x + pad_x
        text_y = y + pad_y
        if style == "clean":
            plain = Pango.Layout.new(ctx)
            plain.set_font_description(Pango.FontDescription(f"DejaVu Sans {font_size}"))
            plain.set_markup(plain_markup, -1)
            cr.set_source_rgba(0, 0, 0, 0.9)
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                cr.move_to(text_x + dx, text_y + dy)
                PangoCairo.show_layout(cr, plain)
        cr.set_source_rgba(1, 1, 1, 1)
        cr.move_to(text_x, text_y)
        PangoCairo.show_layout(cr, layout)
        return False

    def update_preview(self):
        self.preview_area.queue_draw()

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


def main():
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--g-fatal-warnings")]
    Gtk.init(args)
    window = SettingsWindow()
    window.show_all()
    window.color_button.set_sensitive(window.active_id(window.style_combo) == "nvidia")
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
