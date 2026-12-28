Unicode true
!include "version.nsh"
!include "MUI2.nsh"
!include "x64.nsh"
Name "Fjäder ${VERSION}"
OutFile "Fjader-${VERSION}-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\fjader\desktop-x64"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "runtime\se.fjader.Manager.ico"
!define MUI_UNICON "runtime\se.fjader.Manager.ico"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\FjaderDesktop"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Fjäder"
VIAddVersionKey "FileDescription" "Fjäder Setup"
VIAddVersionKey "LegalCopyright" "Fjäder contributors"
VIAddVersionKey "FileVersion" "${VERSION}"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\pythonw.exe"
!define MUI_FINISHPAGE_RUN_PARAMETERS "-B -m fjader_desktop"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Swedish"
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "64-bit Windows required." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd
Section
  ; Versions up to 1.5.1 used Qt and an older Python in the same folder.
  RMDir /r "$INSTDIR\PySide6"
  RMDir /r "$INSTDIR\shiboken6"
  RMDir /r "$INSTDIR\PIL"
  Delete "$INSTDIR\python313.dll"
  Delete "$INSTDIR\python313.zip"
  Delete "$INSTDIR\python313._pth"
  ; Unsigned programs from earlier versions. Fjäder starts with Python's signed one.
  Delete "$INSTDIR\Fjader.exe"
  Delete "$INSTDIR\gspawn-win64-helper.exe"
  Delete "$INSTDIR\gspawn-win64-helper-console.exe"
  Delete "$INSTDIR\pythonwin\Pythonwin.exe"
  Delete "$INSTDIR\win32\pythonservice.exe"
  Delete "$INSTDIR\bin\*.exe"
  SetOutPath "$INSTDIR"
  File /r "runtime\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "Fjäder"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\se.fjader.Manager.ico"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  ExecWait '"$INSTDIR\pythonw.exe" -B -m fjader_desktop --sync' $0
  StrCmp $0 0 done
  MessageBox MB_OK "Could not create shortcuts." /SD IDOK
  SetErrorLevel 1
  done:
SectionEnd
Section "Uninstall"
  ExecWait '"$INSTDIR\pythonw.exe" -B -m fjader_desktop --remove-shortcuts'
  DeleteRegKey HKCU "${KEY}"
  !include "remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
