#!/usr/bin/env python3
"""
Mutual Fund Holdings Analysis by Market Cap
============================================
Analyzes which small-cap, mid-cap, and large-cap stocks are favored by mutual funds.

Usage:
    python mf_analysis.py                 # Full analysis
    python mf_analysis.py --cap small     # Only small-cap picks
    python mf_analysis.py --cap mid       # Only mid-cap picks
    python mf_analysis.py --cap large     # Only large-cap picks
"""

import json
import os
import argparse
from collections import defaultdict

# Fund categorization by market cap focus
FUND_CATEGORIES = {
    # Small Cap Funds
    '876': {'name': 'Quant Small Cap Fund', 'category': 'smallcap'},
    '2066': {'name': 'Kotak Small Cap Fund', 'category': 'smallcap'},
    '3514': {'name': 'Nippon India Small Cap Fund', 'category': 'smallcap'},
    '8989': {'name': 'SBI Small Cap Fund', 'category': 'smallcap'},
    '5623': {'name': 'Axis Small Cap Fund', 'category': 'smallcap'},

    # Mid Cap Funds
    '887': {'name': 'Quant Mid Cap Fund', 'category': 'midcap'},
    '1130': {'name': 'HDFC Mid-Cap Opportunities Fund', 'category': 'midcap'},
    '2065': {'name': 'Kotak Emerging Equity Fund', 'category': 'midcap'},
    '1104': {'name': 'DSP Midcap Fund', 'category': 'midcap'},

    # Large Cap Funds
    '4457': {'name': 'Mirae Asset Large Cap Fund', 'category': 'largecap'},
    '1172': {'name': 'ICICI Prudential Bluechip Fund', 'category': 'largecap'},
    '3508': {'name': 'SBI Blue Chip Fund', 'category': 'largecap'},

    # Flexi/Multi Cap Funds (can hold any cap)
    '6305': {'name': 'Quant Flexi Cap Fund', 'category': 'flexicap'},
    '1010': {'name': 'Parag Parikh Flexi Cap Fund', 'category': 'flexicap'},
    '1131': {'name': 'HDFC Flexi Cap Fund', 'category': 'flexicap'},
    '2063': {'name': 'Kotak Flexi Cap Fund', 'category': 'flexicap'},

    # Thematic/Focused
    '871': {'name': 'Quant Active Fund', 'category': 'focused'},
    '881': {'name': 'Quant Infrastructure Fund', 'category': 'thematic'},
}

# Known large-cap stocks to filter out from small/mid cap analysis
KNOWN_LARGECAPS = {
    'Reliance Industries Ltd.', 'HDFC Bank Ltd.', 'ICICI Bank Ltd.',
    'Infosys Ltd.', 'Tata Consultancy Services Ltd.', 'Bharti Airtel Ltd.',
    'ITC Ltd.', 'Larsen & Toubro Ltd.', 'State Bank Of India', 'Axis Bank Ltd.',
    'Kotak Mahindra Bank Ltd.', 'Hindustan Unilever Ltd.', 'Bajaj Finance Ltd.',
    'Maruti Suzuki India Ltd.', 'Asian Paints Ltd.', 'HCL Technologies Ltd.',
    'Sun Pharmaceutical Industries Ltd.', 'Titan Company Ltd.', 'Wipro Ltd.',
    'Mahindra & Mahindra Ltd.', 'NTPC Ltd.', 'Power Grid Corporation Of India Ltd.',
    'Tata Motors Ltd.', 'Tata Steel Ltd.', 'JSW Steel Ltd.', 'UltraTech Cement Ltd.',
    'Adani Enterprises Ltd.', 'Adani Ports & Special Economic Zone Ltd.',
    'Adani Power Ltd.', 'Adani Green Energy Ltd.', 'Coal India Ltd.',
    'Oil & Natural Gas Corporation Ltd.', 'Life Insurance Corporation of India',
    'Bajaj Auto Ltd.', 'Bajaj Finserv Ltd.', 'Nestle India Ltd.',
    'Britannia Industries Ltd.', 'Divi\'s Laboratories Ltd.', 'Dr. Reddy\'s Laboratories Ltd.',
    'Cipla Ltd.', 'Eicher Motors Ltd.', 'Hero MotoCorp Ltd.', 'Grasim Industries Ltd.',
    'Tech Mahindra Ltd.', 'IndusInd Bank Ltd.', 'SBI Life Insurance Company Ltd.',
    'HDFC Life Insurance Company Ltd.', 'Shriram Finance Ltd.', 'Tata Consumer Products Ltd.',
    'Apollo Hospitals Enterprise Ltd.', 'Zomato Ltd.', 'DLF Ltd.', 'Godrej Consumer Products Ltd.',
    'Pidilite Industries Ltd.', 'Havells India Ltd.', 'Siemens Ltd.', 'ABB India Ltd.',
    'JIO Financial Services Ltd.', 'Samvardhana Motherson International Ltd.',
}


class MFAnalyzer:
    def __init__(self, data_dir='mf_data'):
        self.data_dir = data_dir
        self.fund_data = {}
        self.load_data()

    def load_data(self):
        """Load all fund data from JSON files."""
        for f in os.listdir(self.data_dir):
            if f.endswith('.json'):
                scheme_code = f.replace('fund_', '').replace('.json', '')
                with open(os.path.join(self.data_dir, f)) as file:
                    data = json.load(file)
                    if data.get('holdings'):
                        self.fund_data[scheme_code] = data

    def get_fund_category(self, scheme_code):
        """Get the category of a fund."""
        if scheme_code in FUND_CATEGORIES:
            return FUND_CATEGORIES[scheme_code]['category']
        return 'unknown'

    def analyze_by_cap(self, cap_filter=None):
        """Analyze stocks grouped by market cap category."""

        # Collect all stocks with their fund holdings
        stock_data = defaultdict(lambda: {
            'smallcap_funds': [],
            'midcap_funds': [],
            'largecap_funds': [],
            'flexicap_funds': [],
            'other_funds': [],
            'sector': '',
            'total_allocation': 0
        })

        for scheme_code, data in self.fund_data.items():
            fund_name = data.get('fund_name', 'Unknown')
            category = self.get_fund_category(scheme_code)

            for h in data.get('holdings', []):
                stock = h['name']
                pct = h.get('percentage', 0)
                sector = h.get('sector', '')

                if pct <= 0:
                    continue

                stock_data[stock]['sector'] = sector or stock_data[stock]['sector']
                stock_data[stock]['total_allocation'] += pct

                holding_info = {'fund': fund_name, 'pct': pct}

                if category == 'smallcap':
                    stock_data[stock]['smallcap_funds'].append(holding_info)
                elif category == 'midcap':
                    stock_data[stock]['midcap_funds'].append(holding_info)
                elif category == 'largecap':
                    stock_data[stock]['largecap_funds'].append(holding_info)
                elif category == 'flexicap':
                    stock_data[stock]['flexicap_funds'].append(holding_info)
                else:
                    stock_data[stock]['other_funds'].append(holding_info)

        return stock_data

    def print_smallcap_picks(self, stock_data):
        """Print stocks favored by small-cap fund managers."""
        print("\n" + "=" * 90)
        print("  SMALL-CAP PICKS (Stocks held by Small-Cap Funds)")
        print("  Excludes known large-caps to focus on true small-cap opportunities")
        print("=" * 90)

        # Filter: held by small-cap funds, not a known large-cap
        smallcap_picks = []
        for stock, data in stock_data.items():
            if data['smallcap_funds'] and stock not in KNOWN_LARGECAPS:
                total_smallcap_pct = sum(h['pct'] for h in data['smallcap_funds'])
                smallcap_picks.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'funds': data['smallcap_funds'],
                    'total_pct': total_smallcap_pct,
                    'num_funds': len(data['smallcap_funds'])
                })

        # Sort by number of small-cap funds holding, then by total allocation
        smallcap_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))

        print(f"\n{'Stock':<40} {'Sector':<18} {'#Funds':<7} {'Allocations'}")
        print("-" * 90)

        for item in smallcap_picks[:40]:
            funds_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in sorted(item['funds'], key=lambda x: -x['pct'])[:3]])
            print(f"{item['stock'][:38]:<40} {item['sector'][:16]:<18} {item['num_funds']:<7} {funds_str}")

        return smallcap_picks

    def print_midcap_picks(self, stock_data):
        """Print stocks favored by mid-cap fund managers."""
        print("\n" + "=" * 90)
        print("  MID-CAP PICKS (Stocks held by Mid-Cap Funds)")
        print("  Excludes known large-caps to focus on true mid-cap opportunities")
        print("=" * 90)

        # Filter: held by mid-cap funds, not a known large-cap
        midcap_picks = []
        for stock, data in stock_data.items():
            if data['midcap_funds'] and stock not in KNOWN_LARGECAPS:
                total_midcap_pct = sum(h['pct'] for h in data['midcap_funds'])
                midcap_picks.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'funds': data['midcap_funds'],
                    'total_pct': total_midcap_pct,
                    'num_funds': len(data['midcap_funds'])
                })

        midcap_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))

        print(f"\n{'Stock':<40} {'Sector':<18} {'#Funds':<7} {'Allocations'}")
        print("-" * 90)

        for item in midcap_picks[:40]:
            funds_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in sorted(item['funds'], key=lambda x: -x['pct'])[:3]])
            print(f"{item['stock'][:38]:<40} {item['sector'][:16]:<18} {item['num_funds']:<7} {funds_str}")

        return midcap_picks

    def print_largecap_picks(self, stock_data):
        """Print stocks favored by large-cap fund managers."""
        print("\n" + "=" * 90)
        print("  LARGE-CAP PICKS (Top Holdings of Large-Cap Funds)")
        print("=" * 90)

        largecap_picks = []
        for stock, data in stock_data.items():
            if data['largecap_funds']:
                total_pct = sum(h['pct'] for h in data['largecap_funds'])
                largecap_picks.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'funds': data['largecap_funds'],
                    'total_pct': total_pct,
                    'num_funds': len(data['largecap_funds'])
                })

        largecap_picks.sort(key=lambda x: (-x['total_pct']))

        print(f"\n{'Stock':<40} {'Sector':<18} {'#Funds':<7} {'Allocations'}")
        print("-" * 90)

        for item in largecap_picks[:30]:
            funds_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in sorted(item['funds'], key=lambda x: -x['pct'])[:3]])
            print(f"{item['stock'][:38]:<40} {item['sector'][:16]:<18} {item['num_funds']:<7} {funds_str}")

        return largecap_picks

    def print_hidden_gems(self, stock_data):
        """Print stocks that appear in both small-cap and mid-cap funds (transitioning stocks)."""
        print("\n" + "=" * 90)
        print("  HIDDEN GEMS (Stocks held by BOTH Small-Cap AND Mid-Cap Funds)")
        print("  These could be emerging companies getting noticed across fund categories")
        print("=" * 90)

        gems = []
        for stock, data in stock_data.items():
            if data['smallcap_funds'] and data['midcap_funds'] and stock not in KNOWN_LARGECAPS:
                all_funds = data['smallcap_funds'] + data['midcap_funds']
                total_pct = sum(h['pct'] for h in all_funds)
                gems.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'smallcap_funds': data['smallcap_funds'],
                    'midcap_funds': data['midcap_funds'],
                    'total_pct': total_pct,
                    'total_funds': len(all_funds)
                })

        gems.sort(key=lambda x: (-x['total_funds'], -x['total_pct']))

        if not gems:
            print("\n  No stocks found in both small-cap and mid-cap funds.")
            return gems

        print(f"\n{'Stock':<40} {'Sector':<18} {'Small-Cap Funds':<25} {'Mid-Cap Funds'}")
        print("-" * 90)

        for item in gems[:20]:
            sc_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in item['smallcap_funds'][:2]])
            mc_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in item['midcap_funds'][:2]])
            print(f"{item['stock'][:38]:<40} {item['sector'][:16]:<18} {sc_str:<25} {mc_str}")

        return gems

    def print_high_conviction(self, stock_data, min_funds=2, exclude_largecaps=True):
        """Print high conviction small/mid cap picks (held by multiple funds)."""
        print("\n" + "=" * 90)
        print(f"  HIGH CONVICTION SMALL/MID-CAP PICKS (Held by {min_funds}+ Small/Mid-Cap Funds)")
        print("=" * 90)

        picks = []
        for stock, data in stock_data.items():
            if exclude_largecaps and stock in KNOWN_LARGECAPS:
                continue

            sm_funds = data['smallcap_funds'] + data['midcap_funds']
            if len(sm_funds) >= min_funds:
                picks.append({
                    'stock': stock,
                    'sector': data['sector'],
                    'funds': sm_funds,
                    'total_pct': sum(h['pct'] for h in sm_funds),
                    'num_funds': len(sm_funds)
                })

        picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))

        print(f"\n{'Stock':<40} {'Sector':<18} {'#Funds':<7} {'Total %':<9} {'Top Allocations'}")
        print("-" * 100)

        for item in picks[:30]:
            funds_str = ', '.join([f"{h['fund'].split()[0]} {h['pct']:.1f}%" for h in sorted(item['funds'], key=lambda x: -x['pct'])[:3]])
            print(f"{item['stock'][:38]:<40} {item['sector'][:16]:<18} {item['num_funds']:<7} {item['total_pct']:<9.1f} {funds_str}")

        return picks

    def run_full_analysis(self, cap_filter=None):
        """Run complete analysis."""
        if not self.fund_data:
            print("No fund data found. Run mf_tracker.py first to fetch data.")
            return

        print("\n" + "=" * 90)
        print("  MUTUAL FUND HOLDINGS ANALYSIS BY MARKET CAP")
        print(f"  Analyzing {len(self.fund_data)} funds")
        print("=" * 90)

        stock_data = self.analyze_by_cap()

        if cap_filter is None or cap_filter == 'small':
            self.print_smallcap_picks(stock_data)

        if cap_filter is None or cap_filter == 'mid':
            self.print_midcap_picks(stock_data)

        if cap_filter is None or cap_filter == 'large':
            self.print_largecap_picks(stock_data)

        if cap_filter is None:
            self.print_hidden_gems(stock_data)
            self.print_high_conviction(stock_data)

        print("\n" + "=" * 90)
        print("  END OF ANALYSIS")
        print("=" * 90)


def main():
    parser = argparse.ArgumentParser(
        description='Analyze MF holdings by market cap',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python mf_analysis.py                 # Full analysis
  python mf_analysis.py --cap small     # Only small-cap picks
  python mf_analysis.py --cap mid       # Only mid-cap picks
  python mf_analysis.py --cap large     # Only large-cap picks
        """
    )
    parser.add_argument('--cap', '-c', choices=['small', 'mid', 'large'],
                       help='Filter by market cap category')

    args = parser.parse_args()

    analyzer = MFAnalyzer()
    analyzer.run_full_analysis(cap_filter=args.cap)


if __name__ == '__main__':
    main()
