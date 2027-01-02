import os
import re

POSITIONS = ["top-left", "top-right", "bottom-left", "bottom-right", "top-center", "bottom-center"]
ALL_METRICS = [
    "fps",
    "fps_1pct",
    "fps_avg",
    "fps_01",
    "frametime",
    "frametime_graph",
    "gpu_usage",
    "gpu_temp",
    "gpu_clock",
    "gpu_mem_clock",
    "gpu_power",
    "gpu_power_limit",
    "gpu_fan",
    "vram",
    "cpu_usage",
    "cpu_temp",
    "cpu_clock",
    "ram",
]
METRICS_NVIDIA = [
    "fps",
    "fps_1pct",
    "gpu_usage",
    "gpu_temp",
    "gpu_clock",
    "gpu_mem_clock",
    "gpu_power",
    "gpu_fan",
    "vram",
    "cpu_usage",
    "cpu_temp",
    "cpu_clock",
    "ram",
]
METRICS_MINIMAL = ["fps", "gpu_usage", "gpu_temp", "cpu_usage"]
METRICS_FULL = list(ALL_METRICS)
METRICS_FPS = ["fps"]
PRESETS = {
    "nvidia": METRICS_NVIDIA,
    "minimal": METRICS_MINIMAL,
    "full": METRICS_FULL,
    "fps": METRICS_FPS,
}
PRESET_ORDER = ["nvidia", "minimal", "full", "fps", "custom"]
STYLES = ["clean", "nvidia"]
LANGUAGES = ["en", "nl"]

METRIC_LABELS = {
    "fps": ("FPS", "FPS"),
    "fps_1pct": ("1% low FPS", "1% low FPS"),
    "fps_avg": ("Average FPS", "Gemiddelde FPS"),
    "fps_01": ("0.1% low FPS", "0.1% low FPS"),
    "frametime": ("Frametime (ms)", "Frametime (ms)"),
    "frametime_graph": ("Frametime graph", "Frametime-grafiek"),
    "gpu_usage": ("GPU usage (%)", "GPU-gebruik (%)"),
    "gpu_temp": ("GPU temperature", "GPU-temperatuur"),
    "gpu_clock": ("GPU clock (MHz)", "GPU-kloksnelheid (MHz)"),
    "gpu_mem_clock": ("VRAM clock (MHz)", "VRAM-kloksnelheid (MHz)"),
    "gpu_power": ("GPU power (W)", "GPU-vermogen (W)"),
    "gpu_power_limit": ("GPU power limit (W)", "GPU-vermogenlimiet (W)"),
    "gpu_fan": ("GPU fan (%)", "GPU-fan (%)"),
    "vram": ("VRAM usage", "VRAM-gebruik"),
    "cpu_usage": ("CPU usage (%)", "CPU-gebruik (%)"),
    "cpu_temp": ("CPU temperature", "CPU-temperatuur"),
    "cpu_clock": ("CPU clock (MHz)", "CPU-kloksnelheid (MHz)"),
    "ram": ("RAM usage", "RAM-gebruik"),
}

METRIC_GROUPS = {
    "fps": ("fps", "fps_1pct", "fps_avg", "fps_01", "frametime"),
    "frametime_graph": ("frametime_graph",),
    "gpu": ("gpu_usage", "gpu_temp", "gpu_clock", "gpu_mem_clock", "gpu_power", "gpu_power_limit", "gpu_fan"),
    "vram": ("vram",),
    "cpu": ("cpu_usage", "cpu_temp", "cpu_clock"),
    "ram": ("ram",),
}
GROUP_ORDER = ["fps", "frametime_graph", "gpu", "vram", "cpu", "ram"]
GPU_FAMILY = {"gpu_usage", "gpu_temp", "gpu_clock", "gpu_mem_clock", "gpu_power", "gpu_power_limit", "gpu_fan", "vram"}
FPS_FAMILY = {"fps", "fps_1pct", "fps_avg", "fps_01", "frametime", "frametime_graph"}


def metric_group(metric):
    for group, members in METRIC_GROUPS.items():
        if metric in members:
            return group
    return metric


def groups_in_order(metrics):
    groups = []
    for metric in metrics:
        group = metric_group(metric)
        if group not in groups:
            groups.append(group)
    return groups


def default_settings():
    return {
        "SETTINGS_VERSION": "2",
        "LANGUAGE": "en",
        "POSITION": "top-left",
        "PRESET": "nvidia",
        "METRICS": " ".join(METRICS_NVIDIA),
        "GPU_PCI": "",
        "GPU_LABEL": "",
        "STYLE": "clean",
        "DESKTOP_OVERLAY": "0",
        "MONITOR": "primary",
        "SHOW_LABELS": "1",
        "SHOW_SEPARATORS": "1",
        "ACCENT": "76B900",
        "BACKGROUND_COLOR": "000000",
        "BACKGROUND_ALPHA": "auto",
        "TEXT_COLOR": "FFFFFF",
        "ROUND_CORNERS": "4",
        "OUTLINE_THICKNESS": "1.0",
        "POWER_LIMIT_PCT": "100",
        "TEMP_LIMIT_C": "0",
        "FONT_SIZE": "20",
        "OFFSET_X": "12",
        "OFFSET_Y": "12",
    }


def normalize_metrics(value):
    if isinstance(value, (list, tuple)):
        tokens = [str(token) for token in value]
    else:
        tokens = value.replace(",", " ").split()
    ordered = []
    for token in tokens:
        if token not in ALL_METRICS:
            raise ValueError("unknown metric: " + token)
        if token not in ordered:
            ordered.append(token)

    def add_dependency(dep, family):
        if dep in ordered:
            return
        index = next((i for i, metric in enumerate(ordered) if metric in family), len(ordered))
        ordered.insert(index, dep)

    if "gpu_mem_clock" in ordered:
        add_dependency("vram", {"vram", "gpu_mem_clock"})
    if any(metric in GPU_FAMILY for metric in ordered):
        add_dependency("gpu_usage", GPU_FAMILY)
    if any(metric in FPS_FAMILY for metric in ordered):
        add_dependency("fps", FPS_FAMILY)
    if "frametime_graph" in ordered:
        add_dependency("frametime", {"frametime", "frametime_graph"})
    return ordered


def preset_for_metrics(metrics):
    normalized = normalize_metrics(metrics)
    for name, values in PRESETS.items():
        if normalized == list(values):
            return name
    return "custom"


def parse_settings(path):
    settings = default_settings()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                match = re.match(r'^\s*([A-Z_]+)="([^"]*)"', line)
                if match:
                    settings[match.group(1)] = match.group(2)
    except OSError:
        pass
    return normalize_settings(settings)


def normalize_settings(values):
    settings = default_settings()
    settings.update({key: str(value) for key, value in values.items() if key in settings})
    if settings["POSITION"] not in POSITIONS:
        settings["POSITION"] = "top-left"
    if settings["STYLE"] not in STYLES:
        settings["STYLE"] = "clean"
    if settings["LANGUAGE"] not in LANGUAGES:
        settings["LANGUAGE"] = "en"
    if settings["DESKTOP_OVERLAY"] in ("yes", "true", "on"):
        settings["DESKTOP_OVERLAY"] = "1"
    elif settings["DESKTOP_OVERLAY"] not in ("0", "1"):
        settings["DESKTOP_OVERLAY"] = "0"
    if settings["SHOW_LABELS"] in ("yes", "true", "on"):
        settings["SHOW_LABELS"] = "1"
    elif settings["SHOW_LABELS"] in ("no", "false", "off", ""):
        settings["SHOW_LABELS"] = "0"
    elif settings["SHOW_LABELS"] not in ("0", "1"):
        settings["SHOW_LABELS"] = "1"
    if settings["SHOW_SEPARATORS"] in ("yes", "true", "on"):
        settings["SHOW_SEPARATORS"] = "1"
    elif settings["SHOW_SEPARATORS"] in ("no", "false", "off", ""):
        settings["SHOW_SEPARATORS"] = "0"
    elif settings["SHOW_SEPARATORS"] not in ("0", "1"):
        settings["SHOW_SEPARATORS"] = "1"
    if not re.match(r"^(primary|[0-9]+)$", settings["MONITOR"]):
        settings["MONITOR"] = "primary"
    accent = settings["ACCENT"].lstrip("#")
    if not re.match(r"^[0-9A-Fa-f]{6}$", accent):
        accent = "76B900"
    settings["ACCENT"] = accent.upper()
    for color_key, fallback in (("BACKGROUND_COLOR", "000000"), ("TEXT_COLOR", "FFFFFF")):
        color = settings[color_key].lstrip("#")
        if not re.match(r"^[0-9A-Fa-f]{6}$", color):
            color = fallback
        settings[color_key] = color.upper()
    alpha = settings["BACKGROUND_ALPHA"].strip()
    if alpha.lower() == "auto" or not re.match(r"^[0-9]+$", alpha) or int(alpha) > 100:
        settings["BACKGROUND_ALPHA"] = "auto"
    else:
        settings["BACKGROUND_ALPHA"] = str(int(alpha))
    if not re.match(r"^[0-9]+$", settings["ROUND_CORNERS"]) or int(settings["ROUND_CORNERS"]) > 20:
        settings["ROUND_CORNERS"] = "4"
    else:
        settings["ROUND_CORNERS"] = str(int(settings["ROUND_CORNERS"]))
    if not re.match(r"^[0-9]+(\.[0-9]+)?$", settings["OUTLINE_THICKNESS"]):
        settings["OUTLINE_THICKNESS"] = "1.0"
    if float(settings["OUTLINE_THICKNESS"]) > 5.0:
        settings["OUTLINE_THICKNESS"] = "5.0"
    if not re.match(r"^[0-9]+$", settings["POWER_LIMIT_PCT"]):
        settings["POWER_LIMIT_PCT"] = "100"
    pct = int(settings["POWER_LIMIT_PCT"])
    if pct < 50 or pct > 100:
        settings["POWER_LIMIT_PCT"] = "100"
    if not re.match(r"^[0-9]+$", settings["TEMP_LIMIT_C"]):
        settings["TEMP_LIMIT_C"] = "0"
    temp_limit = int(settings["TEMP_LIMIT_C"])
    if temp_limit > 100:
        settings["TEMP_LIMIT_C"] = "0"
    if not re.match(r"^[0-9]+$", settings["FONT_SIZE"]):
        settings["FONT_SIZE"] = "20"
    size = int(settings["FONT_SIZE"])
    if size < 8 or size > 64:
        settings["FONT_SIZE"] = "20"
    for key in ("OFFSET_X", "OFFSET_Y"):
        if not re.match(r"^[0-9]+$", settings[key]):
            settings[key] = "12"
        elif int(settings[key]) > 5000:
            settings[key] = "5000"
    try:
        metrics = normalize_metrics(settings["METRICS"])
    except ValueError:
        metrics = list(METRICS_NVIDIA)
    if not metrics:
        metrics = list(METRICS_NVIDIA)
    settings["METRICS"] = " ".join(metrics)
    if settings["PRESET"] not in PRESET_ORDER:
        settings["PRESET"] = "custom"
    settings["SETTINGS_VERSION"] = "2"
    return settings


def render_settings(values):
    settings = normalize_settings(values)
    order = [
        "SETTINGS_VERSION",
        "LANGUAGE",
        "POSITION",
        "PRESET",
        "METRICS",
        "GPU_PCI",
        "GPU_LABEL",
        "STYLE",
        "DESKTOP_OVERLAY",
        "MONITOR",
        "SHOW_LABELS",
        "SHOW_SEPARATORS",
        "ACCENT",
        "BACKGROUND_COLOR",
        "BACKGROUND_ALPHA",
        "TEXT_COLOR",
        "ROUND_CORNERS",
        "OUTLINE_THICKNESS",
        "POWER_LIMIT_PCT",
        "TEMP_LIMIT_C",
        "FONT_SIZE",
        "OFFSET_X",
        "OFFSET_Y",
    ]
    lines = []
    for key in order:
        lines.append(f'{key}="{settings.get(key, "")}"')
    return "\n".join(lines) + "\n"


def save_settings(path, values):
    data = render_settings(values)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp." + str(os.getpid())
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(data)
    os.replace(tmp, path)
    return normalize_settings(values)
