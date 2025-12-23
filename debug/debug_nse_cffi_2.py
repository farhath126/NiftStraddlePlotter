from curl_cffi import requests
import json
import time

BASE_URL = "https://www.nseindia.com"
API_URL = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"

headers = {
    "authority": "www.nseindia.com",
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "referer": "https://www.nseindia.com/option-chain",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

s = requests.Session(impersonate="chrome120")
s.headers.update(headers)

print("1. Visiting Homepage...")
r = s.get(BASE_URL)
print(f"   Status: {r.status_code}")

print("2. Visiting Option Chain HTML...")
r = s.get("https://www.nseindia.com/option-chain")
print(f"   Status: {r.status_code}")

time.sleep(1)

print("3. Fetching API...")
r = s.get(API_URL)
print(f"   Status: {r.status_code}")
try:
    data = r.json()
    if 'records' in data:
        print("   SUCCESS!")
        print(f"   Spot: {data['records'].get('underlyingValue')}")
    else:
        print("   FAIL: Empty JSON.")
except Exception as e:
    print(f"   Error: {e}")
