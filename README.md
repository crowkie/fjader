[![Checks](https://github.com/crowkie/fjader/actions/workflows/checks.yml/badge.svg)](https://github.com/crowkie/fjader/actions/workflows/checks.yml)
# Fjäder

Turn a website into a desktop app using Firefox, LibreWolf or Zen. Give it a name, an icon, a window size and its own browser profile. Launch it from your application menu and use the real uBlock Origin extension.

Fjäder is made with the help of the AI assistants Codex and Claude. See [Contributors](#contributors).

## Quick start

1. Install Firefox or LibreWolf. On Arch and CachyOS you can also use Zen.
2. Run the [Windows 11 installer](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-Setup-x64.exe) or [CachyOS KDE installer](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-CachyOS-x86_64). On CachyOS, allow execution in file properties and confirm the pacman prompt. [Arch package](https://github.com/crowkie/fjader/releases/download/v1.6.0/fjader-1.6.0-1-any.pkg.tar.zst) · [Source ZIP](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0.zip)
3. Open **Fjäder**, click **+**, enter a name and a website address, then choose **Save**.

**On Android:** download [Fjäder for Android 0.2.0](https://github.com/crowkie/fjader/releases/download/android-0.2.0/Fjader-Android-0.2.0.apk) on your phone and open it. It needs Android 12 or later, and no other browser. This is an early version, see its [release notes](https://github.com/crowkie/fjader/releases/tag/android-0.2.0).

![The Fjäder manager in English with three example web apps, their logos and their extension and edit buttons](docs/manager-en.png)

Fjäder stores settings locally. The manager can close while apps run. There is no Fjäder background service, browser fork or telemetry collector.

[Installation](#installation) · [First launch](#first-launch) · [Troubleshooting](#troubleshooting) · [Svenska](README.sv.md)

## New in 1.6.0

- **The same Fjäder on Windows and Linux.** The Windows installer now has the GTK manager with its look, menus, extension screen and animations. Python, GTK and everything else are included, so nothing is downloaded during installation. Your web apps, shortcuts and pinned icons are kept.
- **No unsigned start program on Windows.** Windows Defender reported `Fjader.exe` from a test version as a trojan. Fjäder now starts with Python's own program, which is signed by the Python Software Foundation. Task Manager may list Fjäder as Python. The installer itself is still unsigned.
- **Web apps on Windows** get the same rounded title bar buttons as on Linux, and a maximized window closes from the very corner of the screen. The yellow button tips are gone, and with them the hover texts of websites.
- **New logo and colours.** The feather is now dark blue on mint and sky blue. Fjäder and the title bars of web apps follow it, in light and dark. With high contrast turned on, the system's own colours are used.
- **No tooltips** that cover the buttons in Fjäder.
- **Better icons.** Fetch prefers the site's own logo over the small copy in the browser.

## New in 1.5.1

- **Smooth from the first use** in the GTK manager. The first time you opened a dialog or scrolled the list, the animation could stutter while the graphics driver got ready. Fjäder now prepares this shortly after it starts.
- **New top bar** in the GTK manager, with the same look as the title bar in web apps.

## New in 1.5.0

- **Choose extensions in Fjäder.** The extension button lists what you have installed in Firefox, LibreWolf and Zen. Switch on the ones an app should use. The same screen opens after you create an app. Fjäder copies the signed extension file only, never its settings, logins or history. An extension gets the permissions it asks for without a new prompt.
- **New title bar** for web apps, with a soft glow in the accent colour and rounded buttons. Windows keeps its own buttons.
- **New icons** in the GTK manager.

## New in 1.4.0

- **Zen Browser.** Choose **Zen** or **Zen (Flatpak)** in the editor. Fjäder skips Zen's welcome tour, hides its sidebar and shows the app name in Zen's top bar. Its shortcuts for new windows, split view and the sidebar are cleared in app profiles. Tested with Zen 1.28b on CachyOS. The Flatpak and Windows versions are untested. Zen does not include uBlock Origin, so install it the same way as in Firefox.
- **Always show the address.** Turn this on in the editor to keep the address bar visible. It is a good choice for banking, email and other apps where you sign in, because links can lead to other sites.
- **Export and import apps.** Use the menu to save your app settings and icons to one file and load them on another computer. The file never contains logins, cookies or profiles. It does contain app names and addresses in plain text.
- **Check for updates.** Use the menu to ask GitHub for the latest version. The desktop version never checks on its own. The Android version checks once a day, which you can turn off.
- **Motion.** Buttons, switches, icons and the app list move in a Material 3 inspired style. Turn off animations in your system settings to turn them off here too. On Linux with the Qt version they are always on.
- **Visible logos.** Dark logos such as GitHub's get a light tile so they stand out against a dark background. Run `fjader --sync` to update logos you already have.
- **Google logos.** Calendar, Drive, Docs, Sheets, Slides, Meet and other Google apps now get their own logo without signing in.
- **Readable menus.** Selected entries keep their contrast with KDE themes such as Darkly.
- **Smooth scrolling** with a mouse wheel.
- **Normal mouse pointer on Miruro**, which shows a grabbing hand over most of its start page.
- **No loading messages** in the corner of web apps. The address of a link still shows when you point at it.
- **Ctrl+N** adds an app and **Ctrl+F** searches in the manager.

## Language

Choose **System default**, **Svenska** or **English** at the top of the manager. Changes apply immediately and are stored locally in `language.txt`. System default follows Swedish or English and uses English for other languages. System file pickers and desktop menus follow the operating system. Website and browser languages do not change.

## Compatibility

| Platform | Interface | Browsers | Published release status |
| --- | --- | --- | --- |
| CachyOS / Arch Linux | GTK 4 and libadwaita, Swedish / English | Native Firefox, LibreWolf and Zen, optional Flatpaks | Native browser startup tested headlessly on CachyOS |
| Bazzite desktop mode | Qt 6, Swedish / English | Firefox and LibreWolf Flatpaks or native packages. Zen is untested | Unstable in early testing. Not recommended for daily use |
| Windows 11 x64 | GTK 4 and libadwaita, Swedish / English | Standard Firefox, LibreWolf or Zen desktop installations | Supported · EXE includes Python and GTK. The ZIP installation still uses Qt 6 |
| Android 12 or later, arm64 | Its own app, Swedish / English | Built-in Firefox engine (GeckoView) with uBlock Origin | Early version · [Android 0.2.0](https://github.com/crowkie/fjader/releases/tag/android-0.2.0), source in [android](android/README.md) |

Existing 1.0.x apps keep their native LibreWolf profiles. Switch browsers in the editor to get separate data. Fjäder never copies your everyday browser profile. It only reads the list of installed extensions there and copies those you choose. Firefox and LibreWolf 162 were used for Linux testing. Older releases, ESR and future versions may differ in shortcut and title bar behavior.

## Installation

Use one installation method. The executables are unsigned. [Release notes and checksums](https://github.com/crowkie/fjader/releases/tag/v1.6.0).

### CachyOS and Arch Linux

On CachyOS KDE x86-64, download the [native installer](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-CachyOS-x86_64). In Dolphin, select **Properties → Permissions → Allow executing**, then double-click it and confirm in Konsole. Requires Qt 6, Qt SVG, Konsole, sudo and pacman.

Alternatively, download the [pacman package](https://github.com/crowkie/fjader/releases/download/v1.6.0/fjader-1.6.0-1-any.pkg.tar.zst) and run `sudo pacman -U ./fjader-1.6.0-1-any.pkg.tar.zst` from the download folder.

To build from the [source ZIP](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0.zip), extract it and open a terminal in the project folder.

1. Install a browser. Use an existing LibreWolf installation or run `sudo pacman -S --needed firefox`.
2. Install build tools and build the local package. Run makepkg as your regular user.

   ```sh
   sudo pacman -S --needed base-devel
   makepkg -si
   ```

3. Open **Fjäder** in the application menu or run `fjader`. When upgrading, close existing app windows first. If menu entries need updating, run `fjader --sync`.

The PKGBUILD builds from files in this checkout. Keep it alongside the source. See [publishing instructions](PUBLISHING.md#standalone-arch-recipe) for the standalone recipe with a pinned source archive and SHA-256. If you have an older package file in this directory, use `makepkg -fsi` to rebuild. A local package can also be installed using `sudo pacman -U ./fjader-1.6.0-1-any.pkg.tar.zst` when you have obtained it from a trusted source.

**Alternative per-user GTK installation** for systems with Python 3.11+, PyGObject, GTK 4, libadwaita 1.5+, Pillow, pycairo and librsvg already installed. Run `python3 Installera` or double-click the executable Installera file. This copies Fjäder into your user data directory. Do not mix it with the pacman or Qt installation.

### Bazzite

**Unstable preview.** Early testing revealed reliability problems. Use only for testing. Extract the [source ZIP](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0.zip) first. The CachyOS installer does not work on Bazzite.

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

Run the [Windows x64 installer](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-Setup-x64.exe) as your normal user. Python and GTK are included and nothing is downloaded during installation. Open Fjäder from Start. To switch from a script installation, close all apps and run the old Uninstall-Windows.cmd first.

#### Alternative ZIP installation

**This installs the older Qt manager,** not the one in the pictures. Most people should use the installer above.

1. Install the standard desktop edition of [Firefox](https://www.firefox.com/) or [LibreWolf](https://librewolf.net/installation/windows/). Microsoft Store, portable and custom browser paths are not tested.
2. No manual Python installation is required. Setup uses 64-bit Python 3.13 if available through the Python launcher. Otherwise, it downloads [uv 0.13.15](https://github.com/astral-sh/uv/releases/tag/0.13.15), verifies its archive with SHA-256 and installs private Python 3.13 under `%LOCALAPPDATA%\fjader\runtime-x64`. Keep that folder while Fjäder is installed.
3. Extract the project ZIP. Double-click **Install-Windows.cmd**. Installation downloads PySide6 Essentials, Pillow, pywin32 and psutil into an isolated environment under your local app data folder. It does not need administrator rights. With an existing Python installation you can also run `py -3.13 -X utf8 setup_portable.py` from PowerShell.
4. Search the Start menu for **Fjäder**. Create a web app, then search for its name. Fjäder applies the app icon and a separate taskbar identity at launch. Duplicate shortcut names get numbered suffixes.

The ZIP uses a command script. Only run code from a source you trust. If setup fails, read the error before closing the terminal and check Internet access. If automatic setup is blocked, install [64-bit Python 3.13](https://www.python.org/downloads/windows/) with its launcher and run `py -3.13 -X utf8 setup_portable.py`.

## First launch

1. Choose **New app** or **+**. Enter a name and a full HTTPS URL. Pick a browser and an icon. Fetch checks the selected profile’s favicon cache first, then requests the site root, linked icons and web manifest without browser cookies. On Windows, if Fetch fails with an empty icon, save and launch the app. Fjäder checks the app profile for up to 18 seconds at launch and again on manager startup. Reset cancels this fallback. It accepts redirects within the site, including its www alias and upgrades to HTTPS. Use a local PNG or SVG to avoid this network request.
2. Pick a separate profile or share one with an app using the same browser installation. Shared profiles share extensions, permissions and sign-ins. Only one app at a time can own a given profile. The same profile ID in a different browser has separate storage.
3. New profiles keep cookies, site data and browsing history by default. Turn off **Keep cookies and history** to request cleanup on exit. Existing profile choices are preserved. Websites can still expire sessions. Fjäder opens the configured start page each time.
4. Active uBlock Origin runs automatically in the selected profile. LibreWolf normally includes it. Firefox profiles are separate from your everyday browser. Click **Extensions** next to the app and switch uBlock Origin on if you have it in one of your browsers. Otherwise choose **Install uBlock Origin**, confirm **Add to Firefox** on Mozilla’s site and reopen the app.
5. **Block launch without confirmed protection** is an optional startup check. It reads the last saved extension status. It does not toggle uBlock Origin or guarantee filtering on every site. Normal startup never opens the add-on store.

## Everyday use

Managed profiles disable Resist Fingerprinting to allow dark site colors. This reduces fingerprinting protection. AniList gets a domain-specific dark stylesheet. Windows applies the app shortcut identity to the matching browser window at startup.

The Qt manager starts in dark mode. The GTK manager follows the system. Managed browser profiles request dark site colors and suppress automatic translation offers and feature recommendations. Site-specific dialogs and browser permission prompts can still appear. After updating on Windows, unpin any stale Python shortcut and pin Fjäder from Start again if needed.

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
| Windows Defender reports Fjäder | Compare the file with the SHA-256 checksums on the release page. Version 1.6.0 no longer contains `Fjader.exe`, the file reported in a test version. Do not turn off Defender. If it reports the new version, open an issue with the name of the threat and the file. |
| Qt installation fails | Check Python version, Internet access and wheel availability. For Bazzite use uv and retry the script. |

## Upgrades and removal

Close the manager and browser windows. To update, repeat the same installation method. Back up profiles first. **Remove** in the manager can delete an unshared profile permanently if you explicitly select that option.

| Installation | Uninstall command or file |
| --- | --- |
| Arch package | `fjader --remove-shortcuts` followed by `sudo pacman -R fjader` |
| GTK per-user | `python3 Installera --remove` |
| Bazzite | `sh install-bazzite.sh --remove` |
| Windows EXE | Settings → Apps → Installed apps → Fjäder |
| Windows ZIP | Double-click **Uninstall-Windows.cmd** |

Uninstallers retain app settings and browser data. Linux uses `$XDG_DATA_HOME/fjader` or `~/.local/share/fjader`. Windows uses `%LOCALAPPDATA%\fjader`. The apps folder holds configuration and icons. The profiles folder holds browser state. Never upload either folder when reporting an issue.

## Development

Run `python3 -B -m unittest discover -s tests -v` in a Linux checkout with the GTK dependencies and desktop-file-utils. The graphical test requires a display or Xvfb. Run tests/test_portable.py via unittest discovery with the portable dependencies for Qt checks. Bazzite, live extension downloads and desktop integration need [manual verification](PUBLISHING.md#release-checklist) before labeling a release stable.

### Contributors

[crowkie](https://github.com/crowkie) runs the project and decides what goes in. The AI assistants [Claude](https://github.com/claude) by Anthropic and [Codex](https://github.com/codex) by OpenAI wrote much of the code.

[MIT license](LICENSE). Firefox, LibreWolf, Zen and uBlock Origin are separate projects. Fjäder is independent of them.

### Icon lookup and diagnostics

Gmail and other Google apps use fixed Google icons at ssl.gstatic.com and www.gstatic.com. The rest of the address is never sent. If direct lookup fails, the portable editor offers a separate confirmation before sending the hostname to icons.duckduckgo.com. Skip that option for private sites. Starttest-Windows.cmd offers an optional about:blank comparison using the same profile.
