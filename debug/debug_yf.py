import yfinance as yf
import pandas as pd

print("Fetching Nifty data...")
nifty = yf.Ticker("^NSEI")

# Get Spot
try:
    hist = nifty.history(period="1d")
    spot = hist['Close'].iloc[-1]
    print(f"Spot Price: {spot}")
except Exception as e:
    print(f"Failed to get spot: {e}")

# Get Option Chain
try:
    exps = nifty.options
    print(f"Expiries: {exps[:3]}...")
    
    if exps:
        opt = nifty.option_chain(exps[0])
        print("Calls head:")
        print(opt.calls.head())
        print("Puts head:")
        print(opt.puts.head())
    else:
        print("No expiries found.")
except Exception as e:
    print(f"Failed to get options: {e}")
