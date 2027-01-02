import glob
import os
import re
import subprocess

GPU_FIELDS = [
    "name",
    "pci.bus_id",
    "driver_version",
    "memory.total",
    "memory.used",
    "utilization.gpu",
    "utilization.memory",
    "temperature.gpu",
    "power.draw",
    "power.limit",
    "fan.speed",
    "clocks.current.graphics",
    "clocks.current.memory",
    "clocks.max.graphics",
    "clocks.max.memory",
    "power.default_limit",
]


def to_float(value):
    if value is None:
        return None
    text = str(value).strip().strip('"')
    if not text or text == "-" or text.upper().startswith("[N/A]") or text.upper() == "N/A":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def query_fan_rpm():
    lines = _run(["nvidia-settings", "-t", "-q", "GPUCurrentFanSpeedRPM"], timeout=1.5)
    for line in lines:
        match = re.search(r"([0-9]+(?:\.[0-9]+)?)", line)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
    return None


def query_gpu(pci=""):
    fields = ",".join(GPU_FIELDS)
    base = ["nvidia-smi"]
    pci_arg = []
    if pci:
        pci_arg = ["-i", pci]
    cmd = base + pci_arg + ["--query-gpu=" + fields, "--format=csv,noheader,nounits"]
    lines = _run(cmd)
    if not lines and pci_arg:
        lines = _run(base + ["--query-gpu=" + fields, "--format=csv,noheader,nounits"])
    if not lines:
        return {}
    parts = [part.strip() for part in lines[0].split(",")]
    if len(parts) < len(GPU_FIELDS):
        return {}
    data = {}
    data["name"] = parts[0]
    data["pci"] = parts[1]
    data["driver"] = parts[2]
    vram_total = to_float(parts[3])
    vram_used = to_float(parts[4])
    data["vram_total_mib"] = vram_total
    data["vram_used_mib"] = vram_used
    if vram_total and vram_used is not None and vram_total > 0:
        data["vram_pct"] = max(0.0, min(100.0, 100.0 * vram_used / vram_total))
    else:
        data["vram_pct"] = None
    data["gpu_util"] = to_float(parts[5])
    data["mem_util"] = to_float(parts[6])
    data["temp"] = to_float(parts[7])
    data["power"] = to_float(parts[8])
    data["power_limit"] = to_float(parts[9])
    data["fan"] = to_float(parts[10])
    data["clock_graphics"] = to_float(parts[11])
    data["clock_memory"] = to_float(parts[12])
    data["clock_max_graphics"] = to_float(parts[13])
    data["clock_max_memory"] = to_float(parts[14])
    data["default_power_limit"] = to_float(parts[15])
    data.update(query_extra_temps(pci_arg))
    data["fan_rpm"] = query_fan_rpm()
    return data


def query_extra_temps(pci_arg):
    cmd = ["nvidia-smi"]
    if pci_arg:
        cmd += pci_arg
    cmd += ["--query-gpu=temperature.memory,temperature.gpu.tlimit", "--format=csv,noheader,nounits"]
    lines = _run(cmd, timeout=2.0)
    if not lines and pci_arg:
        lines = _run(["nvidia-smi", "--query-gpu=temperature.memory,temperature.gpu.tlimit", "--format=csv,noheader,nounits"], timeout=2.0)
    result = {"temp_memory": None, "temp_limit": None}
    if not lines:
        return result
    parts = [part.strip() for part in lines[0].split(",")]
    if len(parts) >= 1:
        result["temp_memory"] = to_float(parts[0])
    if len(parts) >= 2:
        result["temp_limit"] = to_float(parts[1])
    return result


def query_process_vram():
    lines = _run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], timeout=2.0)
    mapping = {}
    for line in lines:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) >= 2 and parts[0].isdigit():
            value = to_float(parts[1])
            if value is not None:
                mapping[parts[0]] = value
    return mapping


def _run(cmd, timeout=2.5):
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0 or not result.stdout.strip():
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def parse_pmon(text):
    processes = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split(None, 9)
        if len(parts) < 10:
            continue
        gpu_index, pid, proc_type, sm, mem, enc, dec, jpg, ofa, command = parts
        if not pid.isdigit():
            continue
        sm_value = to_float(sm)
        mem_value = to_float(mem)
        processes.append(
            {
                "pid": pid,
                "type": proc_type,
                "sm": sm_value,
                "mem": mem_value,
                "command": command.strip(),
            }
        )
    processes.sort(key=lambda item: (-(item["sm"] if item["sm"] is not None else -1.0), -(item["mem"] if item["mem"] is not None else -1.0), item["command"]))
    return processes


def process_name(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as handle:
            parts = [part.decode("utf-8", "replace") for part in handle.read().split(b"\0") if part]
    except OSError:
        return ""
    if not parts:
        return ""
    name = os.path.basename(parts[0]).split()[0] if parts[0].strip() else ""
    if name in ("python", "python3", "sh", "bash") and len(parts) > 1:
        name = os.path.basename(parts[1]).split()[0]
    return name[:48]


def sample_processes():
    lines = _run(["nvidia-smi", "pmon", "-c", "1"], timeout=4)
    if not lines:
        return []
    processes = parse_pmon("\n".join(lines))
    vram_map = query_process_vram()
    for process in processes:
        name = process_name(process["pid"])
        if name:
            process["command"] = name
        process["vram_mib"] = vram_map.get(process["pid"])
    return processes


class CpuSampler:
    def __init__(self):
        self.prev_total = None
        self.prev_idle = None
        self.temp_path = self.find_temp_path()

    @staticmethod
    def find_temp_path():
        preferred = ("coretemp", "k10temp", "zenpower", "cpu_thermal")
        candidates = []
        for hwmon in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
            try:
                with open(os.path.join(hwmon, "name"), "r", encoding="utf-8") as handle:
                    name = handle.read().strip()
            except OSError:
                continue
            path = os.path.join(hwmon, "temp1_input")
            if not os.path.exists(path):
                continue
            if name in preferred:
                candidates.append((preferred.index(name), path))
            else:
                candidates.append((99, path))
        candidates.sort()
        return candidates[0][1] if candidates else None

    def usage_percent(self):
        try:
            with open("/proc/stat", "r", encoding="utf-8") as handle:
                parts = handle.readline().split()
            values = [int(value) for value in parts[1:]]
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            total = sum(values)
        except (OSError, ValueError):
            return None
        if self.prev_total is None:
            self.prev_total, self.prev_idle = total, idle
            return None
        delta_total = total - self.prev_total
        delta_idle = idle - self.prev_idle
        self.prev_total, self.prev_idle = total, idle
        if delta_total <= 0:
            return None
        return max(0.0, min(100.0, 100.0 * (delta_total - delta_idle) / delta_total))

    def clock_mhz(self):
        try:
            freqs = []
            with open("/proc/cpuinfo", "r", encoding="utf-8") as handle:
                for line in handle:
                    if line.lower().startswith("cpu mhz"):
                        value = to_float(line.split(":", 1)[1].strip())
                        if value is not None:
                            freqs.append(value)
            if freqs:
                return sum(freqs) / len(freqs)
        except OSError:
            pass
        return None

    def temp_c(self):
        if not self.temp_path:
            return None
        try:
            with open(self.temp_path, "r", encoding="utf-8") as handle:
                return int(handle.read().strip()) / 1000.0
        except (OSError, ValueError):
            return None

    @staticmethod
    def ram_info():
        total = available = None
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("MemTotal:"):
                        total = int(line.split()[1])
                    elif line.startswith("MemAvailable:"):
                        available = int(line.split()[1])
        except (OSError, ValueError):
            return None, None, None, None
        if total is None or available is None or total <= 0:
            return None, None, None, None
        used_gib = (total - available) / (1024.0 * 1024.0)
        total_gib = total / (1024.0 * 1024.0)
        pct = max(0.0, min(100.0, 100.0 * (total - available) / total))
        return used_gib, total_gib, pct, available

    def collect(self):
        used_gib, total_gib, ram_pct, _available = self.ram_info()
        return {
            "cpu_usage": self.usage_percent(),
            "cpu_temp": self.temp_c(),
            "cpu_clock": self.clock_mhz(),
            "ram_used_gib": used_gib,
            "ram_total_gib": total_gib,
            "ram_pct": ram_pct,
        }
