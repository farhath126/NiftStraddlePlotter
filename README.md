# Nifty Live Straddle Chart

This tool fetches real-time Nifty 50 Straddle (ATM Call + Put) prices from **StraddleChart.com** and plots them live, along with the underlying Spot price.

## Features

- **Live Data**: Scrapes `straddlechart.com` every second for the latest ATM Straddle Price and Spot Price.
- **Historical Context**: Automatically pre-fills the chart with the last ~60 minutes of intraday data so you can see the trend immediately.
- **Visuals**: Displays a dual-axis chart (Cyan for Straddle Price, Magenta for Spot Price).
- **Auto-Save**: Saves a CSV of the data to `data/` and periodically updates a snapshot image of the chart to `assets/`.

## Screenshot

![Live Chart](assets/nifty_straddle_chart.png)

## Installation

1. Install Python 3.8+
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script:

```bash
python main.py
```

- The script will launch a headless Chrome browser to fetch data.
- A Matplotlib window will open showing the live graph.
- Data is saved to `data/straddle_YYYYMMDD_HHMMSS.csv`.

## Disclaimer

This tool is for educational purposes. Data is sourced from third-party websites and may be delayed or inaccurate.
