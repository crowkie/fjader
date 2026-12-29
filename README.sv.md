[![Checks](https://github.com/crowkie/fjader/actions/workflows/checks.yml/badge.svg)](https://github.com/crowkie/fjader/actions/workflows/checks.yml)

# Fjäder · webbappar för Firefox, LibreWolf och Zen

Fjäder är gjort med hjälp av AI-assistenterna Codex och Claude. Se [Medverkande](#medverkande).

## Kom igång

1. Installera Firefox eller LibreWolf. På Arch och CachyOS går det också bra med Zen.
2. Kör [installationsfilen för Windows 11](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-Setup-x64.exe) eller [CachyOS KDE](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-CachyOS-x86_64). På CachyOS, tillåt körning under Egenskaper → Behörigheter och bekräfta i Konsole.
3. Öppna **Fjäder**, klicka på **+**, ange namn och webbadress och välj **Spara**.

**På Android:** ladda ner [Fjäder för Android 0.2.0](https://github.com/crowkie/fjader/releases/download/android-0.2.0/Fjader-Android-0.2.0.apk) på mobilen och öppna filen. Du behöver Android 12 eller senare, men ingen annan webbläsare. Det är en tidig version, se [versionsnoterna](https://github.com/crowkie/fjader/releases/tag/android-0.2.0).

**Bazzite är en instabil testversion.** De första testerna visade problem med tillförlitligheten. Vi rekommenderar den ännu inte för dagligt bruk. Se [testguiden](README.md#bazzite).

![Fjäder på svenska med tre exempelappar, deras logotyper och knappar för tillägg och redigering](docs/manager-sv.png)

## Nytt i 1.6.0

- **Samma Fjäder på Windows och Linux.** Installationsfilen för Windows har nu GTK-versionen med samma utseende, menyer, tilläggsruta och animationer. Python, GTK och allt annat ingår, så inget laddas ner under installationen. Dina webbappar, genvägar och fästa ikoner blir kvar.
- **Inget osignerat startprogram i Windows.** Windows Defender flaggade `Fjader.exe` i en testversion som en trojan. Fjäder startar nu med Pythons eget program, som är signerat av Python Software Foundation. I Aktivitetshanteraren kan Fjäder heta Python. Själva installationsfilen är fortfarande osignerad.
- **Webbapparna i Windows** har samma rundade knappar som på Linux, och ett maximerat fönster går att stänga längst ut i hörnet. De gula rutorna vid knapparna är borta, och därmed även webbplatsernas egna hjälptexter.
- **Ny logotyp och nya färger.** Fjädern är nu mörkblå på mint och himmelsblått. Fjäder och webbapparnas namnlist följer den, i ljust och mörkt läge. Med hög kontrast påslagen används systemets egna färger.
- **Inga hjälprutor** som täcker knapparna i Fjäder.
- **Bättre ikoner.** Hämtningen väljer webbplatsens egen logotyp framför den lilla kopian i webbläsaren.

## Nytt i 1.5.1

- **Mjukt från första gången** i GTK-versionen. Första gången du öppnade en ruta eller rullade listan kunde animationen hacka medan grafikdrivrutinen gjorde sig redo. Fjäder förbereder nu det här strax efter start.
- **Ny övre list** i GTK-versionen, med samma utseende som namnlisten i webbapparna.

## Nytt i 1.5.0

- **Välj tillägg i Fjäder.** Tilläggsknappen visar vad du har installerat i Firefox, LibreWolf och Zen. Slå på det som appen ska använda. Samma ruta öppnas när du har skapat en app. Fjäder kopierar bara den signerade tilläggsfilen, aldrig inställningar, inloggningar eller historik. Ett tillägg får de behörigheter det ber om utan en ny fråga.
- **Ny namnlist** i webbapparna, med ett svagt sken i accentfärgen och rundade knappar. Windows behåller sina egna knappar.
- **Nya ikoner** i GTK-versionen.

## Nytt i 1.4.0

- **Zen Browser.** Välj **Zen** eller **Zen (Flatpak)** i redigeraren. Fjäder hoppar över Zens välkomstguide, döljer sidopanelen och visar appens namn i Zens övre list. Testat med Zen 1.28b på CachyOS. Flatpak och Windows är otestade. Zen innehåller inte uBlock Origin. Installera det på samma sätt som i Firefox.
- **Visa alltid adressen.** Slå på reglaget i redigeraren för att hålla adressfältet synligt. Det passar bra för bank, e-post och andra appar där du loggar in, eftersom länkar kan leda till andra webbplatser.
- **Exportera och importera appar.** Spara appinställningar och ikoner i en fil via menyn och läs in dem på en annan dator. Filen innehåller aldrig inloggningar, cookies eller profiler. Appnamn och adresser sparas i klartext.
- **Sök efter uppdateringar.** Fråga GitHub efter senaste versionen via menyn. Datorversionen söker aldrig på egen hand. Androidversionen söker en gång om dagen, vilket går att stänga av.
- **Rörelser.** Knappar, reglage, ikoner och applistan rör sig i en stil inspirerad av Material 3. Stäng av animationer i systemets inställningar för att stänga av dem även här. I Qt-versionen på Linux är de alltid på.
- **Synliga logotyper.** Mörka logotyper som GitHubs får en ljus platta så att de syns mot en mörk bakgrund. Kör `fjader --sync` för att uppdatera logotyper du redan har.
- **Googles logotyper.** Kalender, Drive, Dokument, Kalkylark, Presentationer, Meet och andra Google-appar får nu sin egen logotyp utan inloggning.
- **Läsbara menyer.** Valda alternativ behåller sin kontrast med KDE-teman som Darkly.
- **Mjuk rullning** med mushjulet.
- **Vanlig muspekare på Miruro**, som annars visar en gripande hand över det mesta av startsidan.
- **Inga laddningsmeddelanden** i hörnet av webbapparna. Adressen till en länk visas fortfarande när du pekar på den.
- **Ctrl+N** lägger till en app och **Ctrl+F** söker i hanteraren.

## Språk

Välj **Systemstandard**, **Svenska** eller **English** högst upp i Fjäder. Valet sparas lokalt i `language.txt`. Systemstandard följer svenska eller engelska och väljer engelska för andra språk. Systemets filväljare och menyer kan ha systemets eget språk. Valet påverkar inte webbläsaren eller webbplatserna.

## Android

En tidig version finns som en egen app för Android 12 eller senare: [Android 0.2.0](https://github.com/crowkie/fjader/releases/tag/android-0.2.0). Den har Firefox-motorn och uBlock Origin inbyggda och läser samma säkerhetskopior som datorversionen. Koden ligger i [android](android/README.md).

## Windows 11 x64

Kör [EXE-filen](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-Setup-x64.exe) som vanlig användare. Python och GTK ingår, och inget laddas ner under installationen. Öppna Fjäder från Start. Avinstallera via Inställningar → Appar → Installerade appar. Om du tidigare installerat via ZIP, kör först den gamla Uninstall-Windows.cmd. Installationsfilerna är osignerade. [Kontrollsummor](https://github.com/crowkie/fjader/releases/tag/v1.6.0).

### Alternativ installation med ZIP

**Det här installerar den äldre Qt-versionen,** inte den på bilderna. De flesta bör använda EXE-filen ovan.

1. Stäng Fjäder och webbapparna. Installera Firefox eller LibreWolf om du saknar en webbläsare.
2. Ladda ner [Fjäder 1.6.0](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0.zip), packa upp hela arkivet och dubbelklicka på **Install-Windows.cmd**. Installationen kräver internet. Finns Python 3.13 för 64 bitar via py används den. Annars hämtar programmet uv 0.13.15 från GitHub, kontrollerar arkivets SHA-256 och installerar Python 3.13 i en egen mapp under `%LOCALAPPDATA%\fjader`.
3. Öppna Fjäder från Start. För avinstallation, stäng apparna och kör **Uninstall-Windows.cmd**. Profiler och inställningar finns kvar.

Om automatisk installation blockeras fungerar den tidigare metoden med Python 3.13 och `py -3.13 -X utf8 setup_portable.py` i PowerShell.

## Linux

Den här delen gäller GTK-versionen. Se [den engelska guiden](README.md) för Bazzite, Windows och publicering. Välj Firefox eller LibreWolf i redigeraren. Varje webbläsare har separata profiler. uBlock Origin är valfritt.
Webbappsprofilerna stänger av Resist Fingerprinting för att tillåta mörkt tema. Detta minskar skyddet mot fingeravtryck. AniList får en egen mörk stil. Din vanliga webbläsarprofil påverkas inte.


Fjäder skapar lokala webbappar med egna menyval och separata webbläsarprofiler på CachyOS och Arch Linux. Hanteraren använder Python 3, GTK 4 och libadwaita. När du startar en webbapp från menyn startar en kortlivad Python-process den valda webbläsaren och avslutas. Du kan stänga hanteraren medan apparna körs.

## Installation

Använd **ett** av följande alternativ. Installera Firefox eller LibreWolf som systempaket eller Flatpak. Flatpak-stödet är experimentellt.

### CachyOS KDE x86-64

Ladda ner [det körbara programmet](https://github.com/crowkie/fjader/releases/download/v1.6.0/Fjader-1.6.0-CachyOS-x86_64), tillåt körning och dubbelklicka i Dolphin. Installationen använder Qt 6, Qt SVG, Konsole, sudo och pacman. Du kan också ladda ner [pacman-paketet](https://github.com/crowkie/fjader/releases/download/v1.6.0/fjader-1.6.0-1-any.pkg.tar.zst) separat.

### Alternativ installation per användare

Packa upp källarkivet i filhanteraren. Dubbelklicka på **Installera** och välj **Kör**. Om filen öppnas som text, tillåt körning under Egenskaper → Behörigheter. Installationen kopierar programmet till din användarkatalog och öppnar Fjäder. Därefter hittar du Fjäder i programmenyn. Installationsprogrammet laddar inte ned några paket och behöver ingen administratörsbehörighet.

Beroenden är python, python-gobject, gtk4, libadwaita 1.5 eller senare, python-pillow, python-cairo, librsvg och en av webbläsarna. Installera saknade paket med systemets pakethanterare. Alla dessa beroenden fanns i den kontrollerade CachyOS-miljön.

### Med pacman

Kör i katalogen med det färdigbyggda lokala paketet.

```sh
sudo pacman -U ./fjader-1.6.0-1-any.pkg.tar.zst
```

Paketet är osignerat. För att istället bygga från den uppackade källkoden behöver du base-devel. Kör följande i mappen med PKGBUILD som vanlig användare. Alla källfiler ska ligga kvar bredvid PKGBUILD.

```sh
makepkg -si
```

En separat [byggbeskrivning för Arch](PUBLISHING.md#standalone-arch-recipe) använder ett versionslåst källarkiv med SHA-256.

Öppna Fjäder via programmenyn eller kör `fjader`. Om du flyttar mellan installationstyper, avinstallera den gamla först och kör `fjader --sync` efter pacman-installationen för att återskapa befintliga genvägar.

## Skapa och starta en app

1. Välj **+**. Skriv ett namn och en fullständig webbadress som börjar med https:// eller http://. Föredra HTTPS.
2. Klicka på nedladdningspilen för att söka efter en webbplatsikon. Mappknappen väljer en lokal PNG eller SVG. Utan val används en webbläsarikon.
3. Välj önskad bredd och höjd. Låt **Egen profil** vara valt om du vill ha egna tillägg, kunna köra flera appar samtidigt eller hålla konton åtskilda.
4. Aktivera **Behåll webbplatsdata** om inloggningar ska kunna överleva en omstart. Välj **Skapa**.
5. Klicka på appens rad. Om du har valt att kräva uBlock Origin, aktivera tillägget och starta om webbappen.
6. Sök efter appens namn i skrivbordets programmeny. Högerklicka på menyvalet och välj skrivbordets alternativ för att fästa det i panelen eller bland favoriterna.

Pennan öppnar redigering och borttagning. Ändringar av fönster eller profil börjar gälla vid nästa start. Om du byter profil ligger den tidigare profilen kvar på disken. Data kopieras inte till den nya profilen. Vid borttagning kan du uttryckligen välja att radera en odelad profil. Stäng den först. Det går inte att ångra raderingen.

## Tillägg och integritet

LibreWolf innehåller normalt uBlock Origin. I Firefox och Zen väljer du **Tillägg** bredvid webbappen när appfönstret är stängt och slår på det om du har det i någon av dina webbläsare. Välj annars **Installera uBlock Origin**, bekräfta i webbläsaren och starta om webbappen. Varje separat profil har egna tillägg.

Ett aktivt uBlock Origin används automatiskt i profilen. **Blockera start utan bekräftat skydd** kontrollerar senast sparad status och ändrar inte själva tillägget. Vanlig start öppnar aldrig tilläggsbutiken.

Fjäder använder aldrig din vanliga webbläsarprofil. Den läser bara listan över installerade tillägg där och kopierar dem du väljer. Delning sker mellan Fjäder-appar. Samma profil innebär samma tillägg, behörigheter, cookies och lagringsval. Endast en app åt gången kan äga profilen. För att ändra datalagring i en delad profil, flytta först övriga appar till egna profiler.

Nya profiler sparar cookies, lokal webbplatsdata och historik som standard. Stäng av **Behåll cookies och historik** för att begära rensning vid avslut. Befintliga profiler behåller sina val. Webbplatser kan fortfarande avsluta sessioner och kräva ny inloggning. Appen öppnar den valda startadressen varje gång. Gamla flikar återställs inte automatiskt.

På Windows kan du spara och starta appen även om Fetch misslyckas. Om ikonen saknas letar Fjäder då i webbappens egen ikoncache i upp till 18 sekunder och kontrollerar igen när hanteraren startar. Återställ ikonen och spara för att avbryta.

Hanteraren har ingen telemetri, synkronisering eller bakgrundstjänst. När du ber om en ikon kontrolleras först profilens sparade ikoner. Vid behov gör Fjäder en direkt förfrågan till webbplatsens rot utan sökväg, parametrar eller webbläsarcookies. Den följer omdirigeringar inom webbplatsen, inklusive www-varianten och byte till HTTPS, och provar vanliga ikonsökvägar. Begäran går utanför webbläsaren och dess tillägg. Välj en lokal fil om du vill undvika den. Webbläsaren och installerade tillägg har egen nätverkstrafik.

## Fönster och länkar

**Kompakt namnlist** visar appens ikon och namn i en dragbar list. Den följer webbläsarens ljusa eller mörka färgschema. Appnamnet är fast och visar inte vilken domän som är öppen. Kontrollera adressen med Ctrl+L. För att använda systemets namnlist, välj pennan → Fönster → Kompakt namnlist och stäng av reglaget. Spara och starta om webbappen. Om systemet saknar stöd för en egen namnlist används systemets vanliga fönsterram.

- **Ctrl+L** fokuserar adressfältet för att kontrollera aktuell adress. Klicka i sidan för att dölja det igen. Använd **Alt+vänster** för att gå tillbaka och **Ctrl+R** för att ladda om. **Ctrl+W** stänger aktuell flik eller sista fönstret.
- **Externa länkar** öppnas manuellt. Högerklicka på länken, kopiera adressen och välj **Öppna kopierad länk…** i appgenvägens snabbmeny eller länksymbolen i Fjäder. Kontrollera adressen innan du väljer Öppna. Urklippet läses endast på begäran. Vanliga klick stannar i webbappen. Ingen automatisk domänkontroll görs och dolda verktygsfält innebär ingen säkerhetsgräns.
- Notiser, ljud, video, filväljare och webbplatsbehörigheter hanteras av webbläsaren. Behörigheter kan ändras via pusselknappen och webbläsarens inställningar. DRM, automatisk uppspelning och notiser kan begränsas av profilen. Efter avslut körs ingen särskild aviseringsprocess.
- LibreWolf har inget stabilt motsvarande appfönsterläge i den testade versionen. Fjäder använder profilens userChrome.css och user.js. En uppdatering kan ändra Firefox-gränssnittet och kräva ny CSS. I Fjäders profiler stängs Ctrl+T, Ctrl+Alt+T, Ctrl+Shift+T, Ctrl+N, Ctrl+Shift+N och Ctrl+Shift+P av via customKeys.json i LibreWolf 162. Det gäller även profilens tilläggsfönster. Övriga egna tangentbindningar bevaras. Starta om webbappen efter uppgradering. Andra sätt att öppna flikar kan fortfarande fungera. Använd Ctrl+Tab för att växla mellan dem.
- Varje app får eget desktop-id, StartupWMClass, --class, --name och separata processnamn för Gecko-integrationen. Wayland och X11 använder LibreWolfs val av grafiksystem. Skrivbordet kan ändå gruppera fönster under LibreWolf eller ignorera storleksönskemål. Fjäder stänger inte av fingeravtrycksskyddet för att tvinga fram exakta mått.

## Lagring och avinstallation

Standardkatalogen är `~/.local/share/fjader/`. Om XDG_DATA_HOME är satt ersätter den `~/.local/share`. Under apps finns JSON och ikoner. Under profiles finns känsliga profildata. Anpassa inte user.js eller chrome/userChrome.css där, eftersom Fjäder skriver dem vid start. Genvägarna finns i `~/.local/share/applications/fjader-*.desktop`. Konfigurationer lagras i klartext. Undvik hemliga engångslänkar som startadress.

Stäng Fjäder och webbapparna. För installation per användare kör du följande i den uppackade projektmappen.

```sh
./Installera --remove
```

För pacman-installationen kör du följande.

```sh
fjader --remove-shortcuts
sudo pacman -R fjader
```

Båda alternativen bevarar konfiguration och profiler. Om du vill radera allt permanent, granska katalogen fjader i din datakatalog och ta bort den via filhanteraren efter avinstallationen.

## Testning

```sh
python -B -m unittest discover -s tests -v
desktop-file-validate se.fjader.Manager.desktop
```

Det grafiska testet kräver en tillgänglig skärm. Verifiera även fönstergruppering, Ctrl+L, inloggning efter omstart, tillägg, behörigheter och notiser i din egen skrivbordssession. Testa både Wayland och X11 om du använder båda.

Teknisk bakgrund finns i [LibreWolfs funktioner](https://librewolf.net/docs/features/), [LibreWolfs tillägg](https://librewolf.net/docs/addons/) och [Linux Mints webapp-manager](https://github.com/linuxmint/webapp-manager).

## Om en genväg saknas i KDE Plasma

Öppna Fjäder på nytt så kontrolleras menyfilerna. Om en annan lokal genväg har samma namn får Fjäders menyval suffixet **(Fjäder)**. Appens namn i Fjäder, profil och id ändras inte. Leta under **Internet** eller sök på appnamnet. Kör vid behov `fjader --sync` för att återskapa genvägar och bygga om KDE:s menycache. Åtgärden rör inga andra genvägar.

## Caelestia och Quickshell

Stäng webbappens fönster innan du testar ett ändrat kortkommando. Den vanliga LibreWolf-profilen påverkas inte.

Om sökningen saknar en app, kör `fjader --sync` i en terminal som vanlig användare. Genvägarna tas tillfälligt ur menyn och läggs tillbaka med samma id så att Quickshell kan läsa dem igen. Vänta ett par sekunder och sök igen. Om sökningen fortfarande visar gamla resultat, spara pågående arbete och kör `systemctl --user restart caelestia-shell.service` om du använder Caelestia KDE med den tjänsten. Det startar om hela skalet, inklusive paneler.

### Om Windows Defender varnar

Jämför filen med kontrollsummorna på releasesidan. Version 1.6.0 innehåller inte längre `Fjader.exe`, filen som flaggades i en testversion. Stäng inte av Defender. Om den varnar för den nya versionen, skapa ett ärende med hotets namn och filens namn.

### Mät starten i Windows

Installera den nya versionen först. Kör Starttest-Windows.cmd i %LOCALAPPDATA%\fjader\desktop-x64 för EXE-versionen eller från den uppackade mappen för ZIP-versionen. Välj en stängd webbapp med dess nummer och tryck Enter när sidan går att använda. Tiderna är kumulativa. Fönstertiden mäts genom att söka efter ett synligt fönster med rätt profil och kan därför ligga något efter. Sluttiden inkluderar din reaktionstid. Testet sparar ingen logg. Det öppnar webbappen som vanligt med samma profil.

Kör en gång med Enter för webbplatsen och en gång med J för en tom sida i samma profil. Stäng webbappen mellan körningarna och vänta minst fem sekunder. Jämför särskilt tiden fram till första synliga fönster. En tom sida visar inte hur lång tid webbplatsen behöver för inloggning och rendering.

### Ikoner i Windows

För Gmail och andra Google-appar hämtar Fetch fasta ikoner från ssl.gstatic.com och www.gstatic.com. Resten av adressen skickas aldrig. Om vanlig hämtning misslyckas kan du välja Try DuckDuckGo och godkänna att värdnamnet skickas till icons.duckduckgo.com. Undvik detta för privata portaler. Utan godkännande används ingen sådan tjänst. Du kan även spara appen och låta Fjäder leta lokalt i appens ikoncache vid start.

## Medverkande

[crowkie](https://github.com/crowkie) driver projektet och bestämmer vad som ingår. AI-assistenterna [Claude](https://github.com/claude) från Anthropic och [Codex](https://github.com/codex) från OpenAI har skrivit en stor del av koden.
