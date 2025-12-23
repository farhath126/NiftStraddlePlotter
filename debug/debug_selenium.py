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

print("Visiting NSE...")
try:
    driver.get("https://www.nseindia.com/option-chain")
    time.sleep(5) # Wait for JS to load
    
    # Execute fetch in the browser context
    print("Fetching API via JS...")
    js_script = """
        var callback = arguments[0];
        fetch('https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY')
            .then(response => response.json())
            .then(data => callback(JSON.stringify(data)))
            .catch(err => callback(JSON.stringify({error: err.toString()})));
    """
    # Selenium execute_async_script is tricky, let's just use page source or simple fetch if possible.
    # Actually, if we are on the page, the browser has the cookies.
    # We can just navigate to the API URL and get the text.
    
    driver.get("https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY")
    content = driver.find_element("tag name", "pre").text
    data = json.loads(content)
    
    if 'records' in data:
        print("SUCCESS!")
        print(f"Spot: {data['records'].get('underlyingValue')}")
    else:
        print("FAIL: JSON empty.")
except Exception as e:
    print(f"Error: {e}")
finally:
    driver.quit()
