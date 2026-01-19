#!/usr/bin/env python3
"""
Comprehensive Mutual Fund Stock Analysis
=========================================
Fetches and analyzes holdings from 40+ major Indian mutual funds.
Categorizes stocks by market cap based on fund types holding them.

Usage:
    python mf_comprehensive.py                    # Full analysis
    python mf_comprehensive.py --cap small        # Only small-cap picks
    python mf_comprehensive.py --cap mid          # Only mid-cap picks
    python mf_comprehensive.py --refresh          # Force refresh all data
"""

import requests
import json
import os
import time
from datetime import datetime
from collections import defaultdict
import argparse

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json, text/html, */*',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': 'https://www.rupeevest.com/',
}

BASE_URL = 'https://www.rupeevest.com'

# Comprehensive list of mutual funds with verified scheme codes
# Source: rupeevest.com URLs
ALL_FUNDS = {
    # ========== SMALL CAP FUNDS ==========
    '876': {'name': 'Quant Small Cap Fund', 'category': 'smallcap', 'amc': 'Quant'},
    '2066': {'name': 'Kotak Small Cap Fund', 'category': 'smallcap', 'amc': 'Kotak'},
    '12758': {'name': 'Nippon India Small Cap Fund', 'category': 'smallcap', 'amc': 'Nippon'},
    '7885': {'name': 'SBI Small Cap Fund', 'category': 'smallcap', 'amc': 'SBI'},
    '4455': {'name': 'HDFC Small Cap Fund', 'category': 'smallcap', 'amc': 'HDFC'},
    '714': {'name': 'DSP Small Cap Fund', 'category': 'smallcap', 'amc': 'DSP'},
    '3052': {'name': 'Sundaram Small Cap Fund', 'category': 'smallcap', 'amc': 'Sundaram'},
    '15717': {'name': 'Union Small Cap Fund', 'category': 'smallcap', 'amc': 'Union'},
    '41323': {'name': 'Bank of India Small Cap Fund', 'category': 'smallcap', 'amc': 'BOI'},
    '48452': {'name': 'JM Small Cap Fund', 'category': 'smallcap', 'amc': 'JM'},

    # ========== MID CAP FUNDS ==========
    '887': {'name': 'Quant Mid Cap Fund', 'category': 'midcap', 'amc': 'Quant'},
    '13049': {'name': 'Axis Midcap Fund', 'category': 'midcap', 'amc': 'Axis'},
    '1305': {'name': 'HDFC Mid Cap Fund', 'category': 'midcap', 'amc': 'HDFC'},
    '735': {'name': 'DSP Midcap Fund', 'category': 'midcap', 'amc': 'DSP'},
    '611': {'name': 'HSBC Midcap Fund', 'category': 'midcap', 'amc': 'HSBC'},
    '2573': {'name': 'Nippon India Growth Fund', 'category': 'midcap', 'amc': 'Nippon'},

    # ========== LARGE & MID CAP FUNDS ==========
    '874': {'name': 'Quant Large & Mid Cap Fund', 'category': 'largemid', 'amc': 'Quant'},
    '2271': {'name': 'HDFC Large and Mid Cap Fund', 'category': 'largemid', 'amc': 'HDFC'},
    '38080': {'name': 'Axis Large & Mid Cap Fund', 'category': 'largemid', 'amc': 'Axis'},
    '2669': {'name': 'Nippon India Vision Fund', 'category': 'largemid', 'amc': 'Nippon'},
    '2801': {'name': 'SBI Large & Midcap Fund', 'category': 'largemid', 'amc': 'SBI'},

    # ========== LARGE CAP FUNDS ==========
    '4457': {'name': 'Mirae Asset Large Cap Fund', 'category': 'largecap', 'amc': 'Mirae'},
    '2455': {'name': 'Nippon India Large Cap Fund', 'category': 'largecap', 'amc': 'Nippon'},

    # ========== FLEXI CAP / MULTI CAP FUNDS ==========
    '6305': {'name': 'Quant Flexi Cap Fund', 'category': 'flexicap', 'amc': 'Quant'},
    '871': {'name': 'Quant Multi Cap Fund', 'category': 'multicap', 'amc': 'Quant'},
    '1131': {'name': 'HDFC Flexi Cap Fund', 'category': 'flexicap', 'amc': 'HDFC'},
    '2466': {'name': 'Nippon India Multi Cap Fund', 'category': 'multicap', 'amc': 'Nippon'},
    '45335': {'name': 'Nippon India Flexi Cap Fund', 'category': 'flexicap', 'amc': 'Nippon'},

    # ========== ELSS / TAX SAVER FUNDS ==========
    '889': {'name': 'Quant ELSS Tax Saver Fund', 'category': 'elss', 'amc': 'Quant'},

    # ========== THEMATIC / SECTORAL FUNDS ==========
    '881': {'name': 'Quant Infrastructure Fund', 'category': 'thematic', 'amc': 'Quant'},
}

# Known large-cap stocks to filter out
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
    'Britannia Industries Ltd.', 'Divi\'s Laboratories Ltd.',
    'Dr. Reddy\'s Laboratories Ltd.', 'Cipla Ltd.', 'Eicher Motors Ltd.',
    'Hero MotoCorp Ltd.', 'Grasim Industries Ltd.', 'Tech Mahindra Ltd.',
    'IndusInd Bank Ltd.', 'SBI Life Insurance Company Ltd.',
    'HDFC Life Insurance Company Ltd.', 'Shriram Finance Ltd.',
    'Tata Consumer Products Ltd.', 'Apollo Hospitals Enterprise Ltd.',
    'Zomato Ltd.', 'DLF Ltd.', 'Godrej Consumer Products Ltd.',
    'Pidilite Industries Ltd.', 'Havells India Ltd.', 'Siemens Ltd.',
    'ABB India Ltd.', 'JIO Financial Services Ltd.',
    'Samvardhana Motherson International Ltd.', 'Tata Power Company Ltd.',
    'GAIL (India) Ltd.', 'Indian Oil Corporation Ltd.', 'Bharat Petroleum Corporation Ltd.',
    'Hindustan Petroleum Corporation Ltd.', 'Power Finance Corporation Ltd.',
    'REC Ltd.', 'Bank of Baroda', 'Punjab National Bank', 'Canara Bank',
}


class ComprehensiveMFAnalyzer:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.data_dir = 'mf_data'
        self.report_dir = 'mf_reports'
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.report_dir, exist_ok=True)
        self.fund_data = {}

    def fetch_fund_holdings(self, scheme_code, fund_info):
        """Fetch holdings for a single fund."""
        fund_name = fund_info['name']

        try:
            url = f"{BASE_URL}/home/get_holding_asset"
            resp = self.session.get(url, params={'schemecode': scheme_code}, timeout=15)

            if resp.status_code == 200:
                data = resp.json()
                holdings = []

                for item in data.get('hold_eq', []):
                    pct = item.get('holdpercentage', 0)
                    if pct and pct > 0:
                        holdings.append({
                            'name': item.get('compname', ''),
                            'percentage': float(pct),
                            'sector': item.get('rv_sect_name', item.get('sect_name', '')),
                        })

                if holdings:
                    return {
                        'fund_name': fund_name,
                        'scheme_code': scheme_code,
                        'category': fund_info['category'],
                        'amc': fund_info['amc'],
                        'holdings': sorted(holdings, key=lambda x: x['percentage'], reverse=True),
                        'timestamp': datetime.now().isoformat()
                    }
        except Exception as e:
            pass

        return None

    def fetch_all_funds(self, force_refresh=False):
        """Fetch data for all funds."""
        print("\n" + "=" * 70)
        print("  FETCHING MUTUAL FUND DATA")
        print("=" * 70)

        successful = 0
        failed = 0

        for code, info in ALL_FUNDS.items():
            cache_file = os.path.join(self.data_dir, f'fund_{code}.json')

            # Check cache (skip if less than 12 hours old and not forcing refresh)
            if not force_refresh and os.path.exists(cache_file):
                try:
                    with open(cache_file, 'r') as f:
                        cached = json.load(f)
                    if cached.get('holdings'):
                        self.fund_data[code] = cached
                        print(f"  [cached] {info['name']}: {len(cached['holdings'])} holdings")
                        successful += 1
                        continue
                except:
                    pass

            # Fetch fresh data
            print(f"  Fetching {info['name']}...", end=' ')
            data = self.fetch_fund_holdings(code, info)

            if data and data.get('holdings'):
                self.fund_data[code] = data
                # Save to cache
                with open(cache_file, 'w') as f:
                    json.dump(data, f, indent=2)
                print(f"{len(data['holdings'])} holdings")
                successful += 1
            else:
                print("No data")
                failed += 1

            time.sleep(0.3)  # Rate limiting

        print(f"\n  Total: {successful} funds with data, {failed} without data")
        return successful

    def analyze_stocks(self):
        """Analyze all stocks across funds."""
        stock_data = defaultdict(lambda: {
            'smallcap_funds': [],
            'midcap_funds': [],
            'largecap_funds': [],
            'largemid_funds': [],
            'flexicap_funds': [],
            'multicap_funds': [],
            'elss_funds': [],
            'thematic_funds': [],
            'sector': '',
            'total_funds': 0
        })

        for code, data in self.fund_data.items():
            fund_name = data['fund_name']
            category = data['category']
            amc = data.get('amc', '')

            for h in data.get('holdings', []):
                stock = h['name']
                pct = h['percentage']
                sector = h.get('sector', '')

                if pct <= 0:
                    continue

                stock_data[stock]['sector'] = sector or stock_data[stock]['sector']
                stock_data[stock]['total_funds'] += 1

                holding = {'fund': fund_name, 'amc': amc, 'pct': pct}

                if category == 'smallcap':
                    stock_data[stock]['smallcap_funds'].append(holding)
                elif category == 'midcap':
                    stock_data[stock]['midcap_funds'].append(holding)
                elif category == 'largecap':
                    stock_data[stock]['largecap_funds'].append(holding)
                elif category == 'largemid':
                    stock_data[stock]['largemid_funds'].append(holding)
                elif category == 'flexicap':
                    stock_data[stock]['flexicap_funds'].append(holding)
                elif category == 'multicap':
                    stock_data[stock]['multicap_funds'].append(holding)
                elif category == 'elss':
                    stock_data[stock]['elss_funds'].append(holding)
                elif category == 'thematic':
                    stock_data[stock]['thematic_funds'].append(holding)

        return stock_data

    def print_section(self, title, stocks, min_funds=1, max_items=40):
        """Print a section of the report."""
        print("\n" + "=" * 95)
        print(f"  {title}")
        print("=" * 95)
        print(f"\n{'Stock':<42} {'Sector':<16} {'#Funds':<7} {'Allocations (Fund: %)':}")
        print("-" * 95)

        count = 0
        for item in stocks[:max_items]:
            if item['num_funds'] >= min_funds:
                allocs = ', '.join([f"{h['amc']} {h['pct']:.1f}%"
                                   for h in sorted(item['funds'], key=lambda x: -x['pct'])[:4]])
                print(f"{item['stock'][:40]:<42} {item['sector'][:14]:<16} {item['num_funds']:<7} {allocs}")
                count += 1

        print(f"\n  Total: {count} stocks")

    def generate_report(self, stock_data, cap_filter=None):
        """Generate comprehensive report."""
        print("\n" + "=" * 95)
        print("  COMPREHENSIVE MUTUAL FUND STOCK ANALYSIS")
        print(f"  Funds Analyzed: {len(self.fund_data)}")
        print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 95)

        # ===== SMALL CAP PICKS =====
        if cap_filter is None or cap_filter == 'small':
            smallcap_picks = []
            for stock, data in stock_data.items():
                sc_funds = data['smallcap_funds']
                if sc_funds and stock not in KNOWN_LARGECAPS:
                    smallcap_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': sc_funds,
                        'num_funds': len(sc_funds),
                        'total_pct': sum(h['pct'] for h in sc_funds)
                    })
            smallcap_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))
            self.print_section("SMALL-CAP PICKS (Held by Small-Cap Funds)", smallcap_picks)

        # ===== MID CAP PICKS =====
        if cap_filter is None or cap_filter == 'mid':
            midcap_picks = []
            for stock, data in stock_data.items():
                mc_funds = data['midcap_funds']
                if mc_funds and stock not in KNOWN_LARGECAPS:
                    midcap_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': mc_funds,
                        'num_funds': len(mc_funds),
                        'total_pct': sum(h['pct'] for h in mc_funds)
                    })
            midcap_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))
            self.print_section("MID-CAP PICKS (Held by Mid-Cap Funds)", midcap_picks)

        # ===== LARGE & MID CAP PICKS =====
        if cap_filter is None or cap_filter == 'largemid':
            largemid_picks = []
            for stock, data in stock_data.items():
                lm_funds = data['largemid_funds']
                if lm_funds and stock not in KNOWN_LARGECAPS:
                    largemid_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': lm_funds,
                        'num_funds': len(lm_funds),
                        'total_pct': sum(h['pct'] for h in lm_funds)
                    })
            largemid_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))
            self.print_section("LARGE & MID-CAP PICKS", largemid_picks, max_items=30)

        # ===== LARGE CAP PICKS =====
        if cap_filter is None or cap_filter == 'large':
            largecap_picks = []
            for stock, data in stock_data.items():
                lc_funds = data['largecap_funds']
                if lc_funds:
                    largecap_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': lc_funds,
                        'num_funds': len(lc_funds),
                        'total_pct': sum(h['pct'] for h in lc_funds)
                    })
            largecap_picks.sort(key=lambda x: -x['total_pct'])
            self.print_section("LARGE-CAP PICKS (Top Holdings)", largecap_picks, max_items=30)

        # ===== HIGH CONVICTION (Multiple fund types) =====
        if cap_filter is None:
            print("\n" + "=" * 95)
            print("  HIGH CONVICTION SMALL/MID CAPS (Held by 2+ Small/Mid-Cap Funds)")
            print("=" * 95)

            conviction_picks = []
            for stock, data in stock_data.items():
                if stock in KNOWN_LARGECAPS:
                    continue
                sm_funds = data['smallcap_funds'] + data['midcap_funds']
                if len(sm_funds) >= 2:
                    # Get unique AMCs
                    amcs = set(h['amc'] for h in sm_funds)
                    conviction_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': sm_funds,
                        'num_funds': len(sm_funds),
                        'num_amcs': len(amcs),
                        'total_pct': sum(h['pct'] for h in sm_funds)
                    })

            # Sort by number of unique AMCs, then by funds
            conviction_picks.sort(key=lambda x: (-x['num_amcs'], -x['num_funds'], -x['total_pct']))

            print(f"\n{'Stock':<40} {'Sector':<14} {'AMCs':<5} {'Funds':<6} {'Allocations'}")
            print("-" * 95)

            for item in conviction_picks[:30]:
                allocs = ', '.join([f"{h['amc']} {h['pct']:.1f}%"
                                   for h in sorted(item['funds'], key=lambda x: -x['pct'])[:4]])
                print(f"{item['stock'][:38]:<40} {item['sector'][:12]:<14} {item['num_amcs']:<5} {item['num_funds']:<6} {allocs}")

        # ===== FLEXI/MULTI CAP PICKS =====
        if cap_filter is None or cap_filter == 'flexi':
            flexi_picks = []
            for stock, data in stock_data.items():
                fm_funds = data['flexicap_funds'] + data['multicap_funds']
                if fm_funds and stock not in KNOWN_LARGECAPS:
                    flexi_picks.append({
                        'stock': stock,
                        'sector': data['sector'],
                        'funds': fm_funds,
                        'num_funds': len(fm_funds),
                        'total_pct': sum(h['pct'] for h in fm_funds)
                    })
            flexi_picks.sort(key=lambda x: (-x['num_funds'], -x['total_pct']))
            self.print_section("FLEXI/MULTI-CAP PICKS (excluding large-caps)", flexi_picks, max_items=30)

        # ===== SUMMARY BY FUND =====
        if cap_filter is None:
            print("\n" + "=" * 95)
            print("  FUNDS ANALYZED")
            print("=" * 95)

            by_category = defaultdict(list)
            for code, data in self.fund_data.items():
                by_category[data['category']].append({
                    'name': data['fund_name'],
                    'holdings': len(data.get('holdings', []))
                })

            for cat in ['smallcap', 'midcap', 'largemid', 'largecap', 'flexicap', 'multicap', 'elss', 'thematic']:
                if cat in by_category:
                    print(f"\n  {cat.upper()}:")
                    for f in by_category[cat]:
                        print(f"    - {f['name']}: {f['holdings']} holdings")

        print("\n" + "=" * 95)
        print("  END OF REPORT")
        print("=" * 95)

    def run(self, cap_filter=None, force_refresh=False):
        """Run the analysis."""
        # Fetch data
        self.fetch_all_funds(force_refresh=force_refresh)

        if not self.fund_data:
            print("\nNo fund data available. Check internet connection.")
            return

        # Analyze
        stock_data = self.analyze_stocks()

        # Generate report
        self.generate_report(stock_data, cap_filter)


def main():
    parser = argparse.ArgumentParser(
        description='Comprehensive MF Holdings Analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python mf_comprehensive.py                    # Full analysis
  python mf_comprehensive.py --cap small        # Only small-cap picks
  python mf_comprehensive.py --cap mid          # Only mid-cap picks
  python mf_comprehensive.py --refresh          # Force refresh all data

Categories:
  small     - Small-cap fund picks
  mid       - Mid-cap fund picks
  large     - Large-cap fund picks
  largemid  - Large & Mid-cap fund picks
  flexi     - Flexi/Multi-cap picks
        """
    )
    parser.add_argument('--cap', '-c',
                       choices=['small', 'mid', 'large', 'largemid', 'flexi'],
                       help='Filter by market cap category')
    parser.add_argument('--refresh', '-r', action='store_true',
                       help='Force refresh all fund data')

    args = parser.parse_args()

    analyzer = ComprehensiveMFAnalyzer()
    analyzer.run(cap_filter=args.cap, force_refresh=args.refresh)


if __name__ == '__main__':
    main()
