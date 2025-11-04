@echo off
echo ==========================================
echo Automatic HTTPS Setup for Camera Access
echo ==========================================
echo.

REM Check if mkcert is installed
where mkcert >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: mkcert is not installed.
    echo.
    echo Please install mkcert first:
    echo   1. Download from: https://github.com/FiloSottile/mkcert/releases
    echo   2. Save mkcert.exe to a folder in your PATH
    echo   3. Or install via: choco install mkcert
    echo.
    echo Then run this script again.
    echo.
    pause
    exit /b
)

echo mkcert found! Continuing...
echo.

echo Getting your network IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do set IP=%%a
set IP=%IP:~1%
echo Your IP address is: %IP%
echo.

echo Checking if CA is installed...
mkcert -CAROOT >nul 2>nul
if %errorlevel% neq 0 (
    echo Installing Certificate Authority (need admin rights)...
    echo This will ask for confirmation - type Y and press Enter
    mkcert -install
    if %errorlevel% neq 0 (
        echo Failed to install CA. Please run this script as Administrator.
        pause
        exit /b
    )
    echo CA installed successfully!
) else (
    echo CA is already installed.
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

echo Certificates generated successfully!
echo.

echo Looking for certificate files...
dir /b | findstr /i "%IP%\+" > temp_cert.txt
set /p CERTFILE=<temp_cert.txt
del temp_cert.txt

echo Found certificate: %CERTFILE%
echo.

REM Extract the base name without extension for the key file
for %%F in ("%CERTFILE%") do set BASE_NAME=%%~nF
set CERTFILE_KEY=%BASE_NAME%-key.pem

echo Certificate files:
echo   Certificate: %CERTFILE%
echo   Key file: %CERTFILE_KEY%
echo.

echo Setting up environment variables...
echo.
echo Next, you'll need to start the React app with HTTPS.
echo.
echo I'll create a quick-start script for you...
echo.

echo @echo off > start_https_dev.bat
echo echo Starting React with HTTPS... >> start_https_dev.bat
echo cd frontend >> start_https_dev.bat
echo set HTTPS=true >> start_https_dev.bat
echo set SSL_CRT_FILE=..\%CERTFILE% >> start_https_dev.bat
echo set SSL_KEY_FILE=..\%CERTFILE_KEY% >> start_https_dev.bat
echo set HOST=0.0.0.0 >> start_https_dev.bat
echo npm start >> start_https_dev.bat

echo Creating start_https_dev.bat... Done!
echo.

echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Certificates created:
echo   - %CERTFILE%
echo   - %CERTFILE_KEY%
echo.
echo Next steps:
echo   1. Start the backend servers (run start_windows.bat normally)
echo   2. Start the React HTTPS server by running: start_https_dev.bat
echo   3. Access the app at: https://%IP%:3000
echo   4. Accept the security warning (click Advanced, then Proceed)
echo.
echo IMPORTANT: If your IP changes, run this script again to regenerate certificates.
echo.
pause

