@echo off
chcp 65001 > nul

echo ========================================
echo              Запуск...
echo ========================================
echo.

docker compose up --build -d

if errorlevel 1 (
    echo.
    echo Ошибка при запуске приложения.
    pause
    exit /b 1
)

echo.
echo ========================================
echo         Приложение запущено!
echo ========================================
echo.
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000
echo.
echo Для просмотра логов:
echo docker compose logs -f
echo.

pause