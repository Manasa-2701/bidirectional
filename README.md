# 🤟 Sign Language Translator

A real-time sign language translation system that uses computer vision and machine learning to translate hand gestures into text. Built with React, Flask, MediaPipe, and WebRTC.

## ✨ Features

- **Real-time Hand Detection**: Uses MediaPipe for accurate hand landmark detection
- **Machine Learning Translation**: Random Forest classifier for sign language recognition
- **Video Call Integration**: WebRTC peer-to-peer video calls with Socket.IO signaling
- **Modern UI/UX**: Beautiful, responsive interface with real-time feedback
- **Translation History**: Track and copy previous translations
- **Authentication System**: Secure login with user management
- **Error Handling**: Comprehensive error handling and user feedback

## 🏗️ Architecture

```
sign-language-translator/
├── frontend/                 # React application
│   ├── src/
│   │   ├── App.js           # Main app with authentication
│   │   ├── VideoCall.js     # Video call & translation interface
│   │   ├── Login.js         # Authentication component
│   │   └── *.css           # Styling files
│   └── package.json         # React dependencies
├── backend/
│   ├── app.py              # Flask server (hand detection & translation)
│   ├── server.js           # Node.js server (video call signaling)
│   ├── sign_language_model.py # ML model for sign language recognition
│   └── requirements.txt    # Python dependencies
└── package.json            # Root dependencies
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 14+
- Webcam access
- Modern browser with WebRTC support

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd sign-language-translator
   ```

2. **Install Python dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Install Node.js dependencies**
   ```bash
   # Root dependencies
   npm install
   
   # Frontend dependencies
   cd frontend
   npm install
   ```

### Running the Application

1. **Start the Flask backend** (Terminal 1)
   ```bash
   cd backend
   python app.py
   ```
   The server will start on `http://localhost:5000`

2. **Start the Node.js signaling server** (Terminal 2)
   ```bash
   node server.js
   ```
   The signaling server will start on port 5000

3. **Start the React frontend** (Terminal 3)
   ```bash
   cd frontend
   npm start
   ```
   The app will open on `http://localhost:3000`

4. **Access the application**
   - Open `http://localhost:3000` in your browser
   - Login with credentials: `admin` / `password`
   - Allow camera access when prompted

### Access from Another Device (Network Access)

To access the app from another device on your network:

**Basic Setup (No Camera)**
1. Run `start_windows.bat` to start all servers
2. Access from another device at `http://YOUR_IP:3000`

**Camera Access Setup (Requires HTTPS)**
1. Run `setup_https_auto.bat` to create SSL certificates
2. Run `start_windows.bat` for backend servers
3. Run `start_https_dev.bat` for React with HTTPS
4. Access from another device at `https://YOUR_IP:3000`
5. Accept the security warning to enable camera

For detailed network and HTTPS setup, see:
- **NETWORK_SETUP.md** - Network access configuration
- **HTTPS_SETUP_GUIDE.md** - HTTPS setup for camera access

## 🎯 How to Use

### 1. Authentication
- Use the demo credentials: `admin` / `password`
- The system will remember your login session

### 2. Video Calls
- Your Peer ID is automatically generated
- Share your Peer ID with others to start video calls
- Enter another user's Peer ID to initiate a call

### 3. Sign Language Translation
- Click "Start Real-time Translation" to begin
- Show your hands to the camera
- The system will detect hand landmarks and translate them
- View translations in real-time with confidence scores
- Check the translation history for past results

### 4. Translation History
- All successful translations are saved automatically
- Copy translations to clipboard with one click
- Clear history when needed

## 🔧 Technical Details

### Backend Components

#### Flask Server (`app.py`)
- **Hand Detection**: MediaPipe integration for real-time hand landmark extraction
- **ML Model**: Random Forest classifier for sign language recognition
- **APIs**:
  - `GET /get_landmarks`: Get current hand landmarks
  - `POST /translate`: Translate provided landmarks
  - `POST /translate_realtime`: Real-time translation from webcam
  - `POST /train`: Train model with new data

#### Node.js Server (`server.js`)
- **WebRTC Signaling**: Manages peer connections for video calls
- **Socket.IO**: Real-time communication between peers
- **Room Management**: Supports multiple video call rooms

### Frontend Components

#### VideoCall Component
- **WebRTC Integration**: PeerJS for peer-to-peer video calls
- **Real-time Translation**: Continuous hand landmark processing
- **Translation History**: Persistent storage of translations
- **Error Handling**: Comprehensive error management

#### Authentication System
- **Login Component**: Secure authentication interface
- **Session Management**: User state persistence
- **Logout Functionality**: Secure session termination

### Machine Learning Model

#### Sign Language Model (`sign_language_model.py`)
- **Algorithm**: Random Forest Classifier
- **Features**: 21 hand landmarks × 3 coordinates (x, y, z)
- **Labels**: A-Z, SPACE, DELETE, NOTHING
- **Confidence**: Probability-based predictions
- **Training**: Support for model retraining with new data

## 🎨 UI/UX Features

- **Modern Design**: Gradient backgrounds with glassmorphism effects
- **Responsive Layout**: Works on desktop, tablet, and mobile
- **Real-time Feedback**: Live status indicators and error messages
- **Accessibility**: High contrast and readable typography
- **Smooth Animations**: Hover effects and transitions

## 🔒 Security Features

- **CORS Protection**: Cross-origin request handling
- **Input Validation**: Server-side data validation
- **Error Boundaries**: Graceful error handling
- **Secure Authentication**: Session-based user management

## 🚧 Development

### Adding New Features

1. **Backend APIs**: Add new routes in `app.py`
2. **Frontend Components**: Create new React components
3. **Styling**: Add CSS files for new components
4. **Testing**: Test on different devices and browsers

### Training the Model

1. **Collect Data**: Use the preprocessing script to prepare training data
2. **Train Model**: Use the `/train` API endpoint
3. **Validate**: Test with different hand gestures
4. **Deploy**: The model automatically saves and loads

### Customization

- **Styling**: Modify CSS files for different themes
- **Translation**: Update the model labels for different sign languages
- **Features**: Add new functionality through the modular architecture

## 🐛 Troubleshooting

### Common Issues

1. **Camera Access Denied**
   - Ensure browser permissions allow camera access
   - Check if another application is using the camera

2. **Translation Not Working**
   - Ensure good lighting conditions
   - Keep hands clearly visible to the camera
   - Check if the ML model is loaded properly

3. **Video Call Issues**
   - Verify both users have stable internet connections
   - Check if firewall is blocking WebRTC connections
   - Ensure both users are using compatible browsers

4. **Server Connection Errors**
   - Verify all servers are running on correct ports
   - Check if ports 3000 and 5000 are available
   - Ensure firewall allows local connections

### Debug Mode

- **Backend**: Flask runs in debug mode by default
- **Frontend**: Check browser console for JavaScript errors
- **Network**: Use browser dev tools to monitor API calls

## 📊 Performance

- **Real-time Processing**: ~1 second translation latency
- **Video Quality**: Adaptive quality based on connection
- **Memory Usage**: Efficient landmark processing
- **Scalability**: Modular architecture supports scaling

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **MediaPipe**: Google's hand detection technology
- **React**: Facebook's UI library
- **Flask**: Python web framework
- **Socket.IO**: Real-time communication
- **PeerJS**: WebRTC abstraction

---

**Made with ❤️ for the deaf and hard-of-hearing community**
