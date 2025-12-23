"""
Nifty Straddle Live Chart (via StraddleChart.com)
-------------------------------------------------
Fetches real-time Nifty straddle data from straddlechart.com using Selenium
and plots it live. This method avoids heavy scraping of the NSE website.

Author: Antigravity
Date: 2025-12-23
"""

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import datetime
import time
import threading
import argparse
import csv
from collections import deque
import sys
import json

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------
TARGET_URL = "https://straddlechart.com/"

# SELECTORS (Based on inspection)
SEL_SPOT = "spotValue-0"
SEL_ATM = "atmValue-0"
SEL_PRICE = "stdValue-0"

# -----------------------------------------------------------------------------
# DATA FETCHING
# -----------------------------------------------------------------------------
class StraddleChartBrowser:
    def __init__(self):
        self.driver = None
        self._setup_driver()

    def _setup_driver(self):
        print("[INFO] Setting up Headless Chrome...")
        options = Options()
        # Headless mode is faster and less intrusive
        options.add_argument("--headless") 
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        options.add_argument("--log-level=3")
        
        try:
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
            print("[INFO] Browser launched.")
            self.driver.get(TARGET_URL)
            print(f"[INFO] Navigated to {TARGET_URL}. waiting for page load...")
            
            # Wait for key elements to appear
            wait = WebDriverWait(self.driver, 20)
            wait.until(EC.presence_of_element_located((By.ID, SEL_PRICE)))
            print("[INFO] Live data elements found!")
            
            # Give chart JS time to initialize and render
            time.sleep(5)
            
        except Exception as e:
            print(f"[ERROR] Init failed: {e}")
            if self.driver:
                self.driver.quit()
            sys.exit(1)

    def fetch_history(self):
        """
        Extracts historical intraday data from the Chart.js instance in the browser.
        Returns: list of dicts {time, spot, straddle}
        """
        print("[INFO] Attempting to extract historical chart data...")
        
        # Retry loop for chart data extraction
        for attempt in range(1, 6):
            try:
                # We return a JSON string to avoid TypeErrors in Selenium transfer
                script = """
                try {
                    if (window.Chart && window.Chart.instances) {
                        let chart = null;
                        // Iterate to find a valid chart instance with data
                        for (let id in window.Chart.instances) {
                            let c = window.Chart.instances[id];
                            if (c.data && c.data.labels && c.data.labels.length > 0) {
                                chart = c;
                                break;
                            }
                        }
                        
                        if (chart) {
                            const labels = chart.data.labels;
                            const straddleData = chart.data.datasets.find(ds => ds.label === 'ATM Straddle Price')?.data || [];
                            const spotData = chart.data.datasets.find(ds => ds.label === 'Spot Price')?.data || [];
                            
                            const result = [];
                            for (let i = 0; i < labels.length; i++) {
                                result.push({
                                    label: labels[i],
                                    straddle: straddleData[i],
                                    spot: spotData[i]
                                });
                            }
                            return JSON.stringify({status: 'success', data: result});
                        }
                        return JSON.stringify({status: 'no_chart_instance', msg: 'No active chart instance found'});
                    }
                    return JSON.stringify({status: 'no_chart_global', msg: 'Chart.js global not found'});
                } catch (e) {
                    return JSON.stringify({status: 'error', msg: e.toString()});
                }
                """
                json_res = self.driver.execute_script(script)
                res = json.loads(json_res)
                
                if res['status'] == 'success':
                    data = res['data']
                    print(f"[INFO] HISTORY FETCH SUCCESS: {len(data)} points found.")
                    
                    parsed_data = []
                    today = datetime.datetime.now().date()
                    
                    for item in data:
                        try:
                            # Item example: {'label': '09:15', 'straddle': 123.45, 'spot': 24000.0}
                            time_str = item.get('label')
                            if not time_str: continue
                            
                            # Parse "HH:MM"
                            dt_time = datetime.datetime.strptime(time_str.strip(), "%H:%M").time()
                            dt = datetime.datetime.combine(today, dt_time)
                            
                            straddle_val = item.get('straddle')
                            spot_val = item.get('spot')
                            
                            if straddle_val is not None:
                                parsed_data.append({
                                    'time': dt,
                                    'spot': float(spot_val) if spot_val else 0.0,
                                    'price': float(straddle_val),
                                    'atm': 0 
                                })
                        except Exception as e:
                            continue
                    
                    return parsed_data
                
                else:
                    print(f"[DEBUG] Attempt {attempt}: {res.get('msg')}")
                    time.sleep(2)
            
            except Exception as e:
                print(f"[ERROR] execution error: {e}")
                time.sleep(2)

        print("[WARN] Could not fetch history. Chart might be empty or restricted.")
        return []

    def fetch_data(self):
        """
        Reads text from the live DOM elements.
        Returns: (spot, atm, straddle_price)
        """
        try:
            # Re-find elements to ensure freshness (though IDs shouldn't change)
            # Using find_element is fast for local DOM
            spot_txt = self.driver.find_element(By.ID, SEL_SPOT).text
            atm_txt = self.driver.find_element(By.ID, SEL_ATM).text
            price_txt = self.driver.find_element(By.ID, SEL_PRICE).text
            
            # Helper to clean and parse
            def parse(val):
                if not val: return None
                return float(val.replace(",", "").strip())
                
            spot = parse(spot_txt)
            atm = parse(atm_txt)
            price = parse(price_txt)
            
            return spot, atm, price

        except Exception as e:
            # If element missing or stale, likely page reload or issue
            # We silently ignore single read errors but print if persistent
            # print(f"[DEBUG] Read error: {e}")
            return None, None, None

    def close(self):
        if self.driver:
            self.driver.quit()

class StraddleMonitor:
    def __init__(self, refresh_interval=1, save_csv=False):
        self.browser = StraddleChartBrowser()
        self.refresh_interval = refresh_interval
        self.save_csv = save_csv
        
        self.times = deque(maxlen=2000)
        self.prices = deque(maxlen=2000)
        self.spots = deque(maxlen=2000)
        
        self.running = True
        self.latest_data = None
        self.data_lock = threading.Lock()
        
        if self.save_csv:
            self.csv_filename = f"data/straddle_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(self.csv_filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Spot", "ATM", "Straddle_Price"])
            print(f"[INFO] Saving data to {self.csv_filename}")
            
        # Initialize with history
        self._load_history()

    def _load_history(self):
        history = self.browser.fetch_history()
        if history:
            print(f"[INFO] Populating chart with {len(history)} historical points.")
            with self.data_lock:
                for point in history:
                    self.times.append(point['time'])
                    self.spots.append(point['spot'])
                    self.prices.append(point['price'])
                
                # set latest data from last point
                if history:
                    last = history[-1]
                    self.latest_data = {
                        "time": last['time'],
                        "spot": last['spot'],
                        "atm": 0, # Placeholder
                        "price": last['price']
                    }

    def process_data(self):
        print("[INFO] Starting live data stream...")
        while self.running:
            start_time = time.time()
            try:
                spot, atm, price = self.browser.fetch_data()
                
                if spot is not None and price is not None:
                    timestamp = datetime.datetime.now()
                    
                    # Log only if data changed or every few seconds? 
                    # For now log every fetch to terminal
                    print(f"[{timestamp.strftime('%H:%M:%S')}] Spot: {spot:.2f} | ATM: {atm} | Straddle: {price:.2f}")
                    
                    with self.data_lock:
                        self.times.append(timestamp)
                        self.spots.append(spot)
                        self.prices.append(price)
                        self.latest_data = {
                            "time": timestamp, "spot": spot, "atm": atm, "price": price
                        }
                    
                    if self.save_csv:
                        with open(self.csv_filename, 'a', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow([timestamp.strftime('%Y-%m-%d %H:%M:%S'), spot, atm, price])
                            
                else:
                    # Data might be loading
                    pass

            except Exception as e:
                print(f"[ERROR] Loop error: {e}")
            
            # Smart sleep
            elapsed = time.time() - start_time
            sleep_time = max(0.5, self.refresh_interval - elapsed)
            time.sleep(sleep_time)

    def start(self):
        t = threading.Thread(target=self.process_data, daemon=True)
        t.start()

    def stop(self):
        self.running = False
        self.browser.close()

# -----------------------------------------------------------------------------
# PLOTTING
# -----------------------------------------------------------------------------
def run_ui(monitor):
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.canvas.manager.set_window_title("Live Nifty Straddle (v2)")
    
    line_price, = ax.plot([], [], 'c-', linewidth=2, label='Straddle Price')
    line_spot, = ax.plot([], [], 'm--', linewidth=1, alpha=0.5, label='Nifty Spot')
    
    # Dual axis for spot can be confusing if scales differ wildly.
    # Usually straddle price (~100-300) is much lower than Spot (~24000).
    # We should use a secondary axis for Spot.
    ax2 = ax.twinx()
    line_spot_ax2, = ax2.plot([], [], 'm--', linewidth=1, alpha=0.5, label='Spot')
    
    ax.set_title("Real-Time Nifty Straddle (StraddleChart.com)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Straddle Price", color='cyan')
    ax2.set_ylabel("Spot Price", color='magenta')
    
    ax.grid(True, alpha=0.3)
    
    info_text = ax.text(0.02, 0.95, 'Waiting for data...', transform=ax.transAxes, verticalalignment='top', 
                        bbox=dict(boxstyle='round', facecolor='black', alpha=0.7), color='white', fontsize=10)

    def update(frame):
        with monitor.data_lock:
            if not monitor.times:
                return line_price, line_spot_ax2, info_text
            
            x = list(monitor.times)
            y_price = list(monitor.prices)
            y_spot = list(monitor.spots)
            latest = monitor.latest_data

        line_price.set_data(x, y_price)
        line_spot_ax2.set_data(x, y_spot)
        
        ax.relim()
        ax.autoscale_view()
        ax2.relim()
        ax2.autoscale_view()
        
        if latest:
            txt = (f"Time: {latest['time'].strftime('%H:%M:%S')}\n"
                   f"Spot: {latest['spot']:.2f}\n"
                   f"ATM: {latest['atm']}\n"
                   f"Price: {latest['price']:.2f}")
            info_text.set_text(txt)
        
        if frame % 10 == 0:
            try:
                fig.savefig('assets/nifty_straddle_chart.png')
            except:
                pass

        return line_price, line_spot_ax2, info_text

    ani = FuncAnimation(fig, update, interval=1000, blit=False, cache_frame_data=False)
    plt.show()
    monitor.stop()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=1, help="Refresh interval (seconds)")
    args = parser.parse_args()
    
    print("="*50)
    print(" NIFTY STRADDLE V2 (StraddleChart.com)")
    print("="*50)
    
    monitor = StraddleMonitor(refresh_interval=args.interval, save_csv=True)
    monitor.start()
    
    try:
        run_ui(monitor)
    except KeyboardInterrupt:
        monitor.stop()

if __name__ == "__main__":
    main()
