"""Test OANDA API connection directly using requests."""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OANDA_API_KEY")
ACCOUNT_ID = os.getenv("OANDA_ACCOUNT_ID")
ENVIRONMENT = os.getenv("OANDA_ENVIRONMENT", "practice")

# Set base URL based on environment
if ENVIRONMENT == "live":
    BASE_URL = "https://api-fxtrade.oanda.com"
else:
    BASE_URL = "https://api-fxpractice.oanda.com"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def test_account_info():
    """Test fetching account information."""
    url = f"{BASE_URL}/v3/accounts/{ACCOUNT_ID}"
    print(f"Testing connection to OANDA {ENVIRONMENT} environment...")
    print(f"Account ID: {ACCOUNT_ID}")
    print("-" * 50)

    try:
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            data = response.json()
            account = data.get("account", {})
            print("✓ Connection successful!")
            print(f"  Balance: {account.get('balance', 'N/A')} {account.get('currency', '')}")
            print(f"  NAV: {account.get('NAV', 'N/A')}")
            print(f"  Unrealized P/L: {account.get('unrealizedPL', 'N/A')}")
            print(f"  Open Trades: {account.get('openTradeCount', 'N/A')}")
            print(f"  Open Positions: {account.get('openPositionCount', 'N/A')}")
            return True
        else:
            print(f"✗ Connection failed: {response.status_code}")
            print(f"  Error: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"✗ Request error: {e}")
        return False

def test_pricing():
    """Test fetching current prices."""
    url = f"{BASE_URL}/v3/accounts/{ACCOUNT_ID}/pricing"
    params = {"instruments": "EUR_USD,GBP_USD,USD_JPY"}

    print("\nFetching current prices...")
    print("-" * 50)

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()
            prices = data.get("prices", [])

            for price in prices:
                instrument = price.get("instrument")
                bids = price.get("bids", [{}])
                asks = price.get("asks", [{}])
                bid = bids[0].get("price", "N/A") if bids else "N/A"
                ask = asks[0].get("price", "N/A") if asks else "N/A"

                print(f"  {instrument}: Bid={bid} | Ask={ask}")

            return True
        else:
            print(f"✗ Failed to fetch prices: {response.status_code}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"✗ Request error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("OANDA API CONNECTION TEST")
    print("=" * 50)
    print()

    if test_account_info():
        test_pricing()

    print()
    print("=" * 50)
