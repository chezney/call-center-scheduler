"""
This module provides the Reporting & Visualization Service for the Scheduler Program.

It is responsible for aggregating data from optimized schedules and calculating key
performance indicators (KPIs) to evaluate schedule quality and effectiveness.
"""

import pandas as pd
from collections import Counter
from typing import Dict, List, Any

import matplotlib.pyplot as plt
import seaborn as sns
import os
import base64

def plot_day_off_distribution(day_off_distribution: Dict[str, int], output_dir: str):
    """
    Generates and saves a bar chart showing the distribution of day-off patterns.
    """
    patterns = list(day_off_distribution.keys())  # Keys are already strings now
    counts = list(day_off_distribution.values())

    plt.figure(figsize=(12, 8))
    sns.barplot(x=counts, y=patterns, orient='h')
    plt.xlabel("Number of Agents")
    plt.ylabel("Day-Off Pattern")
    plt.title("Distribution of Day-Off Patterns")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "day_off_distribution.png"))
    plt.close()

def plot_staffing_levels(optimized_schedule: pd.DataFrame, demand: pd.DataFrame, output_dir: str):
    """
    Generates and saves a line chart comparing scheduled staffing vs. required staff.
    """
    staffing_levels = _get_staffing_levels(optimized_schedule, demand)
    demand = demand.copy()
    demand['Time'] = pd.to_datetime(demand['Time'], format='%H:%M').dt.time
    
    # Handle different column names for day of week
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    if req_col == 'FTE':
        demand = demand.rename(columns={'FTE': 'Required'})
    
    merged_data = pd.merge(staffing_levels, demand, on=['DayOfWeek', 'Time'], how='left')
    
    # Pivot for plotting
    plot_data = merged_data.pivot_table(index='Time', columns='DayOfWeek', values=['Scheduled', 'Required'])
    
    # Order by days of the week
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    fig, axes = plt.subplots(len(days_order), 1, figsize=(15, 20), sharex=True)
    
    for i, day in enumerate(days_order):
        ax = axes[i]
        if ('Scheduled', day) in plot_data.columns and ('Required', day) in plot_data.columns:
            ax.plot(plot_data.index.astype(str), plot_data[('Scheduled', day)], label='Scheduled')
            ax.plot(plot_data.index.astype(str), plot_data[('Required', day)], label='Required', linestyle='--')
            ax.set_ylabel("Staff Count")
            ax.set_title(day)
            ax.legend()
            ax.grid(True)

    plt.xlabel("Time of Day")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "staffing_levels_comparison.png"))
    plt.close()

def plot_staffing_gap_heatmap(optimized_schedule: pd.DataFrame, demand: pd.DataFrame, output_dir: str):
    """
    Generates and saves a heatmap of staffing gaps (Scheduled - Required).
    """
    staffing_levels = _get_staffing_levels(optimized_schedule, demand)
    demand = demand.copy()
    demand['Time'] = pd.to_datetime(demand['Time'], format='%H:%M').dt.time
    
    # Handle different column names for day of week
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    if req_col == 'FTE':
        demand = demand.rename(columns={'FTE': 'Required'})
    
    merged_data = pd.merge(staffing_levels, demand, on=['DayOfWeek', 'Time'], how='left')
    merged_data['Gap'] = merged_data['Scheduled'] - merged_data['Required']
    
    heatmap_data = merged_data.pivot_table(index='Time', columns='DayOfWeek', values='Gap')
    
    # Order columns by day of the week
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    heatmap_data = heatmap_data.reindex(columns=days_order)

    plt.figure(figsize=(14, 10))
    sns.heatmap(heatmap_data, cmap="coolwarm", annot=True, fmt=".0f")
    plt.title("Staffing Gap Heatmap (Scheduled - Required)")
    plt.xlabel("Day of Week")
    plt.ylabel("Time of Day")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "staffing_gap_heatmap.png"))
    plt.close()

def generate_visualizations(optimized_schedule: pd.DataFrame, demand: pd.DataFrame, output_dir: str = "outputs"):
    """
    Generates and saves all visualizations.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    day_off_dist = calculate_day_off_distribution(optimized_schedule)
    plot_day_off_distribution(day_off_dist, output_dir)
    
    plot_staffing_levels(optimized_schedule, demand.copy(), output_dir)
    
    plot_staffing_gap_heatmap(optimized_schedule, demand.copy(), output_dir)

def normalize_time_string(time_str):
    """Normalize time strings that might have hours >= 24"""
    if not isinstance(time_str, str):
        return time_str
    
    parts = time_str.split(':')
    if len(parts) != 2:
        return time_str
    
    hours = int(parts[0])
    minutes = int(parts[1])
    
    # Normalize hours to 0-23 range
    if hours >= 24:
        hours = hours % 24
    
    return f"{hours:02d}:{minutes:02d}"

def calculate_shift_duration_hours(start_time_str, end_time_str):
    """Calculate shift duration in hours, handling overnight shifts"""
    # Normalize times first
    start_time_str = normalize_time_string(start_time_str)
    end_time_str = normalize_time_string(end_time_str)
    
    # Parse times
    start_hour, start_minute = map(int, start_time_str.split(':'))
    end_hour, end_minute = map(int, end_time_str.split(':'))
    
    # Convert to minutes
    start_minutes = start_hour * 60 + start_minute
    end_minutes = end_hour * 60 + end_minute
    
    # If end time is before start time, it's an overnight shift
    if end_minutes <= start_minutes:
        # Add 24 hours (1440 minutes) to end time
        end_minutes += 1440
    
    # Calculate duration in hours
    duration_hours = (end_minutes - start_minutes) / 60.0
    
    return duration_hours

def calculate_coverage_ratio(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> float:
    """
    Calculates the coverage ratio, defined as the ratio of scheduled staff-hours to
    required staff-hours based on the demand forecast.
    """
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    # Changed to 30 minute intervals (0.5 hours)
    total_required_staff_hours = demand[req_col].sum() * 0.5
    
    # Calculate shift durations with overnight handling
    total_scheduled_staff_hours = 0
    for _, row in optimized_schedule.iterrows():
        try:
            duration = calculate_shift_duration_hours(row['StartTime'], row['EndTime'])
            total_scheduled_staff_hours += duration
        except Exception as e:
            print(f"Warning: Error calculating shift duration for {row['StartTime']}-{row['EndTime']}: {e}")
            # Default to 9 hours if calculation fails
            total_scheduled_staff_hours += 9.0
    
    if total_required_staff_hours == 0:
        return 1.0 if total_scheduled_staff_hours == 0 else float('inf')
        
    return total_scheduled_staff_hours / total_required_staff_hours

def _get_staffing_levels(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> pd.DataFrame:
    """Helper to create a dataframe of staffing levels for each interval that has demand."""
    staffing_levels = []
    
    # Get unique days from demand data
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    demand['Time'] = demand['Time'].apply(lambda x: x.strftime('%H:%M') if isinstance(x, pd.Timestamp) else x)
    
    for day in demand['DayOfWeek'].unique():
        day_demand = demand[demand['DayOfWeek'] == day]
        
        # Only calculate staffing for intervals that have demand
        for _, demand_row in day_demand.iterrows():
            time_interval_str = demand_row['Time']
            time_interval = pd.to_datetime(time_interval_str, format='%H:%M').time()
            
            scheduled_staff = 0
            for _, shift in optimized_schedule[optimized_schedule['DayOfWeek'] == day].iterrows():
                start_time = pd.to_datetime(shift['StartTime'], format='%H:%M').time()
                end_time = pd.to_datetime(shift['EndTime'], format='%H:%M').time()
                if start_time <= time_interval < end_time:
                    scheduled_staff += 1
            staffing_levels.append({'DayOfWeek': day, 'Time': time_interval, 'Scheduled': scheduled_staff})
    
    return pd.DataFrame(staffing_levels)

def calculate_understaffed_intervals(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> int:
    """
    Calculates the total number of time intervals where the number of scheduled staff
    is less than the required staff.
    """
    staffing_levels = _get_staffing_levels(optimized_schedule, demand)
    demand = demand.copy()
    demand['Time'] = pd.to_datetime(demand['Time'], format='%H:%M').dt.time
    
    # Handle different column names for day of week
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    if req_col == 'FTE':
        demand = demand.rename(columns={'FTE': 'Required'})
    
    merged_data = pd.merge(staffing_levels, demand, on=['DayOfWeek', 'Time'])
    
    return int((merged_data['Scheduled'] < merged_data['Required']).sum())

def calculate_overstaffed_intervals(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> int:
    """
    Calculates the total number of time intervals where the number of scheduled staff
    is greater than the required staff.
    """
    staffing_levels = _get_staffing_levels(optimized_schedule, demand)
    demand = demand.copy()
    demand['Time'] = pd.to_datetime(demand['Time'], format='%H:%M').dt.time
    
    # Handle different column names for day of week
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    if req_col == 'FTE':
        demand = demand.rename(columns={'FTE': 'Required'})
    
    merged_data = pd.merge(staffing_levels, demand, on=['DayOfWeek', 'Time'])
    
    return int((merged_data['Scheduled'] > merged_data['Required']).sum())

def calculate_total_absolute_gap(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> int:
    """
    Calculates the total absolute difference between scheduled staff and required
    staff across all time intervals.
    """
    staffing_levels = _get_staffing_levels(optimized_schedule, demand)
    demand = demand.copy()
    demand['Time'] = pd.to_datetime(demand['Time'], format='%H:%M').dt.time
    
    # Handle different column names for day of week
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand.columns else 'Day'
    if day_col == 'Day':
        demand = demand.rename(columns={'Day': 'DayOfWeek'})
    
    # Handle different column names for required staff
    req_col = 'Required' if 'Required' in demand.columns else 'FTE'
    if req_col == 'FTE':
        demand = demand.rename(columns={'FTE': 'Required'})
    
    merged_data = pd.merge(staffing_levels, demand, on=['DayOfWeek', 'Time'])
    
    return int(abs(merged_data['Scheduled'] - merged_data['Required']).sum())

def calculate_day_off_distribution(optimized_schedule: pd.DataFrame) -> Dict[str, int]:
    """
    Calculates the distribution of day-off patterns across all agents in the schedule.
    """
    all_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    agent_work_days = optimized_schedule.groupby('Assignment')['DayOfWeek'].unique().apply(list).to_dict()
    
    day_off_patterns = []
    for agent, work_days in agent_work_days.items():
        off_days = sorted([day for day in all_days if day not in work_days])
        day_off_patterns.append(tuple(off_days))
    
    # Convert tuple keys to string keys for JSON serialization
    pattern_counts = Counter(day_off_patterns)
    return {"-".join(pattern): count for pattern, count in pattern_counts.items()}

def generate_report(optimized_schedule: pd.DataFrame, demand: pd.DataFrame) -> Dict[str, Any]:
    """
    Generates a comprehensive report of all key performance indicators.
    """
    report = {
        "coverage_ratio": calculate_coverage_ratio(optimized_schedule, demand),
        "total_understaffed_intervals": calculate_understaffed_intervals(optimized_schedule, demand),
        "total_overstaffed_intervals": calculate_overstaffed_intervals(optimized_schedule, demand),
        "total_absolute_gap": calculate_total_absolute_gap(optimized_schedule, demand),
        "day_off_distribution": calculate_day_off_distribution(optimized_schedule),
    }
    return report


def export_staffing_analysis_to_csv(
    schedule_df: pd.DataFrame,
    demand_df: pd.DataFrame,
    output_dir: str
):
    """
    Calculates required, actual, overs, and unders staffing levels per interval
    and exports the data to a CSV file.
    Only processes intervals that have actual demand data.
    """
    # Ensure demand_df has 'Day' and 'Time' columns and 'Time' is in minutes
    # This assumes demand_df is already processed by DataProcessor
    
    # Handle different column names for required staff in demand_df
    req_col = 'Required' if 'Required' in demand_df.columns else 'FTE'
    day_col = 'DayOfWeek' if 'DayOfWeek' in demand_df.columns else 'Day'
    
    # Prepare demand_df for merging: ensure 'Time' is string HH:MM and 'Day' is consistent
    demand_df_processed = demand_df.copy()
    demand_df_processed['Time'] = demand_df_processed['Time'].apply(lambda x: x.strftime('%H:%M') if isinstance(x, pd.Timestamp) else x)
    if day_col != 'Day':
        demand_df_processed = demand_df_processed.rename(columns={day_col: 'Day'})
    if req_col != 'Required':
        demand_df_processed = demand_df_processed.rename(columns={req_col: 'Required'})

    analysis_data = []

    # Get unique days from demand data
    days = demand_df_processed['Day'].unique()

    for day in days:
        # Get only the intervals that have actual demand for this day
        day_demand = demand_df_processed[demand_df_processed['Day'] == day]
        
        # Process each interval that has demand
        for _, interval_row in day_demand.iterrows():
            interval_start_str = interval_row['Time']
            interval_minutes = int(interval_start_str.split(':')[0]) * 60 + int(interval_start_str.split(':')[1])
            interval_end_minutes = interval_minutes + 30
            interval_end_str = f"{interval_end_minutes // 60:02d}:{interval_end_minutes % 60:02d}"

            required_staff = int(interval_row['Required']) # Ensure it's an integer

            # Calculate actual staff for this interval
            actual_staff = 0

            # Define day order for overnight shift handling
            day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

            for _, row in schedule_df.iterrows():
                assignment_day = row['DayOfWeek']
                start_time_str = row['StartTime']
                end_time_str = row['EndTime']

                start_hour, start_minute = map(int, start_time_str.split(':'))
                end_hour, end_minute = map(int, end_time_str.split(':'))

                assigned_start_minutes = start_hour * 60 + start_minute
                assigned_end_minutes = end_hour * 60 + end_minute

                # Check if this is an overnight shift
                is_overnight = assigned_end_minutes <= assigned_start_minutes

                # Case 1: Shift on the same day as the interval
                if assignment_day == day:
                    if is_overnight:
                        # For overnight shifts on the same day, check only the portion before midnight
                        shift_end_for_day = 1440  # Midnight
                        if (assigned_start_minutes < interval_end_minutes) and \
                           (shift_end_for_day > interval_minutes):
                            actual_staff += 1
                    else:
                        # Regular shift on same day
                        if (assigned_start_minutes < interval_end_minutes) and \
                           (assigned_end_minutes > interval_minutes):
                            actual_staff += 1

                # Case 2: Overnight shift from previous day
                elif is_overnight:
                    # Find the previous day
                    try:
                        current_day_index = day_order.index(day)
                        prev_day_index = (current_day_index - 1) % 7
                        prev_day = day_order[prev_day_index]

                        if assignment_day == prev_day:
                            # Check if the interval falls in the overnight portion (00:00 to end_time)
                            if (0 < interval_end_minutes) and (assigned_end_minutes > interval_minutes):
                                actual_staff += 1
                    except ValueError:
                        # Day not found in day_order, skip
                        pass
            
            overs = max(0, actual_staff - required_staff)
            unders = max(0, required_staff - actual_staff)

            analysis_data.append({
                'Day': day,
                'Interval_Start': interval_start_str,
                'Interval_End': interval_end_str,
                'Required_Staff': required_staff,
                'Actual_Staff': actual_staff,
                'Overs': overs,
                'Unders': unders
            })
    
    analysis_df = pd.DataFrame(analysis_data)
    output_path = os.path.join(output_dir, "staffing_analysis.csv")
    analysis_df.to_csv(output_path, index=False)
    print(f"Staffing analysis exported to {output_path}")


def generate_html_report(optimized_schedule: pd.DataFrame, demand: pd.DataFrame, metrics: Dict[str, Any], output_dir: str = "outputs"):
    """
    Generates a comprehensive HTML report with metrics and visualizations.
    """
    # Ensure output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Visualizations are assumed to be generated before this function is called.
    # This function's responsibility is to embed them in a report.

    # 1. Read image files and encode them in base64
    def encode_image(image_path):
        if not os.path.exists(image_path):
            print(f"Warning: Image not found at {image_path}")
            return ""
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')

    day_off_dist_path = os.path.join(output_dir, "day_off_distribution.png")
    staffing_levels_path = os.path.join(output_dir, "staffing_levels_comparison.png")
    staffing_gap_path = os.path.join(output_dir, "staffing_gap_heatmap.png")

    day_off_dist_base64 = encode_image(day_off_dist_path)
    staffing_levels_base64 = encode_image(staffing_levels_path)
    staffing_gap_base64 = encode_image(staffing_gap_path)

    # 2. Generate HTML table for the schedule
    schedule_html = optimized_schedule.to_html(classes='table table-striped table-sm', index=False, border=0)

    # 3. Generate HTML table for day-off distribution
    day_off_patterns_data = metrics.get('day_off_distribution', {})
    if day_off_patterns_data:
        # The keys are already strings now
        day_off_df = pd.DataFrame([(k, v) for k, v in day_off_patterns_data.items()], columns=['Pattern', 'Agent Count'])
        day_off_html = day_off_df.to_html(classes='table table-sm table-striped', index=False, border=0)
    else:
        day_off_html = "<p>No day-off distribution data available.</p>"

    # 4. Assemble the full HTML content
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Scheduling Optimization Report</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ font-family: sans-serif; background-color: #f8f9fa; }}
            .container {{ max-width: 1400px; }}
            h1, h2, h3 {{ color: #343a40; }}
            .metric-card {{
                background-color: #fff;
                border: 1px solid #dee2e6;
                border-radius: .25rem;
                padding: 1.5rem;
                margin-bottom: 1rem;
                text-align: center;
                box-shadow: 0 0.125rem 0.25rem rgba(0,0,0,.075);
            }}
            .metric-value {{
                font-size: 2.5em;
                font-weight: bold;
                color: #0d6efd;
            }}
            .metric-label {{
                font-size: 1.1em;
                color: #6c757d;
            }}
            img {{
                max-width: 100%;
                height: auto;
                margin-top: 20px;
                border: 1px solid #dee2e6;
                border-radius: .25rem;
            }}
            .table-responsive {{
                max-height: 500px;
                overflow-y: auto;
            }}
        </style>
    </head>
    <body>
        <div class="container my-5">
            <div class="text-center mb-5">
                <h1>Scheduling Optimization Report</h1>
                <p class="lead text-muted">Generated on {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>

            <h2 class="mt-5 mb-3">Key Performance Indicators</h2>
            <div class="row">
                <div class="col-lg-3 col-md-6">
                    <div class="metric-card">
                        <div class="metric-value">{metrics.get('coverage_ratio', 0):.2%}</div>
                        <div class="metric-label">Coverage Ratio</div>
                    </div>
                </div>
                <div class="col-lg-3 col-md-6">
                    <div class="metric-card">
                        <div class="metric-value">{metrics.get('total_understaffed_intervals', 'N/A')}</div>
                        <div class="metric-label">Understaffed Intervals</div>
                    </div>
                </div>
                <div class="col-lg-3 col-md-6">
                    <div class="metric-card">
                        <div class="metric-value">{metrics.get('total_overstaffed_intervals', 'N/A')}</div>
                        <div class="metric-label">Overstaffed Intervals</div>
                    </div>
                </div>
                <div class="col-lg-3 col-md-6">
                    <div class="metric-card">
                        <div class="metric-value">{metrics.get('total_absolute_gap', 'N/A')}</div>
                        <div class="metric-label">Total Absolute Gap</div>
                    </div>
                </div>
            </div>

            <h2 class="mt-5 mb-3">Visualizations</h2>
            
            <div class="card mb-4">
                <div class="card-header"><h3>Staffing Levels vs. Demand</h3></div>
                <div class="card-body text-center">
                    <img src="data:image/png;base64,{staffing_levels_base64}" alt="Staffing Levels Comparison">
                </div>
            </div>
            <div class="card mb-4">
                <div class="card-header"><h3>Staffing Gap Heatmap</h3></div>
                <div class="card-body text-center">
                    <img src="data:image/png;base64,{staffing_gap_base64}" alt="Staffing Gap Heatmap">
                </div>
            </div>
            <div class="row">
                <div class="col-lg-7">
                    <div class="card mb-4">
                        <div class="card-header"><h3>Day-Off Pattern Distribution</h3></div>
                        <div class="card-body text-center">
                            <img src="data:image/png;base64,{day_off_dist_base64}" alt="Day-Off Distribution">
                        </div>
                    </div>
                </div>
                <div class="col-lg-5">
                     <div class="card mb-4">
                        <div class="card-header"><h3>Day-Off Distribution (Table)</h3></div>
                        <div class="card-body">
                            <div class="table-responsive">
                                {day_off_html}
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-header"><h2 class="mt-2">Optimized Schedule Details</h2></div>
                <div class="card-body">
                    <div class="table-responsive">
                        {schedule_html}
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

    # 5. Save the HTML file
    report_path = os.path.join(output_dir, "scheduling_report.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"HTML report saved to {report_path}")