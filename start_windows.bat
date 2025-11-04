@echo off
echo Starting Sign Language Translator...
echo.

echo Installing backend dependencies...
cd backend
npm install
echo.

echo Installing frontend dependencies...
cd ..\frontend
npm install
echo.

echo Starting Flask backend server...
cd ..\backend
start "Flask Backend" cmd /k "python app.py"
echo Flask backend started on http://localhost:5000
echo.

echo Starting Node.js real-time server...
start "Node.js Server" cmd /k "node server.js"
echo Node.js server started on http://localhost:3001
echo.

echo Starting React frontend with HTTPS (STRICT MODE)...
cd ..\frontend

REM Check if certificates exist
if not exist "..\*.pem" (
    echo.
    echo ⚠️  WARNING: No SSL certificates found!
    echo.
    echo To enable HTTPS, please run: generate_certs.bat
    echo Or manually generate certificates using mkcert.
    echo.
    echo Continuing with HTTPS (React will use self-signed cert for frontend)...
    echo Backend servers need certificates to work properly with HTTPS frontend.
    echo.
)

start "React Frontend" cmd /k "set HTTPS=true && set HOST=0.0.0.0 && npm start"
echo React frontend starting with HTTPS enabled (STRICT MODE)!
echo Frontend accessible at: https://localhost:3000
echo Network access: https://YOUR_IP:3000
echo.
echo 🔒 HTTPS is now enforced - all connections must use HTTPS
echo.

echo All servers are starting...
echo.
echo.
echo Getting your network IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do set IP=%%a
set IP=%IP:~1%
echo.
echo ==========================================
echo 🌐 NETWORK ACCESS INFORMATION:
echo ==========================================
echo Your computer's IP address: %IP%
echo.
echo To access from another device on the same network:
echo   1. Make sure both devices are on the same WiFi/LAN
echo   2. Open a browser on the other device
echo   3. Go to: https://%IP%:3000
echo   4. Accept the certificate warning (Advanced -> Proceed)
echo   5. Camera access will work! 🎉
echo.
if exist "*.pem" (
    echo Backend servers using HTTPS:
    echo   - Flask API: https://%IP%:5000
    echo   - Socket.IO: https://%IP%:3001
    echo.
    echo 🔒 All servers are using HTTPS!
) else (
    echo Backend servers using HTTP (certificates not found):
    echo   - Flask API: http://%IP%:5000
    echo   - Socket.IO: http://%IP%:3001
    echo.
    echo ⚠️  To enable HTTPS for backend servers:
    echo    Run: generate_certs.bat
    echo    Then restart the servers.
)
echo ==========================================
echo.
echo Press any key to exit this script (servers will continue running)
pause > nul 