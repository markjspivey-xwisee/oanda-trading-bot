import os
from datetime import datetime
from dotenv import load_dotenv
from oandapyV20 import API
from oandapyV20.endpoints.pricing import PricingStream
from oandapyV20.exceptions import V20Error
import json

# Load environment variables
load_dotenv()

class TradingBot:
    def __init__(self):
        self.api_key = os.getenv('OANDA_API_KEY')
        self.account_id = os.getenv('OANDA_ACCOUNT_ID')
        self.environment = os.getenv('OANDA_ENVIRONMENT', 'practice')
        
        if not all([self.api_key, self.account_id]):
            raise ValueError("Missing required environment variables")
        
        # Initialize API connection
        self.api = API(access_token=self.api_key,
                      environment=self.environment)
        
    def stream_prices(self, instruments=['EUR_USD']):
        """
        Stream real-time forex prices
        """
        params = {
            "instruments": ",".join(instruments)
        }
        
        pricing = PricingStream(accountID=self.account_id, params=params)
        
        try:
            for price in self.api.request(pricing):
                if price['type'] == 'PRICE':
                    print(f"Timestamp: {datetime.now()}")
                    print(f"Instrument: {price['instrument']}")
                    print(f"Bid: {price['bids'][0]['price']}")
                    print(f"Ask: {price['asks'][0]['price']}")
                    print("-" * 50)
                    
        except V20Error as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    try:
        bot = TradingBot()
        print("Starting price stream...")
        bot.stream_prices()
    except Exception as e:
        print(f"Failed to initialize bot: {e}")
