"""Interactive Windows launch timing. No files written or telemetry sent."""
from .language import tr
import subprocess
import sys
import time


def child(uid, start, blank):
    def measure(stage):
        print(f"{time.perf_counter() - start:6.2f} s   {stage}", flush=True)

    measure(tr("Python started"))
    from . import wolf
    measure(tr("Fjäder loaded"))
    _, setup = wolf.launch(uid, measure=measure, diagnostic_blank=blank)
    if setup:
        print(tr("Extension manager opened. This run does not measure page load."))


def main():
    from . import core
    apps = core.apps()
    print(tr("Close the web app you want to measure, then choose its number."))
    for i, app in enumerate(apps, 1):
        print(f"{i}. {app.name}")
    if not apps:
        return
    choice = int(input(tr("Number: ")))
    if not 1 <= choice <= len(apps):
        raise ValueError(tr("Invalid choice"))
    blank = input(tr("Compare with a blank page in the same profile? [y/N] ")).strip().lower() in ("j", "ja", "y", "yes")
    print(tr("Press Enter here when the blank window appears.") if blank else
          tr("When the page is usable, return here and press Enter."))
    start = time.perf_counter()
    proc = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "fjader.starttest",
                             apps[choice - 1].id, str(start), str(int(blank))])
    input()
    elapsed = time.perf_counter() - start
    if proc.wait() == 0:
        print(f"{elapsed:6.2f} s   " + tr("Manual finish time including reaction time"))


if __name__ == "__main__":
    try:
        if len(sys.argv) == 4:
            child(sys.argv[1], float(sys.argv[2]), sys.argv[3] == "1")
        else:
            main()
    except (OSError, ValueError, EOFError) as exc:
        sys.exit(str(exc))
