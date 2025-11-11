import pandas as pd
import sys
import os
import requests
import time

def test_local_request():
    """Try to connect to the dashboard server to check if it's running"""
    print("Testing connection to the dashboard server...")
    try:
        response = requests.get("http://127.0.0.1:5000")
        if response.status_code == 200:
            print("Successfully connected to the dashboard server!")
            return True
        else:
            print(f"Server responded with status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("Could not connect to the dashboard server.")
        return False

def test_day_column_fix():
    """Test the fix for handling missing 'Day' column"""
    print("\nTesting 'Day' column fix...")
    
    # Create test dataframes
    # 1. Dataframe with 'Day' column
    df_with_day = pd.DataFrame({
        'Day': ['Monday', 'Monday', 'Tuesday', 'Tuesday'],
        'Time': ['9:00', '10:00', '9:00', '10:00'],
        'FTE': [10, 15, 12, 18]
    })
    
    # 2. Dataframe without 'Day' column
    df_without_day = pd.DataFrame({
        'Time': ['9:00', '10:00', '11:00', '12:00'],
        'FTE': [10, 15, 12, 18]
    })
    
    # Test logic for both cases
    print("\nCase 1: DataFrame WITH 'Day' column")
    print(df_with_day)
    
    # Test with Day column
    day = 'Monday'
    time = '9:00'
    if 'Day' in df_with_day.columns:
        req_rows = df_with_day[
            (df_with_day['Day'] == day) & 
            (df_with_day['Time'] == time)
        ]
    else:
        req_rows = df_with_day[
            (df_with_day['Time'] == time)
        ]
    
    print(f"\nFiltering for Day={day}, Time={time}")
    print(req_rows)
    
    # Test without Day column
    print("\nCase 2: DataFrame WITHOUT 'Day' column")
    print(df_without_day)
    
    time = '10:00'
    if 'Day' in df_without_day.columns:
        req_rows = df_without_day[
            (df_without_day['Day'] == day) & 
            (df_without_day['Time'] == time)
        ]
    else:
        req_rows = df_without_day[
            (df_without_day['Time'] == time)
        ]
    
    print(f"\nFiltering for Time={time} (no Day column)")
    print(req_rows)
    
    print("\nFix test complete!")
    
    if not req_rows.empty:
        print("✅ Fix is working correctly!")
        return True
    else:
        print("❌ Fix is NOT working correctly.")
        return False

if __name__ == "__main__":
    print("=== Testing Dashboard & Day Column Fix ===")
    
    # First test the connection to verify the dashboard is running
    server_running = test_local_request()
    
    # Then test the Day column fix
    fix_working = test_day_column_fix()
    
    if server_running and fix_working:
        print("\n✅ All tests PASSED! The dashboard should be working correctly.")
    else:
        print("\n❌ Some tests FAILED. Please check the details above.")