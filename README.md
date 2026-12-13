[![Checks](https://github.com/crowkie/fjader/actions/workflows/checks.yml/badge.svg)](https://github.com/crowkie/fjader/actions/workflows/checks.yml)
# Fjäder

Turn a website into a desktop app using Firefox or LibreWolf. Give it a name, an icon, a window size and its own browser profile. Launch it from your application menu and use the real uBlock Origin extension.

## Quick start

1. Install Firefox or LibreWolf, then [download Fjäder 1.3.0](https://github.com/crowkie/fjader/releases/download/v1.3.0/Fjader-1.3.0.zip) and extract the ZIP.
2. In the extracted folder, run **Install-Windows.cmd** on Windows 11, `makepkg -si` on [Arch or CachyOS](#cachyos-and-arch-linux), or `sh install-bazzite.sh` on [Bazzite](#bazzite) (experimental).
3. Open **Fjäder**, click **+**, enter a name and a website address, then choose **Save**.

![Fjäder’s Qt manager in English with three example web apps and their extension and edit buttons](docs/manager-en.png)

Fjäder stores settings locally. The manager can close while apps run. There is no Fjäder background service, browser fork or telemetry collector.

[Installation](#installation) · [First launch](#first-launch) · [Troubleshooting](#troubleshooting) · [Svenska](README.sv.md)

## Language

Choose **System default**, **Svenska** or **English** at the top of the manager. Changes apply immediately and are stored locally in `language.txt`. System default follows Swedish or English and uses English for other languages. System file pickers and desktop menus follow the operating system. Website and browser languages do not change.

## Compatibility

| Platform | Interface | Browsers | Status in 1.3.0 |
| --- | --- | --- | --- |
| CachyOS / Arch Linux | GTK 4 and libadwaita, Swedish / English | Native Firefox and LibreWolf, optional Flatpaks | Native browser startup tested headlessly on CachyOS |
| Bazzite desktop mode | Qt 6, Swedish / English | Firefox and LibreWolf Flatpaks or native packages | Experimental. Needs desktop testing |
| Windows 11 x64 | Qt 6, Swedish / English | Standard Firefox or LibreWolf desktop installations | Supported · Automatic Python setup needs Windows testing |

Existing 1.0.x apps keep their native LibreWolf profiles. Switch browsers in the editor to get separate data. Fjäder never copies your everyday browser profile. Firefox and LibreWolf 162 were used for Linux testing. Older releases, ESR and future versions may differ in shortcut and title bar behavior.

## Installation

Download the [Fjäder 1.3.0 ZIP](https://github.com/crowkie/fjader/releases/download/v1.3.0/Fjader-1.3.0.zip) and extract the entire folder. On Linux, open a terminal in the folder containing this README. Choose **one** installation method. Installation does not require you to create a GitHub account. Run per-user installers as your normal user.

### CachyOS and Arch Linux

1. Install a browser. Use an existing LibreWolf installation or run `sudo pacman -S --needed firefox`.
2. Install build tools and build the local package. Run makepkg as your regular user.

   ```sh
   sudo pacman -S --needed base-devel
   makepkg -si
   ```

3. Open **Fjäder** in the application menu or run `fjader`. When upgrading, close existing app windows first. If menu entries need updating, run `fjader --sync`.

The PKGBUILD builds from files in this checkout. Keep it alongside the source. If you have an older package file in this directory, use `makepkg -fsi` to rebuild. A local package can also be installed using `sudo pacman -U ./fjader-1.3.0-1-any.pkg.tar.zst` when you have obtained it from a trusted source.

**Alternative per-user GTK installation** for systems with Python 3.11+, PyGObject, GTK 4, libadwaita 1.5+, Pillow, pycairo and librsvg already installed. Run `python3 Installera` or double-click the executable Installera file. This copies Fjäder into your user data directory. Do not mix it with the pacman or Qt installation.

### Bazzite

1. Switch to Desktop Mode. Install **Firefox** or **LibreWolf** using Bazaar. Alternatively, if Flathub is configured, run one of these commands.

   ```sh
   flatpak install flathub org.mozilla.firefox
   # Or
   flatpak install flathub io.gitlab.librewolf-community
   ```

2. Check that `python3 --version` reports Python 3.11 or newer. The installer uses a private virtual environment. If the host lacks venv or pip, install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. For example, with Homebrew available run `brew install uv`. The script uses uv with Python 3.13 when available.
3. In the extracted folder run the following command. This downloads Qt for Python and Pillow into your user account. No system image changes or package layering are required.

   ```sh
   sh install-bazzite.sh
   ```

4. Open **Fjäder** from the app menu. Choose **Firefox (Flatpak)** or **LibreWolf (Flatpak)** in the editor. For a native browser, choose the entry without the suffix. Flatpak receives a per-launch filesystem grant for the selected profile directory. No permanent filesystem override is installed.

For Gaming Mode, add the app's generated desktop entry to Steam as a non-Steam shortcut from Desktop Mode. Gaming Mode and controller behavior have not been tested.

### Windows 11

1. Install the standard desktop edition of [Firefox](https://www.firefox.com/) or [LibreWolf](https://librewolf.net/installation/windows/). Microsoft Store, portable and custom browser paths are not tested.
2. No manual Python installation is required. Setup uses 64-bit Python 3.13 if available through the Python launcher. Otherwise, it downloads [uv 0.13.15](https://github.com/astral-sh/uv/releases/tag/0.13.15), verifies its archive with SHA-256 and installs private Python 3.13 under `%LOCALAPPDATA%\fjader\runtime-x64`. Keep that folder while Fjäder is installed.
3. Extract the project ZIP. Double-click **Install-Windows.cmd**. Installation downloads PySide6 Essentials, Pillow, pywin32 and psutil into an isolated environment under your local app data folder. It does not need administrator rights. With an existing Python installation you can also run `py -3.13 -X utf8 setup_portable.py` from PowerShell.
4. Search the Start menu for **Fjäder**. Create a web app, then search for its name. Fjäder applies the app icon and a separate taskbar identity at launch. Duplicate shortcut names get numbered suffixes.

The Windows installer is a readable command script. There is no signed Windows executable. Only run code from a source you trust. If setup fails, read the error before closing the terminal and check Internet access. If automatic setup is blocked, install [64-bit Python 3.13](https://www.python.org/downloads/windows/) with its launcher and run `py -3.13 -X utf8 setup_portable.py`.

## First launch

1. Choose **New app** or **+**. Enter a name and a full HTTPS URL. Pick a browser and an icon. Fetch checks the selected profile’s favicon cache first, then requests the site root, linked icons and web manifest without browser cookies. On Windows, if Fetch fails with an empty icon, save and launch the app. Fjäder checks the app profile for up to 18 seconds at launch and again on manager startup. Reset cancels this fallback. It accepts redirects within the site, including its www alias and upgrades to HTTPS. Use a local PNG or SVG to avoid this network request.
2. Pick a separate profile or share one with an app using the same browser installation. Shared profiles share extensions, permissions and sign-ins. Only one app at a time can own a given profile. The same profile ID in a different browser has separate storage.
3. New profiles keep cookies, site data and browsing history by default. Turn off **Keep cookies and history** to request cleanup on exit. Existing profile choices are preserved. Websites can still expire sessions. Fjäder opens the configured start page each time.
4. Save and open the app. Active uBlock Origin in this profile works automatically. Fjäder respects extensions disabled by the user. **Require uBlock Origin** is optional and off for new apps. Existing settings are preserved. To launch immediately, leave it off. The remaining setup steps apply only if you enable it. In a new Firefox profile the first launch opens [Mozilla's listing for uBlock Origin by Raymond Hill](https://addons.mozilla.org/firefox/addon/ublock-origin/). Select **Add to Firefox** and confirm the installation. LibreWolf usually provisions it via browser policy. If necessary use the Extensions button to install or enable it.
5. If you enabled the requirement, close every window for that app profile, then open the app again. Fjäder checks the last saved active flag for `uBlock0@raymondhill.net` in extensions.json. This is a startup check, not proof that every request is filtered. If the extension is disabled, opening the app takes you to the add-ons manager.

## Everyday use

Managed profiles disable Resist Fingerprinting to allow dark site colors. This reduces fingerprinting protection. AniList gets a domain-specific dark stylesheet. Windows applies the app shortcut identity to the matching browser window at startup.

The portable manager starts in dark mode. Managed browser profiles request dark site colors and suppress automatic translation offers and feature recommendations. Site-specific dialogs and browser permission prompts can still appear. After updating on Windows, unpin any stale Python shortcut and pin Fjäder from Start again if needed.

- Edit the app to change its browser, dimensions, profile or compact title bar. Settings take effect on the next launch. Changing profile or browser keeps the old data on disk. Switching back to a formerly shared profile may require selecting the sharing partner again.
- **Ctrl+L** shows the current address. Verify the origin before entering sensitive information. The fixed header is the app name and does not authenticate the page. Links can navigate outside the original site. To open a link externally, copy its address and use **Open link** in Fjäder.
- **Ctrl+R** reloads, **Alt+Left** goes back and **Ctrl+W** closes. Managed profiles clear the browser shortcuts Ctrl+T, Ctrl+Alt+T, Ctrl+Shift+T, Ctrl+N, Ctrl+Shift+N and Ctrl+Shift+P using customKeys.json. Browser updates and other ways of creating tabs can affect this.
- Audio, video, uploads, downloads and notifications use the browser's own permissions and codecs. No notification service stays running after the browser exits.
- Fjäder writes user.js, chrome/userChrome.css and managed shortcut entries in its own profiles. The compact title bar uses browser CSS and can break after browser updates. Turn it off to use the system frame. Exact size, decorations, pinning and taskbar identity depend on the desktop.
- Firefox keeps its own privacy defaults apart from the preferences set in [wolf.py](fjader/wolf.py). It does not inherit LibreWolf hardening. The browsers, websites and extensions make their own network requests. Start URLs and names are local plaintext. Avoid putting access tokens in URLs.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Browser missing | Choose the installed variant. On Linux compare `flatpak list --app` with `command -v firefox` or `command -v librewolf`. On Windows use the standard browser installer. |
| Profile busy | Close all of its browser windows and wait a few seconds. Never delete a lock file to force simultaneous use. |
| Extensions page repeats | Enable uBlock Origin in this app's profile, then exit cleanly before relaunching. Installation can require a network connection. |
| Missing Linux shortcut | Run `fjader --sync` for pacman or `~/.local/share/fjader/portable/fjader-app --sync` for Bazzite. Restart the launcher if its index remains stale. |
| No Windows shortcuts | Rerun the installer as the same user. The Start menu requires Windows Script Host COM support. |
| Qt installation fails | Check Python version, Internet access and wheel availability. For Bazzite use uv and retry the script. |

## Upgrades and removal

Close the manager and browser windows. To update, extract a fresh release and repeat the same installation method. Back up profiles first. **Remove** in the manager can delete an unshared profile permanently if you explicitly select that option.

| Installation | Uninstall command or file |
| --- | --- |
| Arch package | `fjader --remove-shortcuts` followed by `sudo pacman -R fjader` |
| GTK per-user | `python3 Installera --remove` |
| Bazzite | `sh install-bazzite.sh --remove` |
| Windows | Double-click **Uninstall-Windows.cmd** |

Uninstallers retain app settings and browser data. Linux uses `$XDG_DATA_HOME/fjader` or `~/.local/share/fjader`. Windows uses `%LOCALAPPDATA%\fjader`. The apps folder holds configuration and icons. The profiles folder holds browser state. Never upload either folder when reporting an issue.

## Development

Run `python3 -B -m unittest discover -s tests -v` in a Linux checkout with the GTK dependencies and desktop-file-utils. The graphical test requires a display or Xvfb. Run tests/test_portable.py via unittest discovery with the portable dependencies for Qt checks. Bazzite, live extension downloads and desktop integration need [manual verification](PUBLISHING.md#release-checklist) before labeling a release stable.

[MIT license](LICENSE). Firefox, LibreWolf and uBlock Origin are separate projects. Fjäder is independent of them.

### Icon lookup and diagnostics

Gmail uses a fixed Google icon at ssl.gstatic.com. If direct lookup fails, the portable editor offers a separate confirmation before sending the hostname to icons.duckduckgo.com. Skip that option for private sites. Starttest-Windows.cmd offers an optional about:blank comparison using the same profile.
