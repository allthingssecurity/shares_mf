#!/usr/bin/env python3
"""
Mutual Fund Momentum Tracker
============================
Identifies stocks with NET BUYING or NET SELLING across multiple funds.
Compares current holdings with previous month to find:
- Stocks being ACCUMULATED (multiple funds increasing positions)
- Stocks being DISTRIBUTED (multiple funds decreasing positions)
- Fresh entries and complete exits

Usage:
    python mf_momentum.py                  # Full momentum analysis
    python mf_momentum.py --buying         # Only show net buying
    python mf_momentum.py --selling        # Only show net selling
    python mf_momentum.py --refresh        # Force refresh current data
"""

import requests
import json
import os
import time
from datetime import datetime
from collections import defaultdict
import argparse
import shutil

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json, text/html, */*',
    'X-Requested-With': 'XMLHttpRequest',
}

BASE_URL = 'https://www.rupeevest.com'

# All funds to track
ALL_FUNDS = {
    # Small Cap
    '876': {'name': 'Quant Small Cap', 'cat': 'SC', 'amc': 'Quant'},
    '2066': {'name': 'Kotak Small Cap', 'cat': 'SC', 'amc': 'Kotak'},
    '12758': {'name': 'Nippon Small Cap', 'cat': 'SC', 'amc': 'Nippon'},
    '7885': {'name': 'SBI Small Cap', 'cat': 'SC', 'amc': 'SBI'},
    '4455': {'name': 'HDFC Small Cap', 'cat': 'SC', 'amc': 'HDFC'},
    '714': {'name': 'DSP Small Cap', 'cat': 'SC', 'amc': 'DSP'},
    '3052': {'name': 'Sundaram Small Cap', 'cat': 'SC', 'amc': 'Sundaram'},
    '15717': {'name': 'Union Small Cap', 'cat': 'SC', 'amc': 'Union'},
    '41323': {'name': 'BOI Small Cap', 'cat': 'SC', 'amc': 'BOI'},
    '48452': {'name': 'JM Small Cap', 'cat': 'SC', 'amc': 'JM'},

    # Mid Cap
    '887': {'name': 'Quant Mid Cap', 'cat': 'MC', 'amc': 'Quant'},
    '13049': {'name': 'Axis Midcap', 'cat': 'MC', 'amc': 'Axis'},
    '1305': {'name': 'HDFC Mid Cap', 'cat': 'MC', 'amc': 'HDFC'},
    '735': {'name': 'DSP Midcap', 'cat': 'MC', 'amc': 'DSP'},
    '611': {'name': 'HSBC Midcap', 'cat': 'MC', 'amc': 'HSBC'},
    '2573': {'name': 'Nippon Growth', 'cat': 'MC', 'amc': 'Nippon'},

    # Large & Mid Cap
    '874': {'name': 'Quant Large&Mid', 'cat': 'LM', 'amc': 'Quant'},
    '2271': {'name': 'HDFC Large&Mid', 'cat': 'LM', 'amc': 'HDFC'},
    '38080': {'name': 'Axis Large&Mid', 'cat': 'LM', 'amc': 'Axis'},
    '2801': {'name': 'SBI Large&Mid', 'cat': 'LM', 'amc': 'SBI'},

    # Large Cap
    '4457': {'name': 'Mirae Large Cap', 'cat': 'LC', 'amc': 'Mirae'},
    '2455': {'name': 'Nippon Large Cap', 'cat': 'LC', 'amc': 'Nippon'},

    # Flexi/Multi Cap
    '6305': {'name': 'Quant Flexi Cap', 'cat': 'FC', 'amc': 'Quant'},
    '871': {'name': 'Quant Multi Cap', 'cat': 'FC', 'amc': 'Quant'},
    '1131': {'name': 'HDFC Flexi Cap', 'cat': 'FC', 'amc': 'HDFC'},
    '2466': {'name': 'Nippon Multi Cap', 'cat': 'FC', 'amc': 'Nippon'},

    # Thematic
    '881': {'name': 'Quant Infra', 'cat': 'TH', 'amc': 'Quant'},
    '889': {'name': 'Quant ELSS', 'cat': 'TH', 'amc': 'Quant'},
}

KNOWN_LARGECAPS = {
    'Reliance Industries Ltd.', 'HDFC Bank Ltd.', 'ICICI Bank Ltd.',
    'Infosys Ltd.', 'Tata Consultancy Services Ltd.', 'Bharti Airtel Ltd.',
    'ITC Ltd.', 'Larsen & Toubro Ltd.', 'State Bank Of India', 'Axis Bank Ltd.',
    'Kotak Mahindra Bank Ltd.', 'Hindustan Unilever Ltd.', 'Bajaj Finance Ltd.',
    'Maruti Suzuki India Ltd.', 'HCL Technologies Ltd.', 'Wipro Ltd.',
    'Tata Motors Ltd.', 'Tata Steel Ltd.', 'JSW Steel Ltd.',
    'Adani Enterprises Ltd.', 'Adani Power Ltd.', 'Adani Green Energy Ltd.',
    'Life Insurance Corporation of India', 'Bajaj Auto Ltd.',
    'Britannia Industries Ltd.', 'Tech Mahindra Ltd.', 'NTPC Ltd.',
    'Power Grid Corporation Of India Ltd.', 'Coal India Ltd.',
    'Oil & Natural Gas Corporation Ltd.', 'Tata Power Company Ltd.',
}


class MomentumTracker:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.current_dir = 'mf_data_current'
        self.previous_dir = 'mf_data_previous'
        os.makedirs(self.current_dir, exist_ok=True)
        os.makedirs(self.previous_dir, exist_ok=True)

    def fetch_fund_holdings(self, scheme_code, fund_info):
        """Fetch current holdings for a fund."""
        try:
            url = f"{BASE_URL}/home/get_holding_asset"
            resp = self.session.get(url, params={'schemecode': scheme_code}, timeout=15)

            if resp.status_code == 200:
                data = resp.json()
                holdings = {}

                for item in data.get('hold_eq', []):
                    name = item.get('compname', '')
                    pct = item.get('holdpercentage', 0)
                    if name and pct and pct > 0:
                        holdings[name] = {
                            'pct': float(pct),
                            'sector': item.get('rv_sect_name', item.get('sect_name', '')),
                        }

                if holdings:
                    return {
                        'fund': fund_info['name'],
                        'amc': fund_info['amc'],
                        'cat': fund_info['cat'],
                        'holdings': holdings,
                        'date': datetime.now().strftime('%Y-%m-%d')
                    }
        except:
            pass
        return None

    def rotate_data(self):
        """Move current data to previous before fetching new."""
        # Clear previous
        if os.path.exists(self.previous_dir):
            for f in os.listdir(self.previous_dir):
                filepath = os.path.join(self.previous_dir, f)
                if os.path.isfile(filepath):
                    os.remove(filepath)

        # Move current to previous
        if os.path.exists(self.current_dir):
            for f in os.listdir(self.current_dir):
                src = os.path.join(self.current_dir, f)
                dst = os.path.join(self.previous_dir, f)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)

    def fetch_all_funds(self, force_refresh=False):
        """Fetch data for all funds."""
        print("\n" + "=" * 70)
        print("  FETCHING CURRENT FUND DATA")
        print("=" * 70)

        # Check if we have existing current data
        existing_files = os.listdir(self.current_dir) if os.path.exists(self.current_dir) else []

        if existing_files and not force_refresh:
            # Check age of data
            sample_file = os.path.join(self.current_dir, existing_files[0])
            with open(sample_file, 'r') as f:
                sample = json.load(f)
            data_date = sample.get('date', '')
            today = datetime.now().strftime('%Y-%m-%d')

            if data_date == today:
                print(f"  Using cached data from today ({today})")
                print(f"  Use --refresh to force new fetch")
                return True
            else:
                print(f"  Previous data from {data_date}, fetching fresh data...")
                self.rotate_data()
        elif force_refresh and existing_files:
            print("  Force refresh requested, rotating data...")
            self.rotate_data()

        successful = 0
        for code, info in ALL_FUNDS.items():
            print(f"  Fetching {info['name']}...", end=' ', flush=True)
            data = self.fetch_fund_holdings(code, info)

            if data:
                filepath = os.path.join(self.current_dir, f'fund_{code}.json')
                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)
                print(f"{len(data['holdings'])} holdings")
                successful += 1
            else:
                print("No data")

            time.sleep(0.3)

        print(f"\n  Fetched {successful}/{len(ALL_FUNDS)} funds")
        return successful > 0

    def load_data(self, directory):
        """Load all fund data from a directory."""
        data = {}
        if not os.path.exists(directory):
            return data

        for f in os.listdir(directory):
            if f.endswith('.json'):
                code = f.replace('fund_', '').replace('.json', '')
                with open(os.path.join(directory, f), 'r') as file:
                    raw = json.load(file)

                    # Handle old format (holdings as list) vs new format (holdings as dict)
                    holdings = raw.get('holdings', {})
                    if isinstance(holdings, list):
                        # Convert list to dict
                        holdings_dict = {}
                        for h in holdings:
                            name = h.get('name', '')
                            if name:
                                holdings_dict[name] = {
                                    'pct': h.get('percentage', 0),
                                    'sector': h.get('sector', '')
                                }
                        raw['holdings'] = holdings_dict

                        # Also fix fund name if missing
                        if 'fund' not in raw:
                            raw['fund'] = raw.get('fund_name', 'Unknown')
                        if 'amc' not in raw:
                            raw['amc'] = 'Unknown'
                        if 'cat' not in raw:
                            raw['cat'] = 'Unknown'

                    data[code] = raw
        return data

    def calculate_momentum(self):
        """Calculate momentum (changes) for all stocks."""
        current = self.load_data(self.current_dir)
        previous = self.load_data(self.previous_dir)

        if not current:
            print("\nNo current data available. Run with --refresh first.")
            return None

        # Track changes per stock
        stock_changes = defaultdict(lambda: {
            'sector': '',
            'buyers': [],      # Funds that increased position
            'sellers': [],     # Funds that decreased position
            'new_entries': [], # Funds that newly bought
            'exits': [],       # Funds that completely sold
            'holders': [],     # All funds currently holding
            'total_current_pct': 0,
            'total_change': 0,
        })

        # Process each fund
        for code, curr_data in current.items():
            fund = curr_data['fund']
            amc = curr_data['amc']
            cat = curr_data['cat']

            curr_holdings = curr_data.get('holdings', {})
            prev_holdings = previous.get(code, {}).get('holdings', {}) if previous else {}

            # Check each current holding
            for stock, curr_info in curr_holdings.items():
                curr_pct = curr_info['pct']
                prev_pct = prev_holdings.get(stock, {}).get('pct', 0)

                stock_changes[stock]['sector'] = curr_info.get('sector', '') or stock_changes[stock]['sector']
                stock_changes[stock]['total_current_pct'] += curr_pct
                stock_changes[stock]['holders'].append({'fund': fund, 'amc': amc, 'cat': cat, 'pct': curr_pct})

                change = curr_pct - prev_pct
                stock_changes[stock]['total_change'] += change

                if prev_pct == 0 and curr_pct > 0:
                    # New entry
                    stock_changes[stock]['new_entries'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'pct': curr_pct
                    })
                    stock_changes[stock]['buyers'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'pct': curr_pct, 'change': curr_pct, 'type': 'NEW'
                    })
                elif change > 0.1:  # Meaningful increase (>0.1%)
                    stock_changes[stock]['buyers'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'pct': curr_pct, 'change': change, 'type': 'ADD'
                    })
                elif change < -0.1:  # Meaningful decrease
                    stock_changes[stock]['sellers'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'pct': curr_pct, 'change': change, 'type': 'REDUCE'
                    })

            # Check for exits (in previous but not in current)
            for stock, prev_info in prev_holdings.items():
                if stock not in curr_holdings:
                    prev_pct = prev_info['pct']
                    stock_changes[stock]['exits'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'prev_pct': prev_pct
                    })
                    stock_changes[stock]['sellers'].append({
                        'fund': fund, 'amc': amc, 'cat': cat, 'pct': 0, 'change': -prev_pct, 'type': 'EXIT'
                    })
                    stock_changes[stock]['total_change'] -= prev_pct

        return stock_changes

    def print_accumulation(self, stock_changes, min_buyers=2, exclude_largecaps=True):
        """Print stocks being accumulated."""
        print("\n" + "=" * 100)
        print("  STOCKS BEING ACCUMULATED (Net Buying by Multiple Funds)")
        print("  Sorted by: Number of buyers, then total % change")
        print("=" * 100)

        accumulating = []
        for stock, data in stock_changes.items():
            if exclude_largecaps and stock in KNOWN_LARGECAPS:
                continue

            num_buyers = len(data['buyers'])
            num_sellers = len(data['sellers'])

            if num_buyers >= min_buyers and num_buyers > num_sellers:
                # Get unique AMCs buying
                buying_amcs = set(b['amc'] for b in data['buyers'])
                accumulating.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'buyers': data['buyers'],
                    'sellers': data['sellers'],
                    'new_entries': data['new_entries'],
                    'num_buyers': num_buyers,
                    'num_sellers': num_sellers,
                    'num_amcs': len(buying_amcs),
                    'total_change': data['total_change'],
                    'net_score': num_buyers - num_sellers
                })

        # Sort by net score, then by number of AMCs, then by total change
        accumulating.sort(key=lambda x: (-x['net_score'], -x['num_amcs'], -x['total_change']))

        print(f"\n{'Stock':<38} {'Sector':<14} {'Buy':<4} {'Sell':<5} {'Net':<4} {'Buyers (Fund: Change)'}")
        print("-" * 100)

        for item in accumulating[:40]:
            buyers_str = ', '.join([
                f"{b['fund']}:{'+' if b['change']>0 else ''}{b['change']:.1f}%{'[NEW]' if b['type']=='NEW' else ''}"
                for b in sorted(item['buyers'], key=lambda x: -x['change'])[:4]
            ])

            print(f"{item['stock'][:36]:<38} {item['sector'][:12]:<14} {item['num_buyers']:<4} {item['num_sellers']:<5} {item['net_score']:+<4} {buyers_str}")

        return accumulating

    def print_distribution(self, stock_changes, min_sellers=2, exclude_largecaps=True):
        """Print stocks being distributed."""
        print("\n" + "=" * 100)
        print("  STOCKS BEING DISTRIBUTED (Net Selling by Multiple Funds)")
        print("  Sorted by: Number of sellers, then total % change")
        print("=" * 100)

        distributing = []
        for stock, data in stock_changes.items():
            if exclude_largecaps and stock in KNOWN_LARGECAPS:
                continue

            num_buyers = len(data['buyers'])
            num_sellers = len(data['sellers'])

            if num_sellers >= min_sellers and num_sellers > num_buyers:
                selling_amcs = set(s['amc'] for s in data['sellers'])
                distributing.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'buyers': data['buyers'],
                    'sellers': data['sellers'],
                    'exits': data['exits'],
                    'num_buyers': num_buyers,
                    'num_sellers': num_sellers,
                    'num_amcs': len(selling_amcs),
                    'total_change': data['total_change'],
                    'net_score': num_sellers - num_buyers
                })

        distributing.sort(key=lambda x: (-x['net_score'], -x['num_amcs'], x['total_change']))

        print(f"\n{'Stock':<38} {'Sector':<14} {'Sell':<5} {'Buy':<4} {'Net':<4} {'Sellers (Fund: Change)'}")
        print("-" * 100)

        for item in distributing[:40]:
            sellers_str = ', '.join([
                f"{s['fund']}:{s['change']:.1f}%{'[EXIT]' if s['type']=='EXIT' else ''}"
                for s in sorted(item['sellers'], key=lambda x: x['change'])[:4]
            ])

            print(f"{item['stock'][:36]:<38} {item['sector'][:12]:<14} {item['num_sellers']:<5} {item['num_buyers']:<4} {item['net_score']:+<4} {sellers_str}")

        return distributing

    def print_fresh_entries(self, stock_changes, min_entries=2, exclude_largecaps=True):
        """Print stocks with multiple fresh entries."""
        print("\n" + "=" * 100)
        print("  FRESH ENTRIES (Stocks Newly Bought by Multiple Funds)")
        print("=" * 100)

        fresh = []
        for stock, data in stock_changes.items():
            if exclude_largecaps and stock in KNOWN_LARGECAPS:
                continue

            if len(data['new_entries']) >= min_entries:
                amcs = set(e['amc'] for e in data['new_entries'])
                fresh.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'entries': data['new_entries'],
                    'num_entries': len(data['new_entries']),
                    'num_amcs': len(amcs),
                    'total_pct': sum(e['pct'] for e in data['new_entries'])
                })

        fresh.sort(key=lambda x: (-x['num_amcs'], -x['num_entries'], -x['total_pct']))

        print(f"\n{'Stock':<40} {'Sector':<14} {'#New':<5} {'AMCs':<5} {'New Positions (Fund: %)'}")
        print("-" * 100)

        for item in fresh[:30]:
            entries_str = ', '.join([
                f"{e['fund']}:{e['pct']:.1f}%"
                for e in sorted(item['entries'], key=lambda x: -x['pct'])[:4]
            ])
            print(f"{item['stock'][:38]:<40} {item['sector'][:12]:<14} {item['num_entries']:<5} {item['num_amcs']:<5} {entries_str}")

        return fresh

    def print_complete_exits(self, stock_changes, min_exits=2, exclude_largecaps=True):
        """Print stocks with multiple complete exits."""
        print("\n" + "=" * 100)
        print("  COMPLETE EXITS (Stocks Fully Sold by Multiple Funds)")
        print("=" * 100)

        exits = []
        for stock, data in stock_changes.items():
            if exclude_largecaps and stock in KNOWN_LARGECAPS:
                continue

            if len(data['exits']) >= min_exits:
                amcs = set(e['amc'] for e in data['exits'])
                exits.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'exits': data['exits'],
                    'num_exits': len(data['exits']),
                    'num_amcs': len(amcs),
                    'total_sold': sum(e['prev_pct'] for e in data['exits'])
                })

        exits.sort(key=lambda x: (-x['num_amcs'], -x['num_exits'], -x['total_sold']))

        print(f"\n{'Stock':<40} {'Sector':<14} {'#Exit':<6} {'AMCs':<5} {'Exited By (Fund: prev %)'}")
        print("-" * 100)

        for item in exits[:30]:
            exits_str = ', '.join([
                f"{e['fund']}:{e['prev_pct']:.1f}%"
                for e in sorted(item['exits'], key=lambda x: -x['prev_pct'])[:4]
            ])
            print(f"{item['stock'][:38]:<40} {item['sector'][:12]:<14} {item['num_exits']:<6} {item['num_amcs']:<5} {exits_str}")

        return exits

    def print_summary(self, stock_changes):
        """Print overall summary."""
        has_previous = len(os.listdir(self.previous_dir)) > 0 if os.path.exists(self.previous_dir) else False

        print("\n" + "=" * 100)
        print("  SUMMARY")
        print("=" * 100)

        if not has_previous:
            print("\n  NOTE: No previous data for comparison!")
            print("  This is the first run. Run again later to see momentum changes.")
            print("  Data has been saved. Next run will show buying/selling trends.")
        else:
            # Count stats
            total_buying = sum(1 for s, d in stock_changes.items() if len(d['buyers']) > len(d['sellers']))
            total_selling = sum(1 for s, d in stock_changes.items() if len(d['sellers']) > len(d['buyers']))
            total_new = sum(1 for s, d in stock_changes.items() if d['new_entries'])
            total_exits = sum(1 for s, d in stock_changes.items() if d['exits'])

            print(f"\n  Stocks with net buying:  {total_buying}")
            print(f"  Stocks with net selling: {total_selling}")
            print(f"  Stocks with new entries: {total_new}")
            print(f"  Stocks with exits:       {total_exits}")

    def run(self, show_buying=True, show_selling=True, force_refresh=False):
        """Run the momentum analysis."""
        # Fetch data
        if not self.fetch_all_funds(force_refresh=force_refresh):
            return

        # Calculate momentum
        stock_changes = self.calculate_momentum()
        if not stock_changes:
            return

        print("\n" + "=" * 100)
        print("  MUTUAL FUND MOMENTUM ANALYSIS")
        print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 100)

        # Check if we have previous data
        has_previous = len(os.listdir(self.previous_dir)) > 0 if os.path.exists(self.previous_dir) else False

        if has_previous:
            if show_buying:
                self.print_accumulation(stock_changes)
                self.print_fresh_entries(stock_changes)

            if show_selling:
                self.print_distribution(stock_changes)
                self.print_complete_exits(stock_changes)

        self.print_summary(stock_changes)

        print("\n" + "=" * 100)
        print("  END OF REPORT")
        print("=" * 100)


def main():
    parser = argparse.ArgumentParser(
        description='MF Momentum Tracker - Find stocks with net buying/selling',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python mf_momentum.py                  # Full momentum analysis
  python mf_momentum.py --buying         # Only show accumulation
  python mf_momentum.py --selling        # Only show distribution
  python mf_momentum.py --refresh        # Force refresh data

How it works:
  1. First run: Fetches current holdings and saves them
  2. Subsequent runs: Compares with previous data to find changes
  3. Shows stocks where multiple funds are buying or selling
        """
    )
    parser.add_argument('--buying', '-b', action='store_true',
                       help='Only show stocks being accumulated')
    parser.add_argument('--selling', '-s', action='store_true',
                       help='Only show stocks being distributed')
    parser.add_argument('--refresh', '-r', action='store_true',
                       help='Force refresh current data')

    args = parser.parse_args()

    show_buying = True
    show_selling = True

    if args.buying and not args.selling:
        show_selling = False
    elif args.selling and not args.buying:
        show_buying = False

    tracker = MomentumTracker()
    tracker.run(show_buying=show_buying, show_selling=show_selling, force_refresh=args.refresh)


if __name__ == '__main__':
    main()
