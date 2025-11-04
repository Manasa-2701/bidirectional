@echo off
echo Starting Sign Language Translator in HTTP mode (Development)...
echo This mode avoids mixed content issues when backends don't have certificates.
echo.
echo ==========================================
echo ⚠️  DEVELOPMENT MODE - HTTP ONLY
echo ==========================================
echo For production/camera access from network, use HTTPS with certificates.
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

echo Starting React frontend in HTTP mode...
cd ..\frontend
start "React Frontend" cmd /k "set HTTPS=false && set HOST=0.0.0.0 && npm start"
echo React frontend starting on http://localhost:3000
echo.

echo All servers are starting...
echo.
echo Access the application at: http://localhost:3000
echo.
echo Note: Camera may not work when accessing from network devices via HTTP.
echo For full camera support, generate certificates and use HTTPS mode.
echo.
echo Getting your network IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do set IP=%%a
set IP=%IP:~1%
echo.
echo Network access: http://%IP%:3000
echo.
echo Press any key to exit this script (servers will continue running)
pause > nul




