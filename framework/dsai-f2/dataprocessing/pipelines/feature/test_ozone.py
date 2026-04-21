# Add this as a standalone test script: test_ozone.py
# Run: python test_ozone.py
# This tests connectivity BEFORE any Spark involvement

import urllib.request
import urllib.error
import hmac
import hashlib
import base64
import datetime
import sys

ENDPOINT    = "http://localhost:9878"   # use localhost since you're on Windows host
ACCESS_KEY  = "ozone_access"           # from docker-compose
SECRET_KEY  = "ozone_secret"           # from docker-compose
BUCKET      = "silver"

def sign(key, msg):
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

def test_connectivity():
    print(f"\n{'='*60}")
    print(f"Ozone S3G Connectivity Test")
    print(f"{'='*60}")
    print(f"Endpoint   : {ENDPOINT}")
    print(f"Access Key : {ACCESS_KEY}")
    print(f"Bucket     : {BUCKET}")
    print()

    # Test 1: Basic connectivity (no auth)
    print("TEST 1: Basic HTTP connectivity...")
    try:
        req = urllib.request.Request(f"{ENDPOINT}/")
        with urllib.request.urlopen(req, timeout=5) as resp:
            print(f"  ✅ Connected — HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        # Any HTTP error (403, 400, etc.) means the gateway IS reachable
        print(f"  ✅ Gateway reachable — HTTP {e.code} (expected, auth required)")
    except Exception as e:
        print(f"  ❌ CANNOT REACH OZONE: {e}")
        print(f"  → Is Docker running? Is port 9878 exposed?")
        print(f"  → Try: docker ps | grep ozone-s3g")
        sys.exit(1)

    # Test 2: List bucket (with auth)
    print(f"\nTEST 2: List bucket '{BUCKET}' with credentials...")
    date_str = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")
    string_to_sign = f"GET\n\n\n{date_str}\n/{BUCKET}/"
    sig = base64.b64encode(
        hmac.new(
            SECRET_KEY.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            hashlib.sha1
        ).digest()
    ).decode()

    url = f"{ENDPOINT}/{BUCKET}/"
    req = urllib.request.Request(url)
    req.add_header("Date", date_str)
    req.add_header("Authorization", f"AWS {ACCESS_KEY}:{sig}")

    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode()
            print(f"  ✅ Bucket accessible — HTTP {resp.status}")
            print(f"  Response preview: {body[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"  HTTP {e.code}: {body[:300]}")
        if e.code == 403:
            print("\n  ❌ 403 FORBIDDEN — credentials are WRONG")
            print(f"  → Check docker-compose: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
            print(f"  → Current test using: {ACCESS_KEY} / {SECRET_KEY}")
            print(f"  → Run: docker exec ozone-s3g env | grep -i aws")
        elif e.code == 404:
            print(f"\n  ❌ 404 — bucket '{BUCKET}' does not exist in Ozone")
            print(f"  → Create it: docker exec ozone-s3g ozone sh bucket create /s3v/{BUCKET}")
        elif e.code == 400:
            print(f"\n  ⚠ 400 Bad Request — auth format issue")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test 3: Check what credentials Ozone actually uses
    print(f"\nTEST 3: Checking Ozone container credentials...")
    import subprocess
    try:
        result = subprocess.run(
            ["docker", "exec", "ozone-s3g", "env"],
            capture_output=True, text=True, timeout=10
        )
        env_lines = [l for l in result.stdout.splitlines()
                     if any(k in l.upper() for k in ["AWS", "ACCESS", "SECRET", "OZONE"])]
        if env_lines:
            print("  Container environment variables:")
            for line in env_lines:
                print(f"    {line}")
        else:
            print("  ⚠ No AWS/OZONE env vars found in container")
    except Exception as e:
        print(f"  Could not inspect container: {e}")


if __name__ == "__main__":
    test_connectivity()