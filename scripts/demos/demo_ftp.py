#!/usr/bin/env python3
"""
FTP Honeypot Attack Demo
========================
Demonstrates FTP brute force and exploitation attacks.
"""
import asyncio
import random
import httpx
import argparse

API_URL = "http://localhost:8000"
DEFAULT_PORT = 21

# Common FTP credentials
FTP_CREDENTIALS = [
    ("anonymous", "anonymous"),
    ("anonymous", "guest@"),
    ("anonymous", ""),
    ("ftp", "ftp"),
    ("admin", "admin"),
    ("admin", "password"),
    ("admin", "12345"),
    ("root", "root"),
    ("root", "toor"),
    ("user", "user"),
    ("test", "test"),
    ("guest", "guest"),
    ("ftpuser", "ftpuser"),
    ("www-data", "www-data"),
    ("backup", "backup"),
]

# FTP commands used in attacks
FTP_RECON_COMMANDS = [
    "PWD",
    "LIST",
    "NLST",
    "STAT",
    "SYST",
    "FEAT",
    "HELP",
    "SITE HELP",
]

# Malicious FTP commands
FTP_EXPLOIT_COMMANDS = [
    "CWD /etc",
    "RETR /etc/passwd",
    "RETR /etc/shadow",
    "CWD /var/www/html",
    "STOR shell.php",
    "SITE EXEC id",
    "SITE CHMOD 777 shell.php",
    "DELE important_file.txt",
    "MKD backdoor",
    "RMD logs",
]

# Path traversal attempts
PATH_TRAVERSAL = [
    "CWD /../../../etc",
    "RETR /../../../etc/passwd",
    "RETR ..\\..\\..\\windows\\system32\\config\\sam",
    "CWD /../../../../root/.ssh",
    "RETR /../../../../root/.ssh/id_rsa",
]

FAKE_IPS = [
    "185.220.101.{}",
    "45.227.253.{}",
    "103.152.118.{}",
    "198.51.100.{}",
    "91.240.118.{}",
]


def random_ip():
    return random.choice(FAKE_IPS).format(random.randint(1, 254))


async def log_attack(port: int, source_ip: str, attack_type: str,
                     credentials: tuple = None, command: str = None, payload: str = None):
    """Log attack to API."""
    data = {
        "honeypot_port": port,
        "source_ip": source_ip,
        "source_port": random.randint(30000, 65000),
        "attack_type": attack_type,
        "protocol": "ftp",
    }
    if credentials:
        data["credentials"] = {"username": credentials[0], "password": credentials[1]}
    if command:
        data["command"] = command
    if payload:
        data["payload"] = payload

    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.post(f"{API_URL}/api/attacks/log", json=data)
        return response.status_code == 201


async def demo_anonymous_access(port: int):
    """Demonstrate anonymous FTP access attempt."""
    print(f"\n🔓 Anonymous FTP Access Demo (Port {port})")
    print("=" * 50)
    print("Simulating anonymous login attempts...\n")
    
    source_ip = random_ip()
    
    anon_creds = [
        ("anonymous", ""),
        ("anonymous", "anonymous"),
        ("anonymous", "guest@example.com"),
        ("ftp", "ftp"),
        ("ftp", ""),
    ]
    
    for creds in anon_creds:
        await log_attack(port, source_ip, "brute_force", credentials=creds)
        pass_display = creds[1] if creds[1] else "(empty)"
        print(f"  → {creds[0]}:{pass_display}")
        await asyncio.sleep(0.3)
    
    # Successful anonymous access
    await log_attack(port, source_ip, "authentication_success", 
                    credentials=("anonymous", ""))
    print(f"\n  ✓ Anonymous login successful!")
    
    print(f"\n✅ Demonstrated anonymous FTP access")


async def demo_brute_force(port: int, count: int = 12):
    """Demonstrate FTP brute force attack."""
    print(f"\n🔐 FTP Brute Force Demo (Port {port})")
    print("=" * 50)
    print("Simulating credential stuffing attack...\n")
    
    source_ip = random_ip()
    
    for i in range(count):
        creds = random.choice(FTP_CREDENTIALS)
        
        success = await log_attack(port, source_ip, "brute_force", credentials=creds)
        status = "✓" if success else "✗"
        pass_display = creds[1] if creds[1] else "(empty)"
        print(f"  {status} [{i+1:2d}/{count}] {source_ip:18s} → {creds[0]}:{pass_display}")
        await asyncio.sleep(random.uniform(0.2, 0.5))
    
    print(f"\n✅ Sent {count} brute force attempts")


async def demo_directory_traversal(port: int):
    """Demonstrate directory traversal attack."""
    print(f"\n📂 FTP Directory Traversal Demo (Port {port})")
    print("=" * 50)
    print("Simulating path traversal to access sensitive files...\n")
    
    source_ip = random_ip()
    print(f"  Attacker IP: {source_ip}\n")
    
    # Login first
    await log_attack(port, source_ip, "authentication_success", 
                    credentials=("anonymous", ""))
    print("  1️⃣  Logged in as anonymous\n")
    await asyncio.sleep(0.2)
    
    # Try path traversal
    print("  2️⃣  Attempting path traversal:")
    for cmd in PATH_TRAVERSAL:
        await log_attack(port, source_ip, "path_traversal", command=cmd)
        print(f"      → {cmd}")
        await asyncio.sleep(0.2)
    
    print(f"\n✅ Attempted {len(PATH_TRAVERSAL)} path traversal attacks")


async def demo_file_operations(port: int):
    """Demonstrate malicious file operations."""
    print(f"\n📁 FTP Malicious File Operations Demo (Port {port})")
    print("=" * 50)
    print("Simulating file theft and webshell upload...\n")
    
    source_ip = random_ip()
    print(f"  Attacker IP: {source_ip}\n")
    
    # Login
    await log_attack(port, source_ip, "authentication_success", 
                    credentials=("admin", "admin"))
    print("  1️⃣  Logged in as admin\n")
    await asyncio.sleep(0.2)
    
    # Reconnaissance
    print("  2️⃣  Listing directories:")
    recon_cmds = ["PWD", "LIST", "CWD /var/www/html", "LIST"]
    for cmd in recon_cmds:
        await log_attack(port, source_ip, "command_execution", command=cmd)
        print(f"      → {cmd}")
        await asyncio.sleep(0.2)
    
    # Webshell upload
    print("\n  3️⃣  Uploading webshell:")
    webshell = "<?php system($_GET['cmd']); ?>"
    await log_attack(port, source_ip, "malware_upload", 
                    command="STOR shell.php", payload=webshell)
    print(f"      → STOR shell.php")
    print(f"      → Payload: {webshell}")
    await asyncio.sleep(0.2)
    
    # Set permissions
    await log_attack(port, source_ip, "command_execution", 
                    command="SITE CHMOD 755 shell.php")
    print(f"      → SITE CHMOD 755 shell.php")
    
    print(f"\n✅ Demonstrated webshell upload via FTP")


async def demo_data_exfiltration(port: int):
    """Demonstrate data exfiltration via FTP."""
    print(f"\n📤 FTP Data Exfiltration Demo (Port {port})")
    print("=" * 50)
    print("Simulating sensitive data download...\n")
    
    source_ip = random_ip()
    print(f"  Attacker IP: {source_ip}\n")
    
    # Login
    await log_attack(port, source_ip, "authentication_success", 
                    credentials=("backup", "backup"))
    print("  1️⃣  Logged in as backup user\n")
    await asyncio.sleep(0.2)
    
    # Find sensitive files
    sensitive_files = [
        ("/backup", "database_dump.sql"),
        ("/backup", "users_export.csv"),
        ("/home/admin", ".bash_history"),
        ("/etc", "shadow"),
        ("/var/log", "auth.log"),
        ("/var/www/html", "config.php"),
    ]
    
    print("  2️⃣  Downloading sensitive files:")
    for directory, filename in sensitive_files:
        await log_attack(port, source_ip, "command_execution", 
                        command=f"CWD {directory}")
        await log_attack(port, source_ip, "data_exfiltration", 
                        command=f"RETR {filename}")
        print(f"      📥 {directory}/{filename}")
        await asyncio.sleep(0.2)
    
    print(f"\n✅ Demonstrated data exfiltration via FTP")


async def demo_bounce_attack(port: int):
    """Demonstrate FTP bounce attack."""
    print(f"\n🔄 FTP Bounce Attack Demo (Port {port})")
    print("=" * 50)
    print("Simulating FTP bounce/port scanning attack...\n")
    
    source_ip = random_ip()
    print(f"  Attacker IP: {source_ip}")
    print("  Target: Internal network scan via FTP bounce\n")
    
    # Login
    await log_attack(port, source_ip, "authentication_success", 
                    credentials=("anonymous", ""))
    print("  1️⃣  Connected to FTP server\n")
    await asyncio.sleep(0.2)
    
    # PORT command abuse for scanning
    internal_targets = [
        ("192.168.1.1", 22, "SSH"),
        ("192.168.1.1", 80, "HTTP"),
        ("192.168.1.1", 3306, "MySQL"),
        ("192.168.1.10", 445, "SMB"),
        ("192.168.1.20", 1433, "MSSQL"),
    ]
    
    print("  2️⃣  Scanning internal network via PORT command:")
    for ip, port_num, service in internal_targets:
        # Convert IP and port to FTP PORT format
        port_hi = port_num // 256
        port_lo = port_num % 256
        port_cmd = f"PORT {ip.replace('.', ',')},{port_hi},{port_lo}"
        
        await log_attack(port, source_ip, "ftp_bounce", command=port_cmd)
        print(f"      🎯 Scanning {ip}:{port_num} ({service})")
        await asyncio.sleep(0.2)
    
    print(f"\n✅ Demonstrated FTP bounce attack for internal scanning")


async def main():
    parser = argparse.ArgumentParser(description="FTP Honeypot Attack Demo")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="FTP honeypot port")
    parser.add_argument("--demo", choices=["anon", "brute", "traverse", "files", "exfil", "bounce", "all"],
                        default="all", help="Demo type to run")
    parser.add_argument("--count", type=int, default=12, help="Number of brute force attempts")
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("       FTP HONEYPOT ATTACK DEMONSTRATION")
    print("=" * 60)
    print(f"Target Port: {args.port}")
    print(f"API: {API_URL}")

    if args.demo in ["anon", "all"]:
        await demo_anonymous_access(args.port)

    if args.demo in ["brute", "all"]:
        await demo_brute_force(args.port, args.count)

    if args.demo in ["traverse", "all"]:
        await demo_directory_traversal(args.port)

    if args.demo in ["files", "all"]:
        await demo_file_operations(args.port)

    if args.demo in ["exfil", "all"]:
        await demo_data_exfiltration(args.port)

    if args.demo in ["bounce", "all"]:
        await demo_bounce_attack(args.port)

    print("\n" + "=" * 60)
    print("Demo complete! Check the dashboard for attack logs.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
