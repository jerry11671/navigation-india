#!/usr/bin/env python3
"""
Paramedic Script - Self-Healing Grid Monitor
Pings the gateway health endpoint and auto-restarts unhealthy containers.
"""

import json
import subprocess
import sys
import time
from typing import Dict, List, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


GATEWAY_HEALTH_URL = "http://localhost:8080/health"
TIMEOUT_SECONDS = 5


def check_gateway_health() -> bool:
    """
    Ping gateway health endpoint.
    Returns True if 200 OK, False otherwise.
    """
    try:
        req = Request(GATEWAY_HEALTH_URL, headers={"User-Agent": "Paramedic/1.0"})
        with urlopen(req, timeout=TIMEOUT_SECONDS) as response:
            if response.status == 200:
                print(f"✅ Gateway is HEALTHY: {GATEWAY_HEALTH_URL}")
                return True
            else:
                print(f"⚠️  Gateway returned HTTP {response.status}")
                return False
    except HTTPError as e:
        print(f"❌ Gateway returned HTTP {e.code}: {e.reason}")
        return False
    except URLError as e:
        print(f"❌ Gateway unreachable: {e.reason}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error checking gateway: {e}")
        return False


def get_container_status() -> List[Dict[str, str]]:
    """
    Scan Docker containers and return their status.
    Returns list of dicts with 'name' and 'status' keys.
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        containers = []
        for line in result.stdout.strip().split("\n"):
            if not line.strip():
                continue
            parts = line.split("\t", 1)
            if len(parts) == 2:
                containers.append({"name": parts[0], "status": parts[1]})
        return containers
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to query Docker containers: {e}")
        return []
    except subprocess.TimeoutExpired:
        print("❌ Docker query timed out")
        return []
    except Exception as e:
        print(f"❌ Unexpected error querying Docker: {e}")
        return []


def identify_unhealthy_containers(containers: List[Dict[str, str]]) -> List[str]:
    """
    Identify containers that are unhealthy or exited.
    Returns list of container names.
    """
    unhealthy = []
    for container in containers:
        name = container["name"]
        status = container["status"].lower()
        
        # Check for Maps-backend containers (navigate-* prefix)
        if not name.startswith("navigate-"):
            continue
        
        # Identify unhealthy states
        if "unhealthy" in status or "exited" in status or "restarting" in status:
            unhealthy.append(name)
            print(f"🚨 UNHEALTHY: {name} ({container['status']})")
    
    return unhealthy


def restart_container(container_name: str) -> bool:
    """
    Restart a Docker container.
    Returns True if successful, False otherwise.
    """
    try:
        print(f"🔄 [PARAMEDIC] Attempting to resuscitate {container_name}...")
        result = subprocess.run(
            ["docker", "restart", container_name],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        print(f"✅ [PARAMEDIC] Resuscitated {container_name}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to restart {container_name}: {e.stderr}")
        return False
    except subprocess.TimeoutExpired:
        print(f"❌ Restart of {container_name} timed out")
        return False
    except Exception as e:
        print(f"❌ Unexpected error restarting {container_name}: {e}")
        return False


def main() -> int:
    """
    Main paramedic logic:
    1. Check gateway health
    2. If healthy, exit green
    3. If unhealthy, scan containers and auto-restart unhealthy ones
    """
    print("=" * 60)
    print("🚑 PARAMEDIC: Grid Health Check")
    print("=" * 60)
    
    # Step 1: Check gateway health
    if check_gateway_health():
        print("\n✅ GRID IS HEALTHY - No intervention required")
        return 0
    
    print("\n⚠️  GRID IS DEGRADED - Scanning for unhealthy containers...")
    
    # Step 2: Scan containers
    containers = get_container_status()
    if not containers:
        print("❌ Could not retrieve container status")
        return 1
    
    print(f"\n📊 Found {len(containers)} containers")
    
    # Step 3: Identify unhealthy containers
    unhealthy = identify_unhealthy_containers(containers)
    
    if not unhealthy:
        print("\n⚠️  No unhealthy Maps-backend containers found")
        print("   Gateway may be degraded due to upstream dependencies")
        print("   Check logs: docker compose -f Maps-backend/docker-compose.yml logs -f gateway")
        return 1
    
    print(f"\n🚨 Found {len(unhealthy)} unhealthy container(s)")
    
    # Step 4: Auto-restart unhealthy containers
    success_count = 0
    for container_name in unhealthy:
        if restart_container(container_name):
            success_count += 1
            time.sleep(2)  # Brief pause between restarts
    
    print("\n" + "=" * 60)
    print(f"🚑 PARAMEDIC SUMMARY: Resuscitated {success_count}/{len(unhealthy)} containers")
    print("=" * 60)
    
    if success_count == len(unhealthy):
        print("\n✅ All unhealthy containers restarted")
        print("   Wait 15-30 seconds for services to become healthy")
        print("   Then re-run: python Maps-backend/scripts/check_pulse.py")
        return 0
    else:
        print("\n⚠️  Some containers could not be restarted")
        print("   Manual intervention may be required")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Paramedic interrupted by user")
        sys.exit(130)
