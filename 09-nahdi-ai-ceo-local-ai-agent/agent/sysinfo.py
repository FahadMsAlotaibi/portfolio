"""Detect local hardware (CPU, RAM, GPU/VRAM, OS) without internet. Cached to logs/sysinfo.json."""
import json
import os
import platform
import subprocess

from config import LOGS_DIR

CACHE = os.path.join(LOGS_DIR, "sysinfo.json")


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20, shell=isinstance(cmd, str)).stdout.strip()
    except Exception:
        return ""


def detect():
    info = {"os": f"{platform.system()} {platform.release()} ({platform.version()})", "python": platform.python_version()}
    if platform.system() == "Windows":
        ps = ("powershell -NoProfile -Command \"$c=Get-CimInstance Win32_Processor; "
              "$m=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory; "
              "$o=Get-CimInstance Win32_OperatingSystem; "
              "Write-Output ($c.Name.Trim()+'|'+$c.NumberOfCores+'|'+$c.NumberOfLogicalProcessors+'|'+[math]::Round($m/1GB)+'|'+$o.Caption)\"")
        parts = _run(ps).split("|")
        if len(parts) == 5:
            info.update(cpu=parts[0], cores=int(parts[1]), threads=int(parts[2]), ram_gb=int(parts[3]), os=parts[4])
    else:
        info["cpu"] = platform.processor() or _run("sysctl -n machdep.cpu.brand_string")
        try:
            import psutil  # optional
            info["ram_gb"] = round(psutil.virtual_memory().total / 2**30)
        except Exception:
            pass
    smi = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
    if smi:
        name, mem = smi.splitlines()[0].split(",")
        info["gpu"] = name.strip()
        info["vram_gb"] = round(int(mem) / 1024)
    else:
        info["gpu"] = "None detected (CPU inference)"
    return info


def get(refresh=False):
    if not refresh and os.path.exists(CACHE):
        try:
            return json.load(open(CACHE))
        except Exception:
            pass
    info = detect()
    json.dump(info, open(CACHE, "w"), indent=2)
    return info


if __name__ == "__main__":
    print(json.dumps(get(refresh=True), indent=2))
