from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import model
import data_utils
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Replace with a secure key in production

import time
import os
import pickle
from flask import request, jsonify

# In-memory user store for demonstration (replace with database in production)
users = {
    'testuser': generate_password_hash('testpassword')
}

# Simple in-memory cache for stock data: {ticker: (timestamp, dataframe)}
stock_data_cache = {}

# Cache expiration time in seconds (e.g., 24 hours)
CACHE_EXPIRATION = 86400

CACHE_DIR = "cache"
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

# Simple in-memory portfolio storage: list of dicts
portfolio = []

@app.route('/portfolio')
def portfolio_page():
    return render_template('portfolio.html')

@app.route('/api/portfolio', methods=['GET'])
def get_portfolio():
    return jsonify(portfolio)

@app.route('/api/portfolio', methods=['POST'])
def add_to_portfolio():
    data = request.get_json()
    ticker = data.get('ticker')
    quantity = data.get('quantity')
    purchase_date = data.get('purchase_date')
    if not ticker or not quantity or not purchase_date:
        return jsonify({'error': 'Missing required fields'}), 400
    # Add to portfolio
    portfolio.append({
        'ticker': ticker.upper(),
        'quantity': quantity,
        'purchase_date': purchase_date
    })
    return jsonify({'message': 'Stock added to portfolio'})

@app.route('/')
def index():
    user = session.get('user')
    return render_template('index.html', user=user)

@app.route('/predict', methods=['POST'])
def predict():
    import time as time_module
    import random
    ticker = request.form['ticker']
    days = int(request.form['days'])
    
    try:
        print(f"Starting prediction for {ticker} ({days} days)")  # Debug log
        
        # Global rate limiting for API calls with cooldown after rate limit error
        if not hasattr(predict, "last_api_call_time"):
            predict.last_api_call_time = 0
        if not hasattr(predict, "cooldown_until"):
            predict.cooldown_until = 0
        
        current_time = time_module.time()
        if current_time < predict.cooldown_until:
            wait_time = predict.cooldown_until - current_time
            print(f"In cooldown period due to previous rate limit. Waiting {wait_time:.1f} seconds.")
            time_module.sleep(wait_time)
        
        min_interval = 60  # seconds (increased from 30)
        elapsed = current_time - predict.last_api_call_time
        if elapsed < min_interval:
            wait_time = min_interval - elapsed
            print(f"Waiting {wait_time:.1f} seconds to respect API rate limit")
            time_module.sleep(wait_time)
        
        # Retry logic for fetching data to handle rate limits with exponential backoff and jitter
        max_retries = 3
        base_retry_delays = [10, 20, 40]  # seconds exponential backoff
        cache_file = os.path.join(CACHE_DIR, f"{ticker}.pkl")
        
        for attempt in range(max_retries):
            try:
                # Check persistent cache
                if os.path.exists(cache_file):
                    cache_mtime = os.path.getmtime(cache_file)
                    if time_module.time() - cache_mtime < CACHE_EXPIRATION:
                        with open(cache_file, "rb") as f:
                            df = pickle.load(f)
                        print(f"Loaded cached data for {ticker} from file")
                        break
                    else:
                        print(f"Cache expired for {ticker}, fetching new data")
                else:
                    print(f"No cache file for {ticker}, fetching data")
                
                # Delay before API call to avoid rate limit
                time_module.sleep(10)
                
                # Fetch data and save to cache file
                df = data_utils.get_stock_data(ticker)
                with open(cache_file, "wb") as f:
                    pickle.dump(df, f)
                print(f"Saved data to cache file for {ticker}")
                predict.last_api_call_time = time_module.time()
                break  # success, exit retry loop
                
            except ValueError as ve:
                error_message = str(ve)
                if "Rate limit" in error_message or "Too Many Requests" in error_message:
                    if attempt < max_retries - 1:
                        base_delay = base_retry_delays[attempt]
                        jitter = random.uniform(0, base_delay * 0.5)
                        delay = base_delay + jitter
                        print(f"Rate limit hit, retrying after {delay:.1f} seconds...")
                        time_module.sleep(delay)
                        continue
                    else:
                        # Set cooldown period of 5 minutes after final rate limit hit
                        cooldown_period = 300
                        predict.cooldown_until = time_module.time() + cooldown_period
                        print(f"Rate limit hit. Entering cooldown for {cooldown_period} seconds.")
                        return jsonify({'error': error_message}), 429
                else:
                    return jsonify({'error': error_message}), 400
        
        if df.empty:
            return jsonify({'error': 'No data available for this ticker'}), 400
        
        current_price = df['Close'].iloc[-1]
        
        # Make prediction
        prediction = model.predict_stock(df, days)
        
        # Prepare historical data for chart
        historical = {
            'dates': df.index.strftime('%Y-%m-%d').tolist(),
            'prices': df['Close'].tolist()
        }
        
        # Prepare prediction dates (next n business days)
        last_date = df.index[-1]
        prediction_dates = pd.date_range(
            start=last_date + pd.Timedelta(days=1),
            periods=days
        ).strftime('%Y-%m-%d').tolist()
        
        return jsonify({
            'prediction': prediction.tolist(),
            'current_price': float(current_price),
            'dates': prediction_dates,
            'historical': historical
        })
        
    except ValueError as e:
        import traceback
        print(f"Error occurred: {str(e)}")
        print("Traceback:")
        traceback.print_exc()
        error_message = str(e)
        if "Rate limit" in error_message or "Too Many Requests" in error_message:
            return jsonify({'error': error_message}), 429
        return jsonify({'error': error_message}), 400
    except Exception as e:
        import traceback
        print(f"Unexpected error occurred: {str(e)}")
        print("Traceback:")
        traceback.print_exc()
        return jsonify({'error': 'An unexpected error occurred.'}), 500

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    if username in users and check_password_hash(users[username], password):
        session['user'] = username
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

@app.route('/profile')
def profile():
    # Replace profile page with prediction page (index.html)
    return render_template('index.html')

@app.route('/home')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True)
