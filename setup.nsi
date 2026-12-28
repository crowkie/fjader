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
!define MUI_FINISHPAGE_RUN "$INSTDIR\Fjader.exe"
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
  SetOutPath "$INSTDIR"
  File /r "runtime\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "Fjäder"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\Fjader.exe"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  ExecWait '"$INSTDIR\Fjader.exe" --sync' $0
  StrCmp $0 0 done
  MessageBox MB_OK "Could not create shortcuts." /SD IDOK
  SetErrorLevel 1
  done:
SectionEnd
Section "Uninstall"
  ExecWait '"$INSTDIR\Fjader.exe" --remove-shortcuts'
  DeleteRegKey HKCU "${KEY}"
  !include "remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
