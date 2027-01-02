#!/usr/bin/env python3

import importlib.util
import os
import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

ROOT = sys.argv[1]
TEMPLATES = os.path.join(ROOT, "templates")
CONFIG_HOME = os.environ["XDG_CONFIG_HOME"]
os.makedirs(os.path.join(CONFIG_HOME, "nvidia-overlay", "profiles"), exist_ok=True)

spec = importlib.util.spec_from_file_location("settings_gui", os.path.join(TEMPLATES, "settings-gui.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
model = mod.model

profile_settings = model.default_settings()
profile_settings.update({"POSITION": "bottom-left", "STYLE": "nvidia", "METRICS": "fps gpu_usage gpu_temp gpu_fan"})
model.save_settings(os.path.join(CONFIG_HOME, "nvidia-overlay", "profiles", "gaming.conf"), profile_settings)

def pump():
    context = GLib.MainContext.default()
    while context.pending():
        context.iteration(False)


Gtk.init([])
window = mod.SettingsWindow()
window.show_all()

assert window.get_title() == "NVIDIA-overlay settings"
assert "gaming" in window.list_profile_names()
window.refresh_profiles("gaming")
window.on_load_profile(None)
assert window.active_id(window.position_combo) == "bottom-left"
assert window.active_id(window.style_combo) == "nvidia"
window.style_combo.set_active_id("clean")
pump()
assert int(window.bg_alpha_spin.get_value()) == 0
window.style_combo.set_active_id("nvidia")
pump()
assert int(window.bg_alpha_spin.get_value()) == 55
window.bg_alpha_spin.set_value(42)
window.round_spin.set_value(12)
window.outline_spin.set_value(2.5)
window.font_spin.set_value(18)
settings = window.current_settings()
assert settings["BACKGROUND_ALPHA"] == "42"
assert settings["ROUND_CORNERS"] == "12"
assert settings["OUTLINE_THICKNESS"] == "2.5"
assert settings["STYLE"] == "nvidia"
window.update_preview()
window.gpu_pci_entry.set_text("0000:01:00.0")
window.power_limit_spin.set_value(90)
window.temp_limit_spin.set_value(80)
assert window.current_settings()["GPU_PCI"] == "0000:01:00.0"
assert window.current_settings()["POWER_LIMIT_PCT"] == "90"
assert window.current_settings()["TEMP_LIMIT_C"] == "80"
assert window.notebook.get_tab_label_text(window.tabs["power"]) == "Power"
assert window.installer_button.get_label() == "Installer..."
assert window.mini_button.get_label() == "Mini monitor"
assert window.current_groups() == ["fps", "gpu"]
window.move_group("fps", 1)
pump()
assert window.current_groups() == ["gpu", "fps"]
assert window.current_settings()["METRICS"].split()[0] in ("gpu_usage", "gpu_temp", "gpu_fan")
assert window.current_settings()["PRESET"] == "custom"
assert len(window.order_list.get_children()) == 2
window.move_group("fps", -1)
pump()
assert window.current_groups() == ["fps", "gpu"]

window.language_combo.set_active_id("nl")
pump()
assert window.get_title() == "NVIDIA-overlay instellingen"
assert window.profile_save_button.get_label() == "Opslaan als..."
assert window.monitor_export_button.get_label() == "CSV exporteren"
assert window.notebook.get_tab_label_text(window.tabs["monitor"]) == "GPU-monitor"
assert window.notebook.get_tab_label_text(window.tabs["power"]) == "Vermogen"
assert window.installer_button.get_label() == "Installatie..."
assert window.mini_button.get_label() == "Mini-monitor"
window.language_combo.set_active_id("en")
pump()
assert window.get_title() == "NVIDIA-overlay settings"

window.start_monitor()
state = {"ticks": 0}


def check():
    state["ticks"] += 1
    if state["ticks"] < 14:
        return True
    sample = window.monitor_latest
    assert sample.get("name"), sample
    assert "temp_memory" in sample and "temp_limit" in sample
    assert sample.get("fan_rpm") is not None
    assert len(window.graph_cards) == 10
    assert len(window.graph_cards["fan_rpm"].samples) > 0
    processes = sample.get("processes") or []
    assert processes
    assert "vram_mib" in processes[0]
    rows = list(window.monitor_store)
    assert rows and len(list(rows[0])) == 6
    csv_path = os.path.join(CONFIG_HOME, "monitor-export.csv")
    assert window.export_history_csv(csv_path)
    with open(csv_path, "r", encoding="utf-8") as handle:
        header = handle.readline().strip()
        data_line = handle.readline().strip()
    assert "fan_rpm" in header and "vram_clock" in header
    assert data_line
    print("GUI tests ok", flush=True)
    window.destroy()
    Gtk.main_quit()
    return False


GLib.timeout_add(500, check)
Gtk.main()

mini = mod.MiniMonitorWindow()
mini.show_all()
mini_state = {"ticks": 0}


def mini_check():
    mini_state["ticks"] += 1
    if mini_state["ticks"] < 6:
        return True
    sample = mini.monitor_latest
    assert sample.get("name"), sample
    assert sample.get("fan_rpm") is not None
    assert len(mini.graphs["gpu"].samples) > 0
    assert mini.toggle_button.get_label() == "Toggle HUD"
    print("Mini monitor tests ok", flush=True)
    mini.destroy()
    Gtk.main_quit()
    return False


GLib.timeout_add(500, mini_check)
Gtk.main()

installer_spec = importlib.util.spec_from_file_location("installer_gui", os.path.join(TEMPLATES, "installer-gui.py"))
installer_mod = importlib.util.module_from_spec(installer_spec)
installer_spec.loader.exec_module(installer_mod)
installer = installer_mod.InstallerWindow()
installer.show_all()
assert installer.get_title() == "NVIDIA-overlay installer"
assert len(installer.page_widgets) == 5
installer.language_combo.set_active_id("nl")
pump()
assert installer.header_title.get_text() == "NVIDIA-overlay installeren"
installer.language_combo.set_active_id("en")
pump()
assert installer.header_title.get_text() == "Install NVIDIA-overlay"
installer.select_combo(installer.style_combo, "nvidia", [("clean", None), ("nvidia", None)])
pump()
installer.show_page(4)
assert installer.summary_label.get_text().strip()
args = installer.build_install_args(installer.current_settings())
assert "--yes" in args and "--style" in args and "--background-alpha" in args
assert "--power-limit" in args and "--temp-limit" in args
assert installer_mod.find_installer().endswith("install.sh")
installer.destroy()
print("Installer GUI tests ok", flush=True)
