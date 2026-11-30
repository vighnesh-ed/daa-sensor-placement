"""Record the machine and software versions behind the timings.
Run from the project root:  python -m experiments.machine_info
Writes docs/machine.md. Times in the paper mean nothing without this."""
import ctypes
import datetime
import os
import platform
import re
import subprocess
from importlib.metadata import version
from pathlib import Path

import pulp


class _MemoryStatus(ctypes.Structure):          # layout fixed by the Windows API
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
        (name, ctypes.c_ulonglong) for name in (
            "total", "free", "total_page", "free_page", "total_virtual",
            "free_virtual", "free_extended")]


class _PowerStatus(ctypes.Structure):
    _fields_ = [("ac_line", ctypes.c_ubyte), ("battery_flag", ctypes.c_ubyte),
                ("battery_percent", ctypes.c_ubyte), ("reserved", ctypes.c_ubyte),
                ("seconds_left", ctypes.c_ulong), ("seconds_full", ctypes.c_ulong)]


def power_state():
    """"mains", "battery" or "unknown". A laptop on battery runs slower, so the
    timing experiments store this with every row."""
    if platform.system() != "Windows":
        return "unknown"
    status = _PowerStatus()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return "unknown"
    return {0: "battery", 1: "mains"}.get(status.ac_line, "unknown")


def fast_cores():
    """Logical processors of the fastest kind (all of them if there is one kind).

    Windows gives each processor an "efficiency class"; on a hybrid CPU the
    performance cores have the highest one. Empty list if this is not Windows."""
    if platform.system() != "Windows":
        return []
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    process, size = ctypes.c_void_p(kernel.GetCurrentProcess()), ctypes.c_ulong()
    kernel.GetSystemCpuSetInformation(None, 0, ctypes.byref(size), process, 0)
    buffer = (ctypes.c_ubyte * size.value)()
    if not kernel.GetSystemCpuSetInformation(buffer, size, ctypes.byref(size), process, 0):
        return []
    cores, offset = {}, 0
    while offset < size.value:                   # one record per logical processor
        length = int.from_bytes(bytes(buffer[offset:offset + 4]), "little")
        cores[buffer[offset + 14]] = buffer[offset + 18]    # index -> efficiency class
        offset += length
    best = max(cores.values())
    return sorted(i for i, kind in cores.items() if kind == best)


def _unthrottle(handle):
    """Ask Windows not to slow this process down to save power."""
    setting = (ctypes.c_ulong * 3)(1, 1, 0)      # version 1, control speed, never throttle
    return bool(ctypes.windll.kernel32.SetProcessInformation(
        ctypes.c_void_p(handle), 4, setting, ctypes.sizeof(setting)))


class _UnthrottledPopen(subprocess.Popen):
    """Starts a program and opts it out of power throttling (used for CBC)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _unthrottle(int(self._handle))


def use_fast_cores():
    """Keep this process, and the CBC processes it starts, at full speed.

    Windows throttles a process without a window after a few seconds of work: it
    moves it to the slow efficiency cores or lowers its speed. Long runs then
    look several times slower than short ones, and by a different factor for
    Python and for CBC, so the solvers could not be compared. Three steps: opt
    this process out, restrict it to the fast cores (child processes inherit
    that), and opt out every program it starts. Returns "fast" if it worked,
    otherwise "any"; the timing experiments store this with every row."""
    cores = fast_cores()
    if not cores:
        return "any"
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    process = kernel.GetCurrentProcess()
    mask = ctypes.c_size_t(sum(1 << i for i in cores))
    pinned = kernel.SetProcessAffinityMask(ctypes.c_void_p(process), mask)
    subprocess.Popen = _UnthrottledPopen         # PuLP starts CBC through this
    return "fast" if pinned and _unthrottle(process) else "any"


def cpu_name():
    if platform.system() == "Windows":
        import winreg
        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    return platform.processor() or platform.machine()


def ram_gib():
    if platform.system() == "Windows":
        status = _MemoryStatus(length=ctypes.sizeof(_MemoryStatus))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        total = status.total
    else:
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    return total / 2 ** 30


def cbc_version():
    """CBC prints its version when it starts; PuLP ships the program."""
    out = subprocess.run([pulp.PULP_CBC_CMD(msg=False).path, "-quit"],
                         capture_output=True, text=True, timeout=30).stdout
    found = re.search(r"Version:\s*(\S+)", out)
    return found.group(1) if found else "unknown"


def collect():
    return {
        "Date recorded": datetime.date.today().isoformat(),
        "CPU": f"{cpu_name()} ({os.cpu_count()} logical processors)",
        "RAM": f"{ram_gib():.1f} GiB usable",
        "Operating system": f"{platform.system()} {platform.release()} (version {platform.version()})",
        "Power when recorded": power_state(),
        "Fast cores (logical processors)": ", ".join(map(str, fast_cores())) or "unknown",
        "Python": f"{platform.python_implementation()} {platform.python_version()}",
        "PuLP": version("pulp"),
        "CBC (bundled with PuLP)": cbc_version(),
        "NetworkX": version("networkx"),
        "TopoHub": version("topohub"),
    }


def report():
    rows = "\n".join(f"| {k} | {v} |" for k, v in collect().items())
    return f"""# Test machine

- Status: generated by `python -m experiments.machine_info`; do not edit by hand
- `results.csv` and `figures/exact_search_wall.csv` record the power state (`power`) and whether the run was kept on the fast cores without throttling (`cores`) for every row

| Item | Value |
|---|---|
{rows}
"""


def main():
    text = report()
    print(text)
    Path("docs/machine.md").write_text(text, encoding="utf-8")
    print("saved docs/machine.md")


if __name__ == "__main__":
    main()
