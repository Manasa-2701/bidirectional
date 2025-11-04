# Quick HTTPS Setup - Manual Instructions

Since automated setup requires administrator privileges, follow these simple manual steps:

## Option 1: Download and Install mkcert Manually (Recommended)

### Step 1: Install mkcert
1. Go to: https://github.com/FiloSottile/mkcert/releases
2. Download: `mkcert-v1.4.4-windows-amd64.exe`
3. Rename it to: `mkcert.exe`
4. Move it to: `C:\Windows\System32\` (requires admin rights) or any folder in your PATH

### Step 2: Install Certificate Authority
Open **PowerShell or Command Prompt as Administrator**:
```bash
mkcert -install
```
Type `y` when asked to confirm.

### Step 3: Get Your IP Address
Run this command in a regular command prompt:
```bash
ipconfig | findstr "IPv4 Address"
```
You'll see something like: `192.168.0.175`

### Step 4: Generate Certificates
```bash
mkcert 192.168.0.175 localhost 127.0.0.1
```
Replace `192.168.0.175` with YOUR IP address.

This creates two files:
- `192.168.0.175+2.pem` (certificate)
- `192.168.0.175+2-key.pem` (private key)

### Step 5: Create Startup Script
Create a file called `start_https_dev.bat` with this content:
```batch
@echo off
cd frontend
set HTTPS=true
set SSL_CRT_FILE=..\192.168.0.175+2.pem
set SSL_KEY_FILE=..\192.168.0.175+2-key.pem
set HOST=0.0.0.0
npm start
```
**Replace `192.168.0.175+2` with YOUR actual certificate filenames!**

### Step 6: Start the Servers

**Terminal 1 - Backend Servers:**
```bash
start_windows.bat
```

**Terminal 2 - React HTTPS:**
```bash
start_https_dev.bat
```

### Step 7: Access the App
On another device, open: `https://YOUR_IP:3000`
- Accept the security warning
- Click "Advanced" then "Proceed to site"
- Camera should now work! ✅

---

## Option 2: Use react-scripts Built-in HTTPS (Easier, No Certificate Needed!)

React has a built-in HTTPS feature that generates certificates automatically!

### Step 1: Update package.json

In `frontend/package.json`, change the start script:
```json
"scripts": {
  "start": "set HTTPS=true&&set HOST=0.0.0.0&&react-scripts start",
  "build": "react-scripts build",
  "test": "react-scripts test",
  "eject": "react-scripts eject"
}
```

Or in `frontend/.env` file, add:
```
HTTPS=true
HOST=0.0.0.0
PORT=3000
```

### Step 2: Start the Servers

**Terminal 1 - Backend:**
```bash
start_windows.bat
```

**Terminal 2 - React:**
```bash
cd frontend
npm start
```

### Step 3: Accept the Certificate
The first time you access https://localhost:3000, you'll get a security warning.
- Click "Advanced"
- Click "Proceed to localhost (unsafe)"
- This adds the certificate to your browser's trust store

### Step 4: Access from Another Device
On another device:
1. Access: `https://YOUR_IP:3000`
2. You'll get a security warning
3. Click "Advanced" → "Proceed to site"
4. Camera should work! ✅

---

## Option 3: Use npm module to create .env automatically

I can create a simple Node.js script that sets up HTTPS automatically. Would you like me to create that?

---

## Troubleshooting

### "Certificate is not trusted"
- Accept it in your browser (Advanced → Proceed)
- The certificate is safe for development

### "Connection refused"
- Make sure the React server started successfully
- Check firewall settings
- Try with `https://localhost:3000` first

### "This site can't be reached"
- Make sure HOST=0.0.0.0 is set
- Check that your IP hasn't changed
- Verify firewall allows port 3000

### Still having issues?
Try Option 2 (built-in HTTPS) - it's the easiest!





