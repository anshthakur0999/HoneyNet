#!/usr/bin/env python3
"""
Honeypot Attack Demo Runner
===========================
Run attack demonstrations for all honeypot types.

Usage:
    python run_all_demos.py              # Run all demos
    python run_all_demos.py --type ssh   # Run specific honeypot demo
    python run_all_demos.py --list       # List available demos
"""
import asyncio
import subprocess
import sys
import argparse
from pathlib import Path

# Demo configurations: (script_name, default_port, description)
DEMOS = {
    "ssh": ("demo_ssh.py", 2222, "SSH brute force & post-exploitation"),
    "telnet": ("demo_telnet.py", 2323, "Mirai botnet & IoT attacks"),
    "http_camera": ("demo_http_camera.py", 8080, "IP camera exploits & CVEs"),
    "http_router": ("demo_http_router.py", 8081, "Router admin attacks & DNS hijack"),
    "mysql": ("demo_mysql.py", 3306, "MySQL injection & data theft"),
    "redis": ("demo_redis.py", 6379, "Redis unauthorized access & RCE"),
    "elasticsearch": ("demo_elasticsearch.py", 9200, "Elasticsearch enumeration & exploits"),
    "mqtt": ("demo_mqtt.py", 1883, "MQTT IoT protocol attacks"),
    "ftp": ("demo_ftp.py", 21, "FTP brute force & file operations"),
}

SCRIPT_DIR = Path(__file__).parent / "demos"


def print_banner():
    """Print welcome banner."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║          🛡️  HONEYPOT ATTACK DEMONSTRATION SUITE  🛡️          ║
║                                                              ║
║    Simulates realistic attacks for testing and demos         ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)


def list_demos():
    """List all available demos."""
    print("\n📋 Available Attack Demonstrations:\n")
    print(f"  {'Type':<15} {'Port':<8} {'Description'}")
    print(f"  {'-'*15} {'-'*8} {'-'*40}")
    for name, (script, port, desc) in DEMOS.items():
        print(f"  {name:<15} {port:<8} {desc}")
    print()


async def run_demo(demo_type: str, port: int = None):
    """Run a specific demo script."""
    if demo_type not in DEMOS:
        print(f"❌ Unknown demo type: {demo_type}")
        print(f"   Available: {', '.join(DEMOS.keys())}")
        return False
    
    script_name, default_port, desc = DEMOS[demo_type]
    actual_port = port or default_port
    script_path = SCRIPT_DIR / script_name
    
    if not script_path.exists():
        print(f"❌ Script not found: {script_path}")
        return False
    
    print(f"\n{'='*60}")
    print(f"🚀 Running {demo_type.upper()} demo on port {actual_port}")
    print(f"   {desc}")
    print(f"{'='*60}")
    
    # Run the demo script
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), "--port", str(actual_port)],
            cwd=str(SCRIPT_DIR)
        )
        return result.returncode == 0
    except KeyboardInterrupt:
        print("\n⚠️  Demo interrupted by user")
        return False
    except Exception as e:
        print(f"❌ Error running demo: {e}")
        return False


async def run_all_demos(delay: int = 5):
    """Run all demos sequentially."""
    print_banner()
    print("🎯 Running ALL attack demonstrations...\n")
    print("This will simulate attacks against all honeypot types.")
    print(f"Delay between demos: {delay} seconds\n")
    
    results = {}
    for demo_type in DEMOS:
        success = await run_demo(demo_type)
        results[demo_type] = success
        
        if demo_type != list(DEMOS.keys())[-1]:
            print(f"\n⏳ Next demo in {delay} seconds...")
            await asyncio.sleep(delay)
    
    # Summary
    print("\n" + "="*60)
    print("📊 DEMONSTRATION SUMMARY")
    print("="*60)
    for demo_type, success in results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {demo_type}")
    
    successful = sum(1 for s in results.values() if s)
    print(f"\n  Total: {successful}/{len(results)} demos completed successfully")
    print("="*60)


async def run_quick_demo():
    """Run a quick demo with just a few attacks per type."""
    print_banner()
    print("⚡ Running QUICK demonstration (fewer attacks per type)...\n")
    
    for demo_type, (script_name, port, desc) in DEMOS.items():
        script_path = SCRIPT_DIR / script_name
        
        if not script_path.exists():
            continue
        
        print(f"\n🎯 {demo_type.upper()}: {desc}")
        
        try:
            subprocess.run(
                [sys.executable, str(script_path), "--port", str(port), 
                 "--demo", "brute" if "brute" in desc.lower() else "all",
                 "--count", "5"],
                cwd=str(SCRIPT_DIR),
                timeout=30
            )
        except subprocess.TimeoutExpired:
            print("  ⏱️  Timeout - moving to next demo")
        except Exception as e:
            print(f"  ❌ Error: {e}")
        
        await asyncio.sleep(2)
    
    print("\n" + "="*60)
    print("Quick demo complete! Check the dashboard for attack logs.")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description="Honeypot Attack Demonstration Suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_all_demos.py                    # Run all demos
  python run_all_demos.py --type ssh         # Run SSH demo only
  python run_all_demos.py --type mysql --port 13306  # Custom port
  python run_all_demos.py --quick            # Quick demo (fewer attacks)
  python run_all_demos.py --list             # List available demos
        """
    )
    
    parser.add_argument("--type", "-t", choices=list(DEMOS.keys()),
                       help="Run specific honeypot demo")
    parser.add_argument("--port", "-p", type=int,
                       help="Override default port")
    parser.add_argument("--list", "-l", action="store_true",
                       help="List available demos")
    parser.add_argument("--quick", "-q", action="store_true",
                       help="Run quick demo with fewer attacks")
    parser.add_argument("--delay", "-d", type=int, default=5,
                       help="Delay between demos in seconds (default: 5)")
    
    args = parser.parse_args()
    
    if args.list:
        print_banner()
        list_demos()
        return
    
    if args.type:
        asyncio.run(run_demo(args.type, args.port))
    elif args.quick:
        asyncio.run(run_quick_demo())
    else:
        asyncio.run(run_all_demos(args.delay))


if __name__ == "__main__":
    main()
