"""Interactive Windows launch timing. No files written or telemetry sent."""
import subprocess
import sys
import time


def child(uid, start, blank):
    def measure(stage):
        print(f"{time.perf_counter() - start:6.2f} s   {stage}", flush=True)

    measure("Python startad")
    from . import wolf
    measure("Fjäder inläst")
    _, setup = wolf.launch(uid, measure=measure, diagnostic_blank=blank)
    if setup:
        print("Tilläggshanteraren öppnades. Testet gäller inte sidladdningen.")


def main():
    from . import core
    apps = core.apps()
    print("Stäng webbappen du vill mäta. Välj sedan dess nummer.")
    for i, app in enumerate(apps, 1):
        print(f"{i}. {app.name}")
    if not apps:
        return
    choice = int(input("Nummer: "))
    if not 1 <= choice <= len(apps):
        raise ValueError("Ogiltigt val")
    blank = input("Jämför med tom sida i samma profil? [j/N] ").strip().lower() in ("j", "ja")
    print("Tryck Enter här när det tomma fönstret syns." if blank else
          "När sidan går att använda, växla tillbaka hit och tryck Enter.")
    start = time.perf_counter()
    proc = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "fjader.starttest",
                             apps[choice - 1].id, str(start), str(int(blank))])
    input()
    elapsed = time.perf_counter() - start
    if proc.wait() == 0:
        print(f"{elapsed:6.2f} s   Manuell sluttid inklusive din reaktionstid")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 4:
            child(sys.argv[1], float(sys.argv[2]), sys.argv[3] == "1")
        else:
            main()
    except (OSError, ValueError, EOFError) as exc:
        sys.exit(str(exc))
