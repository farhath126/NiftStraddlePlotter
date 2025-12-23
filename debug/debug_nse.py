import requests
import json
import time

BASE_URL = "https://www.nseindia.com"
OPTION_CHAIN_URL = "https://www.nseindia.com/option-chain"
API_URL = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.nseindia.com/option-chain",
    "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

s = requests.Session()
s.headers.update(headers)

print("1. Visiting Option Chain Page...")
r_home = s.get(OPTION_CHAIN_URL, timeout=10)
print(f"   Status: {r_home.status_code}")

print("2. Fetching API...")
r = s.get(API_URL, timeout=10)
try:
    data = r.json()
    print(f"Top Level Keys: {list(data.keys())}")
    if 'records' in data:
        print("   Success! Found records.")
    else:
        print("   Still empty JSON.")
except Exception as e:
    print(f"Not JSON: {e}")
