@echo off
echo Starting Enhanced Sign Language Translator...
echo.

echo Installing backend dependencies...
cd backend
pip install -r requirements.txt
echo.

echo Installing frontend dependencies...
cd ..\frontend
npm install
echo.

echo Starting Enhanced Flask backend server...
cd ..\backend
start "Enhanced Flask Backend" cmd /k "python enhanced_app.py"
echo Enhanced Flask backend started on http://localhost:5000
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

echo Running demo to test functionality...
cd ..\backend
python demo_text_to_gif.py
echo.

echo All servers are starting...
echo.
echo 🌟 Enhanced Sign Language Translator Features:
echo    ✅ Real-time sign language recognition
echo    ✅ Text-to-GIF conversion
echo    ✅ Machine learning model training
echo    ✅ Video-based and landmark-based detection
echo    ✅ ISL grammar support
echo.
echo Access the enhanced application at: http://localhost:5000
echo Access the original frontend at: http://localhost:3000
echo.
echo Press any key to exit this script (servers will continue running)
pause > nul 