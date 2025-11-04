const express = require('express');
const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
const socketIo = require('socket.io');
const cors = require('cors');

const app = express();

// Check for SSL certificates
let server;
const certPath = path.resolve(__dirname, '..');

try {
  const certFiles = fs.existsSync(certPath) 
    ? fs.readdirSync(certPath).filter(f => f.endsWith('.pem') && !f.includes('-key'))
    : [];

  if (certFiles.length > 0 && process.env.USE_HTTPS !== 'false') {
    // Use HTTPS if certificate is found
    const certFile = certFiles[0];
    const keyFile = certFile.replace('.pem', '-key.pem');
    const certFilePath = path.join(certPath, certFile);
    const keyFilePath = path.join(certPath, keyFile);
    
    if (fs.existsSync(certFilePath) && fs.existsSync(keyFilePath)) {
      const options = {
        cert: fs.readFileSync(certFilePath),
        key: fs.readFileSync(keyFilePath)
      };
      server = https.createServer(options, app);
      console.log('🔒 Using HTTPS with certificate:', certFile);
    } else {
      server = http.createServer(app);
      console.log('⚠️  Certificate files not found, using HTTP');
    }
  } else {
    if (process.env.USE_HTTPS === 'false') {
      server = http.createServer(app);
      console.log('ℹ️  HTTPS disabled via environment variable, using HTTP');
    } else {
      server = http.createServer(app);
      console.log('⚠️  No SSL certificates found, using HTTP');
      console.log('💡 To enable HTTPS, run: generate_certs.bat');
      console.log('💡 Or set USE_HTTPS=false to suppress this warning');
    }
  }
} catch (error) {
  server = http.createServer(app);
  console.log('⚠️  Error checking for certificates, using HTTP:', error.message);
}
const io = socketIo(server, {
  cors: {
    origin: true, // Allow all origins in development
    methods: ["GET", "POST"],
    credentials: true
  }
});

// Update CORS middleware to allow network access
app.use(cors({
  origin: true, // Allow all origins in development
  credentials: true
}));
app.use(express.json());

// Store connected users
const connectedUsers = new Map();
const rooms = new Map();

io.on('connection', (socket) => {
  console.log('User connected:', socket.id);

  // Join room for gesture sharing
  socket.on('join_room', (data) => {
    const { username } = data;
    const roomId = 'gesture_room';
    
    socket.join(roomId);
    connectedUsers.set(socket.id, { username, roomId });
    
    if (!rooms.has(roomId)) {
      rooms.set(roomId, new Set());
    }
    rooms.get(roomId).add(socket.id);
    
    console.log(`${username} joined room ${roomId}`);
    
    // Notify others in the room
    socket.to(roomId).emit('user_joined', { username, socketId: socket.id });
  });

  // Share gesture with other devices
  socket.on('share_gesture', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`Gesture shared by ${user.username}:`, data.text);
      
      // Broadcast to all other users in the same room
      socket.to(user.roomId).emit('gesture_received', {
        ...data,
        sender: user.username,
        senderId: socket.id
      });
    }
  });

  // Share real-time translation
  socket.on('share_realtime_translation', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`Real-time translation by ${user.username}:`, data.translation);
      
      // Broadcast to all other users in the same room
      socket.to(user.roomId).emit('realtime_translation_received', {
        ...data,
        sender: user.username,
        senderId: socket.id
      });
    }
  });

  // Handle GIF sharing
  socket.on('send-gifs', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`GIFs sent by ${user.username}:`, data.originalText);
      
      // Broadcast to all other users in the same room
      socket.to(user.roomId).emit('receive-gifs', {
        gifs: data.gifs,
        originalText: data.originalText,
        sender: user.username,
        senderId: socket.id
      });
    }
  });

  // Handle ASL alphabet sharing
  socket.on('send-alphabet', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`ASL alphabet sent by ${user.username}:`, data.originalText);
      socket.to(user.roomId).emit('receive-alphabet', {
        alphabet: data.alphabet,
        originalText: data.originalText,
        sender: user.username,
        senderId: socket.id
      });
    }
  });

  // Handle text messages
  socket.on('text_message', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`Text message from ${user.username}: ${data.message}`);
      console.log(`Sending to room: ${user.roomId}`);
      console.log(`Users in room:`, Array.from(rooms.get(user.roomId) || []));
      
      socket.to(user.roomId).emit('text_message', {
        message: data.message,
        sender: user.username,
        timestamp: new Date()
      });
      
      console.log(`Text message sent to room ${user.roomId}`);
    } else {
      console.log(`User not found for socket ${socket.id}`);
    }
  });

  // Handle GIF navigation commands
  socket.on('gif-navigation', (data) => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      console.log(`GIF navigation by ${user.username}:`, data.action);
      
      // Broadcast navigation commands to other users in the same room
      socket.to(user.roomId).emit('gif-navigation', {
        action: data.action,
        sender: user.username,
        senderId: socket.id
      });
    }
  });

  // ===== WebRTC signaling =====
  socket.on('webrtc_join', (data = {}) => {
    const username = data.username || `user_${socket.id.slice(0,5)}`;
    const roomId = 'webrtc_room';
    socket.join(roomId);
    connectedUsers.set(socket.id, { username, roomId });
    if (!rooms.has(roomId)) rooms.set(roomId, new Set());
    rooms.get(roomId).add(socket.id);
    console.log(`[WEBRTC] ${username} joined ${roomId}`);
    socket.to(roomId).emit('webrtc_peer_joined', { socketId: socket.id, username });
  });

  socket.on('webrtc_offer', (data = {}) => {
    const { to, sdp } = data;
    if (!to || !sdp) return;
    io.to(to).emit('webrtc_offer', { from: socket.id, sdp });
  });

  socket.on('webrtc_answer', (data = {}) => {
    const { to, sdp } = data;
    if (!to || !sdp) return;
    io.to(to).emit('webrtc_answer', { from: socket.id, sdp });
  });

  socket.on('webrtc_ice_candidate', (data = {}) => {
    const { to, candidate } = data;
    if (!to || !candidate) return;
    io.to(to).emit('webrtc_ice_candidate', { from: socket.id, candidate });
  });

  // Leave room
  socket.on('leave_room', () => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      const roomId = user.roomId;
      socket.leave(roomId);
      
      if (rooms.has(roomId)) {
        rooms.get(roomId).delete(socket.id);
        if (rooms.get(roomId).size === 0) {
          rooms.delete(roomId);
        }
      }
      
      console.log(`${user.username} left room ${roomId}`);
      socket.to(roomId).emit('user_left', { username: user.username, socketId: socket.id });
    }
  });

  // Handle disconnection
  socket.on('disconnect', () => {
    const user = connectedUsers.get(socket.id);
    if (user) {
      const roomId = user.roomId;
      
      if (rooms.has(roomId)) {
        rooms.get(roomId).delete(socket.id);
        if (rooms.get(roomId).size === 0) {
          rooms.delete(roomId);
        }
      }
      
      console.log(`${user.username} disconnected`);
      socket.to(roomId).emit('user_disconnected', { username: user.username, socketId: socket.id });
    }
    
    connectedUsers.delete(socket.id);
  });
});

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ 
    status: 'OK', 
    connectedUsers: connectedUsers.size,
    activeRooms: rooms.size
  });
});

// Get connected users
app.get('/users', (req, res) => {
  const users = Array.from(connectedUsers.values());
  res.json({ users });
});

const PORT = process.env.PORT || 3001;
const protocol = server instanceof https.Server ? 'https' : 'http';

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Real-time gesture sharing server running on port ${PORT}`);
  console.log(`Health check: ${protocol}://localhost:${PORT}/health`);
  console.log(`🌐 Server accessible from network at ${protocol}://YOUR_IP:${PORT}`);
});