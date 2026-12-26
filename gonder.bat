@echo off
chcp 65001 >nul
cd /d "%~dp0"
git add -A
git diff --cached --quiet
if errorlevel 1 git commit -m "guncelleme"
rem Bu proje canmuhammed012 hesabinda: gonderim her zaman o hesapla yapilir
gh auth switch --hostname github.com --user canmuhammed012 >nul 2>&1
git -c credential.helper= -c "credential.helper=!gh auth git-credential" push
set "pushed=%errorlevel%"
gh auth switch --hostname github.com --user aimusiccompany >nul 2>&1
if not "%pushed%"=="0" (
  echo.
  echo HATA: Gonderilemedi. Yukaridaki mesaji Pene'ye gonder.
  pause
  exit /b 1
)
echo.
echo Bitti. Site birkac dakika icinde guncellenir.
pause
