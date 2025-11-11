import pandas as pd
import sys

def update_schedule_optimizer():
    """
    Update the schedule_optimizer_dashboard.py script to handle missing 'Day' column
    """
    print("Fixing 'Day' column issue in schedule_optimizer_dashboard.py...")
    
    # Read the file
    with open('schedule_optimizer_dashboard.py', 'r') as f:
        content = f.read()
    
    # Find the section that needs to be updated
    original = """            # Find the corresponding requirement from the forecast
            req_rows = schedule_data['forecast'][
                (schedule_data['forecast']['Day'] == day) & 
                (schedule_data['forecast']['Time'] == time)
            ]"""
    
    updated = """            # Find the corresponding requirement from the forecast
            # Handle cases where 'Day' column might not exist
            if 'Day' in schedule_data['forecast'].columns:
                req_rows = schedule_data['forecast'][
                    (schedule_data['forecast']['Day'] == day) & 
                    (schedule_data['forecast']['Time'] == time)
                ]
            else:
                # If 'Day' column doesn't exist, just match by time
                req_rows = schedule_data['forecast'][
                    (schedule_data['forecast']['Time'] == time)
                ]"""
    
    # Replace the content
    new_content = content.replace(original, updated)
    
    # Write back to the file
    with open('schedule_optimizer_dashboard.py', 'w') as f:
        f.write(new_content)
    
    print("Fix applied successfully!")

if __name__ == "__main__":
    update_schedule_optimizer()
    print("Please run 'run_dashboard.bat' to test the updated dashboard.")