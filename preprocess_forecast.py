"""
Preprocess the forecast data to add a Day column based on Date.
This ensures compatibility with the dashboard visualization.
"""

import pandas as pd
from datetime import datetime

# Load the original forecast data
print("Loading forecast data...")
forecast_df = pd.read_csv('idp_forecast.csv')

# Check if Day column already exists
if 'Day' not in forecast_df.columns:
    print("Adding Day column...")
    # Convert Date to datetime
    forecast_df['Date'] = pd.to_datetime(forecast_df['Date'])
    
    # Extract day of week
    forecast_df['Day'] = forecast_df['Date'].dt.day_name()
    
    # Save the updated forecast with Day column
    forecast_df.to_csv('idp_forecast_with_day.csv', index=False)
    print(f"Saved preprocessed forecast to 'idp_forecast_with_day.csv'")
else:
    print("Day column already exists. No preprocessing needed.")