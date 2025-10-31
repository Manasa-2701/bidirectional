@echo off
echo Starting Sign Language Translator...
echo.

echo Installing dependencies...
cd backend
pip install -r requirements.txt
cd ..

cd frontend
npm install
cd ..

echo.
echo Starting servers...
echo.

echo Starting Flask backend...
start "Flask Backend" cmd /k "cd backend && python app.py"

echo Starting Node.js signaling server...
start "Node.js Server" cmd /k "node server.js"

echo Starting React frontend...
start "React Frontend" cmd /k "cd frontend && npm start"

echo.
echo All servers are starting...
echo.
echo Flask Backend: http://localhost:5000
echo React Frontend: http://localhost:3000
echo.
echo Please wait for all servers to start completely.
echo Then open http://localhost:3000 in your browser.
echo.
echo Login credentials: admin / password
echo.
pause 