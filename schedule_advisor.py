import pandas as pd
import numpy as np
import datetime
import json
import os
import matplotlib.pyplot as plt
import argparse
from collections import defaultdict

# Constants
INTERVALS_PER_DAY = 48  # Number of 30-minute intervals in a day
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

class ScheduleAdvisor:
    def __init__(self, schedule_file, gap_file, forecast_file, config_file="scheduling_config.json"):
        """
        Initialize the Schedule Advisor with schedule data and IDP forecast
        """
        self.schedule_file = schedule_file
        self.gap_file = gap_file
        self.forecast_file = forecast_file
        
        # Load configuration
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                self.config = json.load(f)
            print(f"Loaded configuration from {config_file}")
        else:
            self.config = self._get_default_config()
            print("Using default configuration")
            
        # Initialize data containers
        self.agent_schedules = None
        self.staffing_gaps = None
        self.required_staff = None
        self.stats = {}
        self.recommendations = []
        
        # Load data
        self._load_data()
        
    def _get_default_config(self):
        """Get default configuration values"""
        return {
            "constants": {
                "shift_length": 8.5,
                "intervals_per_day": 48
            },
            "day_off_patterns": {
                "allow_split_day_offs": False,
                "split_day_offs_percentage": 0
            },
            "demand_analysis": {
                "high_demand_threshold_percentile": 75,
                "low_demand_threshold_percentile": 25
            },
            "optimization": {
                "high_demand_period_weight": 0.5,
                "low_demand_period_weight": 2.0,
                "overnight_period_weight": 2.5,
                "medium_demand_min_weight": 1.0,
                "medium_demand_max_weight": 1.5
            }
        }
        
    def _load_data(self):
        """Load schedule, gap, and forecast data"""
        print(f"Loading data from {self.schedule_file}, {self.gap_file}, and {self.forecast_file}")
        
        # Load agent schedules
        self.agent_schedules = pd.read_csv(self.schedule_file)
        print(f"Loaded {len(self.agent_schedules)} agent schedules")
        
        # Load staffing gaps
        self.staffing_gaps = pd.read_csv(self.gap_file)
        print(f"Loaded staffing gaps for {len(self.staffing_gaps)} time intervals")
        
        # Load IDP forecast
        self.forecast_df = pd.read_csv(self.forecast_file)
        # Convert dates to days of the week if needed
        if 'Date' in self.forecast_df.columns and 'Day' not in self.forecast_df.columns:
            self.forecast_df['Date'] = pd.to_datetime(self.forecast_df['Date'])
            self.forecast_df['Day'] = self.forecast_df['Date'].dt.day_name()
        print(f"Loaded {len(self.forecast_df)} forecast records")
        
        # Process forecast into required staff
        self.required_staff = self._process_forecast()
        
    def _process_forecast(self):
        """Convert forecast dataframe to required staff dictionary"""
        required_staff = defaultdict(lambda: defaultdict(int))
        
        # Process forecast data
        for _, row in self.forecast_df.iterrows():
            day = row['Day']
            time = row['Time']
            fte = row['FTE']
            required_staff[day][time] = fte
        
        # Ensure all times are present for all days
        times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
        
        for day in DAYS:
            for time in times:
                if time not in required_staff[day]:
                    required_staff[day][time] = 0
                    
        return required_staff
    
    def analyze_current_schedule(self):
        """Analyze the current schedule and identify issues"""
        print("Analyzing current schedule...")
        
        # Calculate basic statistics
        understaffed_count = (self.staffing_gaps.iloc[:, 1:] < 0).sum().sum()
        overstaffed_count = (self.staffing_gaps.iloc[:, 1:] > 0).sum().sum()
        balanced_count = (self.staffing_gaps.iloc[:, 1:] == 0).sum().sum()
        total_intervals = len(self.staffing_gaps) * len(DAYS)
        
        # Calculate total gap (inefficiency)
        total_gap = abs(self.staffing_gaps.iloc[:, 1:]).sum().sum()
        
        # Calculate coverage ratio
        total_required = 0
        total_covered = 0
        for day in DAYS:
            for idx, row in self.staffing_gaps.iterrows():
                time = row['Time']
                gap = row[day]
                req = self.required_staff[day][time]
                total_required += req
                if gap >= 0:  # Fully covered
                    total_covered += req
                else:  # Partially covered
                    total_covered += req + gap  # Gap is negative
        
        coverage_ratio = total_covered / total_required if total_required > 0 else 1.0
        
        # Store statistics
        self.stats = {
            'understaffed_count': understaffed_count,
            'overstaffed_count': overstaffed_count,
            'balanced_count': balanced_count, 
            'total_intervals': total_intervals,
            'total_gap': total_gap,
            'coverage_ratio': coverage_ratio
        }
        
        print(f"Stats: {self.stats}")
        
        # Identify the worst problems
        self._identify_worst_understaffing()
        self._identify_worst_overstaffing()
        self._analyze_day_distribution()
        self._analyze_time_distribution()
        self._analyze_day_off_patterns()
        
        return self.stats
        
    def _analyze_day_off_patterns(self):
        """Analyze if split day-offs could improve coverage"""
        # Count the frequency of each day in the understaffed periods
        understaffed_day_counts = defaultdict(int)
        
        for day, time, gap in self.worst_understaffed:
            understaffed_day_counts[day] += 1
        
        # Analyze if understaffing is concentrated on specific days
        total_understaffed = sum(understaffed_day_counts.values())
        
        if total_understaffed == 0:
            return  # No understaffing, so no need for recommendations
            
        # Sort days by most understaffed
        most_understaffed_days = sorted(understaffed_day_counts.items(), key=lambda x: x[1], reverse=True)
        
        # Check if there are non-consecutive days that are highly understaffed
        non_consecutive_understaffing = False
        high_understaffed_days = []
        
        # Find days with significant understaffing (> 10% of total)
        for day, count in most_understaffed_days:
            if count / total_understaffed > 0.1:  # More than 10% of understaffing
                high_understaffed_days.append(day)
        
        # Check if the high understaffed days are not consecutive
        if len(high_understaffed_days) >= 2:
            day_order = {'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3, 'Friday': 4, 'Saturday': 5, 'Sunday': 6}
            sorted_days = sorted(high_understaffed_days, key=lambda d: day_order[d])
            
            for i in range(len(sorted_days) - 1):
                day1_idx = day_order[sorted_days[i]]
                day2_idx = day_order[sorted_days[i+1]]
                
                # Check if days are not consecutive
                if abs(day1_idx - day2_idx) > 1 and abs(day1_idx - day2_idx) < 6:  # Not consecutive and not wrapping around
                    non_consecutive_understaffing = True
                    break
        
        # Determine if split day-offs could help
        recommend_split = non_consecutive_understaffing
        
        # If we have consecutive high-demand days AND non-consecutive high-demand days,
        # we might benefit from a mix of consecutive and split day-offs
        current_setting = self.config.get("day_off_patterns", {}).get("allow_split_day_offs", False)
        current_percentage = self.config.get("day_off_patterns", {}).get("split_day_offs_percentage", 0)
        
        # Generate recommendations
        if recommend_split:
            # If we have non-consecutive understaffing, suggest split day-offs
            self.recommendations.append({
                'type': 'day_off_patterns',
                'severity': 'medium',
                'description': "Non-consecutive understaffed days detected",
                'details': [
                    f"Significant understaffing on non-consecutive days: {', '.join(high_understaffed_days)}",
                    f"Current split day-offs setting: {'Enabled' if current_setting else 'Disabled'}",
                    f"Current split percentage: {current_percentage}%"
                ],
                'suggestion': self._generate_day_off_pattern_suggestion(high_understaffed_days, current_setting, current_percentage)
            })
            
    def _generate_day_off_pattern_suggestion(self, high_understaffed_days, current_setting, current_percentage):
        """Generate a suggestion for day-off pattern settings"""
        # Format the list of days nicely
        days_str = ", ".join(high_understaffed_days)
        
        if not current_setting:
            # Currently not using split day-offs, but should
            return f"Enable split day-offs with a percentage of 30% to better cover non-consecutive understaffed days ({days_str})."
        elif current_percentage < 20:
            # Using split day-offs but percentage might be too low
            return f"Increase split day-offs percentage to 30-40% to better address understaffing on {days_str}."
        elif current_percentage > 60:
            # Using too high percentage of split day-offs
            return f"Consider reducing split day-offs percentage to 40-50% to balance coverage flexibility with agent preferences."
        else:
            # Current settings seem reasonable
            return f"Current split day-offs settings appear appropriate. Monitor the effect on coverage of {days_str}."
    
    def _identify_worst_understaffing(self):
        """Identify the worst understaffed intervals"""
        worst_understaffed = []
        
        for day in DAYS:
            for idx, row in self.staffing_gaps.iterrows():
                time = row['Time']
                gap = row[day]
                if gap < 0:
                    worst_understaffed.append((day, time, gap))
        
        # Sort by gap (most negative first)
        worst_understaffed.sort(key=lambda x: x[2])
        
        # Store the top 10 worst understaffed intervals
        self.worst_understaffed = worst_understaffed[:10]
        
        # Generate recommendations for worst understaffing
        if self.worst_understaffed:
            self.recommendations.append({
                'type': 'understaffing',
                'severity': 'high' if len(self.worst_understaffed) > 5 else 'medium',
                'description': f"Found {len(worst_understaffed)} understaffed intervals",
                'details': [f"{day} at {time}: {-gap} agents short" for day, time, gap in self.worst_understaffed[:5]],
                'suggestion': self._generate_understaffing_suggestion()
            })
    
    def _identify_worst_overstaffing(self):
        """Identify the worst overstaffed intervals"""
        worst_overstaffed = []
        
        for day in DAYS:
            for idx, row in self.staffing_gaps.iterrows():
                time = row['Time']
                gap = row[day]
                if gap > 0:
                    worst_overstaffed.append((day, time, gap))
        
        # Sort by gap (most positive first)
        worst_overstaffed.sort(key=lambda x: -x[2])
        
        # Store the top 10 worst overstaffed intervals
        self.worst_overstaffed = worst_overstaffed[:10]
        
        # Generate recommendations for worst overstaffing
        if self.worst_overstaffed:
            self.recommendations.append({
                'type': 'overstaffing',
                'severity': 'high' if self.worst_overstaffed[0][2] > 10 else 'medium',
                'description': f"Found significant overstaffing in {len(worst_overstaffed)} intervals",
                'details': [f"{day} at {time}: {gap} excess agents" for day, time, gap in self.worst_overstaffed[:5]],
                'suggestion': self._generate_overstaffing_suggestion()
            })
    
    def _analyze_day_distribution(self):
        """Analyze the distribution of agents across days"""
        day_counts = defaultdict(int)
        
        # Count agents working each day
        for _, row in self.agent_schedules.iterrows():
            days_working = row['Days Working'].split(',')
            for day in days_working:
                day_counts[day.strip()] += 1
        
        # Check if any days are significantly understaffed or overstaffed
        avg_count = sum(day_counts.values()) / len(day_counts)
        
        problem_days = []
        for day, count in day_counts.items():
            if count < avg_count * 0.85:  # More than 15% below average
                problem_days.append((day, count, "understaffed"))
            elif count > avg_count * 1.15:  # More than 15% above average
                problem_days.append((day, count, "overstaffed"))
        
        # Generate recommendations for day distribution
        if problem_days:
            self.recommendations.append({
                'type': 'day_distribution',
                'severity': 'medium',
                'description': "Uneven distribution of agents across days",
                'details': [f"{day} is {status} with {count} agents" for day, count, status in problem_days],
                'suggestion': self._generate_day_distribution_suggestion(problem_days)
            })
    
    def _analyze_time_distribution(self):
        """Analyze the distribution of start times"""
        time_counts = defaultdict(int)
        
        # Count the frequency of each start time
        for _, row in self.agent_schedules.iterrows():
            start_time = row['Start Time']
            time_counts[start_time] += 1
        
        # Check if any start times are overused or underused
        start_times = list(time_counts.keys())
        start_times.sort()
        
        # Group by hour to see distribution across day
        hour_counts = defaultdict(int)
        for start_time, count in time_counts.items():
            hour = int(start_time.split(':')[0])
            hour_counts[hour] += count
        
        # Check for significant concentration in certain hours
        total_agents = sum(hour_counts.values())
        avg_per_hour = total_agents / 24  # Even distribution would have this many per hour
        
        problem_hours = []
        for hour, count in hour_counts.items():
            if hour >= 22 or hour <= 4:  # Overnight hours
                if count > avg_per_hour * 1.5:  # Too many overnight starts
                    problem_hours.append((hour, count, "high"))
            elif 8 <= hour <= 17:  # Business hours
                if count < avg_per_hour * 0.7:  # Too few business hour starts
                    problem_hours.append((hour, count, "low")) 
        
        # Generate recommendations for time distribution
        if problem_hours:
            self.recommendations.append({
                'type': 'time_distribution',
                'severity': 'medium',
                'description': "Suboptimal distribution of shift start times",
                'details': [f"{hour}:00 has {'too many' if status == 'high' else 'too few'} starts ({count} agents)" 
                          for hour, count, status in problem_hours],
                'suggestion': self._generate_time_distribution_suggestion(problem_hours)
            })
    
    def _generate_understaffing_suggestion(self):
        """Generate suggestions for addressing understaffing"""
        # Look for patterns in understaffing
        day_counts = defaultdict(int)
        time_counts = defaultdict(int)
        
        for day, time, _ in self.worst_understaffed:
            day_counts[day] += 1
            time_counts[time] += 1
        
        most_affected_day = max(day_counts.items(), key=lambda x: x[1])[0] if day_counts else None
        most_affected_time = max(time_counts.items(), key=lambda x: x[1])[0] if time_counts else None
        
        if most_affected_day and day_counts[most_affected_day] > 3:
            # Day-specific pattern
            return f"Consider adjusting day-off patterns to increase coverage on {most_affected_day}."
        elif most_affected_time and time_counts[most_affected_time] > 3:
            # Time-specific pattern
            hour = int(most_affected_time.split(':')[0])
            if hour >= 22 or hour <= 5:
                return f"Increase overnight coverage by adding more shifts starting between {(hour-4)%24}:00 and {hour}:00."
            else:
                return f"Add more shifts starting between {(hour-4)%24}:00 and {hour}:00 to increase coverage around {most_affected_time}."
        else:
            # General pattern
            return "Address individual understaffed intervals by shifting agents from overstaffed periods or adding more agents."
    
    def _generate_overstaffing_suggestion(self):
        """Generate suggestions for addressing overstaffing"""
        # Look for patterns in overstaffing
        day_counts = defaultdict(int)
        time_counts = defaultdict(int)
        
        for day, time, _ in self.worst_overstaffed:
            day_counts[day] += 1
            time_counts[time] += 1
        
        most_affected_day = max(day_counts.items(), key=lambda x: x[1])[0] if day_counts else None
        most_affected_time = max(time_counts.items(), key=lambda x: x[1])[0] if time_counts else None
        
        if most_affected_day and day_counts[most_affected_day] > 3:
            # Day-specific pattern
            return f"Reduce staffing on {most_affected_day} by adjusting day-off patterns to distribute agents more evenly."
        elif most_affected_time and time_counts[most_affected_time] > 3:
            # Time-specific pattern
            hour = int(most_affected_time.split(':')[0])
            if 11 <= hour <= 13:  # Lunch hours
                return f"Reduce midday overstaffing by staggering lunch breaks and shift start times around {most_affected_time}."
            elif hour >= 22 or hour <= 4:  # Overnight
                start_hour = (hour - 8) % 24
                return f"Reduce overnight overstaffing by moving some shifts starting around {start_hour}:00 to daytime hours."
            else:
                return f"Reduce overstaffing around {most_affected_time} by adjusting shift start times."
        else:
            # General pattern
            return "Address individual overstaffed intervals by redistributing agents to understaffed periods."
    
    def _generate_day_distribution_suggestion(self, problem_days):
        """Generate suggestions for improving day distribution"""
        understaffed_days = [day for day, _, status in problem_days if status == "understaffed"]
        overstaffed_days = [day for day, _, status in problem_days if status == "overstaffed"]
        
        suggestions = []
        
        if understaffed_days and overstaffed_days:
            suggestions.append(f"Move agents from {', '.join(overstaffed_days)} to {', '.join(understaffed_days)}.")
        
        if "Saturday" in understaffed_days or "Sunday" in understaffed_days:
            suggestions.append("Reduce use of weekend day-off patterns to improve weekend coverage.")
        
        if not suggestions:
            suggestions.append("Adjust day-off patterns to distribute staff more evenly across all days.")
            
        return " ".join(suggestions)
    
    def _generate_time_distribution_suggestion(self, problem_hours):
        """Generate suggestions for improving time distribution"""
        high_hours = [hour for hour, _, status in problem_hours if status == "high"]
        low_hours = [hour for hour, _, status in problem_hours if status == "low"]
        
        suggestions = []
        
        if high_hours:
            high_hours_str = ", ".join([f"{h}:00" for h in high_hours])
            suggestions.append(f"Reduce shifts starting at {high_hours_str}.")
        
        if low_hours:
            low_hours_str = ", ".join([f"{h}:00" for h in low_hours])
            suggestions.append(f"Add more shifts starting at {low_hours_str}.")
        
        if not suggestions:
            suggestions.append("Distribute shift start times more evenly throughout the day.")
            
        return " ".join(suggestions)
    
    def generate_recommendations(self):
        """Generate all recommendations based on analysis"""
        if not self.recommendations:
            self.analyze_current_schedule()
            
        # Add overall recommendation
        if self.stats['coverage_ratio'] < 0.95:
            self.recommendations.insert(0, {
                'type': 'overall',
                'severity': 'high',
                'description': f"Coverage ratio is only {self.stats['coverage_ratio']:.2%}",
                'details': ["Critical understaffing detected", 
                           f"Understaffed intervals: {self.stats['understaffed_count']}",
                           f"Total gap: {self.stats['total_gap']}"],
                'suggestion': "Consider adding more agents or redistributing existing staff more effectively."
            })
        elif self.stats['overstaffed_count'] > self.stats['total_intervals'] * 0.6:
            self.recommendations.insert(0, {
                'type': 'overall',
                'severity': 'medium',
                'description': f"Significant overstaffing detected ({self.stats['overstaffed_count']} intervals)",
                'details': [f"Coverage ratio: {self.stats['coverage_ratio']:.2%}", 
                           f"Overstaffed intervals: {self.stats['overstaffed_count']}",
                           f"Balanced intervals: {self.stats['balanced_count']}"],
                'suggestion': "Optimize staff distribution to reduce overstaffing while maintaining coverage."
            })
        else:
            self.recommendations.insert(0, {
                'type': 'overall',
                'severity': 'low',
                'description': f"Schedule is generally balanced with {self.stats['coverage_ratio']:.2%} coverage",
                'details': [f"Understaffed intervals: {self.stats['understaffed_count']}",
                           f"Balanced intervals: {self.stats['balanced_count']}",
                           f"Overstaffed intervals: {self.stats['overstaffed_count']}"],
                'suggestion': "Fine-tune the schedule to address specific gaps and inefficiencies."
            })
            
        return self.recommendations

    def print_recommendations(self):
        """Print all recommendations in a readable format"""
        recommendations = self.generate_recommendations()
        
        print("\n========== SCHEDULE ADVISOR RECOMMENDATIONS ==========\n")
        
        for i, rec in enumerate(recommendations):
            severity_marker = {
                'high': '!!! HIGH PRIORITY !!!',
                'medium': '!! MEDIUM PRIORITY !!',
                'low': '! SUGGESTION !'
            }[rec['severity']]
            
            print(f"{i+1}. {rec['description']} [{severity_marker}]")
            for detail in rec['details']:
                print(f"   - {detail}")
            print(f"   → RECOMMENDATION: {rec['suggestion']}")
            print()
    
    def create_optimization_profile(self, output_filename=None):
        """Create an optimized configuration profile based on recommendations"""
        # Start with current config
        new_config = dict(self.config)
        
        # Ensure day_off_patterns section exists
        if 'day_off_patterns' not in new_config:
            new_config['day_off_patterns'] = {
                'allow_split_day_offs': False,
                'split_day_offs_percentage': 0
            }
        
        # Adjust configuration based on recommendations
        for rec in self.recommendations:
            if rec['type'] == 'understaffing' and rec['severity'] in ['high', 'medium']:
                # Increase focus on understaffed periods
                new_config['optimization']['high_demand_period_weight'] = 0.3  # Lower weight in Phase 2
                new_config['shift_scoring']['peak_coverage_max_boost'] = 2.0  # Higher boost for coverage
                
            elif rec['type'] == 'overstaffing' and rec['severity'] in ['high', 'medium']:
                # Increase penalty for overstaffed periods
                new_config['optimization']['low_demand_period_weight'] = 2.5
                new_config['optimization']['overnight_period_weight'] = 3.0
                
            elif rec['type'] == 'day_distribution':
                # Adjust pattern distribution
                new_config['pattern_distribution'] = {
                    "use_dynamic_weights": True  # Use dynamic weights based on actual demand
                }
                
            elif rec['type'] == 'time_distribution':
                # Adjust time-specific parameters
                for detail in rec['details']:
                    if "too many" in detail and "00:00" in detail:
                        # Reduce overnight staffing
                        new_config['shift_scoring']['overnight_adjustment'] = 0.6
                    elif "too few" in detail and any(f"{h}:00" in detail for h in range(8, 18)):
                        # Increase business hours staffing
                        new_config['shift_scoring']['business_hours_boost'] = 1.3
                        
            elif rec['type'] == 'day_off_patterns':
                # Apply day-off pattern recommendations
                suggestion = rec['suggestion'].lower()
                
                if "enable split" in suggestion:
                    # Enable split day-offs
                    new_config['day_off_patterns']['allow_split_day_offs'] = True
                    
                    # Extract suggested percentage
                    import re
                    percentage_match = re.search(r'(\d+)%', suggestion)
                    if percentage_match:
                        percentage = int(percentage_match.group(1))
                        new_config['day_off_patterns']['split_day_offs_percentage'] = percentage
                    else:
                        # Default percentage if not specified
                        new_config['day_off_patterns']['split_day_offs_percentage'] = 30
                
                elif "increase split" in suggestion:
                    # Increase split percentage
                    new_config['day_off_patterns']['allow_split_day_offs'] = True
                    
                    # Extract suggested percentage range
                    import re
                    percentage_range = re.search(r'(\d+)-(\d+)%', suggestion)
                    if percentage_range:
                        min_percent = int(percentage_range.group(1))
                        max_percent = int(percentage_range.group(2))
                        # Use the average of the range
                        new_config['day_off_patterns']['split_day_offs_percentage'] = (min_percent + max_percent) // 2
                    else:
                        # Default increase if no specific range
                        current = new_config['day_off_patterns'].get('split_day_offs_percentage', 0)
                        new_config['day_off_patterns']['split_day_offs_percentage'] = min(current + 15, 50)
                
                elif "reducing split" in suggestion:
                    # Reduce split percentage
                    import re
                    percentage_range = re.search(r'(\d+)-(\d+)%', suggestion)
                    if percentage_range:
                        min_percent = int(percentage_range.group(1))
                        max_percent = int(percentage_range.group(2))
                        # Use the average of the range
                        new_config['day_off_patterns']['split_day_offs_percentage'] = (min_percent + max_percent) // 2
                    else:
                        # Default decrease if no specific range
                        current = new_config['day_off_patterns'].get('split_day_offs_percentage', 60)
                        new_config['day_off_patterns']['split_day_offs_percentage'] = max(current - 15, 30)
        
        # Add more iterations for better optimization
        new_config['optimization']['iterations'] = 80
        
        # Save to file if specified
        if output_filename:
            os.makedirs(os.path.dirname(output_filename), exist_ok=True)
            with open(output_filename, 'w') as f:
                json.dump(new_config, f, indent=2)
            print(f"Saved optimized configuration to {output_filename}")
            
        return new_config
    
    def visualize_staffing(self, output_file=None):
        """Create visualizations of staffing levels vs. requirements"""
        # Select a few key days to visualize
        days_to_plot = ['Monday', 'Wednesday', 'Saturday']  # Workday and weekend
        
        # Create a figure with subplots
        fig, axes = plt.subplots(len(days_to_plot), 1, figsize=(12, 4 * len(days_to_plot)))
        
        for i, day in enumerate(days_to_plot):
            ax = axes[i] if len(days_to_plot) > 1 else axes
            
            # Extract data for this day
            times = self.staffing_gaps['Time']
            gaps = self.staffing_gaps[day]
            
            # Calculate actual staffing from gaps and requirements
            staffing = []
            requirements = []
            
            for time_idx, time in enumerate(times):
                req = self.required_staff[day][time]
                gap = gaps.iloc[time_idx]
                staff = req + gap
                
                requirements.append(req)
                staffing.append(staff)
            
            # Plot the data
            ax.plot(range(len(times)), requirements, 'b-', label='Required Staff')
            ax.plot(range(len(times)), staffing, 'r-', label='Actual Staff')
            ax.fill_between(range(len(times)), requirements, staffing, 
                          where=[s > r for s, r in zip(staffing, requirements)],
                          color='lightgreen', alpha=0.5, label='Overstaffed')
            ax.fill_between(range(len(times)), requirements, staffing,
                          where=[s < r for s, r in zip(staffing, requirements)],
                          color='lightcoral', alpha=0.5, label='Understaffed')
            
            # Add labels and grid
            ax.set_title(f'Staffing vs. Requirements - {day}')
            ax.set_xlabel('Time of Day')
            ax.set_ylabel('Number of Agents')
            ax.set_xticks(range(0, len(times), 2))
            ax.set_xticklabels([times.iloc[i] for i in range(0, len(times), 2)], rotation=45)
            ax.grid(True, alpha=0.3)
            ax.legend()
        
        plt.tight_layout()
        
        if output_file:
            plt.savefig(output_file)
            print(f"Saved visualization to {output_file}")
        else:
            plt.show()
            
def main():
    parser = argparse.ArgumentParser(description='Schedule Advisor Tool')
    parser.add_argument('--schedule', required=True, help='Path to agent schedule CSV file')
    parser.add_argument('--gaps', required=True, help='Path to staffing gaps CSV file')
    parser.add_argument('--forecast', required=True, help='Path to IDP forecast CSV file')
    parser.add_argument('--config', default='scheduling_config.json', help='Path to configuration file')
    parser.add_argument('--optimize', action='store_true', help='Create optimized configuration profile')
    parser.add_argument('--visualize', action='store_true', help='Create visualizations of staffing levels')
    parser.add_argument('--output', help='Output file for optimized config or visualization')
    
    args = parser.parse_args()
    
    advisor = ScheduleAdvisor(args.schedule, args.gaps, args.forecast, args.config)
    advisor.analyze_current_schedule()
    advisor.print_recommendations()
    
    if args.optimize:
        output_file = args.output or "config_profiles/optimized_config.json"
        advisor.create_optimization_profile(output_file)
    
    if args.visualize:
        output_file = args.output or "staffing_visualization.png"
        advisor.visualize_staffing(output_file)

if __name__ == "__main__":
    main()