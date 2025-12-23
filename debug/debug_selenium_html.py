from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time

print("Setting up Chrome...")
options = Options()
options.add_argument("--headless")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

print("Visiting NSE Option Chain...")
try:
    driver.get("https://www.nseindia.com/option-chain")
    time.sleep(5)
    
    # Try to find Spot Price
    try:
        spot_el = driver.find_element(By.ID, "equity_underlyingVal")
        print(f"Spot Price Element Found: {spot_el.text}")
    except:
        print("Spot Price Element NOT found.")
        
    # Try to find the table
    try:
        table = driver.find_element(By.ID, "optionChainTable-indices")
        print("Option Chain Table Found!")
        # Get first few rows
        rows = table.find_elements(By.TAG_NAME, "tr")
        print(f"Table has {len(rows)} rows.")
    except:
        print("Option Chain Table NOT found.")

except Exception as e:
    print(f"Error: {e}")
finally:
    driver.quit()
