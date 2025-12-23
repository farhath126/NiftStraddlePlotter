from nsepython import nse_optionchain_scrapper
import json

print("Fetching Nifty Option Chain via nsepython...")
try:
    data = nse_optionchain_scrapper('NIFTY')
    if data and 'records' in data:
        print("SUCCESS!")
        print(f"Spot: {data['records'].get('underlyingValue')}")
    else:
        print("FAIL: Empty or invalid data.")
        print(str(data)[:200])
except Exception as e:
    print(f"Error: {e}")
