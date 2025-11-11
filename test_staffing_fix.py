#!/usr/bin/env python3
"""
Test script to verify the staffing analysis fix for overnight shifts.
This script tests the fixed logic in reporting_service.py
"""

import pandas as pd
import sys
import os

# Add the rebuild_src directory to the path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'rebuild_src'))

from rebuild_src.reporting_service import export_staffing_analysis_to_csv

def test_staffing_analysis():
    """Test the staffing analysis with the current data files."""
    
    # Read the optimized schedule
    schedule_path = "outputs/simulations/8e89fd73-92d0-4c71-aa68-105fb6a04b32/run_1_real_world_test/optimized_schedule.csv"
    schedule_df = pd.read_csv(schedule_path)
    
    # Read the demand data (idp_forecast.csv)
    demand_path = "idp_forecast.csv"
    demand_df = pd.read_csv(demand_path)
    
    # Process demand data to match what the solver expects
    demand_df['Date'] = pd.to_datetime(demand_df['Date'])
    demand_df['Day'] = demand_df['Date'].dt.day_name()
    demand_df['Time'] = pd.to_datetime(demand_df['Time'], format='%H:%M').dt.strftime('%H:%M')
    
    # The demand data uses 'FTE' column for required staff
    # Convert to 30-minute intervals and take the maximum for each interval
    demand_processed = []
    for _, row in demand_df.iterrows():
        hour, minute = map(int, row['Time'].split(':'))
        # Round down to nearest 30 minutes
        if minute < 30:
            interval_time = f"{hour:02d}:00"
        else:
            interval_time = f"{hour:02d}:30"
        
        demand_processed.append({
            'Day': row['Day'],
            'Time': interval_time,
            'Required': int(row['FTE'])
        })
    
    demand_processed_df = pd.DataFrame(demand_processed)
    
    # Test the export function
    output_dir = "test_output"
    os.makedirs(output_dir, exist_ok=True)
    
    print("Running staffing analysis with fixed overnight shift handling...")
    export_staffing_analysis_to_csv(schedule_df, demand_processed_df, output_dir)
    
    # Read the result
    result_path = os.path.join(output_dir, "staffing_analysis.csv")
    result_df = pd.read_csv(result_path)
    
    print(f"\nGenerated staffing analysis with {len(result_df)} rows")
    print("\nSample of operational hours (14:00-23:30) on Monday:")
    monday_ops = result_df[
        (result_df['Day'] == 'Monday') & 
        (result_df['Interval_Start'] >= '14:00') & 
        (result_df['Interval_Start'] <= '23:30')
    ]
    print(monday_ops[['Interval_Start', 'Required_Staff', 'Actual_Staff']].head(10))
    
    print("\nSample of non-operational hours (06:00-13:30) on Monday:")
    monday_non_ops = result_df[
        (result_df['Day'] == 'Monday') & 
        (result_df['Interval_Start'] >= '06:00') & 
        (result_df['Interval_Start'] <= '13:30')
    ]
    print(monday_non_ops[['Interval_Start', 'Required_Staff', 'Actual_Staff']].head(10))
    
    # Check if the fix worked
    max_operational_staff = result_df[
        (result_df['Interval_Start'] >= '14:00') & 
        (result_df['Interval_Start'] <= '23:30')
    ]['Actual_Staff'].max()
    
    min_non_operational_staff = result_df[
        (result_df['Interval_Start'] >= '06:00') & 
        (result_df['Interval_Start'] <= '13:30')
    ]['Actual_Staff'].min()
    
    print(f"\nMaximum staff during operational hours (14:00-23:30): {max_operational_staff}")
    print(f"Minimum staff during non-operational hours (06:00-13:30): {min_non_operational_staff}")
    
    if max_operational_staff > 100:
        print("\n✅ FIX SUCCESSFUL: Staff are now correctly counted during operational hours!")
    else:
        print("\n❌ FIX FAILED: Still showing low staff during operational hours")
    
    return result_df

if __name__ == "__main__":
    test_staffing_analysis()