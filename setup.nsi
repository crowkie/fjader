Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "Fjäder 1.3.0"
OutFile "Fjader-1.3.0-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\fjader\desktop-x64"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "runtime\se.fjader.Manager.ico"
!define MUI_UNICON "runtime\se.fjader.Manager.ico"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\FjaderDesktop"
VIProductVersion "1.3.0.0"
VIAddVersionKey "ProductName" "Fjäder"
VIAddVersionKey "FileDescription" "Fjäder Setup"
VIAddVersionKey "LegalCopyright" "Fjäder contributors"
VIAddVersionKey "FileVersion" "1.3.0"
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
  SetOutPath "$INSTDIR"
  File /r "runtime\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "Fjäder"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.3.0"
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
