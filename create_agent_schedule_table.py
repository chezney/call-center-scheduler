#!/usr/bin/env python3
"""
Script to convert optimized schedule CSV to agent-centric table format.
Creates a table with Agent Name, Start Time, End Time, and binary work indicators for each day.
"""

import pandas as pd
import sys
from pathlib import Path

def convert_schedule_to_agent_table(csv_file_path, output_file_path=None):
    """
    Convert the optimized schedule CSV to agent-centric table format.
    
    Args:
        csv_file_path (str): Path to the optimized_schedule.csv file
        output_file_path (str, optional): Path for output file. If None, prints to console.
    
    Returns:
        pd.DataFrame: The converted schedule table
    """
    
    # Read the schedule CSV
    df = pd.read_csv(csv_file_path)
    
    # Get unique agents
    agents = sorted(df['Assignment'].unique(), key=lambda x: int(x.split('_')[1]))
    
    # Days of the week in the desired order
    days_order = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    
    # Initialize the result table
    result_rows = []
    
    for agent in agents:
        # Get all assignments for this agent
        agent_data = df[df['Assignment'] == agent]
        
        # Get start and end times (should be consistent for each agent due to consistent shift pattern)
        start_time = agent_data['StartTime'].iloc[0]
        end_time = agent_data['EndTime'].iloc[0]
        
        # Get working days
        working_days = set(agent_data['DayOfWeek'].tolist())
        
        # Create row with binary indicators for each day
        row = {
            'Agent': agent,
            'Start Time': start_time,
            'End Time': end_time
        }
        
        # Add binary indicators for each day (1 = working, 0 = off)
        for day in days_order:
            row[day] = 1 if day in working_days else 0
        
        result_rows.append(row)
    
    # Create DataFrame
    result_df = pd.DataFrame(result_rows)
    
    # Reorder columns to match the requested format
    columns = ['Agent', 'Start Time', 'End Time'] + days_order
    result_df = result_df[columns]
    
    # Output results
    if output_file_path:
        result_df.to_csv(output_file_path, index=False)
        print(f"Agent schedule table saved to: {output_file_path}")
    else:
        print("Agent Schedule Table:")
        print("=" * 80)
        print(result_df.to_string(index=False))
    
    return result_df

def main():
    # Default path to the most recent successful simulation
    default_csv_path = "outputs/simulations/7f591565-ce38-47ec-9751-91c30af097cf/run_1_Standalone_9Hour_Enhanced_Solver_With_Restrictions/optimized_schedule.csv"
    
    # Check if file exists
    if not Path(default_csv_path).exists():
        print(f"Error: Schedule file not found at {default_csv_path}")
        print("Please provide the correct path to the optimized_schedule.csv file.")
        return
    
    # Convert and display the schedule
    output_path = "agent_schedule_table.csv"
    result_df = convert_schedule_to_agent_table(default_csv_path, output_path)
    
    # Also print a summary
    print(f"\nSummary:")
    print(f"- Total Agents: {len(result_df)}")
    print(f"- Unique Start Times: {result_df['Start Time'].nunique()}")
    print(f"- Unique End Times: {result_df['End Time'].nunique()}")
    
    # Verify each agent works exactly 5 days
    work_days_per_agent = result_df[['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']].sum(axis=1)
    print(f"- Work days per agent: {work_days_per_agent.unique()}")
    print(f"- All agents work exactly 5 days: {all(work_days_per_agent == 5)}")

if __name__ == "__main__":
    main()