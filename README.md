# Indian Mutual Fund Stock Tracker

Track which stocks major Indian Mutual Funds are buying and selling. Analyzes 28+ funds across Small Cap, Mid Cap, Large Cap, and Flexi Cap categories.

**Data Source:** [rupeevest.com](https://www.rupeevest.com/Mutual-Fund-Holdings)

## Features

- Track holdings of 28+ major mutual funds
- Identify stocks held by multiple funds (high conviction picks)
- Filter by market cap (Small Cap, Mid Cap, Large Cap)
- Track momentum - detect net buying vs net selling over time
- Find fresh entries and complete exits

## Installation

```bash
# Clone the repository
git clone https://github.com/allthingssecurity/shares_mf.git
cd shares_mf

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Scripts Overview

| Script | Purpose |
|--------|---------|
| `mf_tracker.py` | Basic fund data fetcher and change tracker |
| `mf_comprehensive.py` | Detailed analysis by market cap category |
| `mf_momentum.py` | **Main script** - Tracks net buying/selling over time |
| `mf_analysis.py` | Quick analysis of existing data |

---

## 1. mf_momentum.py (Recommended)

**Purpose:** Identifies stocks with NET BUYING or NET SELLING across multiple funds by comparing current holdings with previous data.

### Usage

```bash
# First run - fetches data and saves as baseline
python mf_momentum.py

# Subsequent runs - compares with previous and shows momentum
python mf_momentum.py --refresh

# Only show stocks being accumulated (BUY signals)
python mf_momentum.py --buying

# Only show stocks being distributed (SELL signals)
python mf_momentum.py --selling
```

### Output Sections

1. **STOCKS BEING ACCUMULATED** - More funds buying than selling
2. **FRESH ENTRIES** - Stocks newly bought by multiple funds
3. **STOCKS BEING DISTRIBUTED** - More funds selling than buying
4. **COMPLETE EXITS** - Stocks fully sold by multiple funds

### Sample Output

```
Stock                              Buy  Sell  Net   Buyers (Fund: Change)
Kalpataru Projects International   10   0     10+   SBI:+2.6%, Kotak:+2.5%...
```

This means: 10 funds increased positions, 0 reduced. High conviction!

---

## 2. mf_comprehensive.py

**Purpose:** Analyzes holdings across 30 funds, categorized by market cap.

### Usage

```bash
# Full analysis (all categories)
python mf_comprehensive.py

# Only small-cap picks
python mf_comprehensive.py --cap small

# Only mid-cap picks
python mf_comprehensive.py --cap mid

# Only large-cap picks
python mf_comprehensive.py --cap large

# Force refresh data
python mf_comprehensive.py --refresh
```

### Output Sections

- Small-Cap Picks (stocks held by small-cap funds)
- Mid-Cap Picks (stocks held by mid-cap funds)
- Large-Cap Picks (top holdings of large-cap funds)
- High Conviction (stocks held by 2+ different AMCs)
- Flexi/Multi-Cap Picks

---

## 3. mf_tracker.py

**Purpose:** Basic fund data fetcher. Stores historical data for comparison.

### Usage

```bash
# Fetch all funds
python mf_tracker.py

# Track specific fund by scheme code
python mf_tracker.py --fund 876
```

### Scheme Codes for Popular Funds

| Code | Fund |
|------|------|
| 876 | Quant Small Cap Fund |
| 6305 | Quant Flexi Cap Fund |
| 887 | Quant Mid Cap Fund |
| 2066 | Kotak Small Cap Fund |
| 4457 | Mirae Asset Large Cap Fund |
| 1131 | HDFC Flexi Cap Fund |

---

## 4. mf_analysis.py

**Purpose:** Quick analysis of already-fetched data by market cap.

### Usage

```bash
# Full analysis
python mf_analysis.py

# Only small-cap picks
python mf_analysis.py --cap small

# Only mid-cap picks
python mf_analysis.py --cap mid
```

---

## Funds Tracked

### Small Cap (10 funds)
- Quant Small Cap, Kotak Small Cap, Nippon Small Cap
- SBI Small Cap, HDFC Small Cap, DSP Small Cap
- Sundaram Small Cap, Union Small Cap, BOI Small Cap, JM Small Cap

### Mid Cap (6 funds)
- Quant Mid Cap, Axis Midcap, HDFC Mid Cap
- DSP Midcap, HSBC Midcap, Nippon India Growth

### Large & Mid Cap (5 funds)
- Quant Large & Mid, HDFC Large & Mid, Axis Large & Mid
- SBI Large & Mid, Nippon India Vision

### Large Cap (2 funds)
- Mirae Asset Large Cap, Nippon India Large Cap

### Flexi/Multi Cap (5 funds)
- Quant Flexi Cap, Quant Multi Cap, HDFC Flexi Cap
- Nippon Multi Cap, Nippon Flexi Cap

---

## Daily/Weekly Workflow

```bash
# Activate virtual environment
source venv/bin/activate

# Run momentum tracker (recommended)
python mf_momentum.py --refresh

# Or use the shell script
./run_mf_tracker.sh
```

### Cron Setup (Optional)

Run daily at 9 PM:

```bash
crontab -e
# Add:
0 21 * * * cd /path/to/shares_mf && ./run_mf_tracker.sh >> mf_tracker.log 2>&1
```

---

## Data Storage

| Directory | Purpose |
|-----------|---------|
| `mf_data/` | Current fund holdings (mf_tracker.py) |
| `mf_data_current/` | Current holdings (mf_momentum.py) |
| `mf_data_previous/` | Previous holdings for comparison |
| `mf_reports/` | Generated reports |

---

## How to Interpret Results

### High Conviction Stocks
- Held by **multiple AMCs** (not just multiple funds from same AMC)
- Look for stocks with 5+ different AMCs buying

### Momentum Signals
- **Strong Buy:** 5+ funds buying, 0-1 selling
- **Accumulation:** More buyers than sellers
- **Distribution:** More sellers than buyers
- **Strong Sell:** Multiple funds exiting completely

### Market Cap Filter
- Small-cap funds hold true small-caps
- Stocks in both small-cap and mid-cap funds = transitioning (potential multibaggers)

---

## Notes

- MF portfolios are disclosed monthly (around 15th)
- Run the script after portfolio disclosure for latest data
- First run creates baseline; subsequent runs show changes
- Data cached locally to avoid repeated API calls

---

## License

MIT License
