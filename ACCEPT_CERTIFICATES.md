# Accepting SSL Certificates - Quick Fix

Your servers are now using HTTPS, but your browser doesn't trust the self-signed certificates yet.

## Quick Solution

Before the app will work, you need to accept the certificates in your browser:

### Step 1: Accept the Node.js Server Certificate

1. Open a new tab in your browser
2. Go to: **https://localhost:3001/health**
3. You'll see a security warning
4. Click **"Advanced"** → **"Proceed to localhost (unsafe)"**
5. You should see: `{"status":"OK",...}`

### Step 2: Accept the Flask Server Certificate

1. Open another new tab
2. Go to: **https://localhost:5000/**
3. You'll see another security warning
4. Click **"Advanced"** → **"Proceed to localhost (unsafe)"**
5. You should see: `"Sign Language Translator Server is running!"`

### Step 3: Refresh Your App

1. Go back to your app: **https://localhost:3000**
2. Hard refresh: Press `Ctrl+Shift+R` (or `Ctrl+F5`)
3. The `ERR_CERT_AUTHORITY_INVALID` errors should be gone!

## Why This Happens

Self-signed certificates aren't trusted by browsers by default. Once you accept them manually, your browser will trust them for all future connections.

## Alternative: Use mkcert (Recommended for Development)

If you want certificates that are automatically trusted:

1. Install mkcert: `choco install mkcert` (or download from GitHub)
2. Run as Administrator: `mkcert -install`
3. Delete the current certificates
4. Run: `generate_certs.bat` (it will use mkcert if available)

This creates certificates that browsers automatically trust!




