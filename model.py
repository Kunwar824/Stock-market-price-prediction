import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
import pandas as pd

def predict_stock(data, days_to_predict=7):
    """
    Predict future stock prices using polynomial regression
    Args:
        data: DataFrame with historical stock data
        days_to_predict: Number of days to predict ahead
    Returns:
        Array of predicted prices
    Raises:
        ValueError: If input data is invalid
    """
    try:
        print(f"Starting prediction with {len(data)} data points")  # Debug log
        
        # Validate input data
        if len(data) < 10:
            raise ValueError("Insufficient data points for prediction (minimum 10 required)")
        if 'Close' not in data.columns:
            raise ValueError("DataFrame missing required 'Close' column")
            
        # Prepare data
        X = np.array(range(len(data))).reshape(-1, 1)
        y = data['Close'].values
        
        # Create polynomial features
        poly = PolynomialFeatures(degree=3)
        X_poly = poly.fit_transform(X)
        
        # Train model
        model = LinearRegression()
        model.fit(X_poly, y)
        
        # Predict future days
        future_days = np.array(range(len(data), len(data) + days_to_predict)).reshape(-1, 1)
        future_poly = poly.transform(future_days)
        predictions = model.predict(future_poly)
        
        # Validate predictions
        if any(np.isnan(predictions)) or any(np.isinf(predictions)):
            raise ValueError("Prediction resulted in invalid values (NaN or infinity)")
            
        return predictions
        
    except Exception as e:
        print(f"Prediction failed: {str(e)}")
        raise
