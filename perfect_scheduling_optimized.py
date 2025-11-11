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
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Constants
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
DAY_ORDER = {day: i for i, day in enumerate(DAYS)}
NEXT_DAY = {day: DAYS[(i + 1) % 7] for i, day in enumerate(DAYS)}
PREV_DAY = {day: DAYS[(i - 1) % 7] for i, day in enumerate(DAYS)}
TIMES = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
LATE_NIGHT_TIMES = [f"{h:02d}:{m:02d}" for h in range(0, 4) for m in (0, 30)]
EARLY_MORNING_TIMES = [f"{h:02d}:{m:02d}" for h in range(4, 8) for m in (0, 30)]
WORKDAYS_PER_WEEK = 5

# Define day-off patterns
# Consecutive day off patterns (7 patterns with 2 consecutive days off)
CONSECUTIVE_DAY_OFF_PATTERNS = [
    {"name": "Off Sat-Sun", "off_days": ["Saturday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "type": "consecutive"},
    {"name": "Off Sun-Mon", "off_days": ["Sunday", "Monday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "consecutive"},
    {"name": "Off Mon-Tue", "off_days": ["Monday", "Tuesday"], "work_days": ["Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "type": "consecutive"},
    {"name": "Off Tue-Wed", "off_days": ["Tuesday", "Wednesday"], "work_days": ["Thursday", "Friday", "Saturday", "Sunday", "Monday"], "type": "consecutive"},
    {"name": "Off Wed-Thu", "off_days": ["Wednesday", "Thursday"], "work_days": ["Friday", "Saturday", "Sunday", "Monday", "Tuesday"], "type": "consecutive"},
    {"name": "Off Thu-Fri", "off_days": ["Thursday", "Friday"], "work_days": ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday"], "type": "consecutive"},
    {"name": "Off Fri-Sat", "off_days": ["Friday", "Saturday"], "work_days": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"], "type": "consecutive"}
]

# One weekend day off patterns (work Saturday or work Sunday, but not both)
ONE_WEEKEND_DAY_OFF_PATTERNS = [
    {"name": "Off Sat Only", "off_days": ["Saturday", "Wednesday"], "work_days": ["Sunday", "Monday", "Tuesday", "Thursday", "Friday"], "type": "one_weekend"},
    {"name": "Off Sun Only", "off_days": ["Sunday", "Wednesday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Saturday"], "type": "one_weekend"}
]

# Split day off patterns (21 patterns with 2 non-consecutive days off)
SPLIT_DAY_OFF_PATTERNS = [
    {"name": "Off Mon+Wed", "off_days": ["Monday", "Wednesday"], "work_days": ["Tuesday", "Thursday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Thu", "off_days": ["Monday", "Thursday"], "work_days": ["Tuesday", "Wednesday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Fri", "off_days": ["Monday", "Friday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Sat", "off_days": ["Monday", "Saturday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Mon+Sun", "off_days": ["Monday", "Sunday"], "work_days": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Tue+Thu", "off_days": ["Tuesday", "Thursday"], "work_days": ["Monday", "Wednesday", "Friday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Fri", "off_days": ["Tuesday", "Friday"], "work_days": ["Monday", "Wednesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Sat", "off_days": ["Tuesday", "Saturday"], "work_days": ["Monday", "Wednesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Tue+Sun", "off_days": ["Tuesday", "Sunday"], "work_days": ["Monday", "Wednesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Wed+Fri", "off_days": ["Wednesday", "Friday"], "work_days": ["Monday", "Tuesday", "Thursday", "Saturday", "Sunday"], "type": "split"},
    {"name": "Off Wed+Sat", "off_days": ["Wednesday", "Saturday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Wed+Sun", "off_days": ["Wednesday", "Sunday"], "work_days": ["Monday", "Tuesday", "Thursday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Thu+Sat", "off_days": ["Thursday", "Saturday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Friday", "Sunday"], "type": "split"},
    {"name": "Off Thu+Sun", "off_days": ["Thursday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Friday", "Saturday"], "type": "split"},
    {"name": "Off Fri+Sun", "off_days": ["Friday", "Sunday"], "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Saturday"], "type": "split"}
]

# Default to consecutive day off patterns if split not enabled
DAY_OFF_PATTERNS = CONSECUTIVE_DAY_OFF_PATTERNS # This can remain as a fallback/default

# Utility functions
def load_config():
    """Load configuration from file or use defaults"""
    config_path = 'scheduling_config.json'
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
        logging.info(f"Loaded configuration from {config_path}")
        return config
    else:
        logging.warning(f"Configuration file {config_path} not found, using default values")
        return {
            "constants": {"shift_length": 8.5, "intervals_per_day": 48},
            "pattern_distribution": {"use_dynamic_weights": True},
            "day_off_patterns": {
                "allow_split_day_offs": False,
                "split_day_offs_percentage": 30,
                "allow_one_weekend_day": False,
                "one_weekend_day_percentage": 40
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
            },
            "hours_of_operation": {
                "is_24_7": False,
                "days": {
                    "Monday":    { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Tuesday":   { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Wednesday": { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Thursday":  { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Friday":    { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Saturday":  { "start_time": "00:00", "end_time": "00:00", "is_operational": False },
                    "Sunday":    { "start_time": "00:00", "end_time": "00:00", "is_operational": False }
                }
            }
        }

# Global variables that will be set by _initialize_globals_from_config or during execution
CONFIG = None
SHIFT_LENGTH = None
SHIFT_INTERVALS = None
INTERVALS_PER_DAY = None
HOOP_CONFIG = None
HOOP_IS_24_7 = None
RAW_HOOP_DAYS_SETTINGS = None
PROCESSED_HOOP_DAYS_SETTINGS = {}  # Initialize as dict
# DAY_OFF_PATTERNS is initialized at line 63: DAY_OFF_PATTERNS = CONSECUTIVE_DAY_OFF_PATTERNS
# and modified by create_day_off_distribution based on CONFIG.

def _initialize_globals_from_config(config_to_use):
    """Helper function to initialize/update globals based on a config dictionary."""
    global SHIFT_LENGTH, SHIFT_INTERVALS, INTERVALS_PER_DAY
    global HOOP_CONFIG, HOOP_IS_24_7, RAW_HOOP_DAYS_SETTINGS, PROCESSED_HOOP_DAYS_SETTINGS
    # DAY_OFF_PATTERNS is now handled locally within functions that need it.
    # CONFIG global variable is no longer set here.

    SHIFT_LENGTH = config_to_use["constants"]["shift_length"]
    SHIFT_INTERVALS = int(SHIFT_LENGTH * 2)  # 30-minute intervals
    INTERVALS_PER_DAY = config_to_use["constants"]["intervals_per_day"]

    DEFAULT_DAY_HOOP = {"is_operational": False, "start_time": "00:00", "end_time": "00:00"}
    HOOP_CONFIG = config_to_use.get("hours_of_operation", {"is_24_7": False, "days": {}})
    HOOP_IS_24_7 = HOOP_CONFIG.get("is_24_7", False)
    RAW_HOOP_DAYS_SETTINGS = HOOP_CONFIG.get("days", {})

    PROCESSED_HOOP_DAYS_SETTINGS.clear() # Clear previous state if any
    for day_key in DAYS:  # DAYS is ['Monday', ..., 'Sunday']
        day_specific_config = RAW_HOOP_DAYS_SETTINGS.get(day_key, DEFAULT_DAY_HOOP.copy()) # Use .copy() for safety
        is_op = day_specific_config.get("is_operational", False)
        st_str = day_specific_config.get("start_time", "00:00")
        et_str = day_specific_config.get("end_time", "00:00")
        
        PROCESSED_HOOP_DAYS_SETTINGS[day_key] = {
            "is_operational": is_op,
            "start_time": datetime.datetime.strptime(st_str, "%H:%M").time(),
            "end_time": datetime.datetime.strptime(et_str, "%H:%M").time()
        }
    logging.info("Global configurations re-initialized based on provided config_to_use.")

def is_operational_hour(day_of_week, time_str):
    """Check if a given time slot on a specific day is within operational hours."""
    if HOOP_IS_24_7:
        return True

    day_setting = PROCESSED_HOOP_DAYS_SETTINGS.get(day_of_week)
    if not day_setting or not day_setting["is_operational"]:
        return False

    slot_time_obj = datetime.datetime.strptime(time_str, "%H:%M").time()
    start_time_obj = day_setting["start_time"]
    end_time_obj = day_setting["end_time"]

    # If start and end are both 00:00 for an operational day, it means the full 24 hours of that day.
    if start_time_obj == datetime.time(0, 0) and end_time_obj == datetime.time(0, 0):
        return True
    
    # If end_time_obj is 00:00, it signifies the end of the day (24:00).
    # The slot must be on or after start_time.
    # If end_time is 00:00, any slot_time is effectively before "24:00" for that day.
    if end_time_obj == datetime.time(0, 0):
        return slot_time_obj >= start_time_obj
    else:
        # Standard check: slot is on or after start, and strictly before end.
        return start_time_obj <= slot_time_obj < end_time_obj

def time_to_interval(time_str):
    """Convert time string to interval index"""
    hours, minutes = map(int, time_str.split(':'))
    return hours * 2 + (minutes // 30)

def interval_to_time(interval_idx):
    """Convert interval index to time string"""
    return f"{interval_idx // 2:02d}:{(interval_idx % 2) * 30:02d}"

def load_data():
    """Load data from input files"""
    logging.info("Loading data from input files...")
    
    # Load forecasted demand
    forecast_df = pd.read_csv('idp_forecast.csv')
    
    # Load available agents
    account_fte_df = pd.read_csv('account_fte.csv')
    
    # Load team restrictions
    team_restrictions_df = pd.read_csv('team_restrictions.csv')
    team_size = 12  # Default
    if not team_restrictions_df.empty:
        team_size = team_restrictions_df.iloc[0]['Team_Size']
        logging.info(f"Team size restriction: {team_size} agents per team")
    
    # Load allowed shift start times
    start_times_df = pd.read_csv('start_times.csv')
    
    logging.info(f"Loaded {len(forecast_df)} forecast, {len(account_fte_df)} FTE, {len(team_restrictions_df)} restriction, and {len(start_times_df)} start time records")
    
    # Convert dates to days of the week
    forecast_df['Date'] = pd.to_datetime(forecast_df['Date'])
    forecast_df['Day'] = forecast_df['Date'].dt.day_name()
    
    # Extract allowed start times
    allowed_start_times = []
    # Check if 'Allowed' column exists
    has_allowed_column = 'Allowed' in start_times_df.columns
    # Determine the correct column name for start times
    start_time_column_name = 'Start Time' if 'Start Time' in start_times_df.columns else 'start_time'

    for _, row in start_times_df.iterrows():
        # If 'Allowed' column exists, check its value. Otherwise, assume allowed.
        if has_allowed_column and row['Allowed'] != 'Yes':
            continue  # Skip if not allowed

        start_time = row[start_time_column_name]
        decimal_time = time_to_interval(start_time) / 2
        allowed_start_times.append({
            'time_str': start_time,
            'decimal': decimal_time,
            'interval': time_to_interval(start_time)
        })
    
    if not has_allowed_column:
        logging.info("Column 'Allowed' not found in start_times.csv. Assuming all start times are allowed.")
    if start_time_column_name != 'Start Time':
        logging.info(f"Using '{start_time_column_name}' as the column name for start times in start_times.csv.")

    return forecast_df, account_fte_df, team_restrictions_df, allowed_start_times, team_size

def process_required_staff(forecast_df):
    """Process required staff by day of week and time"""
    logging.info("Processing required staff by day and time...")
    
    # Initialize required staff dictionary
    required_staff = defaultdict(lambda: defaultdict(int))
    
    # Process forecast data
    for _, row in forecast_df.iterrows():
        day = row['Day']
        original_time_str = str(row['Time']).strip()
        fte_value = row['FTE']
        
        normalized_time_key = None
        try:
            parts = original_time_str.split(':')
            if len(parts) == 2:
                h = int(parts[0])
                m = int(parts[1])
                if m not in (0, 30):
                    logging.warning(f"Time '{original_time_str}' for day {day} has minutes not equal to 00 or 30. Skipping entry.")
                else:
                    normalized_time_key = f"{h:02d}:{m:02d}"
                    if normalized_time_key not in TIMES:
                        logging.warning(f"Time '{original_time_str}' (normalized to '{normalized_time_key}') for day {day} is not a standard 30-min interval defined in TIMES. Skipping entry.")
                        normalized_time_key = None # Invalidate
            else:
                logging.warning(f"Time format '{original_time_str}' for day {day} is not in H:M or HH:MM. Skipping entry.")
        except Exception as e: # Catch broader errors during parsing (e.g., non-integer parts)
            logging.warning(f"Error parsing time string '{original_time_str}' for day {day} (Error: {e}). Skipping entry.")
            # normalized_time_key remains None

        if normalized_time_key is None:
            continue

        processed_fte = 0
        if pd.notna(fte_value) and str(fte_value).strip():
            try:
                processed_fte = int(float(str(fte_value)))
            except ValueError:
                logging.warning(f"Invalid FTE value '{fte_value}' for {day} at {normalized_time_key}. Using 0.")
        
        required_staff[day][normalized_time_key] = processed_fte
    
    # Ensure all defined TIMES slots are in the structure.
    # Accessing them via defaultdict ensures they are initialized to 0 if not already set by the forecast.
    for day_key in DAYS:
        for time_key in TIMES:
            _ = required_staff[day_key][time_key] # Ensures key exists, defaults to 0 if new
    
    return required_staff

def create_time_demand_profile(required_staff):
    """Create a demand profile by time of day (averaged across all days)"""
    time_demand = defaultdict(float)
    
    # Calculate average demand for each time across all days
    for time in TIMES:
        time_demand[time] = sum(required_staff[day][time] for day in DAYS) / len(DAYS)
    
    return time_demand

def robust_bool_conversion(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() == 'true':
            return True
        if value.lower() == 'false':
            return False
    # If not a recognizable string or already a bool, return default or apply standard bool conversion
    # For this specific case, if it's not "true" or "false" string, and not a bool,
    # the original .get(key, False) would have provided a boolean default,
    # but to be safe if other string values somehow appear:
    logging.warning(f"Unexpected value for boolean flag: {value}. Using default: {default}")
    return default
def create_day_off_distribution(total_agents, required_staff, config_data):
    """Create an initial distribution of day-off patterns among agents"""
    # Get day-off pattern configurations
    day_off_patterns_config = config_data.get("day_off_patterns", {})
    pattern_distribution_config = config_data.get("pattern_distribution", {})

    raw_allow_split = day_off_patterns_config.get("allow_split_day_offs", False)
    allow_split_day_offs = robust_bool_conversion(raw_allow_split, False)
    split_percentage_str = day_off_patterns_config.get("split_day_offs_percentage", "0")
    raw_allow_one_weekend = day_off_patterns_config.get("allow_one_weekend_day", False)
    allow_one_weekend_day = robust_bool_conversion(raw_allow_one_weekend, False)
    one_weekend_day_percentage_str = day_off_patterns_config.get("one_weekend_day_percentage", "0")
    
    try:
        split_percentage = float(split_percentage_str)
    except ValueError:
        logging.warning(f"Could not convert split_day_offs_percentage '{split_percentage_str}' to float. Using 0.0.")
        split_percentage = 0.0
    
    try:
        one_weekend_day_percentage = float(one_weekend_day_percentage_str)
    except ValueError:
        logging.warning(f"Could not convert one_weekend_day_percentage '{one_weekend_day_percentage_str}' to float. Using 0.0.")
        one_weekend_day_percentage = 0.0

    logging.info(f"DEBUG: split_percentage type: {type(split_percentage)}, value: {split_percentage}")
    logging.info(f"DEBUG: one_weekend_day_percentage type: {type(one_weekend_day_percentage)}, value: {one_weekend_day_percentage}")
    
    # Determine the appropriate pattern set based on configuration
    determined_day_off_patterns = [] 
    
    # Initialize pattern counters
    split_agents = 0
    one_weekend_day_agents = 0
    consecutive_agents = total_agents
    
    # Build complete pattern list based on configurations
    if allow_split_day_offs and allow_one_weekend_day:
        # Calculate agent counts for each pattern type
        split_agents = int(total_agents * (split_percentage / 100))
        one_weekend_day_agents = int(total_agents * (one_weekend_day_percentage / 100))
        # Ensure we don't exceed total_agents
        if split_agents + one_weekend_day_agents > total_agents:
            # Scale back proportionally
            total_special = split_agents + one_weekend_day_agents
            split_agents = int(split_agents * (total_agents / total_special)) if total_special > 0 else 0
            one_weekend_day_agents = total_agents - split_agents
        consecutive_agents = total_agents - split_agents - one_weekend_day_agents
        
        # Combine all pattern types
        determined_day_off_patterns = CONSECUTIVE_DAY_OFF_PATTERNS + SPLIT_DAY_OFF_PATTERNS + ONE_WEEKEND_DAY_OFF_PATTERNS
        logging.info(f"Using all pattern types: {len(CONSECUTIVE_DAY_OFF_PATTERNS)} consecutive, "
                    f"{len(SPLIT_DAY_OFF_PATTERNS)} split, {len(ONE_WEEKEND_DAY_OFF_PATTERNS)} one-weekend-day patterns")
        logging.info(f"Split day-offs: {split_agents} agents ({split_percentage}%), One weekend day: {one_weekend_day_agents} agents ({one_weekend_day_percentage}%)")
    elif allow_split_day_offs:
        # Only consecutive and split patterns
        split_agents = int(total_agents * (split_percentage / 100))
        consecutive_agents = total_agents - split_agents
        
        determined_day_off_patterns = CONSECUTIVE_DAY_OFF_PATTERNS + SPLIT_DAY_OFF_PATTERNS
        logging.info(f"Using mixed day-off patterns: {len(CONSECUTIVE_DAY_OFF_PATTERNS)} consecutive, "
                    f"{len(SPLIT_DAY_OFF_PATTERNS)} split patterns")
        logging.info(f"Split day-offs target: {split_agents} agents ({split_percentage}%)")
    elif allow_one_weekend_day:
        # Only consecutive and one-weekend-day patterns
        one_weekend_day_agents = int(total_agents * (one_weekend_day_percentage / 100))
        consecutive_agents = total_agents - one_weekend_day_agents
        
        determined_day_off_patterns = CONSECUTIVE_DAY_OFF_PATTERNS + ONE_WEEKEND_DAY_OFF_PATTERNS
        logging.info(f"Using mixed day-off patterns: {len(CONSECUTIVE_DAY_OFF_PATTERNS)} consecutive, "
                    f"{len(ONE_WEEKEND_DAY_OFF_PATTERNS)} one-weekend-day patterns")
        logging.info(f"One weekend day target: {one_weekend_day_agents} agents ({one_weekend_day_percentage}%)")
    else:
        # Use only consecutive patterns
        determined_day_off_patterns = CONSECUTIVE_DAY_OFF_PATTERNS
        logging.info("Using only consecutive day-off patterns")
    
    use_dynamic_weights = pattern_distribution_config.get("use_dynamic_weights", True)
    
    if use_dynamic_weights:
        # Calculate total required staff for each day
        day_totals = {day: sum(required_staff[day].values()) for day in DAYS}
        total_demand = sum(day_totals.values())
        
        # Calculate day weights (higher demand = higher weight)
        day_weights = {day: day_totals[day] / total_demand if total_demand > 0 else 1/len(DAYS) for day in DAYS} # Avoid division by zero
        
        # Log the day demand distribution
        sorted_days = sorted(day_weights.items(), key=lambda x: x[1], reverse=True)
        logging.info(f"Day demand distribution: {sorted_days}")
        
        # Calculate pattern weights based on which days are worked
        pattern_weights = []
        
        for pattern in determined_day_off_patterns: # Use local variable
            # Calculate weight based on the sum of demand for days worked
            work_days_weight = sum(day_weights[day] for day in pattern['work_days'])
            # Normalize to ensure appropriate scaling
            normalized_weight = work_days_weight / WORKDAYS_PER_WEEK
            
            # Adjust weight based on pattern type
            if pattern['type'] == 'consecutive':
                # Adjust to maintain the proper ratio of consecutive patterns
                normalized_weight = normalized_weight * (consecutive_agents / total_agents if total_agents > 0 else 0)
            elif pattern['type'] == 'split':
                # Adjust to maintain the proper ratio of split patterns
                normalized_weight = normalized_weight * (split_agents / total_agents if total_agents > 0 else 0)
            elif pattern['type'] == 'one_weekend':
                # Adjust to maintain the proper ratio of one weekend day patterns
                normalized_weight = normalized_weight * (one_weekend_day_agents / total_agents if total_agents > 0 else 0)
                
            pattern_weights.append(normalized_weight)
        
        # Normalize the pattern weights to sum to 1
        weight_sum = sum(pattern_weights)
        if weight_sum > 0:
            pattern_weights = [w / weight_sum for w in pattern_weights]
        else:
            # Fallback if weights sum to zero (shouldn't happen, but just in case)
            pattern_weights = [1.0 / len(determined_day_off_patterns)] * len(determined_day_off_patterns) if determined_day_off_patterns else []
    else:
        # Use static weights from config, but we need to adjust for split patterns
        # Initialize weights for each pattern type
        consec_weights = []
        split_weights = []
        one_weekend_weights = []
        
        # Get base consecutive weights from config or use equal distribution
        config_weights = pattern_distribution_config.get("static_weights", [])
        if len(config_weights) == len(CONSECUTIVE_DAY_OFF_PATTERNS):
            consec_weights = config_weights
        else:
            consec_weights = [1.0 / len(CONSECUTIVE_DAY_OFF_PATTERNS)] * len(CONSECUTIVE_DAY_OFF_PATTERNS) if CONSECUTIVE_DAY_OFF_PATTERNS else []
        
        # Create weights for other pattern types (distribute evenly within their type)
        if allow_split_day_offs and SPLIT_DAY_OFF_PATTERNS:
            split_weights = [1.0 / len(SPLIT_DAY_OFF_PATTERNS)] * len(SPLIT_DAY_OFF_PATTERNS)
        
        if allow_one_weekend_day and ONE_WEEKEND_DAY_OFF_PATTERNS:
            one_weekend_weights = [1.0 / len(ONE_WEEKEND_DAY_OFF_PATTERNS)] * len(ONE_WEEKEND_DAY_OFF_PATTERNS)
        
        # Calculate totals for normalization
        consec_total = sum(consec_weights) if consec_weights else 1.0
        split_total = sum(split_weights) if split_weights else 1.0
        one_weekend_total = sum(one_weekend_weights) if one_weekend_weights else 1.0
        
        # Scale weights by the target percentage for each pattern type
        consec_scale_factor = (consecutive_agents / total_agents if total_agents > 0 else 0) / (consec_total if consec_total > 0 else 1.0)
        consec_weights = [w * consec_scale_factor for w in consec_weights]

        if allow_split_day_offs:
            split_scale_factor = (split_agents / total_agents if total_agents > 0 else 0) / (split_total if split_total > 0 else 1.0)
            split_weights = [w * split_scale_factor for w in split_weights]
            
        if allow_one_weekend_day:
            one_weekend_scale_factor = (one_weekend_day_agents / total_agents if total_agents > 0 else 0) / (one_weekend_total if one_weekend_total > 0 else 1.0)
            one_weekend_weights = [w * one_weekend_scale_factor for w in one_weekend_weights]
        
        # Combine all pattern weights
        pattern_weights = []
        # Check based on the types present in determined_day_off_patterns
        if any(p_type['type'] == 'consecutive' for p_type in determined_day_off_patterns):
            pattern_weights.extend(consec_weights)
        if any(p_type['type'] == 'split' for p_type in determined_day_off_patterns):
             pattern_weights.extend(split_weights)
        if any(p_type['type'] == 'one_weekend' for p_type in determined_day_off_patterns):
            pattern_weights.extend(one_weekend_weights)

        # Ensure pattern_weights matches the length of determined_day_off_patterns
        if len(pattern_weights) != len(determined_day_off_patterns) and determined_day_off_patterns:
             pattern_weights = [1.0 / len(determined_day_off_patterns)] * len(determined_day_off_patterns) # Fallback

        logging.info("Using static pattern weights (adjusted for split patterns if enabled)")
    
    # Log the calculated pattern weights
    for i, weight in enumerate(pattern_weights):
        logging.info(f"Pattern {i} ({determined_day_off_patterns[i]['name']}): {weight:.4f}") # Use local variable
    
    # Calculate target counts based on total agents
    target_counts = [round(total_agents * weight) for weight in pattern_weights]
    
    # Adjust to ensure we have exactly total_agents assigned
    current_sum = sum(target_counts)
    if current_sum != total_agents and total_agents > 0 : # only adjust if there's a mismatch and agents exist
        diff = total_agents - current_sum
        if diff > 0: # Need to add agents
            for _ in range(diff):
                # Add to pattern with smallest current count (preferring those with non-zero weight if possible)
                eligible_indices = [i for i, w in enumerate(pattern_weights) if w > 0] if any(w > 0 for w in pattern_weights) else list(range(len(target_counts)))
                if eligible_indices:
                    min_idx = min(eligible_indices, key=lambda i: target_counts[i])
                    target_counts[min_idx] += 1
        elif diff < 0: # Need to remove agents
             for _ in range(abs(diff)):
                # Remove from pattern with largest current count (preferring those with non-zero weight and count > 0)
                eligible_indices = [i for i, count in enumerate(target_counts) if count > 0 and (i < len(pattern_weights) and pattern_weights[i] > 0)]
                if not eligible_indices: # Fallback if no weighted patterns can be reduced
                    eligible_indices = [i for i, count in enumerate(target_counts) if count > 0]

                if eligible_indices:
                    max_idx = max(eligible_indices, key=lambda i: target_counts[i])
                    target_counts[max_idx] -= 1
    
    # Create the agent patterns list
    agent_patterns = []
    for pattern_idx, count in enumerate(target_counts):
        agent_patterns.extend([pattern_idx] * count)
    
    # Shuffle the patterns to avoid clustering
    random.shuffle(agent_patterns)
    
    # Check our distribution of consecutive vs split
    if allow_split_day_offs:
        # Count how many agents actually got each type
        actual_consecutive = sum(1 for p_idx in agent_patterns if determined_day_off_patterns[p_idx]['type'] == 'consecutive') # Use local variable
        actual_split = sum(1 for p_idx in agent_patterns if determined_day_off_patterns[p_idx]['type'] == 'split') # Use local variable
        logging.info(f"Final pattern distribution: {actual_consecutive} consecutive, {actual_split} split")
    
    return agent_patterns, determined_day_off_patterns # Return the determined patterns

def calculate_start_time_weights(allowed_start_times, time_demand, config_data):
    """Calculate weights for each allowed start time based on demand coverage"""
    demand_analysis_config = config_data.get("demand_analysis", {})
    shift_scoring_config = config_data.get("shift_scoring", {})

    high_demand_percentile = demand_analysis_config.get("high_demand_threshold_percentile", 75) / 100
    
    # Ensure config values are floats, with robust handling for various input types
    def get_config_float(config_dict, value_name, default_float):
        config_val = config_dict.get(value_name, default_float)
        if isinstance(config_val, list):
            if config_val: # List is not empty
                try:
                    return float(config_val[0])
                except (ValueError, TypeError):
                    logging.warning(f"Could not convert first element of list for {value_name}: {config_val[0]}. Using default {default_float}.")
                    return default_float
            else: # Empty list
                logging.warning(f"{value_name} config is an empty list. Using default {default_float}.")
                return default_float
        elif isinstance(config_val, (int, float)):
            return float(config_val)
        else:
            try: # Attempt direct conversion for strings or other coercible types
                return float(config_val)
            except (ValueError, TypeError):
                logging.warning(f"Unexpected type or value for {value_name}: {config_val} (type {type(config_val)}). Using default {default_float}.")
                return default_float

    peak_coverage_max_boost = get_config_float(shift_scoring_config, "peak_coverage_max_boost", 1.0)
    overnight_adjustment = get_config_float(shift_scoring_config, "overnight_adjustment", 1.0)
    business_hours_boost = get_config_float(shift_scoring_config, "business_hours_boost", 1.0)

    # Identify high-demand periods based on configured percentile
    all_demands = sorted(time_demand.values())
    high_demand_threshold = all_demands[int(len(all_demands) * high_demand_percentile)] if all_demands else 0
    
    start_time_weights = {}
    
    for start_time in allowed_start_times:
        time_str = start_time['time_str']
        interval_idx = start_time['interval']
        
        # Calculate which times this shift covers
        covered_times = []
        for i in range(SHIFT_INTERVALS):
            time_idx = (interval_idx + i) % INTERVALS_PER_DAY
            interval_time = interval_to_time(time_idx)
            covered_times.append(interval_time)
        
        # Get all demand values for covered periods
        covered_demand_values = [time_demand.get(t, 0) for t in covered_times]
        avg_demand = sum(covered_demand_values) / len(covered_demand_values) if covered_demand_values else 0
        demand_covered = float(sum(covered_demand_values)) # Ensure demand_covered is float
        
        # Count high demand intervals covered by this shift
        high_demand_intervals = sum(1 for d in covered_demand_values if d >= high_demand_threshold)
        high_demand_percentage = high_demand_intervals / len(covered_times) if covered_times else 0
        
        # Calculate peak coverage factor
        peak_coverage_factor = 1.0
        if high_demand_intervals > 0:
            peak_coverage_factor = 1.0 + (high_demand_percentage * peak_coverage_max_boost)

        # Safeguard: Ensure demand_covered is a float before multiplication
        if not isinstance(demand_covered, (int, float)):
            logging.warning(f"demand_covered is not a float before peak_coverage_factor multiplication. Type: {type(demand_covered)}, Value: {demand_covered}. Attempting conversion.")
            if isinstance(demand_covered, list) and demand_covered:
                try:
                    demand_covered = float(demand_covered[0])
                except (ValueError, TypeError):
                    logging.error(f"Could not convert demand_covered from list: {demand_covered}. Defaulting to 0.0")
                    demand_covered = 0.0
            else:
                try:
                    demand_covered = float(demand_covered)
                except (ValueError, TypeError):
                    logging.error(f"Could not convert demand_covered to float: {demand_covered}. Defaulting to 0.0")
                    demand_covered = 0.0
        
        # Apply boost based on peak coverage
        demand_covered *= peak_coverage_factor
        
        # Apply time-of-day adjustments
        start_hour = int(time_str.split(':')[0])
        
        # Safeguard before overnight_adjustment
        if not isinstance(demand_covered, (int, float)):
            logging.warning(f"demand_covered is not a float before overnight_adjustment. Type: {type(demand_covered)}, Value: {demand_covered}. Attempting conversion.")
            # (Simplified conversion attempt for brevity, similar to above)
            try: demand_covered = float(demand_covered[0] if isinstance(demand_covered, list) and demand_covered else demand_covered)
            except: demand_covered = 0.0

        if 0 <= start_hour <= 3:  # Overnight shifts
            demand_covered *= overnight_adjustment
        
        # Safeguard before business_hours_boost
        if not isinstance(demand_covered, (int, float)):
            logging.warning(f"demand_covered is not a float before business_hours_boost. Type: {type(demand_covered)}, Value: {demand_covered}. Attempting conversion.")
            # (Simplified conversion attempt for brevity, similar to above)
            try: demand_covered = float(demand_covered[0] if isinstance(demand_covered, list) and demand_covered else demand_covered)
            except: demand_covered = 0.0
            
        elif 8 <= start_hour <= 17:  # Daytime shifts covering business hours
            demand_covered *= business_hours_boost
            
        # Log boosting factors for a sample of start times
        if start_hour in [0, 8, 12, 16, 20, 23]:
            logging.debug(f"Start time {time_str} - High demand %: {high_demand_percentage:.2f}, " +
                         f"Peak factor: {peak_coverage_factor:.2f}, Final weight: {demand_covered:.2f}")
            
        start_time_weights[time_str] = demand_covered
    
    return start_time_weights

def create_agent_schedules(allowed_start_times, required_staff, total_agents, team_size, config_data):
    """Create initial agent schedules based on weighted demand distribution with team restrictions"""
    logging.info("Creating initial agent schedules with team restrictions...")
    
    # Create a time-based demand profile
    time_demand = create_time_demand_profile(required_staff)
    
    # Calculate weights for each start time
    start_time_weights = calculate_start_time_weights(allowed_start_times, time_demand, config_data)
    
    # Calculate number of teams
    num_teams = math.ceil(total_agents / team_size) if team_size > 0 else 0 # Avoid division by zero
    logging.info(f"Creating {num_teams} teams with {team_size} agents each")
    
    # Sort start times by weight (highest first)
    sorted_times = sorted(start_time_weights.keys(), key=lambda x: start_time_weights[x], reverse=True)
    
    # Distribute start times to teams (one start time per team)
    team_start_times = {}
    for i in range(num_teams):
        # Choose start time for team based on weights, cycling through the sorted times
        # but use the 5 highest weighted times more frequently to ensure better coverage
        if sorted_times: # Ensure sorted_times is not empty
            if i < 5:
                team_start_time = sorted_times[i % min(5, len(sorted_times))]
            else:
                team_start_time = sorted_times[i % len(sorted_times)]
            team_name = f"Team_{i+1:02d}"
            team_start_times[team_name] = team_start_time
        else: # Fallback if no start times are available (should not happen in normal operation)
            logging.warning("No allowed start times available for team assignment.")
            break
    
    # Create day-off pattern distribution based on IDP demand
    # This now returns agent_pattern_indices and the actual list of patterns used (local_day_off_patterns)
    agent_pattern_indices, local_day_off_patterns = create_day_off_distribution(total_agents, required_staff, config_data)
    
    # Create agent schedules with team assignments
    agent_schedules = {}
    
    # Calculate how many agents to assign to each team
    agents_per_team = []
    if num_teams > 0:
        agents_per_team = [team_size] * (num_teams - 1)  # All teams except last get full size
        remaining_agents = total_agents - (team_size * (num_teams - 1))
        agents_per_team.append(remaining_agents)  # Last team gets remaining agents
    
    agent_id = 1
    for team_idx in range(num_teams):
        team_name = f"Team_{team_idx+1:02d}"
        team_start_time = team_start_times.get(team_name, sorted_times[0] if sorted_times else "00:00") # Fallback start time
        team_size_actual = agents_per_team[team_idx] if team_idx < len(agents_per_team) else 0
        
        logging.debug(f"Assigning {team_size_actual} agents to {team_name} with start time {team_start_time}")
        
        for _ in range(team_size_actual):
            if agent_id > total_agents or not agent_pattern_indices: # Ensure agent_pattern_indices is not empty
                break
                
            # Create agent with team assigned
            agent_name = f"Agent_{agent_id:03d}"
            # Ensure agent_id-1 is a valid index for agent_pattern_indices
            if agent_id -1 >= len(agent_pattern_indices):
                logging.error(f"agent_id {agent_id} is out of bounds for agent_pattern_indices (len {len(agent_pattern_indices)}). Skipping agent.")
                agent_id +=1
                continue

            pattern_idx = agent_pattern_indices[agent_id - 1] # Use agent_pattern_indices
            
            # Ensure pattern_idx is valid for local_day_off_patterns
            if pattern_idx < 0 or pattern_idx >= len(local_day_off_patterns):
                logging.error(f"Invalid pattern_idx {pattern_idx} for agent {agent_name}. Max index: {len(local_day_off_patterns)-1}. Skipping agent.")
                agent_id +=1 # Increment to avoid infinite loop on bad data, but this agent won't be scheduled.
                continue

            pattern = local_day_off_patterns[pattern_idx] # Use local_day_off_patterns
            
            agent_schedules[agent_name] = {
                'team': team_name,
                'start_time': team_start_time,
                'pattern_idx': pattern_idx,
                'off_days': pattern['off_days'],
                'work_days': pattern['work_days']
            }
            
            agent_id += 1
    
    logging.info(f"Created initial schedules for {len(agent_schedules)} agents in {num_teams} teams")
    return agent_schedules, local_day_off_patterns # Return both agent_schedules and local_day_off_patterns

def calculate_staffing_levels(agent_schedules):
    """Calculate staffing levels for each time interval of each day"""
    logging.info("Calculating staffing levels...")
    
    # Initialize staffing levels
    staffing_levels = {day: {time: 0 for time in TIMES} for day in DAYS}
    
    # Calculate staffing level for each time interval
    for agent_name, schedule in agent_schedules.items():
        start_time = schedule['start_time']
        work_days = schedule['work_days']
        
        # Get start interval
        start_interval = time_to_interval(start_time)
        
        # Add agent to staffing levels
        for day in DAYS:
            # Skip if agent doesn't work on this day
            if day not in work_days:
                continue
                
            # Add agent to each interval in their shift
            for i in range(SHIFT_INTERVALS):
                interval_idx = (start_interval + i) % INTERVALS_PER_DAY
                interval_time = interval_to_time(interval_idx)
                
                # Determine if this interval falls on the next day
                if start_interval + i >= INTERVALS_PER_DAY:
                    # This interval is on the next day
                    next_day_name = NEXT_DAY[day]
                    # Only add if agent works on the next day AND it's an operational hour
                    if next_day_name in work_days:
                        if is_operational_hour(next_day_name, interval_time):
                            staffing_levels[next_day_name][interval_time] += 1
                else:
                    # This interval is on the same day
                    if is_operational_hour(day, interval_time):
                        staffing_levels[day][interval_time] += 1
    
    return staffing_levels

def calculate_staffing_gaps(staffing_levels, required_staff):
    """Calculate staffing gaps between current staffing and required staff"""
    logging.info("Calculating staffing gaps...")
    
    # Initialize staffing gaps
    staffing_gaps = {day: {time: 0 for time in TIMES} for day in DAYS}
    
    # Calculate gaps
    for day in DAYS:
        for time in TIMES:
            staffing_gaps[day][time] = staffing_levels[day][time] - required_staff[day][time]
    
    return staffing_gaps

def get_worst_gaps(staffing_gaps, understaffed=True):
    """Find the worst staffing gaps"""
    all_gaps = []
    
    for day in DAYS:
        for time in TIMES:
            gap = staffing_gaps[day][time]
            
            if (understaffed and gap < 0) or (not understaffed and gap > 0):
                all_gaps.append((day, time, gap))
    
    # Sort by gap severity
    all_gaps.sort(key=lambda x: x[2] if understaffed else -x[2])
    
    return all_gaps

def get_agents_working_at(agent_schedules, day, time):
    """Get all agents working at a specific day and time"""
    working_agents = []
    time_interval = time_to_interval(time)
    
    # Check agents who start their shift on the current day
    for agent_name, schedule in agent_schedules.items():
        # Skip if agent doesn't work on this day
        if day not in schedule['work_days']:
            continue
            
        # Check if agent's shift covers this time
        start_interval = time_to_interval(schedule['start_time'])
        end_interval = (start_interval + SHIFT_INTERVALS) % INTERVALS_PER_DAY
        
        if start_interval < end_interval:
            # Normal shift within same day
            if start_interval <= time_interval < end_interval:
                working_agents.append(agent_name)
        else:
            # Shift crosses midnight
            if time_interval >= start_interval or time_interval < end_interval:
                working_agents.append(agent_name)
    
    # Check agents who started their shift on the previous day
    previous_day = PREV_DAY[day]
    for agent_name, schedule in agent_schedules.items():
        # Skip if agent doesn't work on the previous day
        if previous_day not in schedule['work_days']:
            continue
        
        # Check if agent's shift from previous day extends to current time
        start_interval = time_to_interval(schedule['start_time'])
        end_interval = (start_interval + SHIFT_INTERVALS) % INTERVALS_PER_DAY
        
        # This only applies if the shift crosses midnight
        if start_interval > end_interval and time_interval < end_interval:
            working_agents.append(agent_name)
    
    return working_agents

def get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps):
    """Calculate how many understaffed and overstaffed intervals an agent covers"""
    understaffed_count = 0
    overstaffed_count = 0
    
    schedule = agent_schedules[agent_name]
    start_interval = time_to_interval(schedule['start_time'])
    work_days = schedule['work_days']
    
    # Count understaffed and overstaffed intervals
    for day in work_days:
        for i in range(SHIFT_INTERVALS):
            interval_idx = (start_interval + i) % INTERVALS_PER_DAY
            interval_time = interval_to_time(interval_idx)
            
            # Determine which day this interval falls on
            current_day = day
            if start_interval + i >= INTERVALS_PER_DAY:
                # This interval is on the next day
                current_day = NEXT_DAY[day]
                # Skip if agent doesn't work on the next day
                if current_day not in work_days:
                    continue
            
            gap = staffing_gaps[current_day][interval_time]
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
    
    return understaffed_count, overstaffed_count

def try_change_agent_schedule(agent_name, agent_schedules, staffing_gaps, valid_start_times, local_day_off_patterns, try_pattern_change=True):
    """Try different start times or patterns for an agent and return the best option"""
    best_improvement = 0
    best_option = None
    best_option_type = None
    
    current_pattern_idx = agent_schedules[agent_name]['pattern_idx']
    current_start = agent_schedules[agent_name]['start_time']
    
    # Get agent's current coverage
    understaffed_count, overstaffed_count = get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps)
    
    # Try changing start time
    for new_start in valid_start_times:
        if new_start == current_start:
            continue
        
        # Temporarily change start time
        agent_schedules[agent_name]['start_time'] = new_start
        
        # Calculate new coverage
        new_understaffed, new_overstaffed = get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps)
        
        # Calculate improvement (increase in understaffed coverage, decrease in overstaffed)
        improvement = (new_understaffed - understaffed_count) - (new_overstaffed - overstaffed_count)
        
        if improvement > best_improvement:
            best_improvement = improvement
            best_option = new_start
            best_option_type = "start_time"
    
    # Revert temporary change
    agent_schedules[agent_name]['start_time'] = current_start
    
    # Try changing pattern if requested
    if try_pattern_change:
        for pattern_idx, pattern in enumerate(local_day_off_patterns): # Use local_day_off_patterns
            if pattern_idx == current_pattern_idx:
                continue
            
            # Temporarily change pattern
            agent_schedules[agent_name]['pattern_idx'] = pattern_idx
            agent_schedules[agent_name]['off_days'] = pattern['off_days']
            agent_schedules[agent_name]['work_days'] = pattern['work_days']
            
            # Calculate new coverage
            new_understaffed, new_overstaffed = get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps)
            
            # Calculate improvement
            improvement = (new_understaffed - understaffed_count) - (new_overstaffed - overstaffed_count)
            
            if improvement > best_improvement:
                best_improvement = improvement
                best_option = pattern_idx
                best_option_type = "pattern"
        
        # Revert temporary change
        agent_schedules[agent_name]['pattern_idx'] = current_pattern_idx
        agent_schedules[agent_name]['off_days'] = local_day_off_patterns[current_pattern_idx]['off_days'] # Use local_day_off_patterns
        agent_schedules[agent_name]['work_days'] = local_day_off_patterns[current_pattern_idx]['work_days'] # Use local_day_off_patterns
    
    return best_improvement, best_option, best_option_type

def optimize_phase1(agent_schedules, required_staff, allowed_start_times, iterations, local_day_off_patterns, config_data, simulation_id=None, stop_flags_ref=None):
    """Phase 1: Ensure minimum coverage by addressing understaffed intervals with team constraints"""
    logging.info(f"Starting Phase 1: Ensure minimum coverage ({iterations} iterations) for Simulation ID: {simulation_id}")
    
    valid_start_times = [st['time_str'] for st in allowed_start_times]
    optimization_config = config_data.get("optimization", {})
    max_moves_per_iteration = optimization_config.get("max_moves_per_iteration", 3)
    
    # Group agents by team for team-based optimization
    teams = {}
    for agent_name, schedule in agent_schedules.items():
        team = schedule.get('team', 'Unassigned')
        if team not in teams:
            teams[team] = []
        teams[team].append(agent_name)
    
    for iteration in range(iterations):
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Phase 1 optimization stopped at iteration {iteration} due to stop flag.")
            return agent_schedules # Return current state

        # Calculate current staffing levels and gaps
        staffing_levels = calculate_staffing_levels(agent_schedules)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff)
        
        # Find worst understaffed intervals
        worst_understaffed = get_worst_gaps(staffing_gaps, understaffed=True)
        
        if not worst_understaffed:
            logging.info(f"No understaffed intervals left after {iteration} iterations")
            break
        
        # Focus on the worst understaffed interval
        worst_day, worst_time, worst_gap = worst_understaffed[0]
        
        # Calculate which start times would cover this interval
        target_interval = time_to_interval(worst_time)
        covering_start_times = []
        
        for start_time in valid_start_times:
            start_interval = time_to_interval(start_time)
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
        worst_overstaffed = get_worst_gaps(staffing_gaps, understaffed=False)
        
        # Try to move agents from overstaffed to understaffed intervals
        moved_agents = 0
        max_moves = min(max_moves_per_iteration, abs(worst_gap))
        
        for ovs_day, ovs_time, _ in worst_overstaffed:
            if moved_agents >= max_moves:
                break
                
            # Find agents working at this overstaffed interval
            overstaffed_agents = get_agents_working_at(agent_schedules, ovs_day, ovs_time)
            
            # Group overstaffed agents by team
            overstaffed_teams = {}
            for agent_name in overstaffed_agents:
                team = agent_schedules[agent_name].get('team', 'Unassigned')
                if team not in overstaffed_teams:
                    overstaffed_teams[team] = []
                overstaffed_teams[team].append(agent_name)
            
            # Randomize team order for fairness
            team_keys = list(overstaffed_teams.keys())
            random.shuffle(team_keys)
            
            for team in team_keys:
                team_agents = overstaffed_teams[team]
                if not team_agents:
                    continue
                
                # Check if all team agents work on the understaffed day
                if not all(worst_day in agent_schedules[agent]['work_days'] for agent in team_agents):
                    continue
                
                # Get current team start time (all should be the same)
                current_start = agent_schedules[team_agents[0]]['start_time']
                
                # Try changing start time for the entire team
                if current_start not in covering_start_times and covering_start_times:
                    new_start = random.choice(covering_start_times)
                    
                    # Change start time for ALL agents in the same team (not just those working at overstaffed time)
                    all_team_members = teams[team]
                    for agent_name in all_team_members:
                        agent_schedules[agent_name]['start_time'] = new_start
                    
                    moved_agents += len(team_agents)
                    logging.debug(f"Moved team {team} (all {len(all_team_members)} agents) from {current_start} to {new_start}")
                    
                    # If we've moved enough agents, break
                    if moved_agents >= max_moves:
                        break
                    
                    continue
                
                # If start time change didn't work, try changing patterns individually
                # Note: Patterns can be changed individually as they don't affect team constraints
                for agent_name in team_agents:
                    if moved_agents >= max_moves:
                        break
                        
                    current_pattern_idx = agent_schedules[agent_name]['pattern_idx']
                    
                    for pattern_idx, pattern in enumerate(local_day_off_patterns): # Use local_day_off_patterns
                        if pattern_idx == current_pattern_idx:
                            continue
                            
                        if worst_day in pattern['work_days'] and ovs_day in pattern['off_days']:
                            # Found a better pattern
                            agent_schedules[agent_name]['pattern_idx'] = pattern_idx
                            agent_schedules[agent_name]['off_days'] = pattern['off_days']
                            agent_schedules[agent_name]['work_days'] = pattern['work_days']
                            moved_agents += 1
                            logging.debug(f"Changed {agent_name} pattern from {current_pattern_idx} to {pattern_idx}")
                            break
        
        logging.info(f"Phase 1 - Iteration {iteration+1}: Moved {moved_agents} agents to address worst gap of {worst_gap} on {worst_day} at {worst_time}")
    
    return agent_schedules

def optimize_phase2(agent_schedules, required_staff, allowed_start_times, iterations, local_day_off_patterns, config_data, simulation_id=None, stop_flags_ref=None):
    """Phase 2: Distribute excess staff evenly with priority for lower demand periods, respecting team constraints"""
    logging.info(f"Starting Phase 2: Distribute excess staff evenly with dynamic priorities ({iterations} iterations) for Simulation ID: {simulation_id}")
    
    valid_start_times = [st['time_str'] for st in allowed_start_times]
    optimization_config = config_data.get("optimization", {})
    demand_analysis_config = config_data.get("demand_analysis", {})
    max_moves_per_iteration = optimization_config.get("max_moves_per_iteration", 3)
    
    # Group agents by team for team-based optimization
    teams = {}
    for agent_name, schedule in agent_schedules.items():
        team = schedule.get('team', 'Unassigned')
        if team not in teams:
            teams[team] = []
        teams[team].append(agent_name)
    
    # Calculate average required staff for each time period across all days
    avg_required_by_time = {}
    for time in TIMES:
        avg_required_by_time[time] = sum(required_staff[day][time] for day in DAYS) / len(DAYS)
    
    # Calculate time period weights
    high_demand_percentile = demand_analysis_config.get("high_demand_threshold_percentile", 75) / 100
    low_demand_percentile = demand_analysis_config.get("low_demand_threshold_percentile", 25) / 100
    # optimization_config is already defined above

    try:
        high_demand_weight_str = optimization_config.get("high_demand_period_weight", "0.5")
        high_demand_weight = float(high_demand_weight_str)
    except (ValueError, TypeError):
        logging.warning(f"Could not convert high_demand_period_weight '{high_demand_weight_str}' to float. Using 0.5.")
        high_demand_weight = 0.5

    try:
        low_demand_weight_str = optimization_config.get("low_demand_period_weight", "2.0")
        low_demand_weight = float(low_demand_weight_str)
    except (ValueError, TypeError):
        logging.warning(f"Could not convert low_demand_period_weight '{low_demand_weight_str}' to float. Using 2.0.")
        low_demand_weight = 2.0

    try:
        overnight_weight_str = optimization_config.get("overnight_period_weight", "2.5")
        overnight_weight = float(overnight_weight_str)
    except (ValueError, TypeError):
        logging.warning(f"Could not convert overnight_period_weight '{overnight_weight_str}' to float. Using 2.5.")
        overnight_weight = 2.5

    try:
        medium_min_weight_str = optimization_config.get("medium_demand_min_weight", "1.0")
        medium_min_weight = float(medium_min_weight_str)
    except (ValueError, TypeError):
        logging.warning(f"Could not convert medium_demand_min_weight '{medium_min_weight_str}' to float. Using 1.0.")
        medium_min_weight = 1.0
    
    try:
        medium_max_weight_str = optimization_config.get("medium_demand_max_weight", "1.5")
        medium_max_weight = float(medium_max_weight_str)
    except (ValueError, TypeError):
        logging.warning(f"Could not convert medium_demand_max_weight '{medium_max_weight_str}' to float. Using 1.5.")
        medium_max_weight = 1.5
    
    # Find min and max average required staff
    min_avg_required = min(avg_required_by_time.values()) if avg_required_by_time else 0
    max_avg_required = max(avg_required_by_time.values()) if avg_required_by_time else 0
    range_required = max_avg_required - min_avg_required
    
    # Sort demand periods for percentile calculation
    sorted_demand = sorted(avg_required_by_time.items(), key=lambda x: x[1])
    low_demand_cutoff = int(len(sorted_demand) * low_demand_percentile)
    high_demand_cutoff = int(len(sorted_demand) * high_demand_percentile)
    
    # Classify demand periods
    low_demand_times = [time for time, _ in sorted_demand[:low_demand_cutoff]]
    high_demand_times = [time for time, _ in sorted_demand[high_demand_cutoff:]]
    
    # Calculate weights for each time period
    time_weights = {}
    for time, avg_required in avg_required_by_time.items():
        # Default weight
        weight = 1.0
        
        if time in high_demand_times:
            weight = high_demand_weight
        elif time in low_demand_times:
            weight = low_demand_weight
            
            # Special case for overnight hours
            hour = int(time.split(':')[0])
            if 23 <= hour or hour <= 4:  # Late night and early morning
                weight = overnight_weight
        else:
            # Medium demand - scale based on normalized value
            if range_required > 0:
                normalized_value = (avg_required - min_avg_required) / range_required
                weight = medium_max_weight - (normalized_value * (medium_max_weight - medium_min_weight))
        
        time_weights[time] = weight
    
    # Log highest weighted times
    top_weighted_times = sorted(time_weights.items(), key=lambda x: x[1], reverse=True)[:10]
    logging.info(f"Top weighted times for optimization: {top_weighted_times}")
    
    for iteration in range(iterations):
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Phase 2 optimization stopped at iteration {iteration} due to stop flag.")
            return agent_schedules # Return current state

        # Calculate current staffing levels and gaps
        staffing_levels = calculate_staffing_levels(agent_schedules)
        staffing_gaps = calculate_staffing_gaps(staffing_levels, required_staff)
        
        # Find overstaffed intervals with priority based on weights
        all_overstaffed = []
        for day in DAYS:
            for time in TIMES:
                gap = staffing_gaps[day][time]
                if gap > 0:  # Overstaffed
                    priority_weight = time_weights.get(time, 1.0)
                    effective_gap = gap * priority_weight
                    all_overstaffed.append((day, time, gap, effective_gap))
        
        # Sort by effective gap (most overstaffed first based on weighted value)
        all_overstaffed.sort(key=lambda x: -x[3])
        
        if not all_overstaffed:
            logging.info(f"No overstaffed intervals left after {iteration} iterations in Phase 2")
            break
        
        # Focus on the worst overstaffed interval
        worst_day, worst_time, worst_gap, _ = all_overstaffed[0]
        
        # Find agents working at the most overstaffed interval
        overstaffed_agents = get_agents_working_at(agent_schedules, worst_day, worst_time)
        
        # Group overstaffed agents by team
        overstaffed_teams = {}
        for agent_name in overstaffed_agents:
            team = agent_schedules[agent_name].get('team', 'Unassigned')
            if team not in overstaffed_teams:
                overstaffed_teams[team] = []
            overstaffed_teams[team].append(agent_name)
        
        # Try to move agents to more balanced times or days
        moved_agents = 0
        max_moves = min(max_moves_per_iteration, worst_gap)
        
        # Randomize team order for fairness
        team_keys = list(overstaffed_teams.keys())
        random.shuffle(team_keys)
        
        for team in team_keys:
            team_agents = overstaffed_teams[team]
            if not team_agents or moved_agents >= max_moves:
                continue
            
            # Try to find the best start time for the entire team
            best_team_improvement = 0
            best_team_start_time = None
            
            # Get current team start time (all should be the same)
            current_start = agent_schedules[team_agents[0]]['start_time']
            
            # Try each valid start time for the entire team
            for new_start in valid_start_times:
                if new_start == current_start:
                    continue
                
                # Store original start times for all agents in the team to correctly calculate improvement
                # and to revert accurately. team_agents here are those from overstaffed_teams[team].
                # The change will be applied to all_team_members if successful.
                # For evaluation, we consider the impact of moving these specific team_agents.
                
                agent_original_states_for_start_change = {}
                for agent_name in team_agents: # Evaluate based on agents causing overstaffing
                    # Capture original coverage with current_start
                    # agent_schedules[agent_name]['start_time'] is current_start for the team here
                    original_under, original_over = get_agent_coverage_count(agent_name, agent_schedules, staffing_gaps)
                    agent_original_states_for_start_change[agent_name] = {
                        "start_time": agent_schedules[agent_name]['start_time'], # Should be current_start
                        "understaffed": original_under,
                        "overstaffed": original_over
                    }

                # Temporarily change start time for these specific team_agents to new_start
                for agent_name in team_agents:
                    agent_schedules[agent_name]['start_time'] = new_start
                
                current_total_improvement_for_new_start = 0
                for agent_name in team_agents:
                    # Calculate new coverage with new_start
                    new_under, new_over = get_agent_coverage_count(
                        agent_name, agent_schedules, staffing_gaps)
                    
                    original_state = agent_original_states_for_start_change[agent_name]
                    original_under = original_state["understaffed"]
                    original_over = original_state["overstaffed"]
                    
                    # Improvement: (reduction in overstaffing) - (increase in understaffing)
                    improvement_for_agent = (original_over - new_over) - (new_under - original_under)
                    current_total_improvement_for_new_start += improvement_for_agent
                
                # Check if this is the best improvement so far
                if current_total_improvement_for_new_start > best_team_improvement:
                    best_team_improvement = current_total_improvement_for_new_start
                    best_team_start_time = new_start
                
                # Revert temporary changes for the evaluated team_agents
                for agent_name in team_agents:
                    agent_schedules[agent_name]['start_time'] = agent_original_states_for_start_change[agent_name]["start_time"] # Revert to their specific original start
            
            # Apply the best start time change if found
            if best_team_start_time:
                # Change start time for ALL agents in the same team (not just those working at overstaffed time)
                all_team_members = teams[team]
                for agent_name in all_team_members:
                    agent_schedules[agent_name]['start_time'] = best_team_start_time
                
                moved_agents += len(team_agents)
                logging.debug(f"Changed team {team} (all {len(all_team_members)} agents) start time from {current_start} to {best_team_start_time}")
                
                if moved_agents >= max_moves:
                    break
            
            # Try changing patterns individually (patterns don't affect team constraints)
            for agent_name in team_agents:
                if moved_agents >= max_moves:
                    break
                
                # Only try pattern changes, not start time changes
                current_pattern_idx = agent_schedules[agent_name]['pattern_idx']
                best_improvement = 0
                best_pattern = None

                # CAPTURE ORIGINAL STATE FOR THIS AGENT (before trying new patterns for this agent)
                # agent_schedules[agent_name] is in its current state for this agent before pattern trials.
                # staffing_gaps are from the start of the main optimize_phase2 iteration.
                original_agent_understaffed, original_agent_overstaffed = get_agent_coverage_count(
                    agent_name, agent_schedules, staffing_gaps
                )
                
                for pattern_idx, pattern in enumerate(local_day_off_patterns): # Use local_day_off_patterns
                    if pattern_idx == current_pattern_idx:
                        continue
                    
                    # Temporarily change pattern for agent_name
                    # No need to store _current_agent_... here because current_pattern_idx serves that role for revert after loop
                    agent_schedules[agent_name]['pattern_idx'] = pattern_idx
                    agent_schedules[agent_name]['off_days'] = pattern['off_days']
                    agent_schedules[agent_name]['work_days'] = pattern['work_days']
                    
                    # Calculate coverage with the NEW temporary pattern
                    temp_pattern_understaffed, temp_pattern_overstaffed = get_agent_coverage_count(
                        agent_name, agent_schedules, staffing_gaps)
                    
                    # Calculate improvement using original_agent_... (captured above) and temp_pattern_...
                    # Improvement = (reduction in overstaffing) - (increase in understaffing)
                    improvement = (original_agent_overstaffed - temp_pattern_overstaffed) - \
                                  (temp_pattern_understaffed - original_agent_understaffed)
                    
                    if improvement > best_improvement:
                        best_improvement = improvement
                        best_pattern = pattern_idx
                
                # Revert agent_schedules[agent_name] to its state before this inner pattern loop (current_pattern_idx)
                # This ensures that if no better pattern is found, or before applying the best,
                # the agent is in their original state for this pattern-testing sub-loop.
                agent_schedules[agent_name]['pattern_idx'] = current_pattern_idx
                agent_schedules[agent_name]['off_days'] = local_day_off_patterns[current_pattern_idx]['off_days'] # Use local_day_off_patterns
                agent_schedules[agent_name]['work_days'] = local_day_off_patterns[current_pattern_idx]['work_days'] # Use local_day_off_patterns
                
                # Apply best pattern change if found
                if best_pattern is not None:
                    agent_schedules[agent_name]['pattern_idx'] = best_pattern
                    agent_schedules[agent_name]['off_days'] = local_day_off_patterns[best_pattern]['off_days'] # Use local_day_off_patterns
                    agent_schedules[agent_name]['work_days'] = local_day_off_patterns[best_pattern]['work_days'] # Use local_day_off_patterns
                    moved_agents += 1
                    logging.debug(f"Changed {agent_name} pattern from {current_pattern_idx} to {best_pattern}")
        
        logging.info(f"Phase 2 - Iteration {iteration+1}: Moved {moved_agents} agents. Worst overstaffing: {worst_gap} on {worst_day} at {worst_time}")
    
    return agent_schedules

def optimize_schedules(agent_schedules, required_staff, allowed_start_times, local_day_off_patterns, config_data, iterations=60, simulation_id=None, stop_flags_ref=None):
    """Optimize schedules using a two-phase approach"""
    logging.info(f"Starting schedule optimization with {iterations} iterations for Simulation ID: {simulation_id}...")
    
    # Get optimization parameters
    optimization_config = config_data.get("optimization", {})
    phase1_ratio = optimization_config.get("phase1_ratio", 0.5)
    phase1_iterations = int(iterations * phase1_ratio)
    phase2_iterations = iterations - phase1_iterations
    
    # Phase 1: Ensure minimum coverage
    agent_schedules = optimize_phase1(agent_schedules, required_staff, allowed_start_times, phase1_iterations, local_day_off_patterns, config_data, simulation_id, stop_flags_ref)
    
    if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
        logging.info(f"[SimID: {simulation_id}] Optimization stopped after Phase 1.")
        # Calculate current levels and gaps before returning
        final_staffing_levels = calculate_staffing_levels(agent_schedules)
        final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff)
        # Metrics might be incomplete, but let's calculate what we can
        # This part needs careful consideration on what metrics to return if stopped early
        # For now, returning dummy/partial metrics or relying on the caller to handle this.
        # Let's compute basic metrics.
        current_metrics = _calculate_basic_metrics(final_staffing_levels, final_staffing_gaps, required_staff, agent_schedules, local_day_off_patterns)
        return final_staffing_levels, final_staffing_gaps, current_metrics

    # Phase 2: Distribute excess staff evenly
    agent_schedules = optimize_phase2(agent_schedules, required_staff, allowed_start_times, phase2_iterations, local_day_off_patterns, config_data, simulation_id, stop_flags_ref)

    if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
        logging.info(f"[SimID: {simulation_id}] Optimization stopped after Phase 2.")
        # Similar to above, calculate current levels and gaps
        final_staffing_levels = calculate_staffing_levels(agent_schedules)
        final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff)
        current_metrics = _calculate_basic_metrics(final_staffing_levels, final_staffing_gaps, required_staff, agent_schedules, local_day_off_patterns)
        return final_staffing_levels, final_staffing_gaps, current_metrics
        
    # Calculate final staffing levels and gaps
    final_staffing_levels = calculate_staffing_levels(agent_schedules)
    final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff)
    
    # Calculate metrics
    understaffed_count = 0
    overstaffed_count = 0
    balanced_count = 0
    total_gap = 0
    total_required = 0
    total_scheduled = 0
    
    for day in DAYS:
        for time in TIMES:
            gap = final_staffing_gaps[day][time]
            req = required_staff[day][time]
            scheduled = final_staffing_levels[day][time]
            
            total_gap += abs(gap)
            total_required += req
            total_scheduled += min(scheduled, req)
            
            if gap < 0:
                understaffed_count += 1
            elif gap > 0:
                overstaffed_count += 1
            else:
                balanced_count += 1
    
    # Calculate coverage ratio
    coverage_ratio = total_scheduled / total_required if total_required > 0 else 1.0
    
    # Calculate pattern distribution
    pattern_distribution = [0] * len(local_day_off_patterns) # Use local_day_off_patterns
    for schedule in agent_schedules.values():
        pattern_idx = schedule['pattern_idx']
        if 0 <= pattern_idx < len(local_day_off_patterns): # Safety check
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

def _calculate_basic_metrics(staffing_levels, staffing_gaps, required_staff, agent_schedules, local_day_off_patterns):
    """Helper to calculate metrics, used if optimization is stopped early."""
    understaffed_count = 0
    overstaffed_count = 0
    balanced_count = 0
    total_gap = 0
    total_required = 0
    total_scheduled = 0
    for day in DAYS:
        for time in TIMES:
            gap = staffing_gaps[day][time]
            req = required_staff[day][time]
            scheduled = staffing_levels[day][time]
            total_gap += abs(gap)
            total_required += req
            total_scheduled += min(scheduled, req)
            if gap < 0: understaffed_count += 1
            elif gap > 0: overstaffed_count += 1
            else: balanced_count += 1
    coverage_ratio = total_scheduled / total_required if total_required > 0 else 1.0
    pattern_distribution = [0] * len(local_day_off_patterns) # Use local_day_off_patterns
    if agent_schedules: # agent_schedules might be None if called very early
        for schedule in agent_schedules.values():
            pattern_idx = schedule['pattern_idx']
            if 0 <= pattern_idx < len(local_day_off_patterns): # Basic safety check
                 pattern_distribution[pattern_idx] += 1
    return {
        'coverage_ratio': coverage_ratio,
        'understaffed_count': understaffed_count,
        'balanced_count': balanced_count,
        'overstaffed_count': overstaffed_count,
        'total_gap': total_gap,
        'pattern_distribution': pattern_distribution,
        'status_note': 'Metrics potentially incomplete due to early stop.'
    }

def save_results(agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, metrics, output_dir, local_day_off_patterns):
    """Save results to output files"""
    logging.info(f"Saving results to output files in directory: {output_dir}")

    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate timestamp for unique filenames
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Define filenames with timestamp to avoid permission issues
    agent_schedule_file_base = f'agent_schedules_perfect_{timestamp}.csv'
    schedule_view_html_base = f'idp_schedule_view_perfect_{timestamp}.html'
    gap_analysis_file_base = f'staffing_gap_analysis_perfect_{timestamp}.csv'
    metrics_file_base = f'scheduling_metrics_{timestamp}.json'

    agent_schedule_file = os.path.join(output_dir, agent_schedule_file_base)
    schedule_view_html = os.path.join(output_dir, schedule_view_html_base)
    gap_analysis_file = os.path.join(output_dir, gap_analysis_file_base)
    metrics_file = os.path.join(output_dir, metrics_file_base)
    
    # Initialize file paths to None
    saved_agent_schedule_file = None
    saved_schedule_view_html = None
    saved_gap_analysis_file = None
    saved_metrics_file = None

    try:
        # 1. Save agent schedules
        with open(agent_schedule_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Agent', 'Team', 'Start Time', 'Days Working'])
            
            for agent_name, schedule in agent_schedules.items():
                writer.writerow([
                    agent_name,
                    schedule.get('team', 'Unassigned'),  # Include team assignment
                    schedule['start_time'],
                    ','.join(schedule['work_days'])
                ])
        saved_agent_schedule_file = agent_schedule_file
        logging.info(f"Saved agent schedules to {agent_schedule_file}")
    except Exception as e:
        logging.error(f"Error saving agent schedules: {e}")
    
    try:
        # 2. Save HTML with visualization
        html_content = create_html_report(final_staffing_levels, final_staffing_gaps, required_staff, metrics, agent_schedules, local_day_off_patterns)
        
        with open(schedule_view_html, 'w') as f:
            f.write(html_content)
        saved_schedule_view_html = schedule_view_html
        logging.info(f"Saved schedule view to {schedule_view_html}")
    except Exception as e:
        logging.error(f"Error saving HTML report: {e}")
    
    try:
        # 3. Save staffing gap analysis
        with open(gap_analysis_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Time'] + DAYS)
            
            for time in TIMES:
                row = [time]
                for day in DAYS:
                    row.append(final_staffing_gaps[day][time])
                writer.writerow(row)
        saved_gap_analysis_file = gap_analysis_file
        logging.info(f"Saved staffing gap analysis to {gap_analysis_file}")
    except Exception as e:
        logging.error(f"Error saving gap analysis: {e}")

    try:
        # 4. Save metrics to JSON
        # Convert numpy types to standard Python types for JSON serialization
        metrics_to_save = {}
        for key, value in metrics.items():
            if isinstance(value, (np.int_, np.intc, np.intp, np.int8,
                                np.int16, np.int32, np.int64, np.uint8,
                                np.uint16, np.uint32, np.uint64)):
                metrics_to_save[key] = int(value)
            elif isinstance(value, np.floating):
                metrics_to_save[key] = float(value)
            elif isinstance(value, np.ndarray):
                metrics_to_save[key] = value.tolist() # Convert arrays to lists
            elif isinstance(value, list): # Check if list contains numpy types
                metrics_to_save[key] = [int(i) if isinstance(i, (np.int_, np.intc, np.intp, np.int8, np.int16, np.int32, np.int64, np.uint8, np.uint16, np.uint32, np.uint64)) else
                                        float(i) if isinstance(i, np.floating) else
                                        i.tolist() if isinstance(i, np.ndarray) else i for i in value]
            else:
                metrics_to_save[key] = value

        with open(metrics_file, 'w') as f:
            json.dump(metrics_to_save, f, indent=4)
        saved_metrics_file = metrics_file
        logging.info(f"Saved metrics to {metrics_file}")
    except Exception as e:
        logging.error(f"Error saving metrics file: {e}")
        
    return saved_agent_schedule_file, saved_gap_analysis_file, saved_metrics_file, saved_schedule_view_html

def create_html_report(final_staffing_levels, final_staffing_gaps, required_staff, metrics, agent_schedules=None, local_day_off_patterns=None):
    """Create HTML report with staffing data"""
    # Create HTML content part by part to avoid multi-line string formatting issues
    html_parts = []
    
    # HTML header and CSS
    html_parts.append("<html>")
    html_parts.append("<head>")
    html_parts.append("<title>Staffing Schedule View</title>")
    html_parts.append("<style>")
    html_parts.append("table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }")
    html_parts.append("th, td { border: 1px solid #ddd; padding: 8px; text-align: center; }")
    html_parts.append("th { background-color: #f2f2f2; }")
    html_parts.append(".understaffed { background-color: #ffcccc; }")
    html_parts.append(".overstaffed { background-color: #ccffcc; }")
    html_parts.append(".balanced { background-color: #e6f7ff; }")
    html_parts.append(".team-section { margin-bottom: 30px; }")
    html_parts.append(".team-table { width: 100%; margin-top: 10px; }")
    html_parts.append(".team-header { background-color: #e6e6e6; font-weight: bold; }")
    html_parts.append("</style>")
    html_parts.append("</head>")
    html_parts.append("<body>")
    
    # Heading and metrics
    html_parts.append("<h1>Staffing Schedule View</h1>")
    html_parts.append("<h2>Metrics</h2>")
    html_parts.append("<ul>")
    html_parts.append(f"<li>Coverage Ratio: {metrics['coverage_ratio'] * 100:.2f}%</li>")
    html_parts.append(f"<li>Understaffed Intervals: {metrics['understaffed_count']}</li>")
    html_parts.append(f"<li>Balanced Intervals: {metrics['balanced_count']}</li>")
    html_parts.append(f"<li>Overstaffed Intervals: {metrics['overstaffed_count']}</li>")
    html_parts.append(f"<li>Total Absolute Gap: {metrics['total_gap']}</li>")
    
    # Add team size information if available
    if 'team_size' in metrics:
        html_parts.append(f"<li>Team Size: {metrics['team_size']} agents per team</li>")
        
    # Add day-off pattern information if available
    pattern_types = []
    if 'allow_split_day_offs' in metrics and metrics['allow_split_day_offs']:
        pattern_types.append("Split")
    if 'allow_one_weekend_day' in metrics and metrics['allow_one_weekend_day']:
        pattern_types.append("One Weekend Day")
    
    if pattern_types:
        html_parts.append(f"<li>Day Off Pattern Type: Mixed (Consecutive and {', '.join(pattern_types)})</li>")
    else:
        html_parts.append("<li>Day Off Pattern Type: Consecutive Only</li>")
    
    # Show details for each enabled pattern type
    if 'allow_split_day_offs' in metrics and metrics['allow_split_day_offs']:
        html_parts.append(f"<li>Split Day Offs Target: {metrics['split_day_offs_percentage']}%</li>")
        if 'actual_split_percentage' in metrics:
            html_parts.append(f"<li>Actual Split Percentage: {metrics['actual_split_percentage']}%</li>")
    
    if 'allow_one_weekend_day' in metrics and metrics['allow_one_weekend_day']:
        html_parts.append(f"<li>One Weekend Day Target: {metrics['one_weekend_day_percentage']}%</li>")
        if 'actual_one_weekend_percentage' in metrics:
            html_parts.append(f"<li>Actual One Weekend Day Percentage: {metrics['actual_one_weekend_percentage']}%</li>")
    
    # Show overall pattern distribution
    distribution_text = f"{metrics.get('consecutive_patterns_count', 0)} consecutive"
    if 'split_patterns_count' in metrics:
        distribution_text += f", {metrics['split_patterns_count']} split"
    if 'one_weekend_patterns_count' in metrics:
        distribution_text += f", {metrics['one_weekend_patterns_count']} one-weekend-day"
    html_parts.append(f"<li>Pattern Distribution: {distribution_text}</li>")
        
    html_parts.append("<li>Using Configuration File: Yes</li>")
    html_parts.append("</ul>")
    
    # Pattern distribution
    html_parts.append("<h2>Pattern Distribution</h2>")
    html_parts.append("<ul>")
    if local_day_off_patterns: # Use the passed local_day_off_patterns
        for i, count in enumerate(metrics['pattern_distribution']):
            if i < len(local_day_off_patterns): # Ensure index is valid
                pattern = local_day_off_patterns[i]
                html_parts.append(f"<li>{pattern['name']}: {count} agents</li>")
            else:
                html_parts.append(f"<li>Unknown Pattern Index {i}: {count} agents</li>")
    else: # Fallback if local_day_off_patterns is not provided (should not happen in normal flow)
        html_parts.append("<li>Pattern details not available.</li>")
    html_parts.append("</ul>")
    
    # Team-based view
    if agent_schedules and 'team_size' in metrics:
        html_parts.append("<h2>Team Assignments</h2>")
        
        # Group agents by team
        teams = {}
        for agent_name, schedule in agent_schedules.items():
            team = schedule.get('team', 'Unassigned')
            if team not in teams:
                teams[team] = []
            teams[team].append((agent_name, schedule))
        
        # Sort teams by team number
        sorted_teams = sorted(teams.keys())
        
        for team_name in sorted_teams:
            html_parts.append(f"<div class='team-section'>")
            html_parts.append(f"<h3>{team_name}</h3>")
            html_parts.append("<table class='team-table'>")
            html_parts.append("<tr class='team-header'>")
            html_parts.append("<th>Agent</th>")
            html_parts.append("<th>Start Time</th>")
            html_parts.append("<th>Work Days</th>")
            html_parts.append("<th>Off Days</th>")
            html_parts.append("</tr>")
            
            # Sort agents within team by agent number
            sorted_agents = sorted(teams[team_name], key=lambda x: x[0])
            
            for agent_name, schedule in sorted_agents:
                html_parts.append("<tr>")
                html_parts.append(f"<td>{agent_name}</td>")
                html_parts.append(f"<td>{schedule['start_time']}</td>")
                html_parts.append(f"<td>{', '.join(schedule['work_days'])}</td>")
                html_parts.append(f"<td>{', '.join(schedule['off_days'])}</td>")
                html_parts.append("</tr>")
            
            html_parts.append("</table>")
            html_parts.append("</div>")
    
    # Staffing schedule table
    html_parts.append("<h2>Staffing Schedule</h2>")
    html_parts.append("<table>")
    html_parts.append("<tr>")
    html_parts.append("<th>Time</th>")
    
    for day in DAYS:
        html_parts.append(f"<th>{day}</th>")
    html_parts.append("</tr>")
    
    for time in TIMES:
        html_parts.append("<tr>")
        html_parts.append(f"<td>{time}</td>")
        
        for day in DAYS:
            required = required_staff[day][time]
            scheduled = final_staffing_levels[day][time]
            gap = final_staffing_gaps[day][time]
            
            css_class = "balanced"
            if gap < 0:
                css_class = "understaffed"
            elif gap > 0:
                css_class = "overstaffed"
            
            html_parts.append(f'<td class="{css_class}">{scheduled} / {required}</td>')
        
        html_parts.append("</tr>")
    
    html_parts.append("</table>")
    html_parts.append("</body>")
    html_parts.append("</html>")
    
    # Join all parts with newlines
    return "\n".join(html_parts)

def run_optimization_logic(config_data_override=None, output_dir="outputs", simulation_id=None, stop_flags_ref=None):
    """
    Core logic for the scheduling optimization.
    Accepts an optional configuration dictionary to override file-based config,
    an output_dir, an optional simulation_id, and an optional stop_flags_ref dictionary.
    Returns a tuple of four file paths: (schedule_file, gap_file, metrics_file, html_file)
    if successful, or (None, None, None, None, error_message) if stopped or error.
    """
    # global CONFIG # CONFIG is no longer a global that is set by _initialize_globals_from_config

    try:
        current_config_data = None
        if config_data_override:
            logging.info(f"[SimID: {simulation_id}] Using provided configuration override for optimization logic.")
            current_config_data = config_data_override
        else:
            logging.info(f"[SimID: {simulation_id}] Loading configuration from file for optimization logic.")
            current_config_data = load_config() # Uses the original load_config

        # Initialize other globals (SHIFT_LENGTH, etc.) but not the global CONFIG variable itself
        _initialize_globals_from_config(current_config_data)

        logging.info(f"[SimID: {simulation_id}] Starting perfect scheduling algorithm (callable logic)...")
        
        # Check for stop signal before major data loading
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Optimization logic stopped before data loading.")
            return None, None, None, None, "Simulation stopped by user before data loading."

        forecast_df, account_fte_df, team_restrictions_df, allowed_start_times, team_size = load_data()
        
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Optimization logic stopped after data loading.")
            return None, None, None, None, "Simulation stopped by user after data loading."

        required_staff = process_required_staff(forecast_df)
        total_agents = account_fte_df.loc[0, 'Current_FTE']
        # Pass current_config_data to create_agent_schedules
        agent_schedules, local_day_off_patterns = create_agent_schedules(allowed_start_times, required_staff, total_agents, team_size, current_config_data)
        
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Optimization logic stopped after schedule creation.")
            # Potentially save initial state or return specific message
            # Calculate current levels and gaps before returning
            final_staffing_levels = calculate_staffing_levels(agent_schedules)
            final_staffing_gaps = calculate_staffing_gaps(final_staffing_levels, required_staff)
            current_metrics = _calculate_basic_metrics(final_staffing_levels, final_staffing_gaps, required_staff, agent_schedules, local_day_off_patterns) # Pass local_day_off_patterns
            schedule_file, gap_file, metrics_file, html_file = save_results(
                agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, current_metrics, output_dir, local_day_off_patterns # Pass local_day_off_patterns
            )
            return schedule_file, gap_file, metrics_file, html_file, "Simulation stopped by user after initial schedule creation."

        optimization_config = current_config_data.get("optimization", {})
        iterations = optimization_config.get("iterations", 60)
        final_staffing_levels, final_staffing_gaps, metrics = optimize_schedules(
            agent_schedules, required_staff, allowed_start_times, local_day_off_patterns, current_config_data, iterations=iterations,
            simulation_id=simulation_id, stop_flags_ref=stop_flags_ref
        )
        
        # If optimization was stopped, optimize_schedules would have returned.
        # We check the flag again here to be absolutely sure before saving results.
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[SimID: {simulation_id}] Optimization logic stopped before saving results. Metrics might be from a partial run.")
            # Attempt to save whatever state we have, but clearly mark as stopped.
            # The metrics might already have a 'status_note'.
            schedule_file, gap_file, metrics_file, html_file = save_results(
                agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, metrics, output_dir, local_day_off_patterns # Pass local_day_off_patterns
            )
            return schedule_file, gap_file, metrics_file, html_file, "Simulation stopped by user during optimization."

        # Add configuration info to metrics
        metrics['config_used_override'] = bool(config_data_override)
        metrics['team_size'] = team_size
        
        # Add day-off pattern metrics (uses current_config_data)
        day_off_patterns_config = current_config_data.get("day_off_patterns", {})
        allow_split_day_offs = day_off_patterns_config.get("allow_split_day_offs", False)
        split_percentage = day_off_patterns_config.get("split_day_offs_percentage", 0)
        allow_one_weekend_day = day_off_patterns_config.get("allow_one_weekend_day", False)
        one_weekend_day_percentage = day_off_patterns_config.get("one_weekend_day_percentage", 0)
        
        metrics['allow_split_day_offs'] = allow_split_day_offs
        metrics['split_day_offs_percentage'] = split_percentage
        metrics['allow_one_weekend_day'] = allow_one_weekend_day
        metrics['one_weekend_day_percentage'] = one_weekend_day_percentage
        
        # Count actual patterns used by type (relies on local_day_off_patterns)
        pattern_counts = metrics['pattern_distribution']
        consecutive_count = 0
        split_count = 0
        one_weekend_count = 0

        for i, count in enumerate(pattern_counts):
            if i < len(local_day_off_patterns): # Ensure index is valid
                pattern_type = local_day_off_patterns[i]['type']
                if pattern_type == 'consecutive':
                    consecutive_count += count
                elif pattern_type == 'split':
                    split_count += count
                elif pattern_type == 'one_weekend':
                    one_weekend_count += count
        
        metrics['consecutive_patterns_count'] = consecutive_count
        
        current_total_agents_for_percentage = float(total_agents) # Use total_agents for percentage calculation base

        if allow_split_day_offs:
            metrics['split_patterns_count'] = split_count
            metrics['actual_split_percentage'] = round((split_count / current_total_agents_for_percentage) * 100, 1) if current_total_agents_for_percentage > 0 else 0.0
            logging.info(f"Split day-off patterns: {split_count} ({metrics['actual_split_percentage']}% of total agents)")
        
        if allow_one_weekend_day:
            metrics['one_weekend_patterns_count'] = one_weekend_count
            metrics['actual_one_weekend_percentage'] = round((one_weekend_count / current_total_agents_for_percentage) * 100, 1) if current_total_agents_for_percentage > 0 else 0.0
            logging.info(f"One weekend day patterns: {one_weekend_count} ({metrics['actual_one_weekend_percentage']}% of total agents)")
        
        log_msg = f"Day-off patterns: {consecutive_count} consecutive"
        if metrics.get('split_patterns_count', 0) > 0 : log_msg += f", {metrics.get('split_patterns_count', 0)} split"
        if metrics.get('one_weekend_patterns_count', 0) > 0 : log_msg += f", {metrics.get('one_weekend_patterns_count', 0)} one-weekend-day"
        logging.info(log_msg)
        
        # Save results and get the gap analysis file path
        # The agent_schedules passed here is the final one after optimization
        schedule_file, gap_file, metrics_file, html_file = save_results(
            agent_schedules, final_staffing_levels, final_staffing_gaps, required_staff, metrics, output_dir, local_day_off_patterns # Pass local_day_off_patterns
        )
        
        logging.info(f"[SimID: {simulation_id}] Perfect scheduling algorithm (callable logic) completed successfully.")
        return schedule_file, gap_file, metrics_file, html_file
    
    except Exception as e:
        logging.error(f"[SimID: {simulation_id}] Error in run_optimization_logic: {e}", exc_info=True)
        return None, None, None, None, str(e)


def main():
    """Main function to execute the optimized scheduling algorithm using default config file"""
    # This will load config from scheduling_config.json by default
    # and save to a default 'outputs' directory if not specified otherwise.
    # Example: run_optimization_logic(output_dir="my_custom_outputs")
    schedule_file, gap_file, metrics_file, html_file, error_message = run_optimization_logic() # Adjusted to expect 5 values
    if html_file: # Check html_file as a primary output for viewing
        logging.info(f"Process completed. View report at: {html_file}")
    elif schedule_file: # Fallback if html_file is None but other files were generated
        logging.info(f"Process completed. Main output files: Schedule: {schedule_file}, Gap: {gap_file}, Metrics: {metrics_file}")
    else:
        logging.error(f"Process completed with errors or no output file generated. Error: {error_message}")

if __name__ == "__main__":
    main()