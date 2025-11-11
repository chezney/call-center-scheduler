"""
Add the required 'Day' column to the forecast data based on the Date field.
"""

import pandas as pd
import argparse
from datetime import datetime

def add_day_column(df):
    """
    Add Day column to the dataframe based on Date column
    """
    print("Adding Day column to forecast data...")
    
    # Make a copy to avoid modifying the original
    df_with_day = df.copy()
    
    # Convert Date to datetime
    df_with_day['Date'] = pd.to_datetime(df_with_day['Date'])
    
    # Extract day of week
    df_with_day['Day'] = df_with_day['Date'].dt.day_name()
    
    # Format Time column to HH:MM
    print("Formatting Time column to HH:MM...")
    # Ensure 'Time' column is string type
    df_with_day['Time'] = df_with_day['Time'].astype(str)
    # Apply formatting
    df_with_day['Time'] = df_with_day['Time'].apply(
        lambda x: f"{int(x.split(':')[0]):02d}:{x.split(':')[1]}"
    )
    print("Time column formatted successfully!")
    
    print("Day column added successfully!")
    return df_with_day

def process_file(input_file, output_file):
    """
    Process the input CSV file and save with Day column added
    """
    print(f"Reading forecast from {input_file}...")
    try:
        # Load the original forecast data
        forecast_df = pd.read_csv(input_file)
        
        # Check if Day column already exists
        if 'Day' in forecast_df.columns:
            print("Day column already exists. No preprocessing needed.")
            return True
            
        # Add the Day column
        updated_df = add_day_column(forecast_df)
        
        # Save the updated forecast with Day column
        updated_df.to_csv(output_file, index=False)
        print(f"Saved forecast with Day column to '{output_file}'")
        return True
        
    except Exception as e:
        print(f"Error processing forecast file: {str(e)}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Add Day column to forecast data')
    parser.add_argument('--input', default='idp_forecast.csv', help='Input forecast CSV file')
    parser.add_argument('--output', default='idp_forecast_with_day.csv', help='Output file name')
    
    args = parser.parse_args()
    
    success = process_file(args.input, args.output)
    
    if success:
        print("Done! The forecast file now has the Day column and can be used for scheduling.")
    else:
        print("Failed to add Day column to the forecast data.")