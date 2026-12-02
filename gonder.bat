@echo off
chcp 65001 >nul
cd /d "%~dp0"
git add -A
git diff --cached --quiet
if not errorlevel 1 (
  echo Gonderilecek degisiklik yok.
  pause
  exit /b
)
set "msg=%~1"
if "%msg%"=="" set "msg=guncelleme"
git commit -m "%msg%"
git push
echo.
echo Bitti. Site birkac dakika icinde guncellenir.
pause
