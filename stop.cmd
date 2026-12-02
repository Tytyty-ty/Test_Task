@echo off
chcp 65001 > nul

echo Останавливаем приложение...

docker compose down

echo.
echo Приложение остановлено.
echo Данные SQLite сохранены.
echo.

pause