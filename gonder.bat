@echo off
chcp 65001 >nul
cd /d "%~dp0"
git add -A
git diff --cached --quiet
if errorlevel 1 (
  set "msg=%~1"
  if "%msg%"=="" set "msg=guncelleme"
  git commit -m "guncelleme"
)
git push
if errorlevel 1 (
  echo.
  echo HATA: Gonderilemedi. Yukaridaki mesaji Pene'ye gonder.
  pause
  exit /b 1
)
echo.
echo Bitti. Site birkac dakika icinde guncellenir.
pause
