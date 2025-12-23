"""
Nifty Straddle Live Chart (Selenium Version)
--------------------------------------------
A Python script to fetch real-time Nifty 50 option chain data from NSE
using Selenium (to bypass bot protection), calculate the ATM straddle,
and plot it live.

Author: Antigravity
Date: 2025-12-09

Requirements:
    pip install selenium webdriver-manager pandas matplotlib lxml html5lib

Usage:
    python nifty_straddle_live.py
    python nifty_straddle_live.py --interval 15

Disclaimer:
    This tool is for educational purposes only.
    Data is scraped from NSE website. Use responsibly.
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
import re

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------
NSE_URL = "https://www.nseindia.com/option-chain"

# -----------------------------------------------------------------------------
# DATA FETCHING
# -----------------------------------------------------------------------------
class NSEBrowser:
    def __init__(self):
        self.driver = None
        self._setup_driver()

    def _setup_driver(self):
        print("[INFO] Setting up Headless Chrome...")
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Suppress logs
        options.add_argument("--log-level=3")
        
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        print("[INFO] Browser ready.")

    def fetch_data(self):
        """
        Navigates to NSE Option Chain, extracts Spot Price and Table.
        Returns: (spot_price, dataframe_of_chain)
        """
        try:
            self.driver.get(NSE_URL)
            # Wait for table to load
            time.sleep(3) 
            
            # 1. Get Spot Price
            try:
                spot_text = self.driver.find_element(By.ID, "equity_underlyingVal").text
                # Format: "NIFTY 24,123.45"
                match = re.search(r"[\d,]+\.\d+", spot_text)
                if match:
                    spot_price = float(match.group().replace(",", ""))
                else:
                    print(f"[WARN] Could not parse spot price from '{spot_text}'")
                    return None, None
            except Exception as e:
                print(f"[WARN] Spot price element not found: {e}")
                return None, None

            # 2. Get Table
            # We can parse the page source with pandas
            dfs = pd.read_html(self.driver.page_source, attrs={"id": "optionChainTable-indices"})
            if not dfs:
                print("[WARN] Option chain table not found in page source.")
                return None, None
            
            df = dfs[0]
            return spot_price, df

        except Exception as e:
            print(f"[ERROR] Browser fetch failed: {e}")
            # Try to restart driver if it crashed
            try:
                self.driver.quit()
            except:
                pass
            self._setup_driver()
            return None, None

    def close(self):
        if self.driver:
            self.driver.quit()

class NiftyStraddleMonitor:
    def __init__(self, refresh_interval=15, save_csv=False):
        self.browser = NSEBrowser()
        self.refresh_interval = refresh_interval
        self.save_csv = save_csv
        
        # Data storage
        self.times = deque(maxlen=1000)
        self.straddle_prices = deque(maxlen=1000)
        self.ce_prices = deque(maxlen=1000)
        self.pe_prices = deque(maxlen=1000)
        self.spots = deque(maxlen=1000)
        
        self.running = True
        self.latest_data = None
        self.data_lock = threading.Lock()
        
        if self.save_csv:
            self.csv_filename = f"nifty_straddle_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(self.csv_filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Spot", "ATM_Strike", "CE_LTP", "PE_LTP", "Straddle_Price"])
            print(f"[INFO] Data will be saved to {self.csv_filename}")

    def process_data(self):
        while self.running:
            start_time = time.time()
            try:
                spot_price, df = self.browser.fetch_data()
                
                if spot_price and df is not None:
                    # Clean up DataFrame
                    # The NSE table has multi-level headers. 
                    # Columns usually: [CALLS, ..., STRIKE, ..., PUTS]
                    # We need to identify columns by index or name.
                    # Standard NSE Table:
                    # CALLS: OI, Chng in OI, Volume, IV, LTP, Chng, Bid Qty, Bid Price, Ask Price, Ask Qty
                    # STRIKE PRICE
                    # PUTS: Bid Qty, Bid Price, Ask Price, Ask Qty, Chng, LTP, IV, Volume, Chng in OI, OI
                    
                    # Flatten columns if multi-level
                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = ['_'.join(col).strip() for col in df.columns.values]
                    
                    # Identify columns (names might vary, so we look for keywords)
                    # We need: Strike Price, Calls LTP, Puts LTP
                    
                    # Find Strike Column
                    strike_col = next((c for c in df.columns if "Strike" in c or "STRIKE" in c), None)
                    
                    # Find Call LTP (usually "CALLS_LTP" or similar)
                    # The table structure is tricky. Let's assume column positions if names fail.
                    # But names are safer.
                    # On NSE website: "CALLS" -> "LTP" and "PUTS" -> "LTP"
                    # After flattening: "CALLS_LTP" and "PUTS_LTP"
                    
                    ce_ltp_col = next((c for c in df.columns if "CALLS" in c and "LTP" in c), None)
                    pe_ltp_col = next((c for c in df.columns if "PUTS" in c and "LTP" in c), None)
                    
                    if not (strike_col and ce_ltp_col and pe_ltp_col):
                        print(f"[WARN] Could not identify columns. Cols: {df.columns[:5]}")
                        continue
                        
                    # Filter valid numeric strikes
                    df = df[pd.to_numeric(df[strike_col], errors='coerce').notnull()]
                    df[strike_col] = df[strike_col].astype(float)
                    
                    # Find ATM
                    df['diff'] = abs(df[strike_col] - spot_price)
                    atm_row = df.loc[df['diff'].idxmin()]
                    
                    atm_strike = atm_row[strike_col]
                    
                    # Extract LTPs
                    # Values might be strings with commas or "-"
                    def parse_price(val):
                        if isinstance(val, str):
                            val = val.replace(",", "")
                            if val == "-": return 0.0
                        return float(val)

                    ce_ltp = parse_price(atm_row[ce_ltp_col])
                    pe_ltp = parse_price(atm_row[pe_ltp_col])
                    
                    straddle_price = ce_ltp + pe_ltp
                    timestamp = datetime.datetime.now()
                    
                    print(f"[{timestamp.strftime('%H:%M:%S')}] Spot: {spot_price} | ATM: {atm_strike} | CE: {ce_ltp} | PE: {pe_ltp} | Straddle: {straddle_price:.2f}")
                    
                    with self.data_lock:
                        self.times.append(timestamp)
                        self.spots.append(spot_price)
                        self.ce_prices.append(ce_ltp)
                        self.pe_prices.append(pe_ltp)
                        self.straddle_prices.append(straddle_price)
                        self.latest_data = {
                            "time": timestamp, "spot": spot_price, "atm": atm_strike,
                            "ce": ce_ltp, "pe": pe_ltp, "straddle": straddle_price
                        }
                    
                    if self.save_csv:
                        with open(self.csv_filename, 'a', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow([timestamp.strftime('%Y-%m-%d %H:%M:%S'), spot_price, atm_strike, ce_ltp, pe_ltp, straddle_price])
                            
                else:
                    print("[WARN] No data from browser.")
            
            except Exception as e:
                print(f"[ERROR] Process loop: {e}")
            
            elapsed = time.time() - start_time
            sleep_time = max(0, self.refresh_interval - elapsed)
            time.sleep(sleep_time)

    def start(self):
        t = threading.Thread(target=self.process_data, daemon=True)
        t.start()

    def stop(self):
        self.running = False
        self.browser.close()

# -----------------------------------------------------------------------------
# VISUALIZATION
# -----------------------------------------------------------------------------
def run_chart(monitor):
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.canvas.manager.set_window_title("Live Nifty Straddle (Selenium)")
    
    line_straddle, = ax.plot([], [], 'c-', linewidth=2, label='Straddle (CE+PE)')
    line_ce, = ax.plot([], [], 'g--', linewidth=1, alpha=0.5, label='CE LTP')
    line_pe, = ax.plot([], [], 'r--', linewidth=1, alpha=0.5, label='PE LTP')
    
    ax.set_title("Real-Time Nifty ATM Straddle Price")
    ax.set_xlabel("Time")
    ax.set_ylabel("Price")
    ax.legend(loc='upper left')
    ax.grid(True, alpha=0.3)
    
    info_text = ax.text(0.02, 0.95, '', transform=ax.transAxes, verticalalignment='top', 
                        bbox=dict(boxstyle='round', facecolor='black', alpha=0.7))

    def init():
        line_straddle.set_data([], [])
        line_ce.set_data([], [])
        line_pe.set_data([], [])
        info_text.set_text("Initializing browser...")
        return line_straddle, line_ce, line_pe, info_text

    def update(frame):
        with monitor.data_lock:
            if not monitor.times:
                return line_straddle, line_ce, line_pe, info_text
            
            x_data = list(monitor.times)
            y_straddle = list(monitor.straddle_prices)
            y_ce = list(monitor.ce_prices)
            y_pe = list(monitor.pe_prices)
            latest = monitor.latest_data

        line_straddle.set_data(x_data, y_straddle)
        line_ce.set_data(x_data, y_ce)
        line_pe.set_data(x_data, y_pe)
        
        ax.relim()
        ax.autoscale_view()
        
        if latest:
            txt = (f"Spot: {latest['spot']}\n"
                   f"ATM: {latest['atm']}\n"
                   f"Straddle: {latest['straddle']:.2f}")
            info_text.set_text(txt)
        
        return line_straddle, line_ce, line_pe, info_text

    ani = FuncAnimation(fig, update, init_func=init, interval=1000, blit=False, cache_frame_data=False)
    plt.show()
    monitor.stop()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=15, help="Refresh interval (seconds)")
    parser.add_argument("--no-csv", action="store_true")
    args = parser.parse_args()
    
    print("="*60)
    print(" NIFTY STRADDLE LIVE (SELENIUM)")
    print("="*60)
    
    monitor = NiftyStraddleMonitor(refresh_interval=args.interval, save_csv=not args.no_csv)
    monitor.start()
    run_chart(monitor)

if __name__ == "__main__":
    main()
