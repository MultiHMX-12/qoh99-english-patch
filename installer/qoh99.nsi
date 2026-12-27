; Queen of Heart '99 SE English patch installer (installer/make.sh builds it).
; No game data inside: each English file is made from the player's own copy with a VPatch
; patch (installer/payload.py). Works on a plain copy and on one set up for QOH99 Caster: the
; files the caster checks (qoh99.exe, the .chr files, System.bin, two win quotes) are left as
; they are.
; Silent: QOH99SE_English_Patch.exe /S /D=<game folder>
Unicode true
Target amd64-unicode
SetCompressor /SOLID lzma
RequestExecutionLevel admin
!include MUI2.nsh
!include LogicLib.nsh

!ifndef OUT
  !error "-DOUT=payload folder (payload.py)"
!endif
!ifndef OUTFILE
  !define OUTFILE "QOH99SE_English_Patch.exe"
!endif
!define BK "$INSTDIR\_original"
!define UNEXE "Uninstall QOH99 English.exe"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\QOH99SE_EN"
!define LNK "$SMPROGRAMS\Queen of Heart '99 SE (English).lnk"

Name "Queen of Heart '99 SE English Patch"
OutFile "${OUTFILE}"
InstallDir ""
ShowInstDetails show
ShowUninstDetails show

Var FAILED

!define MUI_ICON "${NSISDIR}\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_UNICON "${NSISDIR}\Contrib\Graphics\Icons\modern-uninstall.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Queen of Heart '99 SE English Patch"
!define MUI_WELCOMEPAGE_TEXT "This translates Queen of Heart '99 SE (Watanabe Seisakusho, 1999) into English: names, win quotes, menus, config, album and credits.$\r$\n$\r$\nIt works on a plain copy of the game and on one set up for QOH99 Caster.$\r$\n$\r$\nThe original files are kept in the game's _original folder: the uninstaller puts them back."
!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_HEADER_TEXT "Queen of Heart '99 SE"
!define MUI_PAGE_HEADER_SUBTEXT "Where is the game?"
!define MUI_DIRECTORYPAGE_TEXT_TOP "Pick the game's folder, the one with qoh99.exe, Config.exe and the System folder."
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "Game folder"
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE LeaveDir
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TEXT "qoh99_en.exe is the English game: it runs on its own, in a window (on Windows 10/11 it needs the same compatibility fix as qoh99.exe, made for qoh99_en.exe).$\r$\n$\r$\nQOH99 Caster keeps starting the original qoh99.exe; dsound.dll gives it the English layout, and two win quotes the caster checks stay in Japanese there."
!define MUI_FINISHPAGE_RUN "$INSTDIR\qoh99_en.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Start Queen of Heart '99 SE (English)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; a new file (qoh99_en.exe, English\...) made from a game file that stays as it is
!macro NEWFILE PAT SRC DST
  File "/oname=$PLUGINSDIR\p.pat" "${OUT}\${PAT}"
  DetailPrint "${DST}"
  vpatch::vpatchfile "$PLUGINSDIR\p.pat" "$INSTDIR\${SRC}" "$INSTDIR\${DST}"
  Pop $0
  StrCpy $1 $0 2
  ${If} $1 != "OK"
    DetailPrint "  $0"
    StrCpy $FAILED "$FAILED$\r$\n${DST}"
  ${EndIf}
!macroend

; a game file replaced by its English version; the original goes to _original (once: on a
; reinstall the patch is made from that copy)
!macro INPLACE PAT F DIR
  File "/oname=$PLUGINSDIR\p.pat" "${OUT}\${PAT}"
  DetailPrint "${F}"
  StrCpy $2 0
  ${IfNot} ${FileExists} "${BK}\${F}"
    CreateDirectory "${BK}\${DIR}"
    Rename "$INSTDIR\${F}" "${BK}\${F}"
    StrCpy $2 1
  ${EndIf}
  vpatch::vpatchfile "$PLUGINSDIR\p.pat" "${BK}\${F}" "$INSTDIR\${F}"
  Pop $0
  StrCpy $1 $0 2
  ${If} $1 != "OK"
  ${OrIfNot} ${FileExists} "$INSTDIR\${F}"
    DetailPrint "  $0"
    StrCpy $FAILED "$FAILED$\r$\n${F}"
    ${If} $2 == 1                        ; not ours to change: put it back
      Delete "$INSTDIR\${F}"
      Rename "${BK}\${F}" "$INSTDIR\${F}"
    ${EndIf}
  ${EndIf}
!macroend

!macro RESTORE F
  ${If} ${FileExists} "${BK}\${F}"
    Delete "$INSTDIR\${F}"
    Rename "${BK}\${F}" "$INSTDIR\${F}"
  ${EndIf}
!macroend

!include "${OUT}\patches.nsh"

Function .onInit
  ${If} ${FileExists} "$EXEDIR\qoh99.exe"
    StrCpy $INSTDIR $EXEDIR
  ${EndIf}
FunctionEnd

; the folder holds the Queen of Heart '99 SE this patch is for: its qoh99.exe patches
Function LeaveDir
  ${IfNot} ${FileExists} "$INSTDIR\qoh99.exe"
  ${OrIfNot} ${FileExists} "$INSTDIR\System\*.*"
    MessageBox MB_ICONEXCLAMATION "qoh99.exe and the System folder aren't in this folder. Pick the game's folder." /SD IDOK
    Abort
  ${EndIf}
  InitPluginsDir
  File "/oname=$PLUGINSDIR\check.pat" "${OUT}\${QOH99_PAT}"
  vpatch::vpatchfile "$PLUGINSDIR\check.pat" "$INSTDIR\qoh99.exe" "$PLUGINSDIR\check.exe"
  Pop $0
  Delete "$PLUGINSDIR\check.exe"
  StrCpy $1 $0 2
  ${If} $1 != "OK"
    MessageBox MB_ICONSTOP "This qoh99.exe isn't the one this patch is for (Queen of Heart '99 SE, unmodified; QOH99 Caster needs that one too).$\r$\n$\r$\n$0" /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Section
  Call LeaveDir                          ; silent installs skip the page
  SetOutPath $INSTDIR
  InitPluginsDir
  StrCpy $FAILED ""
  CreateDirectory "$INSTDIR\English"
  !insertmacro PATCH_ALL
  File "${OUT}\dsound.dll"
  WriteUninstaller "$INSTDIR\${UNEXE}"
  WriteRegStr HKLM "${UNKEY}" "DisplayName" "Queen of Heart '99 SE English Patch"
  WriteRegStr HKLM "${UNKEY}" "UninstallString" '"$INSTDIR\${UNEXE}"'
  WriteRegStr HKLM "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNKEY}" "Publisher" "MultiHMX-12"
  WriteRegDWORD HKLM "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNKEY}" "NoRepair" 1
  SetShellVarContext all
  CreateShortCut "${LNK}" "$INSTDIR\qoh99_en.exe"
  ${If} $FAILED != ""
    MessageBox MB_ICONEXCLAMATION "These files differ from the original game and were left as they are (another patch or mod may have changed them):$FAILED" /SD IDOK
  ${EndIf}
SectionEnd

Section Uninstall
  !insertmacro RESTORE_ALL
  !insertmacro DELETE_NEW
  RMDir "$INSTDIR\English"
  RMDir /r "${BK}"
  SetShellVarContext all
  Delete "${LNK}"
  DeleteRegKey HKLM "${UNKEY}"
  Delete "$INSTDIR\${UNEXE}"
SectionEnd
