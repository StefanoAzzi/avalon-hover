Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"

!define APP "Avalon Hover"
!define VERSION "1.1.0"
!define PUBLISHER "StefanoAzzi"
!define EXE "Avalon Hover.exe"
!define PY_URL "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18+20261215-x86_64-pc-windows-msvc-install_only.tar.gz"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\AvalonHover"
!define MUTEX "AvalonHoverSingleInstance"

Name "${APP}"
OutFile "Avalon Hover Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Avalon Hover"
InstallDirRegKey HKCU "Software\AvalonHover" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "${APP} ${VERSION}"
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1046 "ProductName" "${APP}"
VIAddVersionKey /LANG=1046 "FileDescription" "${APP} Setup"
VIAddVersionKey /LANG=1046 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1046 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=1046 "CompanyName" "${PUBLISHER}"
VIAddVersionKey /LANG=1046 "LegalCopyright" "MIT License - ${PUBLISHER}"

!define MUI_ICON "payload\portal.ico"
!define MUI_UNICON "payload\portal.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "$(RunApp)"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "PortugueseBR"
!insertmacro MUI_LANGUAGE "English"

LangString RunApp ${LANG_PORTUGUESEBR} "Abrir o Avalon Hover"
LangString RunApp ${LANG_ENGLISH} "Open Avalon Hover"
LangString CloseApp ${LANG_PORTUGUESEBR} "O Avalon Hover está aberto.$\n$\nFeche pelo ícone do portal perto do relógio (botão direito > Sair) e clique em OK."
LangString CloseApp ${LANG_ENGLISH} "Avalon Hover is running.$\n$\nClose it from the portal icon near the clock (right click > Quit) and click OK."
LangString StepFiles ${LANG_PORTUGUESEBR} "Copiando os arquivos do Avalon Hover..."
LangString StepFiles ${LANG_ENGLISH} "Copying Avalon Hover files..."
LangString StepPython ${LANG_PORTUGUESEBR} "Baixando o Python portátil (cerca de 30 MB)..."
LangString StepPython ${LANG_ENGLISH} "Downloading portable Python (about 30 MB)..."
LangString StepExtract ${LANG_PORTUGUESEBR} "Extraindo o Python..."
LangString StepExtract ${LANG_ENGLISH} "Extracting Python..."
LangString StepLibs ${LANG_PORTUGUESEBR} "Baixando as bibliotecas do app (pode levar alguns minutos)..."
LangString StepLibs ${LANG_ENGLISH} "Downloading the app libraries (this may take a few minutes)..."
LangString ErrDownload ${LANG_PORTUGUESEBR} "Não consegui baixar o Python. Confira sua internet e rode o instalador de novo."
LangString ErrDownload ${LANG_ENGLISH} "I couldn't download Python. Check your internet connection and run the installer again."
LangString ErrExtract ${LANG_PORTUGUESEBR} "Não consegui extrair o Python. Rode o instalador de novo."
LangString ErrExtract ${LANG_ENGLISH} "I couldn't extract Python. Run the installer again."
LangString ErrLibs ${LANG_PORTUGUESEBR} "Não consegui baixar as bibliotecas do app. Confira sua internet e rode o instalador de novo."
LangString ErrLibs ${LANG_ENGLISH} "I couldn't download the app libraries. Check your internet connection and run the installer again."
LangString KeepData ${LANG_PORTUGUESEBR} "Apagar também o seu guia, os favoritos e as configurações?$\n$\nClique em Não para guardar, caso queira instalar de novo depois."
LangString KeepData ${LANG_ENGLISH} "Also delete your guide, favorites and settings?$\n$\nClick No to keep them in case you install again later."

Function WaitAppClosed
  loop:
    System::Call 'kernel32::OpenMutexW(i 0x00100000, i 0, w "${MUTEX}") p .r0'
    ${If} $0 P<> 0
      System::Call 'kernel32::CloseHandle(p r0)'
      MessageBox MB_OKCANCEL|MB_ICONINFORMATION "$(CloseApp)" IDOK loop
      Abort
    ${EndIf}
FunctionEnd

Function un.WaitAppClosed
  loop:
    System::Call 'kernel32::OpenMutexW(i 0x00100000, i 0, w "${MUTEX}") p .r0'
    ${If} $0 P<> 0
      System::Call 'kernel32::CloseHandle(p r0)'
      MessageBox MB_OKCANCEL|MB_ICONINFORMATION "$(CloseApp)" IDOK loop
      Abort
    ${EndIf}
FunctionEnd

Function .onInit
  Call WaitAppClosed
FunctionEnd

Function un.onInit
  Call un.WaitAppClosed
FunctionEnd

Section "Install"
  DetailPrint "$(StepFiles)"
  SetOutPath "$INSTDIR"
  File /r "payload\*.*"

  ${IfNot} ${FileExists} "$INSTDIR\runtime\pythonw.exe"
    DetailPrint "$(StepPython)"
    nsExec::ExecToLog `powershell -NoProfile -ExecutionPolicy Bypass -Command "$$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '${PY_URL}' -OutFile '$TEMP\avalon_hover_python.tar.gz'"`
    Pop $0
    ${If} $0 != 0
    ${OrIfNot} ${FileExists} "$TEMP\avalon_hover_python.tar.gz"
      MessageBox MB_ICONSTOP "$(ErrDownload)"
      Abort
    ${EndIf}
    DetailPrint "$(StepExtract)"
    RMDir /r "$INSTDIR\python"
    nsExec::ExecToLog `"$SYSDIR\tar.exe" -xzf "$TEMP\avalon_hover_python.tar.gz" -C "$INSTDIR"`
    Pop $0
    Delete "$TEMP\avalon_hover_python.tar.gz"
    ${IfNot} ${FileExists} "$INSTDIR\python\pythonw.exe"
      MessageBox MB_ICONSTOP "$(ErrExtract)"
      Abort
    ${EndIf}
    Rename "$INSTDIR\python" "$INSTDIR\runtime"
  ${EndIf}

  DetailPrint "$(StepLibs)"
  nsExec::ExecToLog `"$INSTDIR\runtime\python.exe" -m pip install --disable-pip-version-check --no-warn-script-location -r "$INSTDIR\requirements.txt"`
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "$(ErrLibs)"
    Abort
  ${EndIf}

  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\portal.ico"
  CreateShortcut "$DESKTOP\${APP}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\portal.ico"

  WriteRegStr HKCU "Software\AvalonHover" "InstallDir" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\portal.ico"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
  WriteRegStr HKCU "${UNINST_KEY}" "URLInfoAbout" "https://github.com/StefanoAzzi/avalon-hover"
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "EstimatedSize" 250000
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${APP}"
  DeleteRegKey HKCU "${UNINST_KEY}"
  DeleteRegKey HKCU "Software\AvalonHover"

  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\icones"
  RMDir /r "$INSTDIR\__pycache__"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\app.py"
  Delete "$INSTDIR\detector.py"
  Delete "$INSTDIR\i18n.py"
  Delete "$INSTDIR\online.py"
  Delete "$INSTDIR\atualizar_mapas.py"
  Delete "$INSTDIR\zones.json"
  Delete "$INSTDIR\requirements.txt"
  Delete "$INSTDIR\portal.ico"
  Delete "$INSTDIR\portal.png"
  Delete "$INSTDIR\avalon_hover.log"
  Delete "$INSTDIR\Avalon Hover.lnk"

  MessageBox MB_YESNO|MB_ICONQUESTION "$(KeepData)" IDNO keep
    RMDir /r "$INSTDIR\meu_guia"
    Delete "$INSTDIR\config.json"
    Delete "$INSTDIR\favoritos.txt"
    Delete "$INSTDIR\maps.json"
  keep:

  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
SectionEnd
