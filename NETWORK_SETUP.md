# Network Setup Guide

This guide will help you access the Sign Language Translator from another device on the same network.

## Quick Start

### For HTTP Access (No Camera)
1. **Start the servers** by running:
   ```bash
   start_windows.bat
   ```

2. **Find your computer's IP address** - it will be displayed in the startup script output.

3. **On your other device**:
   - Make sure it's connected to the same WiFi/LAN as your computer
   - Open a web browser
   - Navigate to: `http://YOUR_COMPUTER_IP:3000`

### For HTTPS Access (Camera Enabled)
**IMPORTANT**: Camera requires HTTPS! Follow these steps:

1. **Run the HTTPS setup**:
   ```bash
   setup_https_auto.bat
   ```
   This will create SSL certificates for your IP address.

2. **Start the servers**:
   - Run `start_windows.bat` normally (for Flask and Node.js)
   - Run `start_https_dev.bat` (created by setup script) for React with HTTPS

3. **Access from another device**:
   - Navigate to: `https://YOUR_COMPUTER_IP:3000`
   - Accept the security warning (click Advanced → Proceed)
   - Camera will now work! ✅

For detailed HTTPS setup instructions, see **HTTPS_SETUP_GUIDE.md**

## Configuration Details

### What's Been Changed

1. **Frontend Configuration** (`frontend/src/config.js`):
   - Automatically detects whether you're accessing via localhost or network IP
   - Dynamically sets API endpoints based on the current host

2. **Backend Servers**:
   - **React Frontend**: Configured to bind to `0.0.0.0` on port 3000 ✅
   - **Flask Server**: Now bound to `0.0.0.0` on port 5000 ✅
   - **Node.js Server**: Now bound to `0.0.0.0` on port 3001 ✅
   - **CORS**: Configured to allow network access ✅

3. **API Endpoints**:
   - All hardcoded `localhost` URLs replaced with dynamic configuration
   - Automatically uses the correct hostname based on how the app is accessed

## Firewall Configuration

If you can't access the app from another device, you may need to allow the ports through Windows Firewall:

1. Open **Windows Defender Firewall**
2. Click **Advanced Settings**
3. Click **Inbound Rules** → **New Rule**
4. Add rules for:
   - **Port 3000** (React frontend)
   - **Port 5000** (Flask API)
   - **Port 3001** (Socket.IO)

Or temporarily disable the firewall for testing (not recommended for production).

## Security Notes

- The configuration currently allows all origins (development mode)
- For production, restrict CORS to specific domains
- The Flask app is running in debug mode

## Troubleshooting

### Can't access from another device?

1. **Check IP Address**: Make sure you're using the correct local IP (usually 192.168.x.x or 10.0.x.x)
2. **Check Firewall**: Windows Firewall may be blocking the connections
3. **Check Network**: Both devices must be on the same network (same router)
4. **Check Servers**: Make sure all servers are running successfully

### Camera Access from Network Devices

**IMPORTANT**: Camera access requires HTTPS when accessing from another device over the network.

- **Accessing from localhost**: Camera works with HTTP ✅
- **Accessing from another device via HTTP**: Camera does NOT work ❌ (browser security restriction)
- **Accessing from another device via HTTPS**: Camera works ✅

**Options**:
1. **Setup HTTPS** (recommended for production):
   - Use a reverse proxy like nginx with SSL certificates
   - Or use a tool like mkcert for local development with HTTPS
   
2. **Use localhost only**:
   - Access the app only from the same computer where servers are running
   - Open `http://localhost:3000` in the browser

3. **Use without camera**:
   - Network access will work for messaging and other features
   - Camera-dependent features will be disabled
   - You'll see a clear error message explaining the limitation

### Camera permissions on mobile devices

- Make sure to allow camera permissions when prompted
- HTTPS is REQUIRED for camera access on mobile devices
- For best mobile support with camera, use HTTPS with Chrome or Firefox

## Testing

To test if everything is working:

1. **On your computer**: Open `http://localhost:3000`
   - Camera should work ✅
   - All features should work ✅

2. **On another device via HTTP**: Open `http://YOUR_IP:3000`
   - Camera will NOT work ❌ (shows error message)
   - Messaging and non-camera features should work ✅
   - App remains functional for communication features

3. **On another device via HTTPS**: Open `https://YOUR_IP:3000` (after setting up HTTPS)
   - Camera should work ✅
   - All features should work ✅

## Setting Up HTTPS for Camera Access

To enable camera access from network devices, you need HTTPS. Here's a quick setup:

### Option 1: mkcert (Recommended for Development)

```bash
# Install mkcert (if not already installed)
choco install mkcert  # Windows with Chocolatey
# or download from https://github.com/FiloSottile/mkcert/releases

# Create local CA
mkcert -install

# Generate certificate for your IP
mkcert 192.168.0.175

# This creates 192.168.0.175.pem and 192.168.0.175-key.pem
```

### Option 2: Self-Signed Certificate with Node.js

Use a tool like `http-server` with HTTPS:
```bash
npm install -g http-server
http-server -S -p 3000 --cert /path/to/cert.pem --key /path/to/key.pem
```

### Option 3: nginx Reverse Proxy

Set up nginx to proxy HTTP to HTTPS with SSL certificates.

## Next Steps

For production deployment, consider:
- Setting up SSL/HTTPS with valid certificates
- Using a proper domain name
- Configuring environment-based settings
- Implementing proper authentication
- Using a reverse proxy (nginx)

