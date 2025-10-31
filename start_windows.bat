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

echo Starting React frontend...
cd ..\frontend
start "React Frontend" cmd /k "npm start"
echo React frontend starting on http://localhost:3000
echo.

echo All servers are starting...
echo.
echo Access the application at: http://localhost:3000
echo.
echo Press any key to exit this script (servers will continue running)
pause > nul 