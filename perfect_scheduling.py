import pandas as pd
import numpy as np
import datetime
import math
import random
import csv
import os
import json
import logging
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Load configuration
def load_config():
    config_path = 'scheduling_config.json'
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
        logging.info(f"Loaded configuration from {config_path}")
        return config
    else:
        logging.warning(f"Configuration file {config_path} not found, using default values")
        return {
            "constants": {
                "shift_length": 8.5,
                "intervals_per_day": 48
            },
            "pattern_distribution": {
                "use_dynamic_weights": True
            },
            "demand_analysis": {
                "high_demand_threshold_percentile": 75,
                "low_demand_threshold_percentile": 25
            },
            "shift_scoring": {
                "peak_coverage_max_boost": 1.5,
                "overnight_adjustment": 0.8,
                "business_hours_boost": 1.1
            },
            "optimization": {
                "iterations": 60,
                "phase1_ratio": 0.5,
                "high_demand_period_weight": 0.5,
                "low_demand_period_weight": 2.0,
                "overnight_period_weight": 2.5,
                "medium_demand_min_weight": 1.0,
                "medium_demand_max_weight": 1.5,
                "max_moves_per_iteration": 3
            }
        }

# Load configuration and set constants
CONFIG = load_config()
SHIFT_LENGTH = CONFIG["constants"]["shift_length"]
SHIFT_INTERVALS = int(SHIFT_LENGTH * 2)  # 30-minute intervals
WORKDAYS_PER_WEEK = 5  # Each agent works 5 days
INTERVALS_PER_DAY = CONFIG["constants"]["intervals_per_day"]

# Define day-off patterns (7 patterns with 2 consecutive days off)
DAY_OFF_PATTERNS = [
    {"name": "Off Sat-Sun", "off_days": ["Saturday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]},
    {"name": "Off Sun-Mon", "off_days": ["Sunday", "Monday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]},
    {"name": "Off Mon-Tue", "off_days": ["Monday", "Tuesday"], "work_days": ["Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]},
    {"name": "Off Tue-Wed", "off_days": ["Tuesday", "Wednesday"], "work_days": ["Thursday", "Friday", "Saturday", "Sunday", "Monday"]},
    {"name": "Off Wed-Thu", "off_days": ["Wednesday", "Thursday"], "work_days": ["Friday", "Saturday", "Sunday", "Monday", "Tuesday"]},
    {"name": "Off Thu-Fri", "off_days": ["Thursday", "Friday"], "work_days": ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday"]},
    {"name": "Off Fri-Sat", "off_days": ["Friday", "Saturday"], "work_days": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]}
]

def load_data():
    """
    Load data from input files: idp_forecast.csv, account_fte.csv, team_restrictions.csv, start_times.csv
    """
    logging.info("Loading data from input files...")
    
    # Load forecasted demand
    forecast_df = pd.read_csv('idp_forecast.csv')
    logging.info(f"Loaded {len(forecast_df)} forecast records")
    
    # Load available agents
    account_fte_df = pd.read_csv('account_fte.csv')
    logging.info(f"Loaded {len(account_fte_df)} account FTE records")
    
    # Load team restrictions
    team_restrictions_df = pd.read_csv('team_restrictions.csv')
    logging.info(f"Loaded {len(team_restrictions_df)} team restriction records")
    
    # Load allowed shift start times
    start_times_df = pd.read_csv('start_times.csv')
    logging.info(f"Loaded {len(start_times_df)} start time records")
    
    # Convert dates to days of the week
    forecast_df['Date'] = pd.to_datetime(forecast_df['Date'])
    forecast_df['Day'] = forecast_df['Date'].dt.day_name()
    
    # Extract allowed start times
    allowed_start_times = []
    for _, row in start_times_df.iterrows():
        if row['Allowed'] == 'Yes':
            start_time = row['Start Time']
            # Convert start time to hours and minutes
            hours, minutes = map(int, start_time.split(':'))
            decimal_time = hours + minutes / 60
            allowed_start_times.append({
                'time_str': start_time,
                'decimal': decimal_time,
                'interval': int(decimal_time * 2)  # Convert to 30-min interval index
            })
    
    # Return loaded data
    return forecast_df, account_fte_df, team_restrictions_df, allowed_start_times

def process_required_staff(forecast_df):
    """
    Process required staff by day of week and time
    """
    logging.info("Processing required staff by day and time...")
    
    # Initialize required staff dictionary
    required_staff = defaultdict(lambda: defaultdict(int))
    
    # Process forecast data
    for _, row in forecast_df.iterrows():
        day = row['Day']
        time = row['Time']
        fte = row['FTE']
        required_staff[day][time] = fte
    
    # Ensure all times are present for all days
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
    
    for day in days:
        for time in times:
            if time not in required_staff[day]:
                required_staff[day][time] = 0
    
    logging.info(f"Processed required staff for {len(days)} days and {len(times)} time intervals")
    return required_staff

def create_time_demand_profile(required_staff):
    """
    Create a demand profile by time of day (averaged across all days)
    """
    time_demand = defaultdict(float)
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
    
    # Calculate average demand for each time across all days
    for time in times:
        total_demand = sum(required_staff[day][time] for day in days)
        time_demand[time] = total_demand / len(days)
    
    return time_demand

def create_day_off_distribution(total_agents, required_staff):
    """
    Create an initial distribution of day-off patterns among agents
    based on configuration settings - can use either dynamic weights from IDP data
    or static weights from config file
    """
    use_dynamic_weights = CONFIG["pattern_distribution"]["use_dynamic_weights"]
    
    if use_dynamic_weights:
        # Calculate total required staff for each day
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_totals = {day: sum(required_staff[day].values()) for day in days}
        total_demand = sum(day_totals.values())
        
        # Calculate day weights (higher demand = higher weight)
        day_weights = {day: day_totals[day] / total_demand for day in days}
        
        # Log the day demand distribution
        sorted_days = sorted(day_weights.items(), key=lambda x: x[1], reverse=True)
        logging.info(f"Day demand distribution: {sorted_days}")
        
        # Calculate pattern weights based on which days are worked
        # Higher weight = more important to have agents working that pattern
        pattern_weights = []
        
        for pattern in DAY_OFF_PATTERNS:
            # Calculate weight based on the sum of demand for days worked
            work_days_weight = sum(day_weights[day] for day in pattern['work_days'])
            # Normalize to ensure appropriate scaling
            normalized_weight = work_days_weight / 5  # Divide by workdays per week
            pattern_weights.append(normalized_weight)
        
        # Normalize the pattern weights to sum to 1
        weight_sum = sum(pattern_weights)
        pattern_weights = [w / weight_sum for w in pattern_weights]
    else:
        # Use static weights from config
        pattern_weights = CONFIG["pattern_distribution"]["static_weights"]
        logging.info("Using static pattern weights from configuration")
    
    # Log the calculated pattern weights
    for i, weight in enumerate(pattern_weights):
        logging.info(f"Pattern {i} ({DAY_OFF_PATTERNS[i]['name']}): {weight:.4f}")
    
    # Calculate target counts based on total agents
    target_counts = [round(total_agents * weight) for weight in pattern_weights]
    
    # Adjust to ensure we have exactly total_agents assigned
    while sum(target_counts) > total_agents:
        # Remove one from the pattern with the most agents
        max_idx = target_counts.index(max(target_counts))
        target_counts[max_idx] -= 1
        
    while sum(target_counts) < total_agents:
        # Add one to the pattern with the least agents
        min_idx = target_counts.index(min(target_counts))
        target_counts[min_idx] += 1
    
    # Create the agent patterns list
    agent_patterns = []
    for pattern_idx in range(len(target_counts)):
        agent_patterns.extend([pattern_idx] * target_counts[pattern_idx])
    
    # Shuffle the patterns to avoid clustering
    random.shuffle(agent_patterns)
    
    return agent_patterns

def create_agent_schedules(allowed_start_times, required_staff, total_agents):
    """
    Create initial agent schedules based on weighted demand distribution
    """
    logging.info("Creating initial agent schedules...")
    
    # Create a time-based demand profile
    time_demand = create_time_demand_profile(required_staff)
    
    # Identify time periods for boosting
    late_night_times = [f"{h:02d}:{m:02d}" for h in range(0, 4) for m in (0, 30)]
    early_morning_times = [f"{h:02d}:{m:02d}" for h in range(4, 8) for m in (0, 30)]
    
    # Calculate total demand for each allowed start time
    start_time_weights = {}
    for start_time in allowed_start_times:
        time_str = start_time['time_str']
        interval_idx = start_time['interval']
        
        # Calculate the total demand covered by a shift starting at this time
        demand_covered = 0
        covers_late_night = False
        covers_early_morning = False
        covers_critical_periods = 0  # Count of critical periods covered
        
        # Track which time periods this shift covers
        covered_times = []
        for i in range(SHIFT_INTERVALS):
            time_idx = (interval_idx + i) % INTERVALS_PER_DAY
            interval_time = f"{time_idx // 2:02d}:{(time_idx % 2) * 30:02d}"
            covered_times.append(interval_time)
            demand_covered += time_demand.get(interval_time, 0)
            
            # Check if this shift covers priority hours
            if interval_time in late_night_times:
                covers_late_night = True
            if interval_time in early_morning_times:
                covers_early_morning = True
        
        # Get configuration parameters
        high_demand_percentile = CONFIG["demand_analysis"]["high_demand_threshold_percentile"] / 100
        peak_coverage_max_boost = CONFIG["shift_scoring"]["peak_coverage_max_boost"]
        overnight_adjustment = CONFIG["shift_scoring"]["overnight_adjustment"]
        business_hours_boost = CONFIG["shift_scoring"]["business_hours_boost"]

        # Identify high-demand periods based on configured percentile
        all_demands = list(time_demand.values())
        all_demands.sort()
        high_demand_threshold = all_demands[int(len(all_demands) * high_demand_percentile)] if all_demands else 0
        
        # Get all demand values for the time periods covered by this shift
        covered_demand_values = [time_demand.get(t, 0) for t in covered_times]
        
        # Count high demand intervals covered by this shift
        high_demand_intervals = sum(1 for d in covered_demand_values if d >= high_demand_threshold)
        high_demand_percentage = high_demand_intervals / len(covered_times) if covered_times else 0
        
        # Calculate peak coverage - how well this shift covers peak demand periods
        peak_coverage_factor = 1.0
        if high_demand_intervals > 0:
            # Boost shifts that cover high-demand periods using configured boost factor
            peak_coverage_factor = 1.0 + (high_demand_percentage * peak_coverage_max_boost)
            
        # Apply boost based on peak coverage
        demand_covered *= peak_coverage_factor
        
        # For balance, apply configured adjustments for different time periods
        start_hour = int(time_str.split(':')[0])
        
        # Apply configured adjustments to balance coverage
        if 0 <= start_hour <= 3:  # Overnight shifts
            demand_covered *= overnight_adjustment
        elif 8 <= start_hour <= 17:  # Daytime shifts covering business hours
            demand_covered *= business_hours_boost
            
        # Calculate average demand for logging
        avg_demand = sum(covered_demand_values) / len(covered_demand_values) if covered_demand_values else 0
        
        # Log boosting factors for a sample of start times (to avoid excessive logging)
        if start_hour in [0, 8, 12, 16, 20, 23]:
            logging.debug(f"Start time {time_str} - High demand %: {high_demand_percentage:.2f}, " +
                         f"Peak factor: {peak_coverage_factor:.2f}, Final weight: {demand_covered:.2f}")
            
        start_time_weights[time_str] = demand_covered
    
    # Create a weighted distribution of start times
    total_weight = sum(start_time_weights.values())
    start_time_distribution = {
        time: math.ceil(weight / total_weight * total_agents)
        for time, weight in start_time_weights.items()
    }
    
    # Adjust to match total number of agents
    current_total = sum(start_time_distribution.values())
    if current_total > total_agents:
        # Remove agents from times with lowest weight until we match total
        sorted_times = sorted(
            start_time_weights.keys(),
            key=lambda x: start_time_weights[x]
        )
        
        for time in sorted_times:
            if current_total <= total_agents:
                break
            if start_time_distribution[time] > 0:
                start_time_distribution[time] -= 1
                current_total -= 1
    
    elif current_total < total_agents:
        # Add agents to times with highest weight until we match total
        sorted_times = sorted(
            start_time_weights.keys(),
            key=lambda x: start_time_weights[x],
            reverse=True
        )
        
        for time in sorted_times:
            if current_total >= total_agents:
                break
            start_time_distribution[time] += 1
            current_total += 1
    
    # Create day-off pattern distribution based on IDP demand
    agent_patterns = create_day_off_distribution(total_agents, required_staff)
    
    # Create agent schedules
    agent_schedules = {}
    agent_id = 1
    
    # Distribute start times to agents
    for start_time, count in start_time_distribution.items():
        for _ in range(count):
            if agent_id > total_agents:
                break
                
            agent_name = f"Agent_{agent_id:03d}"
            pattern_idx = agent_patterns[agent_id - 1]
            pattern = DAY_OFF_PATTERNS[pattern_idx]
            
            agent_schedules[agent_name] = {
                'start_time': start_time,
                'pattern_idx': pattern_idx,
                'off_days': pattern['off_days'],
                'work_days': pattern['work_days']
            }
            
            agent_id += 1
    
    logging.info(f"Created initial schedules for {len(agent_schedules)} agents")
    return agent_schedules

def calculate_staffing_levels(agent_schedules, days, times):
    """
    Calculate staffing levels for each time interval of each day
    """
    logging.info("Calculating staffing levels...")
    
    # Initialize staffing levels
    staffing_levels = {day: {time: 0 for time in times} for day in days}
    
    # Day mapping to handle shifts across days
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    next_day = {day: day_order[(i + 1) % 7] for i, day in enumerate(day_order)}
    
    # Calculate staffing level for each time interval
    for agent_name, schedule in agent_schedules.items():
        start_time = schedule['start_time']
        work_days = schedule['work_days']
        
        # Get start interval
        start_hour, start_minute = map(int, start_time.split(':'))
        start_interval = start_hour * 2 + (start_minute // 30)
        
        # Add agent to staffing levels
        for day in days:
            # Skip if agent doesn't work on this day
            if day not in work_days:
                continue
                
            # Add agent to each interval in their shift
            for i in range(SHIFT_INTERVALS):
                interval_idx = (start_interval + i) % INTERVALS_PER_DAY
                interval_time = f"{interval_idx // 2:02d}:{(interval_idx % 2) * 30:02d}"
                
                # Determine if this interval falls on the next day
                if start_interval + i >= INTERVALS_PER_DAY:
                    # This interval is on the next day
                    next_day_name = next_day[day]
                    # Only add if agent works on the next day as well
                    if next_day_name in work_days:
                        staffing_levels[next_day_name][interval_time] += 1
                else:
                    # This interval is on the same day
                    staffing_levels[day][interval_time] += 1
    
    return staffing_levels

def calculate_staffing_gaps(staffing_levels, required_staff, days, times):
    """
    Calculate staffing gaps between current staffing and required staff
    Positive gap = overstaffed, Negative gap = understaffed
    """
    logging.info("Calculating staffing gaps...")
    
    # Initialize staffing gaps
    staffing_gaps = {day: {time: 0 for time in times} for day in days}
    
    # Calculate gaps
    for day in days:
        for time in times:
            current_staff = staffing_levels[day][time]
            required = required_staff[day][time]
            staffing_gaps[day][time] = current_staff - required
    
    return staffing_gaps

def get_worst_gaps(staffing_gaps, days, times, understaffed=True):
    """
    Find the worst staffing gaps
    If understaffed=True, find the most understaffed intervals
    If understaffed=False, find the most overstaffed intervals
    Returns a list of (day, time, gap) tuples sorted by gap severity
    """
    all_gaps = []
    
    for day in days:
        for time in times:
            gap = staffing_gaps[day][time]
            
            if (understaffed and gap < 0) or (not understaffed and gap > 0):
                all_gaps.append((day, time, gap))
    
    # Sort by gap severity (most negative first for understaffed,
    # most positive first for overstaffed)
    all_gaps.sort(key=lambda x: x[2] if understaffed else -x[2])
    
    return all_gaps

def get_agents_working_at(agent_schedules, day, time):
    """
    Get all agents working at a specific day and time
    Returns a list of agent names
    """
    working_agents = []
    
    # Day mapping to handle shifts across days
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    prev_day = {day: day_order[(i - 1) % 7] for i, day in enumerate(day_order)}
    
    # First, check agents who start their shift on the current day
    for agent_name, schedule in agent_schedules.items():
        # Check if agent works on this day
        if day not in schedule['work_days']:
            continue
            
        # Check if agent's shift covers this time
        start_time = schedule['start_time']
        start_hour, start_minute = map(int, start_time.split(':'))
        start_interval = start_hour * 2 + (start_minute // 30)
        
        # Calculate time interval
        time_hour, time_minute = map(int, time.split(':'))
        time_interval = time_hour * 2 + (time_minute // 30)
        
        # Check if time falls within agent's shift
        shift_end_interval = (start_interval + SHIFT_INTERVALS) % INTERVALS_PER_DAY
        
        if start_interval < shift_end_interval:
            # Normal shift within same day
            if start_interval <= time_interval < shift_end_interval:
                working_agents.append(agent_name)
        else:
            # Shift crosses midnight
            if time_interval >= start_interval or time_interval < shift_end_interval:
                working_agents.append(agent_name)
    
    # Next, check agents who started their shift on the previous day
    previous_day = prev_day[day]
    for agent_name, schedule in agent_schedules.items():
        # Skip if agent doesn't work on the previous day
        if previous_day not in schedule['work_days']:
            continue
        
        # Check if agent's shift from previous day extends to current time
        start_time = schedule['start_time']
        start_hour, start_minute = map(int, start_time.split(':'))
        start_interval = start_hour * 2 + (start_minute // 30)
        
        # Calculate time interval
        time_hour, time_minute = map(int, time.split(':'))
        time_interval = time_hour * 2 + (time_minute // 30)
        
        # This only applies if the shift crosses midnight
        shift_end_interval = (start_interval + SHIFT_INTERVALS) % INTERVALS_PER_DAY
        
        if start_interval > shift_end_interval:  # Shift crosses midnight
            # Check if current time is in the early part of the day and falls in the overflow period
            if time_interval < shift_end_interval:
                working_agents.append(agent_name)
    
    return working_agents

def get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps, days, times):
    """
    Calculate how many understaffed and overstaffed intervals an agent covers
    Returns a tuple (understaffed_count, overstaffed_count)
    """
    understaffed_count = 0
    overstaffed_count = 0
    
    schedule = agent_schedules[agent_name]
    start_time = schedule['start_time']
    work_days = schedule['work_days']
    
    # Day mapping to handle shifts across days
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    next_day = {day: day_order[(i + 1) % 7] for i, day in enumerate(day_order)}
    
    # Get start interval
    start_hour, start_minute = map(int, start_time.split(':'))
    start_interval = start_hour * 2 + (start_minute // 30)
    
    # Count understaffed and overstaffed intervals
    for day in work_days:
        for i in range(SHIFT_INTERVALS):
            interval_idx = (start_interval + i) % INTERVALS_PER_DAY
            interval_time = f"{interval_idx // 2:02d}:{(interval_idx % 2) * 30:02d}"
            
            # Determine which day this interval falls on
            current_day = day
            if start_interval + i >= INTERVALS_PER_DAY:
                # This interval is on the next day
                current_day = next_day[day]
                # Skip if agent doesn't work on the next day
                if current_day not in work_days:
                    continue
            
            gap = staffing_gaps[current_day][interval_time]
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
    
    return understaffed_count, overstaffed_count

def optimize_schedules(agent_schedules, required_staff, allowed_start_times, days, times, iterations=60):
    """
    Optimize schedules using a two-phase approach:
    1. Ensure minimum coverage (Phase 1)
    2. Distribute excess staff evenly (Phase 2)
    """
    logging.info(f"Starting schedule optimization with {iterations} iterations...")
    
    # Get optimization parameters from config
    max_moves_per_iteration = CONFIG["optimization"]["max_moves_per_iteration"]
    
    # Define helper function to get valid start times
    def get_valid_start_times():
        return [st['time_str'] for st in allowed_start_times]
    
    # Get optimization parameters from config
    phase1_ratio = CONFIG["optimization"]["phase1_ratio"]
    
    # Phase 1: Ensure minimum coverage
    phase1_iterations = int(iterations * phase1_ratio)
    logging.info(f"Starting Phase 1: Ensure minimum coverage ({phase1_iterations} iterations)")
    
    for iteration in range(phase1_iterations):
        # Calculate current staffing levels and gaps
        staffing_levels = calculate_staffing_levels(agent_schedules, days, times)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff, days, times)
        
        # Find worst understaffed intervals
        worst_understaffed = get_worst_gaps(staffing_gaps, days, times, understaffed=True)
        
        if not worst_understaffed:
            logging.info(f"No understaffed intervals left after {iteration} iterations")
            break
        
        # Focus on the worst understaffed interval
        worst_day, worst_time, worst_gap = worst_understaffed[0]
        
        # Find agents that could cover this interval if their schedule changed
        hour, minute = map(int, worst_time.split(':'))
        target_interval = hour * 2 + (minute // 30)
        
        # Calculate which start times would cover this interval
        covering_start_times = []
        valid_start_times = get_valid_start_times()
        
        for start_time in valid_start_times:
            start_hour, start_minute = map(int, start_time.split(':'))
            start_interval = start_hour * 2 + (start_minute // 30)
            
            end_interval = (start_interval + SHIFT_INTERVALS) % INTERVALS_PER_DAY
            
            if start_interval < end_interval:
                # Normal shift within same day
                if start_interval <= target_interval < end_interval:
                    covering_start_times.append(start_time)
            else:
                # Shift crosses midnight
                if target_interval >= start_interval or target_interval < end_interval:
                    covering_start_times.append(start_time)
        
        # Find the most overstaffed intervals
        worst_overstaffed = get_worst_gaps(staffing_gaps, days, times, understaffed=False)
        
        # Try to move agents from overstaffed intervals to cover understaffed intervals
        moved_agents = 0
        max_moves = min(max_moves_per_iteration, abs(worst_gap))  # Limit to configured max or the gap size
        
        for ovs_day, ovs_time, ovs_gap in worst_overstaffed:
            if moved_agents >= max_moves:
                break
                
            # Find agents working at this overstaffed interval
            overstaffed_agents = get_agents_working_at(agent_schedules, ovs_day, ovs_time)
            
            # Shuffle agents to introduce randomness
            random.shuffle(overstaffed_agents)
            
            for agent_name in overstaffed_agents:
                if moved_agents >= max_moves:
                    break
                    
                # Skip agents that already work on the understaffed day
                if worst_day not in agent_schedules[agent_name]['work_days']:
                    continue
                
                # Try different pattern or start time
                current_pattern = agent_schedules[agent_name]['pattern_idx']
                current_start = agent_schedules[agent_name]['start_time']
                
                # Try changing start time first
                if current_start not in covering_start_times and covering_start_times:
                    # Pick a covering start time
                    new_start = random.choice(covering_start_times)
                    
                    # Update agent schedule
                    agent_schedules[agent_name]['start_time'] = new_start
                    moved_agents += 1
                    logging.debug(f"Moved {agent_name} from {current_start} to {new_start}")
                    continue
                
                # If start time change didn't work, try changing pattern
                for pattern_idx, pattern in enumerate(DAY_OFF_PATTERNS):
                    if pattern_idx == current_pattern:
                        continue
                        
                    if worst_day in pattern['work_days'] and ovs_day in pattern['off_days']:
                        # Found a better pattern
                        agent_schedules[agent_name]['pattern_idx'] = pattern_idx
                        agent_schedules[agent_name]['off_days'] = pattern['off_days']
                        agent_schedules[agent_name]['work_days'] = pattern['work_days']
                        moved_agents += 1
                        logging.debug(f"Changed {agent_name} pattern from {current_pattern} to {pattern_idx}")
                        break
        
        logging.info(f"Phase 1 - Iteration {iteration+1}: Moved {moved_agents} agents to address worst gap of {worst_gap} on {worst_day} at {worst_time}")
    
    # Phase 2: Distribute excess staff evenly with priority for lower demand periods
    phase2_iterations = iterations - phase1_iterations
    logging.info(f"Starting Phase 2: Distribute excess staff evenly with dynamic priorities ({phase2_iterations} iterations)")
    
    # Calculate average required staff for each time period across all days
    avg_required_by_time = {}
    for time in times:
        total_required = sum(required_staff[day][time] for day in days)
        avg_required_by_time[time] = total_required / len(days)
    
    # Find min and max average required staff
    min_avg_required = min(avg_required_by_time.values())
    max_avg_required = max(avg_required_by_time.values())
    range_required = max_avg_required - min_avg_required
    
    # Get optimization weight parameters from config
    high_demand_percentile = CONFIG["demand_analysis"]["high_demand_threshold_percentile"] / 100
    low_demand_percentile = CONFIG["demand_analysis"]["low_demand_threshold_percentile"] / 100
    high_demand_weight = CONFIG["optimization"]["high_demand_period_weight"]
    low_demand_weight = CONFIG["optimization"]["low_demand_period_weight"]
    overnight_weight = CONFIG["optimization"]["overnight_period_weight"]
    medium_min_weight = CONFIG["optimization"]["medium_demand_min_weight"]
    medium_max_weight = CONFIG["optimization"]["medium_demand_max_weight"]
    
    # Calculate dynamic weights that protect high-demand periods
    time_weights = {}
    
    # Identify low, medium, high demand periods based on configuration
    sorted_demand = sorted(avg_required_by_time.items(), key=lambda x: x[1])
    
    # Use configured percentiles for low and high demand cutoffs
    low_demand_cutoff = int(len(sorted_demand) * low_demand_percentile)
    high_demand_cutoff = int(len(sorted_demand) * high_demand_percentile)
    
    # Bottom X% of times (low demand)
    low_demand_times = [time for time, _ in sorted_demand[:low_demand_cutoff]]
    
    # Top X% of times (high demand)
    high_demand_times = [time for time, _ in sorted_demand[high_demand_cutoff:]]
    
    for time, avg_required in avg_required_by_time.items():
        # Initialize with base weight of 1.0
        weight = 1.0
        
        if time in high_demand_times:
            # Use configured weight for high-demand periods
            weight = high_demand_weight
        elif time in low_demand_times:
            # Use configured weight for low-demand periods
            weight = low_demand_weight
            
            # Apply hour-specific adjustments for special cases
            hour = int(time.split(':')[0])
            if 23 <= hour or hour <= 4:  # Late night and early morning
                # Use configured overnight weight
                weight = overnight_weight
        else:
            # Middle demand times - scale based on demand
            if range_required > 0:
                normalized_value = (avg_required - min_avg_required) / range_required
                # Scale between configured min and max for medium demand
                weight = medium_max_weight - (normalized_value * (medium_max_weight - medium_min_weight))
        
        time_weights[time] = weight
    
    # Log the highest weighted time periods
    top_weighted_times = sorted(time_weights.items(), key=lambda x: x[1], reverse=True)[:10]
    logging.info(f"Top weighted times for optimization: {top_weighted_times}")
    
    for iteration in range(phase2_iterations):
        # Calculate current staffing levels and gaps
        staffing_levels = calculate_staffing_levels(agent_schedules, days, times)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff, days, times)
        
        # Find most overstaffed intervals with priority for early morning and late night
        all_overstaffed = []
        for day in days:
            for time in times:
                gap = staffing_gaps[day][time]
                if gap > 0:  # Overstaffed
                    # Apply time-specific weight from the dictionary, default to 1.0 if not defined
                    priority_weight = time_weights.get(time, 1.0)
                    effective_gap = gap * priority_weight
                    all_overstaffed.append((day, time, gap, effective_gap))
        
        # Sort by effective gap (most overstaffed first based on weighted value)
        all_overstaffed.sort(key=lambda x: -x[3])
        
        # Convert to format expected by rest of code
        worst_overstaffed = [(day, time, gap) for day, time, gap, _ in all_overstaffed]
        
        if not worst_overstaffed:
            logging.info(f"No overstaffed intervals left after {iteration} iterations in Phase 2")
            break
        
        # Focus on the worst overstaffed interval
        worst_day, worst_time, worst_gap = worst_overstaffed[0]
        
        # Find least overstaffed intervals (or most understaffed if any)
        all_gaps = []
        for day in days:
            for time in times:
                gap = staffing_gaps[day][time]
                all_gaps.append((day, time, gap))
        
        # Sort by gap (lowest first)
        all_gaps.sort(key=lambda x: x[2])
        
        # Find agents working at the most overstaffed interval
        overstaffed_agents = get_agents_working_at(agent_schedules, worst_day, worst_time)
        
        # Try to move agents to more balanced times or days
        moved_agents = 0
        max_moves = min(max_moves_per_iteration, worst_gap)  # Limit to configured max or the gap size
        
        # Shuffle agents to introduce randomness
        random.shuffle(overstaffed_agents)
        
        for agent_name in overstaffed_agents:
            if moved_agents >= max_moves:
                break
                
            # Get agent's current coverage
            understaffed_count, overstaffed_count = get_agent_coverage_count(
                agent_name, agent_schedules, staffing_gaps, days, times)
            
            # Try different start times or patterns
            current_pattern = agent_schedules[agent_name]['pattern_idx']
            current_start = agent_schedules[agent_name]['start_time']
            
            best_improvement = 0
            best_option = None
            best_option_type = None
            
            # Check if changing start time would improve balance
            valid_start_times = get_valid_start_times()
            for new_start in valid_start_times:
                if new_start == current_start:
                    continue
                
                # Temporarily change start time
                agent_schedules[agent_name]['start_time'] = new_start
                
                # Calculate new coverage
                new_understaffed, new_overstaffed = get_agent_coverage_count(
                    agent_name, agent_schedules, staffing_gaps, days, times)
                
                # Calculate improvement (increase in understaffed coverage, decrease in overstaffed)
                improvement = (new_understaffed - understaffed_count) - (new_overstaffed - overstaffed_count)
                
                if improvement > best_improvement:
                    best_improvement = improvement
                    best_option = new_start
                    best_option_type = "start_time"
            
            # Revert temporary change
            agent_schedules[agent_name]['start_time'] = current_start
            
            # Check if changing pattern would improve balance
            for pattern_idx, pattern in enumerate(DAY_OFF_PATTERNS):
                if pattern_idx == current_pattern:
                    continue
                
                # Temporarily change pattern
                agent_schedules[agent_name]['pattern_idx'] = pattern_idx
                agent_schedules[agent_name]['off_days'] = pattern['off_days']
                agent_schedules[agent_name]['work_days'] = pattern['work_days']
                
                # Calculate new coverage
                new_understaffed, new_overstaffed = get_agent_coverage_count(
                    agent_name, agent_schedules, staffing_gaps, days, times)
                
                # Calculate improvement (increase in understaffed coverage, decrease in overstaffed)
                improvement = (new_understaffed - understaffed_count) - (new_overstaffed - overstaffed_count)
                
                if improvement > best_improvement:
                    best_improvement = improvement
                    best_option = pattern_idx
                    best_option_type = "pattern"
            
            # Revert temporary change
            agent_schedules[agent_name]['pattern_idx'] = current_pattern
            agent_schedules[agent_name]['off_days'] = DAY_OFF_PATTERNS[current_pattern]['off_days']
            agent_schedules[agent_name]['work_days'] = DAY_OFF_PATTERNS[current_pattern]['work_days']
            
            # Apply best change if found
            if best_improvement > 0:
                if best_option_type == "start_time":
                    agent_schedules[agent_name]['start_time'] = best_option
                    moved_agents += 1
                    logging.debug(f"Changed {agent_name} start time from {current_start} to {best_option}")
                elif best_option_type == "pattern":
                    agent_schedules[agent_name]['pattern_idx'] = best_option
                    agent_schedules[agent_name]['off_days'] = DAY_OFF_PATTERNS[best_option]['off_days']
                    agent_schedules[agent_name]['work_days'] = DAY_OFF_PATTERNS[best_option]['work_days']
                    moved_agents += 1
                    logging.debug(f"Changed {agent_name} pattern from {current_pattern} to {best_option}")
        
        logging.info(f"Phase 2 - Iteration {iteration+1}: Moved {moved_agents} agents to balance staffing. Worst overstaffing: {worst_gap} on {worst_day} at {worst_time}")
    
    # Final staffing levels and gaps
    final_staffing_levels = calculate_staffing_levels(agent_schedules, days, times)
    final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff, days, times)
    
    # Calculate metrics
    understaffed_count = 0
    overstaffed_count = 0
    balanced_count = 0
    total_gap = 0
    
    for day in days:
        for time in times:
            gap = final_staffing_gaps[day][time]
            total_gap += abs(gap)
            
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
            else:
                balanced_count += 1
    
    # Calculate coverage ratio
    total_required = 0
    total_scheduled = 0
    
    for day in days:
        for time in times:
            req = required_staff[day][time]
            total_required += req
            scheduled = final_staffing_levels[day][time]
            total_scheduled += min(scheduled, req)
    
    coverage_ratio = total_scheduled / total_required if total_required > 0 else 1.0
    
    # Calculate pattern distribution
    pattern_distribution = [0] * len(DAY_OFF_PATTERNS)
    for schedule in agent_schedules.values():
        pattern_idx = schedule['pattern_idx']
        pattern_distribution[pattern_idx] += 1
    
    logging.info(f"Optimization complete. Coverage ratio: {coverage_ratio:.2f}")
    logging.info(f"Understaffed intervals: {understaffed_count}, Balanced: {balanced_count}, Overstaffed: {overstaffed_count}")
    logging.info(f"Pattern distribution: {pattern_distribution}")
    
    return final_staffing_levels, final_staffing_gaps, {
        'coverage_ratio': coverage_ratio,
        'understaffed_count': understaffed_count,
        'balanced_count': balanced_count,
        'overstaffed_count': overstaffed_count,
        'total_gap': total_gap,
        'pattern_distribution': pattern_distribution
    }

def save_results(agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, metrics, days, times):
    """
    Save results to output files
    """
    logging.info("Saving results to output files...")
    
    # Generate timestamp for unique filenames
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Define filenames with timestamp to avoid permission issues
    agent_schedule_file = f'agent_schedules_perfect_{timestamp}.csv'
    schedule_view_csv = f'idp_schedule_view_perfect_{timestamp}.csv'
    schedule_view_html = f'idp_schedule_view_perfect_{timestamp}.html'
    gap_analysis_file = f'staffing_gap_analysis_perfect_{timestamp}.csv'
    
    try:
        # 1. Save agent schedules
        with open(agent_schedule_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Agent', 'Start Time', 'Days Working'])
            
            for agent_name, schedule in agent_schedules.items():
                start_time = schedule['start_time']
                days_working = ','.join(schedule['work_days'])
                writer.writerow([agent_name, start_time, days_working])
        
        logging.info(f"Saved agent schedules to {agent_schedule_file}")
        
        # 2. Save staffing view (comparison of required vs. scheduled staff)
        # Prepare dataframes
        required_df = pd.DataFrame({
            'Time': times,
            **{day: [required_staff[day][time] for time in times] for day in days}
        })
        
        scheduled_df = pd.DataFrame({
            'Time': times,
            **{day: [final_staffing_levels[day][time] for time in times] for day in days}
        })
        
        # Save CSV
        required_df.to_csv(schedule_view_csv, index=False)
    except Exception as e:
        logging.error(f"Error saving files: {e}")
        # Still continue with the rest of the function
    
    # Save HTML with visualization
    html_content = """
    <html>
    <head>
        <title>Staffing Schedule View</title>
        <style>
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
            th {{ background-color: #f2f2f2; }}
            .understaffed {{ background-color: #ffcccc; }}
            .overstaffed {{ background-color: #ccffcc; }}
            .balanced {{ background-color: #e6f7ff; }}
        </style>
    </head>
    <body>
        <h1>Staffing Schedule View</h1>
        <h2>Metrics</h2>
        <ul>
            <li>Coverage Ratio: {:.2f}%</li>
            <li>Understaffed Intervals: {}</li>
            <li>Balanced Intervals: {}</li>
            <li>Overstaffed Intervals: {}</li>
            <li>Total Absolute Gap: {}</li>
            <li>Using Configuration File: Yes</li>
        </ul>
        <h2>Pattern Distribution</h2>
        <ul>
    """.format(
        metrics['coverage_ratio'] * 100,
        metrics['understaffed_count'],
        metrics['balanced_count'],
        metrics['overstaffed_count'],
        metrics['total_gap']
    )
    
    for i, count in enumerate(metrics['pattern_distribution']):
        pattern = DAY_OFF_PATTERNS[i]
        html_content += f"<li>{pattern['name']}: {count} agents</li>\n"
    
    html_content += """
        </ul>
        <h2>Staffing Schedule</h2>
        <table>
            <tr>
                <th>Time</th>
    """
    
    for day in days:
        html_content += f"<th>{day}</th>\n"
    
    html_content += "</tr>\n"
    
    for time in times:
        html_content += f"<tr><td>{time}</td>\n"
        
        for day in days:
            required = required_staff[day][time]
            scheduled = final_staffing_levels[day][time]
            gap = final_staffing_gaps[day][time]
            
            if gap < 0:
                css_class = "understaffed"
            elif gap > 0:
                css_class = "overstaffed"
            else:
                css_class = "balanced"
            
            html_content += f'<td class="{css_class}">{scheduled} / {required}</td>\n'
        
        html_content += "</tr>\n"
    
    html_content += """
        </table>
    </body>
    </html>
    """
    
    with open(schedule_view_html, 'w') as f:
        f.write(html_content)
    
    logging.info(f"Saved schedule view to {schedule_view_csv} and {schedule_view_html}")
    
    # 3. Save staffing gap analysis
    with open(gap_analysis_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Time'] + days)
        
        for time in times:
            row = [time]
            for day in days:
                row.append(final_staffing_gaps[day][time])
            writer.writerow(row)
    
    logging.info(f"Saved staffing gap analysis to {gap_analysis_file}")

def main():
    """
    Main function to execute the perfect scheduling algorithm
    """
    logging.info("Starting perfect scheduling algorithm...")
    
    # Load data
    forecast_df, account_fte_df, team_restrictions_df, allowed_start_times = load_data()
    
    # Process required staff
    required_staff = process_required_staff(forecast_df)
    
    # Get days and times
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
    
    # Get total agents
    total_agents = account_fte_df.loc[0, 'Current_FTE']
    
    # Create initial agent schedules
    agent_schedules = create_agent_schedules(allowed_start_times, required_staff, total_agents)
    
    # Optimize schedules using configured iterations
    iterations = CONFIG["optimization"]["iterations"]
    final_staffing_levels, final_staffing_gaps, metrics = optimize_schedules(
        agent_schedules, required_staff, allowed_start_times, days, times, iterations=iterations)
    
    # Add configuration info to metrics
    metrics['config_used'] = True
    
    # Save results
    save_results(agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, metrics, days, times)
    
    logging.info("Perfect scheduling algorithm completed successfully")

if __name__ == "__main__":
    main()