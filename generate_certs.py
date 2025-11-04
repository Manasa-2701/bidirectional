#!/usr/bin/env python3
"""
Generate self-signed SSL certificates for HTTPS development
"""

import os
import sys
import subprocess
import socket
from pathlib import Path

try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from datetime import datetime, timedelta
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

def get_local_ip():
    """Get the local IP address"""
    try:
        # Connect to a dummy address to get local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def generate_certs_with_crypto(hosts):
    """Generate certificates using cryptography library"""
    print("Generating SSL certificates using cryptography library...")
    print(f"   Hosts: {', '.join(hosts)}")
    
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    
    # Create certificate
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Development"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Local"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Sign Language Translator"),
        x509.NameAttribute(NameOID.COMMON_NAME, hosts[0]),
    ])
    
    # Add Subject Alternative Names
    import ipaddress
    san_list = []
    for host in hosts:
        try:
            # Try to parse as IP address
            ip = ipaddress.IPv4Address(host)
            san_list.append(x509.IPAddress(ip))
        except ValueError:
            # If not an IP, treat as DNS name
            san_list.append(x509.DNSName(host))
    
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        private_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.utcnow()
    ).not_valid_after(
        datetime.utcnow() + timedelta(days=365)
    ).add_extension(
        x509.SubjectAlternativeName(san_list),
        critical=False,
    ).sign(private_key, hashes.SHA256())
    
    # Serialize private key
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    # Serialize certificate
    cert_pem = cert.public_bytes(encoding=serialization.Encoding.PEM)
    
    return cert_pem, private_pem

def generate_certs_with_openssl(hosts):
    """Generate certificates using OpenSSL (fallback)"""
    print("Generating SSL certificates using OpenSSL...")
    print(f"   Hosts: {', '.join(hosts)}")
    
    project_root = Path(__file__).parent
    cert_file = project_root / f"{hosts[0]}+{len(hosts)}.pem"
    key_file = project_root / f"{hosts[0]}+{len(hosts)}-key.pem"
    
    # Create OpenSSL config
    config_content = f"""
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = US
ST = Development
L = Local
O = Sign Language Translator
CN = {hosts[0]}

[v3_req]
keyUsage = keyEncipherment, dataEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
"""
    for i, host in enumerate(hosts, 1):
        if host.replace('.', '').isdigit():
            config_content += f"IP.{i} = {host}\n"
        else:
            config_content += f"DNS.{i} = {host}\n"
    
    config_file = project_root / "openssl.conf"
    config_file.write_text(config_content)
    
    try:
        # Generate private key
        subprocess.run([
            "openssl", "genrsa", "-out", str(key_file), "2048"
        ], check=True, capture_output=True)
        
        # Generate certificate signing request
        csr_file = project_root / "cert.csr"
        subprocess.run([
            "openssl", "req", "-new", "-key", str(key_file),
            "-out", str(csr_file), "-config", str(config_file)
        ], check=True, capture_output=True)
        
        # Generate self-signed certificate
        subprocess.run([
            "openssl", "x509", "-req", "-days", "365",
            "-in", str(csr_file), "-signkey", str(key_file),
            "-out", str(cert_file), "-extensions", "v3_req",
            "-extfile", str(config_file)
        ], check=True, capture_output=True)
        
        # Cleanup
        csr_file.unlink(missing_ok=True)
        config_file.unlink(missing_ok=True)
        
        return cert_file.read_bytes(), key_file.read_bytes()
    except Exception as e:
        print(f"ERROR: Error using OpenSSL: {e}")
        raise

def main():
    # Set UTF-8 encoding for Windows console
    import sys
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except:
            pass
    
    print("=" * 50)
    print("SSL Certificate Generator for HTTPS")
    print("=" * 50)
    print()
    
    # Get IP address
    ip = get_local_ip()
    hosts = [ip, "localhost", "127.0.0.1"]
    
    print(f"Detected IP address: {ip}")
    print()
    
    project_root = Path(__file__).parent
    cert_file = project_root / f"{ip}+{len(hosts)}.pem"
    key_file = project_root / f"{ip}+{len(hosts)}-key.pem"
    
    # Check if certificates already exist
    if cert_file.exists() and key_file.exists():
        print(f"WARNING: Certificates already exist:")
        print(f"   - {cert_file.name}")
        print(f"   - {key_file.name}")
        response = input("\nRegenerate? (y/n): ").lower()
        if response != 'y':
            print("Skipping certificate generation.")
            return
        cert_file.unlink()
        key_file.unlink()
    
    try:
        if HAS_CRYPTO:
            cert_pem, key_pem = generate_certs_with_crypto(hosts)
        else:
            try:
                cert_pem, key_pem = generate_certs_with_openssl(hosts)
            except FileNotFoundError:
                print("\nERROR: Neither cryptography nor OpenSSL is available!")
                print()
                print("Please install one of the following:")
                print("  1. Install cryptography: pip install cryptography")
                print("  2. Install OpenSSL and ensure it's in PATH")
                print("  3. Install mkcert: choco install mkcert")
                sys.exit(1)
        
        # Save certificates
        cert_file.write_bytes(cert_pem)
        key_file.write_bytes(key_pem)
        
        print()
        print("=" * 50)
        print("SUCCESS: Certificates generated successfully!")
        print("=" * 50)
        print()
        print(f"Certificate files created in project root:")
        print(f"   - {cert_file.name} (certificate)")
        print(f"   - {key_file.name} (private key)")
        print()
        print("The backend servers will automatically use HTTPS on next restart!")
        print()
        print("Next steps:")
        print("  1. Restart all servers using: start_windows.bat")
        print("  2. Access the app at: https://localhost:3000")
        print("  3. Accept the certificate warning (first time only)")
        print("  4. Camera will work!")
        print()
        
    except Exception as e:
        print(f"\nERROR: Failed to generate certificates: {e}")
        print()
        print("Troubleshooting:")
        if not HAS_CRYPTO:
            print("  1. Install cryptography: pip install cryptography")
        print("  2. Or install OpenSSL and ensure it's in PATH")
        print("  3. Or use mkcert: choco install mkcert")
        sys.exit(1)

if __name__ == "__main__":
    main()

