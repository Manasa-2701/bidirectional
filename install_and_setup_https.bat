@echo off
echo ==========================================
echo Complete HTTPS Setup and Installation
echo ==========================================
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: This script needs Administrator privileges.
    echo Please right-click and select "Run as administrator"
    echo.
    pause
    exit /b
)

echo Checking for Chocolatey...
where choco >nul 2>nul
if %errorlevel% neq 0 (
    echo Chocolatey not found. Installing Chocolatey...
    powershell -Command "Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))"
    if %errorlevel% neq 0 (
        echo Failed to install Chocolatey. Please install manually.
        pause
        exit /b
    )
    echo Chocolatey installed successfully!
    echo Refreshing environment...
    call refreshenv.cmd 2>nul
) else (
    echo Chocolatey is already installed.
)
echo.

echo Installing mkcert...
choco install mkcert -y
if %errorlevel% neq 0 (
    echo Failed to install mkcert with Chocolatey.
    echo Please install manually from: https://github.com/FiloSottile/mkcert/releases
    pause
    exit /b
)

echo.
echo mkcert installed successfully!
echo Refreshing environment...
call refreshenv.cmd 2>nul
echo.

echo Getting IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do set IP=%%a
set IP=%IP:~1%
echo Your IP: %IP%
echo.

echo Installing Certificate Authority...
mkcert -install
if %errorlevel% neq 0 (
    echo Failed to install CA. Please check mkcert installation.
    pause
    exit /b
)

echo.
echo Generating certificates for %IP%, localhost, and 127.0.0.1...
mkcert %IP% localhost 127.0.0.1
if %errorlevel% neq 0 (
    echo Failed to generate certificates.
    pause
    exit /b
)

echo.
echo Certificates generated!
echo.

REM Find the certificate files
for /f %%f in ('dir /b /o-d *.pem ^| findstr "%IP%" ^| findstr /v "key"') do set CERTFILE=%%f
for /f %%f in ('dir /b /o-d *.pem ^| findstr "%IP%" ^| findstr "key"') do set CERTKEY=%%f

if not defined CERTFILE (
    echo ERROR: Could not find certificate files.
    pause
    exit /b
)

echo Found certificates:
echo   Certificate: %CERTFILE%
echo   Key: %CERTKEY%
echo.

echo Creating startup scripts...
echo.

REM Create start_https_dev.bat
echo @echo off > start_https_dev.bat
echo echo Starting React with HTTPS... >> start_https_dev.bat
echo cd frontend >> start_https_dev.bat
echo set HTTPS=true >> start_https_dev.bat
echo set SSL_CRT_FILE=..\%CERTFILE% >> start_https_dev.bat
echo set SSL_KEY_FILE=..\%CERTKEY% >> start_https_dev.bat
echo set HOST=0.0.0.0 >> start_https_dev.bat
echo npm start >> start_https_dev.bat

echo Created start_https_dev.bat
echo.

echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Certificate files created:
echo   - %CERTFILE%
echo   - %CERTKEY%
echo.
echo Startup script created:
echo   - start_https_dev.bat
echo.
echo Next steps:
echo   1. Run start_windows.bat to start backend servers
echo   2. Run start_https_dev.bat to start React with HTTPS
echo   3. Access at: https://%IP%:3000
echo   4. Accept the security warning
echo.
echo Press any key to continue...
pause > nul

echo.
echo Do you want to start the backend servers now? (Y/N)
set /p START_SERVERS=

if /i "%START_SERVERS%"=="Y" (
    echo.
    echo Starting backend servers...
    call start_windows.bat
)

echo.
echo All done! Access your app at: https://%IP%:3000
echo.
pause





