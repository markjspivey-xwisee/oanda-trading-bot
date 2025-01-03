import os
from datetime import datetime
from dotenv import load_dotenv
from oandapyV20 import API
from oandapyV20.endpoints.pricing import PricingStream
from oandapyV20.endpoints.orders import OrderCreate
from oandapyV20.endpoints.positions import OpenPositions
from oandapyV20.exceptions import V20Error
import json
from typing import Dict, List
import time

# Load environment variables
load_dotenv()

class EnhancedTradingBot:
    def __init__(self):
        self.api_key = os.getenv('OANDA_API_KEY')
        self.account_id = os.getenv('OANDA_ACCOUNT_ID')
        self.environment = os.getenv('OANDA_ENVIRONMENT', 'practice')
        
        if not all([self.api_key, self.account_id]):
            raise ValueError("Missing required environment variables")
        
        # Initialize API connection
        self.api = API(access_token=self.api_key,
                      environment=self.environment)
        
        # Trading parameters
        self.instruments = ['EUR_USD']
        self.units = 1000  # Mini lot
        self.price_history: List[float] = []
        self.ma_period = 20  # Moving average period
        
    def get_open_positions(self) -> Dict:
        """Get current open positions"""
        try:
            r = OpenPositions(accountID=self.account_id)
            return self.api.request(r)
        except Exception as e:
            print(f"Error getting positions: {e}")
            return {"positions": []}

    def place_order(self, instrument: str, units: int, price: float) -> None:
        """Place a market order"""
        data = {
            "order": {
                "type": "MARKET",
                "instrument": instrument,
                "units": str(units),
                "timeInForce": "FOK",
                "positionFill": "DEFAULT"
            }
        }
        
        try:
            r = OrderCreate(accountID=self.account_id, data=data)
            response = self.api.request(r)
            print(f"Order placed: {response}")
        except Exception as e:
            print(f"Error placing order: {e}")

    def calculate_signals(self, price: float) -> str:
        """Simple moving average crossover strategy"""
        self.price_history.append(price)
        
        if len(self.price_history) > self.ma_period:
            self.price_history.pop(0)
            
            if len(self.price_history) == self.ma_period:
                ma = sum(self.price_history) / self.ma_period
                
                # Simple strategy: Buy if price crosses above MA, Sell if below
                if price > ma and self.price_history[-2] <= ma:
                    return "BUY"
                elif price < ma and self.price_history[-2] >= ma:
                    return "SELL"
        
        return "HOLD"

    def stream_and_trade(self):
        """Stream prices and execute trades based on signals"""
        params = {
            "instruments": ",".join(self.instruments)
        }
        
        pricing = PricingStream(accountID=self.account_id, params=params)
        
        try:
            print(f"Starting price stream and trading for {self.instruments}")
            
            for price in self.api.request(pricing):
                if price['type'] == 'PRICE':
                    timestamp = datetime.now()
                    instrument = price['instrument']
                    bid = float(price['bids'][0]['price'])
                    ask = float(price['asks'][0]['price'])
                    mid_price = (bid + ask) / 2
                    
                    # Generate trading signal
                    signal = self.calculate_signals(mid_price)
                    
                    print(f"\nTimestamp: {timestamp}")
                    print(f"Instrument: {instrument}")
                    print(f"Bid: {bid}")
                    print(f"Ask: {ask}")
                    print(f"Signal: {signal}")
                    
                    # Execute trades based on signal
                    if signal in ["BUY", "SELL"]:
                        # Check current positions
                        positions = self.get_open_positions()
                        has_position = any(p['instrument'] == instrument 
                                         for p in positions.get('positions', []))
                        
                        if not has_position:
                            units = self.units if signal == "BUY" else -self.units
                            self.place_order(instrument, units, mid_price)
                    
                    print("-" * 50)
                    
                    # Add small delay to prevent hitting rate limits
                    time.sleep(0.5)
                    
        except V20Error as e:
            print(f"OANDA API Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    try:
        bot = EnhancedTradingBot()
        bot.stream_and_trade()
    except Exception as e:
        print(f"Failed to initialize bot: {e}")
