# HTTPS Setup Guide for Camera Access

To enable camera access from another device on your network, you need to set up HTTPS. This guide uses `mkcert` which is the easiest and most reliable method.

## Quick Setup with mkcert

### Step 1: Install mkcert

**Windows:**
1. Download mkcert from: https://github.com/FiloSottile/mkcert/releases
2. Download `mkcert-v1.4.4-windows-amd64.exe` (or latest version)
3. Rename it to `mkcert.exe` and place it in a folder that's in your PATH
   - Or just place it in `C:\Windows\System32\`

**Alternative - Using Chocolatey:**
```bash
choco install mkcert
```

### Step 2: Install the Certificate Authority

Open PowerShell or Command Prompt as Administrator and run:
```bash
mkcert -install
```

This will ask you to confirm. Type `y` and press Enter.

### Step 3: Generate Certificates

Get your IP address (it will be shown when you run the start script), then:

```bash
# Generate certificate for your IP and localhost
mkcert 192.168.0.175 localhost 127.0.0.1
```

Replace `192.168.0.175` with YOUR actual IP address.

This will create two files:
- `192.168.0.175+2.pem` (certificate)
- `192.168.0.175+2-key.pem` (private key)

**Important:** Move these files to the project root directory!

### Step 4: Update start_windows.bat

I've created a modified startup script. Look for `start_https_windows.bat` or update your existing startup script to use HTTPS.

### Step 5: Start the Servers

Run the HTTPS startup script or use these commands manually:

```bash
# In frontend directory
set HTTPS=true
set SSL_CRT_FILE=..\192.168.0.175+2.pem
set SSL_KEY_FILE=..\192.168.0.175+2-key.pem
set HOST=0.0.0.0
npm start
```

### Step 6: Access from Another Device

1. On your computer, get your IP address from the startup output
2. On another device on the same network, open: `https://YOUR_IP:3000`
3. You'll see a security warning (this is normal for self-signed certificates)
4. Click "Advanced" → "Proceed to [site] (unsafe)" or similar
5. Camera should now work! ✅

## Alternative: Automatic Setup Script

If you want an automated setup, run:
```bash
setup_https_auto.bat
```

This will:
1. Check if mkcert is installed
2. Get your IP address automatically
3. Generate certificates with the right names
4. Update configuration files
5. Start all servers with HTTPS

## Troubleshooting

### "mkcert: command not found"
- Make sure mkcert is in your PATH
- Or use the full path: `C:\path\to\mkcert.exe -install`

### Certificate not working
- Make sure the IP address in the certificate matches your current IP
- If your IP changes, regenerate the certificate
- Make sure you installed the CA with `mkcert -install`

### Still see security warnings
- This is normal for self-signed certificates
- Accept the exception in your browser
- The certificate is trusted by mkcert's CA, so it's safe for development

### Camera still not working
- Make sure you're accessing via HTTPS (https://, not http://)
- Check browser console for errors
- Make sure camera permissions are granted in browser settings

## Backend Servers Still Need HTTPS

Currently, the React frontend runs on HTTPS, but the Flask and Node.js backends still use HTTP. For full security:

1. **Flask** - Add SSL support to Flask (or use a reverse proxy)
2. **Node.js** - Add HTTPS support to the Socket.IO server

For development, this usually works fine because:
- Browsers allow mixed content on localhost
- The main requirement (HTTPS frontend) is met for camera access

## Production Deployment

For production, use proper SSL certificates from Let's Encrypt or another CA, and configure all servers to use HTTPS.





