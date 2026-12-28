"""Language for the manager only. Browser locales are independent."""
import locale
import os
import sys

OPTIONS = ("system", "sv", "en")


def resolve(choice, system):
    if choice in ("sv", "en"):
        return choice
    code = (system or "").split(":")[0].split(".")[0].replace("-", "_").lower()
    return "sv" if code.split("_")[0] in ("sv", "swedish") else "en"


def system_locale():
    if sys.platform == "win32":
        import ctypes
        ui = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return locale.windows_locale.get(ui, "")
    return next((os.environ[key] for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                 if os.environ.get(key)), "")


def preference():
    from . import core
    try:
        value = (core.BASE / "language.txt").read_text(encoding="utf-8").strip()
        return value if value in OPTIONS else "system"
    except (OSError, UnicodeError):
        return "system"


def select(choice):
    from . import core
    global _active
    if choice not in OPTIONS:
        raise ValueError(choice)
    core.write(core.BASE / "language.txt", choice)
    _active = resolve(choice, system_locale())


_active = None


def tr(text):
    global _active
    if _active is None:
        _active = resolve(preference(), system_locale())
    return SV.get(text, text) if _active == "sv" else text


def labels():
    return [tr("System default"), "Svenska", "English"]


SV = {
    'This app no longer exists. Remove its old shortcut.': 'Appen finns inte längre. Ta bort den gamla genvägen.',
    'Always show the address': 'Visa alltid adressen',
    'Shows which site you are on. Otherwise press Ctrl+L to see it.': 'Visar vilken webbplats du är på. Annars trycker du på Ctrl+L för att se den.',
    'More': 'Mer',
    'Export apps…': 'Exportera appar…',
    'Import apps…': 'Importera appar…',
    'Export apps': 'Exportera appar',
    'Import apps': 'Importera appar',
    'Exported apps: {count}.': 'Exporterade appar: {count}.',
    'Imported apps: {count}.': 'Importerade appar: {count}.',
    'Already here: {count}.': 'Fanns redan: {count}.',
    'Could not be imported: {count}.': 'Kunde inte importeras: {count}.',
    'Sign in again in each app. Backups never contain logins.': 'Logga in igen i varje app. Säkerhetskopior innehåller aldrig inloggningar.',
    'There are no apps to export.': 'Det finns inga appar att exportera.',
    'This is not a Fjäder backup file.': 'Det här är ingen säkerhetskopia från Fjäder.',
    'This backup was made by a newer Fjäder version.': 'Säkerhetskopian kommer från en nyare version av Fjäder.',
    'Check for updates': 'Sök efter uppdateringar',
    'Could not check for updates. Try again later.': 'Kunde inte söka efter uppdateringar. Försök igen senare.',
    'Fjäder {version} is available. You have {current}.': 'Fjäder {version} finns att hämta. Du har {current}.',
    'Fjäder {current} is the latest version.': 'Fjäder {current} är den senaste versionen.',
    'Open the download page?': 'Vill du öppna hämtningssidan?',
    'Cannot lock Fjäder settings. Close other Fjäder operations and retry.': 'Kan inte låsa Fjäders inställningar. Avsluta andra Fjäder-åtgärder och försök igen.',
    'Invalid app settings.': 'Ogiltiga appinställningar.',
    'Cannot verify profile sharing. Repair invalid app files first.': 'Kan inte kontrollera profildelning. Reparera ogiltiga appfiler först.',
    'Install Firefox, LibreWolf or Zen first.': 'Installera Firefox, LibreWolf eller Zen först.',
    'Fjäder – web apps with Firefox, LibreWolf or Zen': 'Fjäder – webbappar med Firefox, LibreWolf eller Zen',
    'Rebuild app shortcuts': 'Återskapa apparnas menyval',
    'Could not start Fjäder.': 'Det gick inte att starta Fjäder.',
    'Remove app shortcuts': 'Ta bort apparnas menyval',

    'Block launch without confirmed protection': 'Blockera start utan bekräftat skydd',
    'Optional check. This does not turn uBlock Origin on or off.': 'Valfri kontroll. Reglaget ändrar inte om uBlock Origin är aktivt.',
    'Automatic when available. Use Extensions after saving.': 'Används automatiskt när det är aktivt. Välj Tillägg efter att du sparat.',
    'On automatically in this profile': 'På automatiskt i den här profilen',
    'Disabled in this profile. Enable it in Manage extensions.': 'Avstängt i profilen. Aktivera det under Hantera tillägg.',
    'Not confirmed in this profile. Installation is optional.': 'Ej bekräftat i den här profilen. Installation är frivillig.',
    'LibreWolf normally includes uBlock Origin. Check this profile after first launch.': 'LibreWolf innehåller normalt uBlock Origin. Kontrollera profilen efter första starten.',
    'Install uBlock Origin': 'Installera uBlock Origin',
    'System default': 'Systemstandard',
    'Language': 'Språk',
    'Something went wrong': 'Det gick inte',
    'Close': 'Stäng',
    'Edit web app': 'Redigera webbapp',
    'New web app': 'Ny webbapp',
    'Name': 'Namn',
    'Web address': 'Webbadress',
    'Icon': 'Ikon',
    'Fetch from website': 'Hämta från webbplatsen',
    'Choose PNG or SVG': 'Välj PNG eller SVG',
    'Reset icon': 'Använd standardikon',
    'Website': 'Webbplats',
    'Use the arrow to fetch an icon or the picture to choose a local image.': 'Hämta ikonen med pilen eller välj en egen bild med bildknappen.',
    'Width (px)': 'Bredd (px)',
    'Height (px)': 'Höjd (px)',
    'Compact title bar': 'Kompakt namnlist',
    'Show the app icon and name. Turn off to use the system title bar.': 'Visa appens ikon och namn. Stäng av för systemets namnlist.',
    'Window': 'Fönster',
    'Browser': 'Webbläsare',
    'Profile': 'Profil',
    'Keep cookies and history': 'Behåll cookies och historik',
    'Also keep local site data between launches.': 'Spara även lokal webbplatsdata mellan starter.',
    'Require uBlock Origin': 'Kräv uBlock Origin',
    'The active extension always runs. Enable this to block startup if it is missing.': 'Aktivt tillägg används alltid. Slå på för att blockera start om det saknas.',
    'Browser and profile': 'Webbläsare och profil',
    'Each browser has separate profiles. Shared profiles share extensions and logins. Open one app at a time per profile.': 'Varje webbläsare har separata profiler. Delade profiler har gemensamma tillägg och inloggningar. Öppna en app i taget per profil.',
    'Remove web app…': 'Ta bort webbapp…',
    'Save': 'Spara',
    'Create': 'Skapa',
    'Current profile': 'Aktuell profil',
    'Separate profile': 'Egen profil',
    'Share with ': 'Dela med ',
    'New separate profile': 'Ny, separat profil',
    'Checked after first launch': 'Kontrolleras efter första start',
    ' · Shared with ': ' · Delas med ',
    'Select an icon': 'Välj ikon',
    'Remove ': 'Ta bort ',
    'The shared profile will be kept.': 'Den delade profilen behålls.',
    'The app will disappear from the menu. You can also delete all profile data.': 'Appen försvinner från menyn. Du kan även radera alla data i profilen.',
    'Also delete the profile and logins': 'Radera även profil och inloggningar',
    'Cancel': 'Avbryt',
    'Remove': 'Ta bort',
    'Search by name or website': 'Sök på namn eller webbplats',
    'Open copied link…': 'Öppna kopierad länk…',
    'No matches': 'Inga träffar',
    'Your web apps': 'Dina webbappar',
    'Try another search.': 'Prova ett annat sökord.',
    'Create a separate window for a website with Firefox, LibreWolf or Zen.': 'Skapa ett eget fönster för en webbplats med Firefox, LibreWolf eller Zen.',
    'Create web app': 'Skapa webbapp',
    'Web apps': 'Webbappar',
    'Click to launch. Close the app before managing extensions.': 'Klicka för att starta. Stäng appen innan du hanterar tillägg.',
    ' · Check uBlock Origin': ' · Kontrollera uBlock Origin',
    'Manage extensions': 'Hantera tillägg',
    'Edit': 'Redigera',
    'Check uBlock Origin': 'Kontrollera uBlock Origin',
    'Install or enable uBlock Origin by Raymond Hill. Close all windows for this profile, then open the app again.': 'Installera eller aktivera uBlock Origin från Raymond Hill i profilen. Stäng sedan profilens alla fönster och starta appen igen.',
    'Opening extensions…': 'Öppnar tillägg…',
    'Starting web app…': 'Startar webbappen…',
    'Open in default browser': 'Öppna i standardwebbläsaren',
    'Open': 'Öppna',
    'Could not open your default browser.': 'Kunde inte öppna standardwebbläsaren.',
    'Fetch': 'Hämta',
    'Try DuckDuckGo…': 'Prova DuckDuckGo…',
    'Show the app icon and name.': 'Visa appens ikon och namn.',
    'Shared profiles share extensions and logins. Open one app at a time per profile.': 'Delade profiler har gemensamma tillägg och inloggningar. Öppna en app i taget per profil.',
    'Active extensions always run. Turn this on only to block launch if protection is unconfirmed.': 'Aktiva tillägg används alltid. Slå på om appen bara får starta när skyddet är bekräftat.',
    'Active': 'Aktivt',
    'Disabled in browser': 'Inaktiverat',
    'Not confirmed': 'Ej bekräftat',
    'Could not display the icon. Select a local PNG or SVG.': 'Kunde inte visa ikonen. Välj en lokal PNG eller SVG.',
    'Icons (*.svg *.SVG *.png *.PNG *.ico *.ICO)': 'Ikoner (*.svg *.SVG *.png *.PNG *.ico *.ICO)',
    'External icon lookup': 'Extern ikonsökning',
    'Send {host} to DuckDuckGo for an icon? The URL path and cookies stay private. Skip this for private or work portals.': 'Skicka {host} till DuckDuckGo för att hämta en ikon? Sökväg och cookies skickas inte. Undvik detta för privata portaler och arbetsportaler.',
    'Fetching…': 'Hämtar…',
    'No icon available from DuckDuckGo.': 'Ingen ikon hittades hos DuckDuckGo.',
    ' Save and launch the app. Fjäder will look for the icon in its browser profile.': ' Spara och starta appen. Fjäder letar efter ikonen i webbläsarprofilen.',
    ' Choose a local PNG or SVG, or retry after opening the app.': ' Välj en lokal PNG eller SVG eller försök igen när du har öppnat appen.',
    'Install {browser} or choose another browser.': 'Installera {browser} eller välj en annan webbläsare.',
    'Open link in default browser': 'Öppna länk i standardwebbläsaren',
    'New app': 'Ny app',
    'Extensions': 'Tillägg',
    'Choose which of your installed extensions {name} uses. Fjäder copies the extension only, not its settings. Changes apply the next time the app starts.': 'Välj vilka av dina installerade tillägg som {name} använder. Fjäder kopierar bara själva tillägget, inte dess inställningar. Ändringarna gäller nästa gång appen startar.',
    'Added by LibreWolf': 'Läggs till av LibreWolf',
    'Blocked by the browser': 'Blockeras av webbläsaren',
    'From {browser}': 'Från {browser}',
    'No extensions found in your browsers': 'Inga tillägg hittades i dina webbläsare',
    "Browser's extension page": 'Webbläsarens tilläggssida',
    "Find, update and remove extensions. Opens the app's profile.": 'Hitta, uppdatera och ta bort tillägg. Öppnar appens profil.',
    'Done': 'Klar',
    'Extensions saved': 'Tilläggen är sparade',
    'Use + to add your first web app.': 'Klicka på + för att skapa din första webbapp.',
    'Remove app': 'Ta bort app',
    'Remove the selected shortcut and app settings?': 'Ta bort den valda genvägen och appens inställningar?',
    'Profile data': 'Profildata',
    'Permanently delete this profile and its logins too?': 'Vill du även radera profilen och dess inloggningar permanent?',
    'Yes': 'Ja',
    'No': 'Nej',
    'Invalid app ID.': 'Ogiltigt app-id.',
    'The address contains invalid characters.': 'Adressen innehåller otillåtna tecken.',
    'Enter a full HTTP or HTTPS address without a password.': 'Ange en fullständig http- eller https-adress utan lösenord.',
    'Unknown browser': 'Okänd webbläsare',
    'Enter a name with 1–90 visible characters.': 'Ange ett namn med 1–90 synliga tecken.',
    'Invalid window size.': 'Ogiltig fönsterstorlek.',
    'Use the same storage setting as the other apps in this profile.': 'Välj samma datalagring som övriga appar i profilen.',
    'This profile is starting or already in use. Close its windows first.': 'Profilen startar eller används redan. Stäng dess fönster först.',
    'Profile in use. Close its browser windows and try again.': 'Profilen används. Stäng dess webbläsarfönster och försök igen.',
    'The app has changed. Open it again.': 'Appen har ändrats. Öppna den igen.',
    'Other apps use this profile.': 'Profilen används av andra appar.',
    'The profile has an invalid customKeys.json. The file was left unchanged.': 'Profilens customKeys.json är ogiltig. Filen har lämnats orörd.',
    'Close the windows using this profile before continuing.': 'Stäng fönstren som använder den här profilen innan du fortsätter.',
    'This profile is starting. Please wait a moment.': 'Profilen startar. Vänta en stund.',
    'Icons must be at most 2 MiB.': 'Ikonen får vara högst 2 MiB.',
    'Image too large.': 'För stor bild.',
    'Unsupported SVG reference': 'SVG-referensen stöds inte',
    'Invalid SVG': 'Ogiltig SVG',
    'Expected SVG': 'Förväntade en SVG',
    'Use a static SVG': 'Använd en statisk SVG',
    'External resources unsupported': 'Externa resurser stöds inte',
    'External resource': 'Extern resurs',
    'External icon lookup unavailable for this address.': 'Extern ikonsökning är inte tillgänglig för denna adress.',
    'DNS could not find this host. Check the spelling and your network.': 'DNS kunde inte hitta värden. Kontrollera stavningen och nätverket.',
    'The site certificate could not be verified.': 'Webbplatsens certifikat kunde inte verifieras.',
    'A secure connection could not be established.': 'En säker anslutning kunde inte upprättas.',
    'The site timed out.': 'Webbplatsen svarade inte i tid.',
    'The server refused the connection.': 'Servern nekade anslutningen.',
    'No readable icon in the site response.': 'Ingen läsbar ikon hittades på webbplatsen.',
    'The site redirects to another host or a sign-in page.': 'Webbplatsen omdirigerar till en annan värd eller en inloggningssida.',
    'Site returned HTTP {code}.': 'Webbplatsen svarade med HTTP {code}.',
    'Site request failed': 'Kunde inte nå webbplatsen',
    'Python started': 'Python startad',
    'Fjäder loaded': 'Fjäder inläst',
    'Profile ready, starting browser': 'Profil klar, startar webbläsaren',
    'Browser process created': 'Webbläsarprocess skapad',
    'First visible browser window detected': 'Första synliga webbläsarfönster upptäckt',
    'Extension manager opened. This run does not measure page load.': 'Tilläggshanteraren öppnades. Testet gäller inte sidladdningen.',
    'Close the web app you want to measure, then choose its number.': 'Stäng webbappen du vill mäta. Välj sedan dess nummer.',
    'Number: ': 'Nummer: ',
    'Invalid choice': 'Ogiltigt val',
    'Compare with a blank page in the same profile? [y/N] ': 'Jämför med tom sida i samma profil? [j/N] ',
    'Press Enter here when the blank window appears.': 'Tryck Enter här när det tomma fönstret syns.',
    'When the page is usable, return here and press Enter.': 'När sidan går att använda, växla tillbaka hit och tryck Enter.',
    'Manual finish time including reaction time': 'Manuell sluttid inklusive din reaktionstid',
}
