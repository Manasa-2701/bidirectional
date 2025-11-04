@echo off
echo ==========================================
echo 🔒 SSL Certificate Generator for HTTPS
echo ==========================================
echo.

REM Check if mkcert is available
where mkcert >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ ERROR: mkcert is not installed!
    echo.
    echo Please install mkcert first:
    echo   1. Download from: https://github.com/FiloSottile/mkcert/releases
    echo      Download: mkcert-v1.4.4-windows-amd64.exe (or latest)
    echo   2. Rename to: mkcert.exe
    echo   3. Place in: C:\Windows\System32\ (or any folder in PATH)
    echo   4. Or use: choco install mkcert
    echo.
    echo Then run as Administrator:
    echo   mkcert -install
    echo.
    pause
    exit /b 1
)

echo Checking if mkcert CA is installed...
mkcert -CAROOT >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ⚠️  WARNING: mkcert Certificate Authority not installed!
    echo.
    echo Please run as Administrator:
    echo   mkcert -install
    echo.
    echo This will install a local CA to trust self-signed certificates.
    echo.
    set /p continue="Continue anyway? (y/n): "
    if /i not "%continue%"=="y" (
        exit /b 1
    )
)

echo.
echo Getting your IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do set IP=%%a
set IP=%IP:~1%
echo Your IP address: %IP%
echo.

cd /d "%~dp0"

echo Generating SSL certificates for:
echo   - %IP%
echo   - localhost
echo   - 127.0.0.1
echo.
echo This will create certificate files in the project root directory.
echo.

mkcert %IP% localhost 127.0.0.1

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ==========================================
    echo ✅ Certificates generated successfully!
    echo ==========================================
    echo.
    
    REM Find the generated certificate files
    for %%f in ("%IP%+2.pem" "%IP%+2-key.pem") do (
        if exist "%%f" (
            echo Found: %%f
            move "%%f" "%%f" >nul 2>&1
        )
    )
    
    echo.
    echo Certificate files created in project root:
    echo   - %IP%+2.pem (certificate)
    echo   - %IP%+2-key.pem (private key)
    echo.
    echo 🔒 The backend servers will automatically use HTTPS on next restart!
    echo.
    echo Next steps:
    echo   1. Restart all servers using: start_windows.bat
    echo   2. Access the app at: https://localhost:3000
    echo   3. Accept the certificate warning (first time only)
    echo   4. Camera will work! 🎉
    echo.
) else (
    echo.
    echo ❌ Failed to generate certificates.
    echo.
    echo Troubleshooting:
    echo   1. Make sure mkcert is in your PATH
    echo   2. Run: mkcert -install (as Administrator)
    echo   3. Check your IP address is correct
    echo.
)

pause

