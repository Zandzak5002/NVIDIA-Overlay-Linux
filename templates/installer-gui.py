#!/usr/bin/env python3

import os

os.environ.setdefault("GDK_BACKEND", "x11")
os.environ.setdefault("DISPLAY", ":0")

import math
import queue
import re
import subprocess
import sys
import threading
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gpu_monitor
import settings_gui_model as model
from dropdown import Dropdown

ICON_CANDIDATES = [
    os.path.join(SCRIPT_DIR, "nvidia-overlay.png"),
    os.path.join(SCRIPT_DIR, "templates", "nvidia-overlay.png"),
    os.path.join(SCRIPT_DIR, "app", "templates", "nvidia-overlay.png"),
    os.path.expanduser("~/.local/share/icons/hicolor/128x128/apps/nvidia-overlay.png"),
]

TEXT = {
    "en": {
        "window_title": "NVIDIA-overlay installer",
        "header_title": "Install NVIDIA-overlay",
        "header_subtitle": "MangoHud performance overlay for NixOS with GPU monitor, mini monitor and graphical settings",
        "welcome_step": "Welcome",
        "step": "Step {current} of {total}",
        "welcome_title": "Welcome",
        "welcome_text": "This wizard installs the MangoHud overlay, the Alt+R toggle shortcut, desktop entries, the graphical settings app and the optional desktop overlay in your own nix profile. No sudo is needed.",
        "detected_gpu": "Detected GPU",
        "no_gpu": "No NVIDIA GPU detected automatically; you can set the GPU name and PCI address later.",
        "language": "Language",
        "installs_title": "What will be installed",
        "installs_list": "MangoHud and the generated HUD configuration\nAlt+R shortcut for KDE Plasma or GNOME\nOne NVIDIA-overlay app with settings, GPU monitor and mini monitor\nModrinth App / Minecraft wrapper hook when present\nOptional desktop overlay (off by default)",
        "layout_title": "HUD layout",
        "layout_intro": "Choose where and how the HUD is shown.",
        "position": "Position",
        "screen": "Monitor",
        "style": "Style",
        "preset": "Preset",
        "desktop_overlay": "Overlay over whole desktop / all apps (optional, always on top)",
        "show_labels": "Show labels (FPS, GPU, CPU, ...)",
        "show_separators": "Show separators (|) between groups when labels are off",
        "position_top_left": "top left",
        "position_top_right": "top right",
        "position_bottom_left": "bottom left",
        "position_bottom_right": "bottom right",
        "position_top_center": "top center",
        "position_bottom_center": "bottom center",
        "monitor_primary": "Primary monitor",
        "monitor_number": "Monitor {number} ({width}x{height})",
        "monitor_number_only": "Monitor {number}",
        "style_clean": "Clean (small, transparent, white)",
        "style_nvidia": "NVIDIA App (colored on dark bar)",
        "preset_nvidia": "NVIDIA App",
        "preset_minimal": "Minimal",
        "preset_full": "Full",
        "preset_fps": "FPS only",
        "preset_custom": "Custom",
        "statistics_title": "Statistics",
        "statistics_intro": "Choose what the HUD shows. Selecting a checkbox switches the preset to Custom.",
        "appearance_title": "Appearance",
        "appearance_intro": "Fine-tune colors, size, outline and placement.",
        "color": "Accent color (NVIDIA style)",
        "bg_color": "Background color",
        "bg_alpha": "Background opacity (0-100)",
        "text_color": "Text color",
        "round_corners": "Corner radius (0-20)",
        "outline_thickness": "Text outline thickness (NVIDIA style)",
        "power_limit": "Power limit (%)",
        "temp_limit": "Max GPU temperature (°C, 0 = off)",
        "power_info": "Default {default} W; {pct}% = {target} W",
        "power_info_setup": "Power control is set up separately on NixOS with services.nvidia-overlay.powerControl plus sudo nixos-rebuild switch, then sudo nvidia-overlay --power-setup.",
        "font_size": "Font size (8-64)",
        "offset_x": "Horizontal distance from edge (px)",
        "offset_y": "Vertical distance from edge (px)",
        "gpu_label": "GPU name in HUD",
        "gpu_pci": "GPU PCI address (optional)",
        "summary_title": "Review and install",
        "summary_intro": "Check the settings below and press Install.",
        "summary_position": "Position",
        "summary_screen": "Monitor",
        "summary_style": "Style",
        "summary_preset": "Preset",
        "summary_metrics": "Statistics",
        "summary_desktop": "Desktop overlay",
        "summary_labels": "Show labels",
        "summary_separators": "Show separators",
        "summary_accent": "Accent color",
        "summary_bg": "Background",
        "summary_text_color": "Text color",
        "summary_corners": "Corner radius",
        "summary_outline": "Outline thickness",
        "summary_power": "Power limit",
        "summary_temp": "Temperature cap",
        "summary_font": "Font size",
        "summary_offsets": "Offsets",
        "summary_gpu": "GPU",
        "summary_gpu_pci": "GPU PCI",
        "on": "on",
        "off": "off",
        "back": "Back",
        "next": "Next",
        "cancel": "Cancel",
        "install": "Install",
        "installing": "Installing...",
        "install_log": "Installation log",
        "done_title": "Installation complete",
        "done_text": "NVIDIA-overlay is installed. Log out and back in once so MANGOHUD=1 and the updated PATH are active everywhere. You can open the settings app or close this window.",
        "failed_title": "Installation failed",
        "failed_text": "The installer returned an error. Check the log above for details.",
        "close": "Close",
        "open_settings": "Open settings",
        "open_monitor": "Open GPU monitor",
    },
    "nl": {
        "window_title": "NVIDIA-overlay installer",
        "header_title": "NVIDIA-overlay installeren",
        "header_subtitle": "MangoHud-prestatieoverlay voor NixOS met GPU-monitor, mini-monitor en grafische instellingen",
        "welcome_step": "Welkom",
        "step": "Stap {current} van {total}",
        "welcome_title": "Welkom",
        "welcome_text": "Deze wizard installeert de MangoHud-overlay, de Alt+R-sneltoets, desktop-entries, de grafische instellingen-app en de optionele desktop-overlay in je eigen nix-profiel. Er is geen sudo nodig.",
        "detected_gpu": "Gedetecteerde GPU",
        "no_gpu": "Geen NVIDIA-GPU automatisch gedetecteerd; je kunt de GPU-naam en het PCI-adres later instellen.",
        "language": "Taal",
        "installs_title": "Wat er wordt geïnstalleerd",
        "installs_list": "MangoHud en de gegenereerde HUD-configuratie\nAlt+R-sneltoets voor KDE Plasma of GNOME\nEén NVIDIA-overlay-app met instellingen, GPU-monitor en mini-monitor\nModrinth App / Minecraft wrapper-hook indien aanwezig\nOptionele desktop-overlay (standaard uit)",
        "layout_title": "HUD-indeling",
        "layout_intro": "Kies waar en hoe de HUD wordt weergegeven.",
        "position": "Positie",
        "screen": "Monitor",
        "style": "Stijl",
        "preset": "Voorinstelling",
        "desktop_overlay": "Overlay over het hele bureaublad / alle apps (optioneel, altijd bovenop)",
        "show_labels": "Labels tonen (FPS, GPU, CPU, ...)",
        "show_separators": "Scheidingstekens (|) tussen groepen tonen zonder labels",
        "position_top_left": "linksboven",
        "position_top_right": "rechtsboven",
        "position_bottom_left": "linksonder",
        "position_bottom_right": "rechtsonder",
        "position_top_center": "boven midden",
        "position_bottom_center": "onder midden",
        "monitor_primary": "Primaire monitor",
        "monitor_number": "Monitor {number} ({width}x{height})",
        "monitor_number_only": "Monitor {number}",
        "style_clean": "Clean (klein, transparant, wit)",
        "style_nvidia": "NVIDIA App (gekleurd op donkere balk)",
        "preset_nvidia": "NVIDIA App",
        "preset_minimal": "Minimaal",
        "preset_full": "Volledig",
        "preset_fps": "Alleen FPS",
        "preset_custom": "Aangepast",
        "statistics_title": "Statistieken",
        "statistics_intro": "Kies wat de HUD toont. Een checkbox aanpassen zet de voorinstelling op Aangepast.",
        "appearance_title": "Uiterlijk",
        "appearance_intro": "Pas kleuren, grootte, rand en plaatsing aan.",
        "color": "Accentkleur (NVIDIA-stijl)",
        "bg_color": "Achtergrondkleur",
        "bg_alpha": "Achtergronddekking (0-100)",
        "text_color": "Tekstkleur",
        "round_corners": "Hoekradius (0-20)",
        "outline_thickness": "Tekstrandikte (NVIDIA-stijl)",
        "power_limit": "Powerlimiet (%)",
        "temp_limit": "Max GPU-temperatuur (°C, 0 = uit)",
        "power_info": "Standaard {default} W; {pct}% = {target} W",
        "power_info_setup": "Powerbesturing wordt op NixOS apart ingesteld met services.nvidia-overlay.powerControl plus sudo nixos-rebuild switch, daarna sudo nvidia-overlay --power-setup.",
        "font_size": "Lettergrootte (8-64)",
        "offset_x": "Horizontale afstand tot rand (px)",
        "offset_y": "Verticale afstand tot rand (px)",
        "gpu_label": "GPU-naam in HUD",
        "gpu_pci": "GPU PCI-adres (optioneel)",
        "summary_title": "Controleren en installeren",
        "summary_intro": "Controleer de instellingen en druk op Installeren.",
        "summary_position": "Positie",
        "summary_screen": "Monitor",
        "summary_style": "Stijl",
        "summary_preset": "Voorinstelling",
        "summary_metrics": "Statistieken",
        "summary_desktop": "Desktop-overlay",
        "summary_labels": "Labels tonen",
        "summary_separators": "Scheidingstekens",
        "summary_accent": "Accentkleur",
        "summary_bg": "Achtergrond",
        "summary_text_color": "Tekstkleur",
        "summary_corners": "Hoekradius",
        "summary_outline": "Randdikte",
        "summary_power": "Powerlimiet",
        "summary_temp": "Temperatuurlimiet",
        "summary_font": "Lettergrootte",
        "summary_offsets": "Offsets",
        "summary_gpu": "GPU",
        "summary_gpu_pci": "GPU PCI",
        "on": "aan",
        "off": "uit",
        "back": "Terug",
        "next": "Volgende",
        "cancel": "Annuleren",
        "install": "Installeren",
        "installing": "Installeren...",
        "install_log": "Installatielog",
        "done_title": "Installatie voltooid",
        "done_text": "NVIDIA-overlay is geïnstalleerd. Log één keer uit en weer in zodat MANGOHUD=1 en het bijgewerkte PATH overal actief zijn. Je kunt de instellingen-app openen of dit venster sluiten.",
        "failed_title": "Installatie mislukt",
        "failed_text": "De installer gaf een fout. Bekijk het log hierboven.",
        "close": "Sluiten",
        "open_settings": "Instellingen openen",
        "open_monitor": "GPU-monitor openen",
    },
}

POSITION_KEYS = {
    "top-left": "position_top_left",
    "top-right": "position_top_right",
    "bottom-left": "position_bottom_left",
    "bottom-right": "position_bottom_right",
    "top-center": "position_top_center",
    "bottom-center": "position_bottom_center",
}


def find_icon():
    for path in ICON_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


def short_gpu_label(name):
    value = name
    for prefix in ("NVIDIA ", "GeForce ", "Quadro "):
        if value.startswith(prefix):
            value = value[len(prefix):]
    match = re.match(r"^(RTX\s+[0-9]{4}|GTX\s+[0-9]{3,4}|TITAN\s+[A-Za-z0-9]+)", value)
    return match.group(1) if match else value


def detect_gpu():
    data = gpu_monitor.query_gpu("")
    name = data.get("name", "") if data else ""
    pci = data.get("pci", "") if data else ""
    if pci:
        pci = gpu_monitor_normalize_pci(pci)
    label = short_gpu_label(name) if name else ""
    default_limit = (data.get("default_power_limit") or data.get("power_limit")) if data else None
    return name, pci, label, default_limit


def gpu_monitor_normalize_pci(value):
    lowered = value.lower().replace("0x", "")
    if len(lowered) >= 12 and lowered[4] == ":":
        return lowered[4:]
    return lowered


def rgba_to_hex(rgba):
    return f"{int(round(rgba.red * 255)):02X}{int(round(rgba.green * 255)):02X}{int(round(rgba.blue * 255)):02X}"


def find_installer():
    candidates = []
    if os.environ.get("NVIDIA_OVERLAY_INSTALLER"):
        candidates.append(os.environ["NVIDIA_OVERLAY_INSTALLER"])
    candidates.extend(
        [
            os.path.join(SCRIPT_DIR, "install.sh"),
            os.path.join(SCRIPT_DIR, "app", "install.sh"),
            os.path.join(os.path.dirname(SCRIPT_DIR), "install.sh"),
            os.path.expanduser("~/.local/share/nvidia-overlay/app/install.sh"),
        ]
    )
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return ""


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


class InstallerWindow(Gtk.Window):
    def __init__(self):
        Gdk.set_program_class("nvidia-overlay")
        GLib.set_prgname("nvidia-overlay")
        super().__init__(title="NVIDIA-overlay installer")
        self.settings = model.default_settings()
        self.language = self.settings["LANGUAGE"]
        self.updating = False
        self.current_page = 0
        self.page_widgets = []
        self.page_buttons = []
        self.step_label = None
        self.back_button = None
        self.next_button = None
        self.cancel_button = None
        self.status_label = None
        self.log_view = None
        self.log_scrolled = None
        self.done_label = None
        self.open_settings_button = None
        self.open_monitor_button = None
        self.metric_checks = {}
        self.label_widgets = {}
        self.position_options = []
        self.monitor_options = []
        self.gpu_name, self.gpu_pci, self.gpu_label, self.default_power_limit = detect_gpu()
        if self.gpu_label:
            self.settings["GPU_LABEL"] = self.gpu_label
        if self.gpu_pci:
            self.settings["GPU_PCI"] = self.gpu_pci
        self.install_state = "idle"
        self.install_process = None
        self.install_queue = queue.Queue()
        self.install_returncode = None
        self.destroyed = False

        self.set_default_size(780, 640)
        self.set_border_width(0)
        icon = find_icon()
        if icon:
            try:
                self.set_icon_from_file(icon)
            except Exception:
                pass
        self.connect("destroy", self.on_destroy)

        css = Gtk.CssProvider()
        css.load_from_data(
            b".installer-header { background-color: rgba(128,128,128,0.10); padding: 16px; }\n"
            b".installer-page { padding: 18px; }\n"
            b".installer-card { background-color: rgba(128,128,128,0.08); border-radius: 8px; padding: 12px; }\n"
        )
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header.get_style_context().add_class("installer-header")
        self.header_title = Gtk.Label(xalign=0)
        self.header_title.set_markup('<span size="x-large" weight="bold"></span>')
        self.header_subtitle = Gtk.Label(xalign=0)
        self.header_subtitle.set_line_wrap(True)
        header.pack_start(self.header_title, False, False, 0)
        header.pack_start(self.header_subtitle, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        outer.pack_start(self.stack, True, True, 0)

        self.build_welcome_page()
        self.build_layout_page()
        self.build_statistics_page()
        self.build_appearance_page()
        self.build_summary_page()

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.set_border_width(12)
        self.back_button = Gtk.Button()
        self.back_button.connect("clicked", self.on_back)
        footer.pack_start(self.back_button, False, False, 0)
        self.cancel_button = Gtk.Button()
        self.cancel_button.connect("clicked", self.on_cancel)
        footer.pack_start(self.cancel_button, False, False, 0)
        self.step_label = Gtk.Label()
        self.step_label.set_hexpand(True)
        self.step_label.set_markup('<span foreground="#9aa4b2"></span>')
        footer.pack_start(self.step_label, True, True, 0)
        self.next_button = Gtk.Button()
        self.next_button.get_style_context().add_class("suggested-action")
        self.next_button.connect("clicked", self.on_next)
        footer.pack_end(self.next_button, False, False, 0)
        outer.pack_start(footer, False, False, 0)

        self.populate_from_settings(self.settings)
        self.retranslate()
        self.show_page(0)

    def t(self, key, **kwargs):
        table = TEXT.get(self.language, TEXT["en"])
        value = table.get(key, TEXT["en"].get(key, key))
        if kwargs:
            try:
                return value.format(**kwargs)
            except Exception:
                return value
        return value

    def make_label(self, key, xalign=0):
        label = Gtk.Label(xalign=xalign)
        self.label_widgets[key] = label
        return label

    def page_box(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.get_style_context().add_class("installer-page")
        box.set_border_width(14)
        return box

    def build_welcome_page(self):
        box = self.page_box()
        title = Gtk.Label(xalign=0)
        self.label_widgets["welcome_title"] = title
        title.set_markup('<span size="xx-large" weight="bold"></span>')
        box.pack_start(title, False, False, 0)
        body = self.make_label("welcome_text")
        body.set_line_wrap(True)
        body.set_max_width_chars(80)
        box.pack_start(body, False, False, 0)

        gpu_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        gpu_card.get_style_context().add_class("installer-card")
        gpu_title = self.make_label("detected_gpu")
        gpu_title.set_markup('<b></b>')
        gpu_card.pack_start(gpu_title, False, False, 0)
        self.gpu_info_label = Gtk.Label(xalign=0)
        self.gpu_info_label.set_line_wrap(True)
        gpu_card.pack_start(self.gpu_info_label, False, False, 0)
        box.pack_start(gpu_card, False, False, 0)

        lang_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        lang_row.pack_start(self.make_label("language"), False, False, 0)
        self.language_combo = Dropdown()
        self.language_combo.connect("changed", self.on_language_changed)
        lang_row.pack_start(self.language_combo, False, False, 0)
        box.pack_start(lang_row, False, False, 0)

        what_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        what_card.get_style_context().add_class("installer-card")
        what_title = self.make_label("installs_title")
        what_title.set_markup('<b></b>')
        what_card.pack_start(what_title, False, False, 0)
        what_list = self.make_label("installs_list")
        what_list.set_line_wrap(True)
        what_card.pack_start(what_list, False, False, 0)
        box.pack_start(what_card, False, False, 0)

        self.page_widgets.append(box)
        self.stack.add_named(box, "welcome")

    def build_layout_page(self):
        box = self.page_box()
        title = Gtk.Label(xalign=0)
        self.label_widgets["layout_title"] = title
        title.set_markup('<span size="x-large" weight="bold"></span>')
        box.pack_start(title, False, False, 0)
        box.pack_start(self.make_label("layout_intro"), False, False, 0)
        grid = Gtk.Grid()
        grid.set_row_spacing(10)
        grid.set_column_spacing(12)
        row = 0
        for key in ("position", "screen", "style", "preset"):
            grid.attach(self.make_label(key), 0, row, 1, 1)
            combo = Dropdown()
            if key == "position":
                self.position_combo = combo
                combo.connect("changed", self.on_simple_changed)
            elif key == "screen":
                self.monitor_combo = combo
                combo.connect("changed", self.on_simple_changed)
            elif key == "style":
                self.style_combo = combo
                combo.connect("changed", self.on_style_changed)
            else:
                self.preset_combo = combo
                combo.connect("changed", self.on_preset_changed)
            grid.attach(combo, 1, row, 1, 1)
            row += 1
        self.desktop_check = Gtk.CheckButton()
        self.desktop_check.connect("toggled", self.on_simple_changed)
        self.label_widgets["desktop_overlay"] = self.desktop_check
        grid.attach(self.desktop_check, 0, row, 2, 1)
        row += 1
        self.labels_check = Gtk.CheckButton()
        self.labels_check.connect("toggled", self.on_labels_changed)
        self.label_widgets["show_labels"] = self.labels_check
        grid.attach(self.labels_check, 0, row, 2, 1)
        row += 1
        self.separators_check = Gtk.CheckButton()
        self.separators_check.connect("toggled", self.on_simple_changed)
        self.label_widgets["show_separators"] = self.separators_check
        grid.attach(self.separators_check, 0, row, 2, 1)
        box.pack_start(grid, False, False, 0)
        self.page_widgets.append(box)
        self.stack.add_named(box, "layout")

    def build_statistics_page(self):
        box = self.page_box()
        title = Gtk.Label(xalign=0)
        self.label_widgets["statistics_title"] = title
        title.set_markup('<span size="x-large" weight="bold"></span>')
        box.pack_start(title, False, False, 0)
        intro = self.make_label("statistics_intro")
        intro.set_line_wrap(True)
        box.pack_start(intro, False, False, 0)
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(24)
        for index, metric in enumerate(model.ALL_METRICS):
            check = Gtk.CheckButton()
            check.connect("toggled", self.on_metric_toggled, metric)
            self.metric_checks[metric] = check
            grid.attach(check, index // 6, index % 6, 1, 1)
        box.pack_start(grid, False, False, 0)
        self.page_widgets.append(box)
        self.stack.add_named(box, "statistics")

    def build_appearance_page(self):
        box = self.page_box()
        title = Gtk.Label(xalign=0)
        self.label_widgets["appearance_title"] = title
        title.set_markup('<span size="x-large" weight="bold"></span>')
        box.pack_start(title, False, False, 0)
        box.pack_start(self.make_label("appearance_intro"), False, False, 0)
        grid = Gtk.Grid()
        grid.set_row_spacing(10)
        grid.set_column_spacing(12)
        row = 0

        grid.attach(self.make_label("color"), 0, row, 1, 1)
        self.color_button = Gtk.ColorButton()
        grid.attach(self.color_button, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("bg_color"), 0, row, 1, 1)
        self.bg_color_button = Gtk.ColorButton()
        grid.attach(self.bg_color_button, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("bg_alpha"), 0, row, 1, 1)
        self.bg_alpha_spin = Gtk.SpinButton.new_with_range(0, 100, 1)
        grid.attach(self.bg_alpha_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("text_color"), 0, row, 1, 1)
        self.text_color_button = Gtk.ColorButton()
        grid.attach(self.text_color_button, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("round_corners"), 0, row, 1, 1)
        self.round_spin = Gtk.SpinButton.new_with_range(0, 20, 1)
        grid.attach(self.round_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("outline_thickness"), 0, row, 1, 1)
        self.outline_spin = Gtk.SpinButton.new_with_range(0, 5, 0.5)
        self.outline_spin.set_digits(1)
        grid.attach(self.outline_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("font_size"), 0, row, 1, 1)
        self.font_spin = Gtk.SpinButton.new_with_range(8, 64, 1)
        grid.attach(self.font_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("offset_x"), 0, row, 1, 1)
        self.offset_x_spin = Gtk.SpinButton.new_with_range(0, 5000, 1)
        grid.attach(self.offset_x_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("offset_y"), 0, row, 1, 1)
        self.offset_y_spin = Gtk.SpinButton.new_with_range(0, 5000, 1)
        grid.attach(self.offset_y_spin, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("gpu_label"), 0, row, 1, 1)
        self.gpu_entry = Gtk.Entry()
        grid.attach(self.gpu_entry, 1, row, 1, 1)
        row += 1
        grid.attach(self.make_label("gpu_pci"), 0, row, 1, 1)
        self.gpu_pci_entry = Gtk.Entry()
        grid.attach(self.gpu_pci_entry, 1, row, 1, 1)
        row += 1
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
        grid.attach(self.power_info_label, 0, row, 2, 1)
        box.pack_start(grid, False, False, 0)
        self.page_widgets.append(box)
        self.stack.add_named(box, "appearance")

    def build_summary_page(self):
        box = self.page_box()
        title = Gtk.Label(xalign=0)
        self.label_widgets["summary_title"] = title
        title.set_markup('<span size="x-large" weight="bold"></span>')
        box.pack_start(title, False, False, 0)
        box.pack_start(self.make_label("summary_intro"), False, False, 0)
        self.summary_label = Gtk.Label(xalign=0, yalign=0)
        self.summary_label.set_line_wrap(True)
        self.summary_label.set_selectable(True)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class("installer-card")
        card.pack_start(self.summary_label, True, True, 0)
        box.pack_start(card, True, True, 0)
        self.status_label = Gtk.Label(xalign=0)
        self.status_label.set_line_wrap(True)
        box.pack_start(self.status_label, False, False, 0)
        self.log_scrolled = Gtk.ScrolledWindow()
        self.log_scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.log_scrolled.set_min_content_height(170)
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_scrolled.add(self.log_view)
        box.pack_start(self.log_scrolled, True, True, 0)
        done_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.open_settings_button = Gtk.Button()
        self.open_settings_button.connect("clicked", self.on_open_settings)
        self.open_monitor_button = Gtk.Button()
        self.open_monitor_button.connect("clicked", self.on_open_monitor)
        done_row.pack_start(self.open_settings_button, False, False, 0)
        done_row.pack_start(self.open_monitor_button, False, False, 0)
        self.done_row = done_row
        box.pack_start(done_row, False, False, 0)
        self.page_widgets.append(box)
        self.stack.add_named(box, "summary")

    def position_label(self, position):
        return self.t(POSITION_KEYS.get(position, position))

    def position_items(self):
        return [(position, self.position_label(position)) for position in model.POSITIONS]

    def monitor_items(self):
        items = [("primary", self.t("monitor_primary"))]
        for index, width, height in list_monitors():
            if width and height:
                label = self.t("monitor_number", number=index + 1, width=width, height=height)
            else:
                label = self.t("monitor_number_only", number=index + 1)
            items.append((str(index), label))
        return items

    def rebuild_combos(self):
        current_position = self.active_id(self.position_combo) if self.position_combo.get_active() >= 0 else "top-left"
        current_monitor = self.active_id(self.monitor_combo) if self.monitor_combo.get_active() >= 0 else "primary"
        current_style = self.active_id(self.style_combo) if self.style_combo.get_active() >= 0 else "clean"
        current_preset = self.active_id(self.preset_combo) if self.preset_combo.get_active() >= 0 else "nvidia"
        self.position_options = self.position_items()
        self.position_combo.remove_all()
        for value, label in self.position_options:
            self.position_combo.append(value, label)
        self.monitor_options = self.monitor_items()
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
        self.language_combo.append("en", "English")
        self.language_combo.append("nl", "Nederlands")
        self.select_combo(self.position_combo, current_position, self.position_options)
        values = [value for value, _ in self.monitor_options]
        if current_monitor not in values and current_monitor.isdigit():
            self.monitor_options.append((current_monitor, self.t("monitor_number_only", number=int(current_monitor) + 1)))
            self.monitor_combo.append(current_monitor, self.t("monitor_number_only", number=int(current_monitor) + 1))
            values.append(current_monitor)
        self.select_combo(self.monitor_combo, current_monitor, self.monitor_options)
        self.select_combo(self.style_combo, current_style, [("clean", None), ("nvidia", None)])
        self.select_combo(self.preset_combo, current_preset, [(name, None) for name in model.PRESET_ORDER])
        self.select_combo(self.language_combo, self.language, [("en", None), ("nl", None)])

    def select_combo(self, combo, value, options):
        values = [item[0] for item in options]
        if value in values:
            combo.set_active_id(value)
        elif values:
            combo.set_active(values[0])

    def active_id(self, combo):
        value = combo.get_active_id()
        return value if value is not None else ""

    def populate_from_settings(self, settings):
        self.updating = True
        self.language = settings.get("LANGUAGE", "en")
        self.rebuild_combos()
        self.select_combo(self.position_combo, settings["POSITION"], self.position_options)
        self.select_combo(self.monitor_combo, settings["MONITOR"], self.monitor_options)
        self.select_combo(self.style_combo, settings["STYLE"], [("clean", None), ("nvidia", None)])
        self.select_combo(self.preset_combo, settings["PRESET"], [(name, None) for name in model.PRESET_ORDER])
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
        self.font_spin.set_value(int(settings["FONT_SIZE"]))
        self.offset_x_spin.set_value(int(settings["OFFSET_X"]))
        self.offset_y_spin.set_value(int(settings["OFFSET_Y"]))
        self.gpu_entry.set_text(settings.get("GPU_LABEL", ""))
        self.gpu_pci_entry.set_text(settings.get("GPU_PCI", ""))
        self.power_limit_spin.set_value(int(settings["POWER_LIMIT_PCT"]))
        self.temp_limit_spin.set_value(int(settings["TEMP_LIMIT_C"]))
        self.color_button.set_sensitive(settings["STYLE"] == "nvidia")
        self.updating = False
        self.update_power_info()

    def retranslate(self):
        self.set_title(self.t("window_title"))
        self.header_title.set_markup(f'<span size="x-large" weight="bold">{GLib.markup_escape_text(self.t("header_title"))}</span>')
        self.header_subtitle.set_text(self.t("header_subtitle"))
        title = self.label_widgets.get("welcome_title")
        if title is not None:
            title.set_markup(f'<span size="xx-large" weight="bold">{GLib.markup_escape_text(self.t("welcome_title"))}</span>')
        for key in ("layout_title", "statistics_title", "appearance_title", "summary_title"):
            widget = self.label_widgets.get(key)
            if widget is not None:
                widget.set_markup(f'<span size="x-large" weight="bold">{GLib.markup_escape_text(self.t(key))}</span>')
        for key in ("detected_gpu", "installs_title"):
            widget = self.label_widgets.get(key)
            if widget is not None:
                widget.set_markup(f'<b>{GLib.markup_escape_text(self.t(key))}</b>')
        for key, widget in self.label_widgets.items():
            if key in ("welcome_title", "layout_title", "statistics_title", "appearance_title", "summary_title", "detected_gpu", "installs_title"):
                continue
            if isinstance(widget, Gtk.CheckButton):
                widget.set_label(self.t(key))
            elif isinstance(widget, Gtk.Label):
                widget.set_text(self.t(key))
        for metric, check in self.metric_checks.items():
            labels = model.METRIC_LABELS.get(metric, (metric, metric))
            check.set_label(labels[1] if self.language == "nl" else labels[0])
        if self.gpu_name:
            self.gpu_info_label.set_text(f"{self.gpu_name}  (PCI {self.gpu_pci})" if self.gpu_pci else self.gpu_name)
        else:
            self.gpu_info_label.set_text(self.t("no_gpu"))
        self.back_button.set_label(self.t("back"))
        self.cancel_button.set_label(self.t("cancel"))
        self.next_button.set_label(self.t("next"))
        if self.open_settings_button is not None:
            self.open_settings_button.set_label(self.t("open_settings"))
            self.open_monitor_button.set_label(self.t("open_monitor"))
        was_updating = self.updating
        self.updating = True
        self.rebuild_combos()
        self.updating = was_updating
        self.update_footer()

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
        if self.current_page == 4 and self.install_state == "idle":
            self.update_summary()
        return False

    def on_style_changed(self, combo):
        if self.updating:
            return
        style = self.active_id(self.style_combo)
        GLib.idle_add(self.apply_style_change, style)

    def apply_style_change(self, style):
        self.color_button.set_sensitive(style == "nvidia")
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
        self.updating = False
        return False

    def on_metric_toggled(self, check, metric):
        if self.updating:
            return
        GLib.idle_add(self.apply_metric_change)

    def apply_metric_change(self):
        metrics = [name for name in model.ALL_METRICS if self.metric_checks[name].get_active()]
        preset = model.preset_for_metrics(metrics) if metrics else "custom"
        self.updating = True
        self.select_combo(self.preset_combo, preset, [(name, None) for name in model.PRESET_ORDER])
        self.updating = False
        return False

    def on_labels_changed(self, check):
        self.separators_check.set_sensitive(not check.get_active())

    def on_simple_changed(self, widget):
        pass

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
        if pct < 100 or temp > 0:
            extra = self.t("power_info_setup")
            text = (text + "\n" if text else "") + extra
        self.power_info_label.set_text(text)

    def current_metrics(self):
        return [metric for metric in model.ALL_METRICS if self.metric_checks[metric].get_active()]

    def current_settings(self):
        alpha = str(int(self.bg_alpha_spin.get_value()))
        settings = dict(self.settings)
        settings.update(
            {
                "LANGUAGE": self.language,
                "POSITION": self.active_id(self.position_combo) or "top-left",
                "MONITOR": self.active_id(self.monitor_combo) or "primary",
                "STYLE": self.active_id(self.style_combo) or "clean",
                "PRESET": self.active_id(self.preset_combo) or "custom",
                "DESKTOP_OVERLAY": "1" if self.desktop_check.get_active() else "0",
                "SHOW_LABELS": "1" if self.labels_check.get_active() else "0",
                "SHOW_SEPARATORS": "1" if self.separators_check.get_active() else "0",
                "METRICS": " ".join(self.current_metrics()),
                "ACCENT": rgba_to_hex(self.color_button.get_rgba()),
                "BACKGROUND_COLOR": rgba_to_hex(self.bg_color_button.get_rgba()),
                "BACKGROUND_ALPHA": alpha,
                "TEXT_COLOR": rgba_to_hex(self.text_color_button.get_rgba()),
                "ROUND_CORNERS": str(int(self.round_spin.get_value())),
                "OUTLINE_THICKNESS": f"{float(self.outline_spin.get_value()):.1f}",
                "FONT_SIZE": str(int(self.font_spin.get_value())),
                "OFFSET_X": str(int(self.offset_x_spin.get_value())),
                "OFFSET_Y": str(int(self.offset_y_spin.get_value())),
                "POWER_LIMIT_PCT": str(int(self.power_limit_spin.get_value())),
                "TEMP_LIMIT_C": str(int(self.temp_limit_spin.get_value())),
                "GPU_LABEL": self.gpu_entry.get_text().strip(),
                "GPU_PCI": self.gpu_pci_entry.get_text().strip(),
            }
        )
        return model.normalize_settings(settings)

    def build_install_args(self, settings):
        installer = find_installer()
        if not installer:
            return []
        args = [installer, "--yes"]
        args += ["--lang", settings["LANGUAGE"]]
        args += ["--position", settings["POSITION"]]
        args += ["--screen", settings["MONITOR"]]
        args += ["--style", settings["STYLE"]]
        if settings["PRESET"] in ("nvidia", "minimal", "full", "fps"):
            args += ["--preset", settings["PRESET"]]
        else:
            args += ["--metrics", settings["METRICS"]]
        args += ["--show-labels", settings["SHOW_LABELS"]]
        args += ["--separators", settings["SHOW_SEPARATORS"]]
        args += ["--desktop-overlay", settings["DESKTOP_OVERLAY"]]
        args += ["--accent", settings["ACCENT"]]
        args += ["--background-color", settings["BACKGROUND_COLOR"]]
        args += ["--background-alpha", settings["BACKGROUND_ALPHA"]]
        args += ["--text-color", settings["TEXT_COLOR"]]
        args += ["--round-corners", settings["ROUND_CORNERS"]]
        args += ["--outline", settings["OUTLINE_THICKNESS"]]
        args += ["--font-size", settings["FONT_SIZE"]]
        args += ["--offset-x", settings["OFFSET_X"]]
        args += ["--offset-y", settings["OFFSET_Y"]]
        args += ["--gpu-label", settings["GPU_LABEL"]]
        if settings.get("GPU_PCI"):
            args += ["--pci-dev", settings["GPU_PCI"]]
        args += ["--power-limit", settings["POWER_LIMIT_PCT"]]
        args += ["--temp-limit", settings["TEMP_LIMIT_C"]]
        return args

    def update_summary(self):
        settings = self.current_settings()
        yes_no = lambda value: self.t("on") if value == "1" else self.t("off")
        metrics_display = settings["METRICS"]
        lines = [
            f"{self.t('summary_position')}: {self.position_label(settings['POSITION'])}",
            f"{self.t('summary_screen')}: {settings['MONITOR']}",
            f"{self.t('summary_style')}: {self.t('style_' + settings['STYLE'])}",
            f"{self.t('summary_preset')}: {self.t('preset_' + settings['PRESET'])}",
            f"{self.t('summary_metrics')}: {metrics_display}",
            f"{self.t('summary_desktop')}: {yes_no(settings['DESKTOP_OVERLAY'])}",
            f"{self.t('summary_labels')}: {yes_no(settings['SHOW_LABELS'])}",
            f"{self.t('summary_separators')}: {yes_no(settings['SHOW_SEPARATORS'])}",
            f"{self.t('summary_accent')}: #{settings['ACCENT']}",
            f"{self.t('summary_bg')}: #{settings['BACKGROUND_COLOR']} ({settings['BACKGROUND_ALPHA']}%)",
            f"{self.t('summary_text_color')}: #{settings['TEXT_COLOR']}",
            f"{self.t('summary_corners')}: {settings['ROUND_CORNERS']}",
            f"{self.t('summary_outline')}: {settings['OUTLINE_THICKNESS']}",
            f"{self.t('summary_font')}: {settings['FONT_SIZE']}",
            f"{self.t('summary_offsets')}: {settings['OFFSET_X']} / {settings['OFFSET_Y']} px",
            f"{self.t('summary_power')}: {settings['POWER_LIMIT_PCT']}%",
            f"{self.t('summary_temp')}: {settings['TEMP_LIMIT_C']} °C",
            f"{self.t('summary_gpu')}: {settings['GPU_LABEL'] or '-'}",
            f"{self.t('summary_gpu_pci')}: {settings['GPU_PCI'] or '-'}",
        ]
        self.summary_label.set_text("\n".join(lines))

    def update_footer(self):
        total = 4
        if self.current_page == 0:
            self.step_label.set_markup(f'<span foreground="#9aa4b2">{GLib.markup_escape_text(self.t("welcome_step"))}</span>')
        elif self.current_page < 4:
            self.step_label.set_markup(f'<span foreground="#9aa4b2">{GLib.markup_escape_text(self.t("step", current=self.current_page, total=total))}</span>')
        else:
            self.step_label.set_markup(f'<span foreground="#9aa4b2">{GLib.markup_escape_text(self.t("step", current=4, total=4))}</span>')
        self.back_button.set_sensitive(self.current_page > 0 and self.install_state == "idle")
        self.cancel_button.set_sensitive(self.install_state == "idle")
        if self.current_page == 4:
            if self.install_state == "idle":
                self.next_button.set_label(self.t("install"))
            elif self.install_state == "running":
                self.next_button.set_label(self.t("installing"))
            else:
                self.next_button.set_label(self.t("close"))
            self.next_button.set_sensitive(self.install_state != "running")
        else:
            self.next_button.set_label(self.t("next"))
            self.next_button.set_sensitive(True)

    def show_page(self, index):
        self.current_page = index
        self.stack.set_visible_child(self.page_widgets[index])
        if index == 4 and self.install_state == "idle":
            self.update_summary()
        self.update_footer()

    def on_back(self, button):
        if self.current_page > 0 and self.install_state == "idle":
            self.show_page(self.current_page - 1)

    def on_cancel(self, button):
        if self.install_state == "idle":
            self.destroy()

    def on_next(self, button):
        if self.install_state == "running":
            return
        if self.current_page < 4:
            if self.current_page == 2 and not self.current_metrics():
                self.status_label.set_text(self.t("statistics_intro"))
                self.show_page(2)
                return
            self.show_page(self.current_page + 1)
            return
        if self.install_state == "done":
            self.destroy()
            return
        self.start_install()

    def start_install(self):
        args = self.build_install_args(self.current_settings())
        if not args:
            self.install_state = "failed"
            self.status_label.set_text(self.t("failed_text"))
            self.update_footer()
            return
        self.install_state = "running"
        self.back_button.set_sensitive(False)
        self.cancel_button.set_sensitive(False)
        self.log_scrolled.show_all()
        self.done_row.hide()
        self.summary_label.set_sensitive(False)
        self.status_label.set_text(self.t("installing"))
        self.update_footer()
        self.log_append("$ " + " ".join(args) + "\n\n")
        worker = threading.Thread(target=self.install_worker, args=(args,), daemon=True)
        worker.start()
        GLib.timeout_add(150, self.poll_install)

    def install_worker(self, args):
        try:
            process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self.install_process = process
            if process.stdout is not None:
                for line in process.stdout:
                    self.install_queue.put(line)
            code = process.wait()
        except Exception as exc:
            self.install_queue.put(f"error: {exc}\n")
            code = 1
        self.install_returncode = code
        self.install_queue.put(None)

    def log_append(self, text):
        if self.log_view is None:
            return
        buffer = self.log_view.get_buffer()
        buffer.insert(buffer.get_end_iter(), text)
        mark = buffer.create_mark(None, buffer.get_end_iter(), False)
        self.log_view.scroll_mark_onscreen(mark)

    def poll_install(self):
        if self.destroyed:
            return False
        finished = False
        while True:
            try:
                item = self.install_queue.get_nowait()
            except queue.Empty:
                break
            if item is None:
                finished = True
            else:
                self.log_append(item)
        if not finished:
            return True
        if self.install_returncode == 0:
            self.install_state = "done"
            self.status_label.set_markup(
                f'<span weight="bold">{GLib.markup_escape_text(self.t("done_title"))}</span>\n{GLib.markup_escape_text(self.t("done_text"))}'
            )
            self.done_row.show_all()
        else:
            self.install_state = "failed"
            self.status_label.set_markup(
                f'<span weight="bold">{GLib.markup_escape_text(self.t("failed_title"))}</span>\n{GLib.markup_escape_text(self.t("failed_text"))}'
            )
        self.update_footer()
        return False

    def on_open_settings(self, button):
        script = os.path.expanduser("~/.local/share/nvidia-overlay/settings-gui.sh")
        if os.path.isfile(script):
            try:
                subprocess.Popen([script])
            except OSError:
                pass

    def on_open_monitor(self, button):
        script = os.path.expanduser("~/.local/share/nvidia-overlay/settings-gui.sh")
        if os.path.isfile(script):
            try:
                subprocess.Popen([script, "--monitor"])
            except OSError:
                pass

    def on_destroy(self, widget):
        self.destroyed = True


def main():
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--g-fatal-warnings")]
    Gtk.init(args)
    window = InstallerWindow()
    window.show_all()
    window.log_scrolled.hide()
    window.done_row.hide()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
