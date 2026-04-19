import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from yfinance.exceptions import YFRateLimitError

def get_stock_data(ticker, period='1y'):
    """
    Fetch and validate historical stock data using yfinance
    Args:
        ticker: Stock symbol (e.g., 'AAPL')
        period: Time period to fetch (default: 1 year)
    Returns:
        DataFrame with historical data
    Raises:
        ValueError: If invalid ticker or no data available
    """
    try:
        print(f"Fetching data for {ticker} (period: {period})")  # Debug log
        # Download data with timeout
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        
        if df.empty:
            raise ValueError(f"No historical data available for {ticker}")
            
        # Validate we have recent data (ensure both dates are timezone-naive)
        latest_date = pd.to_datetime(df.index[-1]).tz_localize(None)  # Remove timezone
        current_date = pd.to_datetime('today').tz_localize(None)  # Ensure no timezone
        days_diff = (current_date - latest_date).days
        print(f"Data freshness check - Current: {current_date}, Latest: {latest_date}, Diff: {days_diff} days")  # Debug
        if days_diff > 7:
            raise ValueError(f"Data appears to be stale (last date: {latest_date.date()}, {days_diff} days old)")
            
        # Clean and prepare data
        df = df[['Close']]
        df = df.dropna()
        
        # Ensure we have enough data points
        if len(df) < 30:
            raise ValueError("Insufficient historical data (minimum 30 days required)")
            
        return df
        
    except YFRateLimitError as e:
        print(f"Rate limit error for {ticker}: {str(e)}")
        raise ValueError("Too Many Requests. Rate limited. Try after a while.")
    except Exception as e:
        import traceback
        print(f"Error details for {ticker}:")
        traceback.print_exc()
        raise ValueError(f"Error fetching data for {ticker}: {str(e)}")
