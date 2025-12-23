from curl_cffi import requests
import json

BASE_URL = "https://www.nseindia.com"
API_URL = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"

s = requests.Session(impersonate="chrome110")

print("1. Visiting Homepage...")
try:
    r = s.get(BASE_URL, timeout=10)
    print(f"   Status: {r.status_code}")
except Exception as e:
    print(f"   Error: {e}")

print("2. Fetching API...")
try:
    r = s.get(API_URL, timeout=10)
    print(f"   Status: {r.status_code}")
    data = r.json()
    if 'records' in data:
        print("   SUCCESS: Got records!")
        print(f"   Spot: {data['records'].get('underlyingValue')}")
    else:
        print("   FAIL: Empty JSON.")
except Exception as e:
    print(f"   Error: {e}")
