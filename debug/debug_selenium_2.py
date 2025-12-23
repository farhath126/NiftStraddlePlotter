from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import time
import json

print("Setting up Chrome...")
options = Options()
options.add_argument("--headless")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

print("Visiting NSE Option Chain...")
try:
    driver.get("https://www.nseindia.com/option-chain")
    time.sleep(5) # Wait for page to load
    
    print("Fetching API via JS...")
    # We use a callback to get the result back to Python
    data_str = driver.execute_script("""
        return fetch('https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY', {
            headers: {
                'Accept': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => JSON.stringify(data))
        .catch(err => JSON.stringify({error: err.toString()}));
    """)
    
    # Wait a bit for the promise to resolve? 
    # execute_script is synchronous but fetch is async.
    # We need execute_async_script.
    
    print("Using execute_async_script...")
    data_str = driver.execute_async_script("""
        var callback = arguments[arguments.length - 1];
        fetch('https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY')
            .then(response => response.json())
            .then(data => callback(JSON.stringify(data)))
            .catch(err => callback(JSON.stringify({error: err.toString()})));
    """)
    
    data = json.loads(data_str)
    if 'records' in data:
        print("SUCCESS!")
        print(f"Spot: {data['records'].get('underlyingValue')}")
    else:
        print("FAIL: JSON empty or error.")
        print(str(data)[:200])

except Exception as e:
    print(f"Error: {e}")
finally:
    driver.quit()
