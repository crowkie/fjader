# Fjäder for Android

Turn a website into its own app with its own icon, window and sign-ins, as on the desktop.

- Runs on the Firefox engine (GeckoView) with strict tracking protection and uBlock Origin.
- Each app has a separate profile, or shares one with another app.
- Backups use the same `fjader-apps.json` file as the desktop version, in both directions. They never contain logins.
- Share a link from any browser to Fjäder to make an app of it.
- Pull down at the top of a page for the title bar: address, reload, protection and start page.
- Updates itself: Fjäder asks GitHub for a newer version once a day when you open it, and installs it when you tap **Update**. Turn this off with **Check automatically** in the menu.
- English and Swedish.

## Differences from the desktop

- The engine is built in, so there is no browser to choose. The choice in a desktop backup is kept for the way back.
- uBlock Origin is the only extension.
- Window size and title bar style are desktop settings. They are also kept in backups.
- Media pauses when the app is not on screen, and websites cannot send notifications.

## Build

Needs JDK 21 and the Android SDK (platform 37.2). Set `sdk.dir` in `local.properties`, then:

    ./gradlew :app:assembleRelease

The APK ends up in `app/build/outputs/apk/release/`. It is signed with the key named in the file that `-PfjaderSigning=` points to (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`), otherwise with the local debug key. `-PfjaderVersion=1.2.3` sets the version.
A new Firefox engine means a new `geckoview` version in `app/build.gradle.kts` and a rebuild. Do this about once a month for security fixes.

## Code

| File | Contents |
| --- | --- |
| `Core.kt` | Apps, rules, backups, shortcuts, downloads |
| `Icons.kt` | Finds and draws icons |
| `Engine.kt` | Engine settings, uBlock Origin, telemetry off |
| `Page.kt`, `WebAppActivity.kt` | The window of a web app |
| `ManagerActivity.kt` | The list and the editor |
| `Updater.kt` | Finds, checks and installs new versions |
| `Design.kt` | Colours, animations and controls, from `palette.py` and `motion.css` |

## Licences

Fjäder is MIT. GeckoView is MPL 2.0. AndroidSVG is Apache 2.0. uBlock Origin is GPLv3 and is included unmodified in `assets/ublock.xpi`.

Made with the help of Codex and Claude, like the rest of Fjäder.
