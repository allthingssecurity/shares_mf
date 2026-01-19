#!/usr/bin/env python3
"""
Indian Mutual Fund Stock Movement Tracker
==========================================
Tracks which stocks major Indian Mutual Funds are buying and selling.
Data source: rupeevest.com

Usage:
    python mf_tracker.py                    # Full analysis
    python mf_tracker.py --quick            # Quick summary only
    python mf_tracker.py --fund 876         # Track specific fund by scheme code

The script stores historical data locally and compares current holdings
with previous snapshots to detect:
- NEW: Stocks newly added to portfolios
- EXIT: Stocks completely removed from portfolios
- INCREASED: Positions that have grown
- DECREASED: Positions that have shrunk
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
from collections import defaultdict
import argparse
import os

# Configuration
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/html, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.rupeevest.com/',
    'X-Requested-With': 'XMLHttpRequest',
}

BASE_URL = 'https://www.rupeevest.com'

# Top performing equity mutual funds to track
# Format: scheme_code: fund_name
# Scheme codes verified from rupeevest.com URLs
TOP_FUNDS = {
    # Small Cap (high performers)
    '876': 'Quant Small Cap Fund',
    '2066': 'Kotak Small Cap Fund',
    '3514': 'Nippon India Small Cap Fund',
    '8989': 'SBI Small Cap Fund',
    '5623': 'Axis Small Cap Fund',

    # Flexi/Multi Cap
    '6305': 'Quant Flexi Cap Fund',
    '1010': 'Parag Parikh Flexi Cap Fund',
    '1131': 'HDFC Flexi Cap Fund',
    '2063': 'Kotak Flexi Cap Fund',

    # Mid Cap
    '887': 'Quant Mid Cap Fund',
    '1130': 'HDFC Mid-Cap Opportunities Fund',
    '2065': 'Kotak Emerging Equity Fund',
    '1104': 'DSP Midcap Fund',

    # Large Cap
    '4457': 'Mirae Asset Large Cap Fund',
    '1172': 'ICICI Prudential Bluechip Fund',
    '3508': 'SBI Blue Chip Fund',

    # Focused/Active
    '871': 'Quant Active Fund',
    '881': 'Quant Infrastructure Fund',
}


class MutualFundTracker:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.data_dir = 'mf_data'
        self.report_dir = 'mf_reports'
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.report_dir, exist_ok=True)

    def get_fund_holdings(self, scheme_code, fund_name):
        """Fetch current holdings for a mutual fund using the API."""
        print(f"  Fetching: {fund_name} ({scheme_code})...")

        try:
            # Primary endpoint - detailed holdings with sectors
            url = f"{BASE_URL}/home/get_holding_asset"
            resp = self.session.get(url, params={'schemecode': scheme_code}, timeout=30)

            if resp.status_code == 200:
                data = resp.json()
                holdings = []

                # Process equity holdings
                for item in data.get('hold_eq', []):
                    holdings.append({
                        'name': item.get('compname', ''),
                        'percentage': float(item.get('holdpercentage', 0)),
                        'sector': item.get('rv_sect_name', item.get('sect_name', '')),
                        'fincode': item.get('fincode', ''),
                        'date': item.get('invdate', '')
                    })

                return {
                    'fund_name': fund_name,
                    'scheme_code': scheme_code,
                    'holdings': sorted(holdings, key=lambda x: x['percentage'], reverse=True),
                    'timestamp': datetime.now().isoformat(),
                    'date': holdings[0]['date'] if holdings else None
                }

            # Fallback endpoint
            url = f"{BASE_URL}/functionalities/portfolio_holdings"
            resp = self.session.get(url, params={'schemecode': scheme_code}, timeout=30)

            if resp.status_code == 200:
                data = resp.json()
                holdings = []
                for item in data.get('portfolio_holdings', []):
                    holdings.append({
                        'name': item.get('compname', ''),
                        'percentage': float(item.get('holdpercentage', 0)),
                        'sector': '',
                        'fincode': '',
                        'date': ''
                    })
                return {
                    'fund_name': fund_name,
                    'scheme_code': scheme_code,
                    'holdings': sorted(holdings, key=lambda x: x['percentage'], reverse=True),
                    'timestamp': datetime.now().isoformat(),
                    'date': None
                }

        except Exception as e:
            print(f"    Error fetching {fund_name}: {e}")

        return None

    def load_previous_data(self, scheme_code):
        """Load previously saved holdings data for comparison."""
        filepath = os.path.join(self.data_dir, f'fund_{scheme_code}.json')
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                return json.load(f)
        return None

    def save_current_data(self, scheme_code, data):
        """Save current holdings data for future comparison."""
        filepath = os.path.join(self.data_dir, f'fund_{scheme_code}.json')
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def compare_holdings(self, current, previous):
        """Compare current and previous holdings to detect changes."""
        if not previous:
            return None

        current_stocks = {h['name']: h for h in current.get('holdings', [])}
        previous_stocks = {h['name']: h for h in previous.get('holdings', [])}

        changes = {
            'fund_name': current['fund_name'],
            'current_date': current.get('date'),
            'previous_date': previous.get('date'),
            'new_entries': [],
            'exits': [],
            'increased': [],
            'decreased': []
        }

        # Find new entries and increases
        for name, curr in current_stocks.items():
            if name not in previous_stocks:
                changes['new_entries'].append({
                    'stock': name,
                    'percentage': curr['percentage'],
                    'sector': curr['sector']
                })
            else:
                prev = previous_stocks[name]
                diff = curr['percentage'] - prev['percentage']
                if diff > 0.1:  # Meaningful increase (>0.1%)
                    changes['increased'].append({
                        'stock': name,
                        'previous': prev['percentage'],
                        'current': curr['percentage'],
                        'change': diff,
                        'sector': curr['sector']
                    })
                elif diff < -0.1:  # Meaningful decrease
                    changes['decreased'].append({
                        'stock': name,
                        'previous': prev['percentage'],
                        'current': curr['percentage'],
                        'change': diff,
                        'sector': curr['sector']
                    })

        # Find exits
        for name, prev in previous_stocks.items():
            if name not in current_stocks:
                changes['exits'].append({
                    'stock': name,
                    'previous_pct': prev['percentage'],
                    'sector': prev['sector']
                })

        # Sort by magnitude
        changes['increased'].sort(key=lambda x: x['change'], reverse=True)
        changes['decreased'].sort(key=lambda x: x['change'])
        changes['new_entries'].sort(key=lambda x: x['percentage'], reverse=True)
        changes['exits'].sort(key=lambda x: x['previous_pct'], reverse=True)

        return changes

    def aggregate_changes(self, all_changes):
        """Aggregate stock movements across all funds."""
        stock_activity = defaultdict(lambda: {
            'buying_funds': [],
            'selling_funds': [],
            'new_in_funds': [],
            'exited_funds': [],
            'sectors': set()
        })

        for changes in all_changes:
            if not changes:
                continue

            fund = changes['fund_name']

            for entry in changes.get('new_entries', []):
                stock_activity[entry['stock']]['new_in_funds'].append({
                    'fund': fund,
                    'pct': entry['percentage']
                })
                stock_activity[entry['stock']]['sectors'].add(entry.get('sector', ''))

            for entry in changes.get('exits', []):
                stock_activity[entry['stock']]['exited_funds'].append({
                    'fund': fund,
                    'pct': entry['previous_pct']
                })
                stock_activity[entry['stock']]['sectors'].add(entry.get('sector', ''))

            for entry in changes.get('increased', []):
                stock_activity[entry['stock']]['buying_funds'].append({
                    'fund': fund,
                    'change': entry['change']
                })
                stock_activity[entry['stock']]['sectors'].add(entry.get('sector', ''))

            for entry in changes.get('decreased', []):
                stock_activity[entry['stock']]['selling_funds'].append({
                    'fund': fund,
                    'change': abs(entry['change'])
                })
                stock_activity[entry['stock']]['sectors'].add(entry.get('sector', ''))

        return stock_activity

    def get_common_holdings(self, all_holdings):
        """Find stocks held by multiple top funds."""
        stock_count = defaultdict(lambda: {'funds': [], 'total_weight': 0, 'sectors': set()})

        for holdings_data in all_holdings:
            if not holdings_data:
                continue
            fund = holdings_data['fund_name']
            for h in holdings_data.get('holdings', [])[:30]:  # Top 30 holdings per fund
                stock_count[h['name']]['funds'].append(fund)
                stock_count[h['name']]['total_weight'] += h['percentage']
                stock_count[h['name']]['sectors'].add(h.get('sector', ''))

        # Filter to stocks held by 3+ funds
        common = {k: v for k, v in stock_count.items() if len(v['funds']) >= 3}
        return dict(sorted(common.items(), key=lambda x: len(x[1]['funds']), reverse=True))

    def generate_report(self, all_holdings, all_changes, stock_activity, common_holdings):
        """Generate comprehensive analysis report."""
        report_date = datetime.now().strftime('%Y-%m-%d')
        report_time = datetime.now().strftime('%H:%M:%S')

        lines = []
        lines.append("=" * 70)
        lines.append("    MUTUAL FUND STOCK MOVEMENT TRACKER")
        lines.append(f"    Report Generated: {report_date} {report_time}")
        lines.append("=" * 70)

        # Summary
        total_funds = len([h for h in all_holdings if h])
        lines.append(f"\nAnalyzed {total_funds} mutual funds")

        # Check if we have historical data to compare
        has_changes = any(c for c in all_changes if c)

        if has_changes:
            # SECTION: Stocks being accumulated by multiple funds
            lines.append("\n" + "=" * 70)
            lines.append("STOCKS BEING ACCUMULATED (Bought by Multiple Funds)")
            lines.append("=" * 70)

            accumulating = [(s, d) for s, d in stock_activity.items()
                           if len(d['buying_funds']) + len(d['new_in_funds']) >= 2]
            accumulating.sort(key=lambda x: len(x[1]['buying_funds']) + len(x[1]['new_in_funds']), reverse=True)

            for stock, data in accumulating[:20]:
                sector = ', '.join([s for s in data['sectors'] if s])
                new_count = len(data['new_in_funds'])
                buy_count = len(data['buying_funds'])
                lines.append(f"\n  {stock} [{sector}]")
                lines.append(f"    Funds Buying: {buy_count} | Fresh Entries: {new_count}")
                if data['new_in_funds']:
                    funds = [f"{e['fund']} ({e['pct']:.1f}%)" for e in data['new_in_funds'][:3]]
                    lines.append(f"    New in: {', '.join(funds)}")

            # SECTION: Stocks being distributed
            lines.append("\n\n" + "=" * 70)
            lines.append("STOCKS BEING DISTRIBUTED (Sold by Multiple Funds)")
            lines.append("=" * 70)

            distributing = [(s, d) for s, d in stock_activity.items()
                           if len(d['selling_funds']) + len(d['exited_funds']) >= 2]
            distributing.sort(key=lambda x: len(x[1]['selling_funds']) + len(x[1]['exited_funds']), reverse=True)

            for stock, data in distributing[:20]:
                sector = ', '.join([s for s in data['sectors'] if s])
                exit_count = len(data['exited_funds'])
                sell_count = len(data['selling_funds'])
                lines.append(f"\n  {stock} [{sector}]")
                lines.append(f"    Funds Selling: {sell_count} | Complete Exits: {exit_count}")
                if data['exited_funds']:
                    funds = [e['fund'] for e in data['exited_funds'][:3]]
                    lines.append(f"    Exited by: {', '.join(funds)}")

            # SECTION: Fresh entries
            lines.append("\n\n" + "=" * 70)
            lines.append("FRESH ENTRIES (New Stocks Added to Portfolios)")
            lines.append("=" * 70)

            new_stocks = [(s, d) for s, d in stock_activity.items() if d['new_in_funds']]
            new_stocks.sort(key=lambda x: len(x[1]['new_in_funds']), reverse=True)

            for stock, data in new_stocks[:15]:
                sector = ', '.join([s for s in data['sectors'] if s])
                funds = [f"{e['fund']} ({e['pct']:.1f}%)" for e in data['new_in_funds']]
                lines.append(f"\n  {stock} [{sector}]")
                lines.append(f"    Added by: {', '.join(funds[:3])}")

            # SECTION: Complete exits
            lines.append("\n\n" + "=" * 70)
            lines.append("COMPLETE EXITS (Stocks Fully Sold)")
            lines.append("=" * 70)

            exits = [(s, d) for s, d in stock_activity.items() if d['exited_funds']]
            exits.sort(key=lambda x: len(x[1]['exited_funds']), reverse=True)

            for stock, data in exits[:15]:
                sector = ', '.join([s for s in data['sectors'] if s])
                funds = [e['fund'] for e in data['exited_funds']]
                lines.append(f"\n  {stock} [{sector}]")
                lines.append(f"    Exited by: {', '.join(funds[:3])}")

        else:
            lines.append("\n\nNote: No historical data available for comparison.")
            lines.append("Run the script again later to see portfolio changes.")

        # SECTION: Common holdings across funds (always show)
        lines.append("\n\n" + "=" * 70)
        lines.append("CONVICTION PICKS (Stocks Held by 3+ Top Funds)")
        lines.append("=" * 70)

        for stock, data in list(common_holdings.items())[:25]:
            sector = ', '.join([s for s in data['sectors'] if s])
            num_funds = len(data['funds'])
            avg_weight = data['total_weight'] / num_funds
            lines.append(f"\n  {stock} [{sector}]")
            lines.append(f"    Held by {num_funds} funds | Avg Weight: {avg_weight:.2f}%")
            lines.append(f"    Funds: {', '.join(data['funds'][:4])}{'...' if num_funds > 4 else ''}")

        # SECTION: Individual fund summaries
        lines.append("\n\n" + "=" * 70)
        lines.append("INDIVIDUAL FUND SUMMARIES")
        lines.append("=" * 70)

        for changes in all_changes:
            if not changes:
                continue
            lines.append(f"\n  {changes['fund_name']}")
            lines.append("  " + "-" * 50)

            if changes.get('current_date'):
                lines.append(f"    Holdings as of: {changes['current_date']}")

            if changes['new_entries']:
                lines.append(f"    New Entries ({len(changes['new_entries'])}):")
                for e in changes['new_entries'][:5]:
                    lines.append(f"      + {e['stock']} ({e['percentage']:.2f}%)")

            if changes['exits']:
                lines.append(f"    Exits ({len(changes['exits'])}):")
                for e in changes['exits'][:5]:
                    lines.append(f"      - {e['stock']}")

            if changes['increased']:
                lines.append(f"    Increased ({len(changes['increased'])}): {', '.join([e['stock'] for e in changes['increased'][:3]])}")
            if changes['decreased']:
                lines.append(f"    Decreased ({len(changes['decreased'])}): {', '.join([e['stock'] for e in changes['decreased'][:3]])}")

        lines.append("\n\n" + "=" * 70)
        lines.append("    END OF REPORT")
        lines.append("=" * 70)

        return '\n'.join(lines)

    def save_report(self, report):
        """Save report to file."""
        date_str = datetime.now().strftime('%Y%m%d_%H%M')
        filepath = os.path.join(self.report_dir, f'mf_report_{date_str}.txt')
        with open(filepath, 'w') as f:
            f.write(report)
        return filepath

    def run(self, funds_to_track=None, quick=False):
        """Main execution."""
        print("\n" + "=" * 50)
        print("  MUTUAL FUND STOCK MOVEMENT TRACKER")
        print("=" * 50)

        funds = funds_to_track or TOP_FUNDS

        print(f"\nTracking {len(funds)} mutual funds...\n")

        all_holdings = []
        all_changes = []
        successful = 0
        failed = 0

        for code, name in funds.items():
            # Fetch current holdings
            current = self.get_fund_holdings(code, name)
            if current and current.get('holdings'):
                all_holdings.append(current)
                successful += 1

                # Load previous and compare
                previous = self.load_previous_data(code)
                changes = self.compare_holdings(current, previous)
                all_changes.append(changes)

                # Save current for next comparison
                self.save_current_data(code, current)
            else:
                failed += 1

            time.sleep(0.5)  # Be nice to the server

        print(f"\nFetched data for {successful}/{successful + failed} funds")

        if not any(all_holdings):
            print("\nCould not fetch any fund data. Check internet connection.")
            return

        # Aggregate and analyze
        stock_activity = self.aggregate_changes(all_changes)
        common_holdings = self.get_common_holdings(all_holdings)

        # Generate and display report
        report = self.generate_report(all_holdings, all_changes, stock_activity, common_holdings)
        print(report)

        # Save report
        filepath = self.save_report(report)
        print(f"\nReport saved to: {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description='Track mutual fund stock movements',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python mf_tracker.py                    # Full analysis
  python mf_tracker.py --fund 876         # Track specific fund (Quant Small Cap)

Scheme codes for popular funds (verified working):
  876  - Quant Small Cap Fund
  6305 - Quant Flexi Cap Fund
  887  - Quant Mid Cap Fund
  871  - Quant Active Fund
  881  - Quant Infrastructure Fund
  2066 - Kotak Small Cap Fund
  1131 - HDFC Flexi Cap Fund
  4457 - Mirae Asset Large Cap Fund
        """
    )
    parser.add_argument('--fund', '-f', type=str,
                       help='Track specific fund by scheme code')

    args = parser.parse_args()

    tracker = MutualFundTracker()

    if args.fund:
        funds = {args.fund: f'Fund {args.fund}'}
        tracker.run(funds_to_track=funds)
    else:
        tracker.run()


if __name__ == '__main__':
    main()
