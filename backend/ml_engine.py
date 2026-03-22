import pandas as pd
import numpy as np
import xgboost as xgb
from datetime import date, timedelta
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from .models import Product, SalesHistory

# --- Core Functions ---

def preprocess_sales_data(sales_data: List[Dict]) -> pd.DataFrame:
    """
    Converts raw sales records into a time-series DataFrame with engineered features.
    
    Args:
        sales_data: List of dicts, e.g., [{"date": "2023-01-01", "units_sold": 5}, ...]
        
    Returns:
        pd.DataFrame: DataFrame with columns [date, units_sold, day_of_week, month, is_weekend, lag_1, lag_7, rolling_mean_7d]
        indexed by date.
    """
    if not sales_data:
        return pd.DataFrame()

    df = pd.DataFrame(sales_data)
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')
    
    # Resample to ensure every day is present; fill missing with 0
    df = df.resample('D').sum().fillna(0)
    
    # Feature Engineering
    df['day_of_week'] = df.index.dayofweek
    df['month'] = df.index.month
    df['is_weekend'] = df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
    
    # Lag Features (Shifted to prevent data leakage during training)
    df['lag_1'] = df['units_sold'].shift(1)
    df['lag_7'] = df['units_sold'].shift(7)
    
    # Rolling Statistics
    df['rolling_mean_7d'] = df['units_sold'].shift(1).rolling(window=7).mean()
    
    # Drop rows with NaN values created by shifting/rolling (first 7 days)
    df = df.dropna()
    
    return df

def forecast_demand(df: pd.DataFrame, forecast_days: int = 60) -> List[float]:
    """
    Trains an XGBoost model on historical data and recursively predicts future demand.
    """
    if df.empty or len(df) < 14: # Minimum data requirement for lags/rolling
        # Fallback: simple average if not enough history for ML
        return [df['units_sold'].mean()] * forecast_days if not df.empty else [0] * forecast_days

    # Prepare Training Data
    features = ['day_of_week', 'month', 'is_weekend', 'lag_1', 'lag_7', 'rolling_mean_7d']
    X = df[features]
    y = df['units_sold']
    
    # Initialize and Train Model
    model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100, max_depth=3, learning_rate=0.1)
    model.fit(X, y)
    
    # Recursive Forecasting Loop
    predictions = []
    
    # Start with the last known data point
    last_row = df.iloc[-1].copy()
    current_date = df.index[-1] + timedelta(days=1)
    
    # We need a history buffer to calculate rolling means dynamically
    # For simplicity in this recursive step, we'll maintain a sliding window of past 'units_sold'
    history_sold = df['units_sold'].tolist()

    for _ in range(forecast_days):
        # Construct feature vector for 'tomorrow'
        # lag_1 is the last value in history (either real or predicted)
        lag_1 = history_sold[-1]
        # lag_7 is from 7 days ago
        lag_7 = history_sold[-7] if len(history_sold) >= 7 else np.mean(history_sold)
        # rolling_mean_7d
        rolling_mean_7d = np.mean(history_sold[-7:]) if len(history_sold) >= 7 else np.mean(history_sold)
        
        # Date features
        day_of_week = current_date.weekday()
        month = current_date.month
        is_weekend = 1 if day_of_week >= 5 else 0
        
        # Create input row
        input_features = pd.DataFrame([{
            'day_of_week': day_of_week,
            'month': month,
            'is_weekend': is_weekend,
            'lag_1': lag_1,
            'lag_7': lag_7,
            'rolling_mean_7d': rolling_mean_7d
        }])
        
        # Predict
        pred = model.predict(input_features)[0]
        # Ensure non-negative predictions for sales
        pred = max(0.0, float(pred))
        
        predictions.append(pred)
        history_sold.append(pred) # Append prediction to history for next iteration's lags
        current_date += timedelta(days=1)
        
    return predictions

def calculate_procurement_action(
    predictions: List[float], 
    current_stock: int, 
    lead_time_days: int, 
    buffer_days: int = 5, 
    moq: int = 0
) -> Dict:
    """
    Determines if and when to reorder based on predicted stockout.
    """
    cumulative_sales = np.cumsum(predictions)
    
    # Find Stockout Date
    # numpy.searchsorted finds the first index where cumulative sales > current stock
    # If it never exceeds, index will be len(predictions)
    stockout_idx = np.searchsorted(cumulative_sales, current_stock)
    
    today = date.today()
    
    if stockout_idx < len(predictions):
        days_until_stockout = int(stockout_idx)
        predicted_stockout_date = today + timedelta(days=days_until_stockout)
        
        # Calculate Order Trigger Date
        # Trigger = Stockout Date - (Lead Time + Buffer)
        # If today is 20th, Stockout is 30th (10 days away). Lead time 7, Buffer 5 = 12 days needed.
        # Trigger = 30th - 12 days = 18th. Since 18th < 20th (Today), we are LATE and must order NOW.
        days_needed = lead_time_days + buffer_days
        order_trigger_date = predicted_stockout_date - timedelta(days=days_needed)
        
        requires_action = order_trigger_date <= today
        
        # Calculate Recommended Qty
        # We want to cover sales for (Lead Time + Buffer) days starting from when we run out? 
        # Usually, reorder qty is based on Cycle Stock + Safety Stock. 
        # Simple Logic from Spec: "Sum predictions for 30 days following stockout"
        
        # Predictions array is 0-indexed starting "tomorrow".
        # Stockout happens at index `stockout_idx`.
        # We need coverage for 30 days AFTER stockout.
        start_coverage_idx = stockout_idx
        end_coverage_idx = min(start_coverage_idx + 30, len(predictions))
        
        if start_coverage_idx < len(predictions):
            future_demand = sum(predictions[start_coverage_idx:end_coverage_idx])
            
            # If we ran out of prediction range (e.g. stockout is at day 55, we only have 60 days predicted),
            # we might under-calculate. Let's extrapolate simply if needed, or just take what we have.
            # For robust MVP, taking what we have is safer than guessing.
            
            recommended_qty = int(future_demand)
        else:
            recommended_qty = 0
            
    else:
        # No stockout predicted in forecast range
        return {
            "requires_action": False,
            "predicted_stockout_date": None,
            "recommended_order_date": None,
            "recommended_qty": 0,
            "status": "Healthy"
        }

    # Respect MOQ
    if recommended_qty < moq:
        recommended_qty = moq

    return {
        "requires_action": requires_action,
        "predicted_stockout_date": predicted_stockout_date,
        "recommended_order_date": order_trigger_date,
        "recommended_qty": recommended_qty,
        "status": "Critical" if requires_action else "Low Stock"
    }

# --- Main Orchestrator ---

def predict_stockout(product_id: int, db: Session) -> Optional[Dict]:
    """
    Orchestrates the ML pipeline for a single product.
    Fetches data -> Preprocesses -> Forecasts -> Decides Action.
    """
    # 1. Fetch Data
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return None
        
    sales_history = db.query(SalesHistory).filter(SalesHistory.product_id == product_id).all()
    if not sales_history:
        return None

    # Convert SQLAlchemy objects to list of dicts
    data = [{"date": s.date, "units_sold": s.units_sold} for s in sales_history]
    
    # 2. Preprocess
    df = preprocess_sales_data(data)
    
    # 3. Forecast
    forecast = forecast_demand(df, forecast_days=90) # Forecast 90 days out
    
    # 4. Decision Logic
    supplier = product.supplier
    lead_time = supplier.lead_time_days if supplier else 7
    moq = product.minimum_order_qty or 0
    
    decision = calculate_procurement_action(
        predictions=forecast,
        current_stock=product.current_stock,
        lead_time_days=lead_time,
        buffer_days=7, # 1 week safety buffer
        moq=moq
    )
    
    # Rename keys to match what agent.py expects, or update agent.py?
    # agent.py expects: 'predicted_stockout_date', 'recommended_reorder_qty'
    
    return {
        "product_id": product.id,
        "sku": product.sku,
        "current_stock": product.current_stock,
        "predicted_stockout_date": decision["predicted_stockout_date"],
        "recommended_reorder_qty": decision["recommended_qty"],
        "requires_action": decision["requires_action"],
        "status": decision["status"]
    }
