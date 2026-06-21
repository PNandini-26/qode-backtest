"""
OPTIONAL / BONUS: Screener.in scraper.

yfinance gives ~4 years of annual fundamentals which is enough to run the
full backtest pipeline end-to-end. If you want deeper history (10 yrs)
or India-specific metrics exactly as Screener computes them, you can
extend this scraper.

Screener.in renders data server-side in HTML tables, so BeautifulSoup
works without needing a headless browser. You will need to be logged in
(via requests.Session + cookies) to access more than the first few years
of data on some pages - free tier shows ~10 years for most ratios already
without login.

This file is intentionally a minimal working stub showing the pattern -
extend the `parse_ratio_table` function for whichever rows you need.
"""
import time
import requests
from bs4 import BeautifulSoup
from sqlalchemy import text

from app.core.database import SessionLocal

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}


def get_screener_page(nse_symbol_no_suffix: str) -> BeautifulSoup:
    """nse_symbol_no_suffix e.g. 'RELIANCE' (no .NS suffix)."""
    url = f"https://www.screener.in/company/{nse_symbol_no_suffix}/consolidated/"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "lxml")


def parse_ratio_table(soup: BeautifulSoup, section_id: str):
    """
    Screener pages have sections like #profit-loss, #balance-sheet, #cash-flow,
    #ratios each containing a <table> of yearly figures. This parses one
    such table into {row_label: [values_per_year...]}.
    """
    section = soup.find("section", id=section_id)
    if not section:
        return {}
    table = section.find("table")
    if not table:
        return {}

    rows = {}
    for tr in table.find_all("tr"):
        cells = [td.get_text(strip=True).replace(",", "") for td in tr.find_all(["td", "th"])]
        if not cells:
            continue
        label = cells[0]
        values = cells[1:]
        rows[label] = values
    return rows


def scrape_company(nse_symbol_no_suffix: str):
    """
    Example usage - returns the raw parsed sections. Mapping these into
    the `financials` / `metrics` table schema is straightforward: match
    row labels (e.g. 'Sales', 'Net Profit', 'ROCE %') to the relevant
    columns and insert similarly to fetch_fundamentals.py's store_financials().
    """
    soup = get_screener_page(nse_symbol_no_suffix)
    return {
        "profit_loss": parse_ratio_table(soup, "profit-loss"),
        "balance_sheet": parse_ratio_table(soup, "balance-sheet"),
        "cash_flow": parse_ratio_table(soup, "cash-flow"),
        "ratios": parse_ratio_table(soup, "ratios"),
    }


if __name__ == "__main__":
    # quick demo on a single company
    data = scrape_company("RELIANCE")
    for section, rows in data.items():
        print(f"\n--- {section} ---")
        for label, values in list(rows.items())[:5]:
            print(f"  {label}: {values}")
        time.sleep(1)
