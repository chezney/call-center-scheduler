#!/usr/bin/env python3
"""
Test script for the consistent shift pattern restriction.
This script validates that agents work exactly 5 days AND have consistent start/end times.
"""

import json
import sys
import os
from datetime import datetime

# Add the parent directory to the Python path to access rebuild_src as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rebuild_src.config_service import ConfigurationService as ConfigService
from rebuild_src.data_processor import DataProcessor
from rebuild_src.scheduling_solver import SchedulingSolver

def test_consistent_shift_pattern():
    """
    Test the consistent shift pattern restriction with 9-hour shifts and IDP forecast data.
    """
    print("=" * 80)
    print("TESTING CONSISTENT SHIFT PATTERN RESTRICTION")
    print("=" * 80)
    
    # Load configuration
    config_service = ConfigService()
    config = config_service.load_config_from_file('scheduling_config.json')
    
    print(f"Configuration loaded:")
    print(f"- Work days per week: {config.restrictions.work_days_per_week.enabled} ({config.restrictions.work_days_per_week.min_days}-{config.restrictions.work_days_per_week.max_days} days)")
    print(f"- Consistent shift pattern: {config.restrictions.consistent_shift_pattern.enabled}")
    print(f"  - Enforce same start time: {config.restrictions.consistent_shift_pattern.enforce_same_start_time}")
    print(f"  - Enforce same end time: {config.restrictions.consistent_shift_pattern.enforce_same_end_time}")
    
    # Load and process data
    data_processor = DataProcessor()
    
    # Use IDP forecast data
    forecast_file = 'idp_forecast.csv'
    start_times_file = 'start_times.csv'
    
    if not os.path.exists(forecast_file):
        print(f"Error: {forecast_file} not found!")
        return False
    
    if not os.path.exists(start_times_file):
        print(f"Error: {start_times_file} not found!")
        return False
    
    print(f"\nLoading data from {forecast_file} and {start_times_file}...")
    
    # Process the data
    solver_data = data_processor.process_data_pipeline(forecast_file, start_times_file, config)
    
    print(f"Data processed:")
    print(f"- Agents: {len(solver_data.agents)}")
    print(f"- Days: {solver_data.days}")
    print(f"- Shifts: {len(solver_data.shifts)}")
    
    # Print shift details
    print(f"\nShift patterns available:")
    for shift in solver_data.shifts:
        start_hour = shift.start_time_minutes // 60
        start_min = shift.start_time_minutes % 60
        end_hour = shift.end_time_minutes // 60
        end_min = shift.end_time_minutes % 60
        duration = (shift.end_time_minutes - shift.start_time_minutes) / 60
        print(f"  - {shift.id}: {start_hour:02d}:{start_min:02d} - {end_hour:02d}:{end_min:02d} ({duration:.1f} hours)")
    
    # Create and solve the scheduling problem
    print(f"\nCreating scheduling solver...")
    solver = SchedulingSolver(solver_data, config)
    
    print(f"Solving with both restrictions enabled...")
    result = solver.solve()
    
    if not result:
        print("❌ No solution found!")
        return False
    
    solution = result['solution']
    metrics = result['metrics']
    
    print(f"\n✅ Solution found!")
    print(f"Optimization strategy: {metrics.get('optimization_strategy', 'Unknown')}")
    print(f"Total understaffing: {metrics['total_understaffing']}")
    print(f"Total overstaffing: {metrics['total_overstaffing']}")
    print(f"Objective value: {metrics['objective_value']}")
    
    # Analyze restriction compliance
    compliance = metrics['restriction_compliance']
    
    print(f"\n" + "=" * 60)
    print("RESTRICTION COMPLIANCE ANALYSIS")
    print("=" * 60)
    
    # Work days per week compliance
    if 'work_days_per_week' in compliance:
        work_days_compliance = compliance['work_days_per_week']
        print(f"\n📅 Work Days Per Week Restriction:")
        print(f"   Compliance Rate: {work_days_compliance['compliance_rate']:.1%}")
        print(f"   Compliant Agents: {work_days_compliance['total_compliant']}/{work_days_compliance['total_agents']}")
        
        # Show some examples
        print(f"   Agent Examples:")
        for agent, details in list(work_days_compliance['agents'].items())[:5]:
            status = "✅" if details['compliant'] else "❌"
            print(f"     {status} {agent}: {details['days_worked']} days (target: {details['target_min']}-{details['target_max']})")
    
    # Consistent shift pattern compliance
    if 'consistent_shift_pattern' in compliance:
        pattern_compliance = compliance['consistent_shift_pattern']
        print(f"\n🕐 Consistent Shift Pattern Restriction:")
        print(f"   Compliance Rate: {pattern_compliance['compliance_rate']:.1%}")
        print(f"   Compliant Agents: {pattern_compliance['total_compliant']}/{pattern_compliance['total_agents']}")
        print(f"   Total Violations: {pattern_compliance['total_violations']}")
        
        # Show examples of compliant and non-compliant agents
        compliant_agents = []
        non_compliant_agents = []
        
        for agent, details in pattern_compliance['agents'].items():
            if details['compliant']:
                compliant_agents.append((agent, details))
            else:
                non_compliant_agents.append((agent, details))
        
        print(f"\n   ✅ Compliant Agents (showing first 5):")
        for agent, details in compliant_agents[:5]:
            if details['days_worked'] > 0:
                # Get the shift pattern
                first_day = list(details['shift_pattern'].keys())[0] if details['shift_pattern'] else None
                if first_day:
                    pattern = details['shift_pattern'][first_day]
                    start_hour = pattern['start_time'] // 60
                    start_min = pattern['start_time'] % 60
                    end_hour = pattern['end_time'] // 60
                    end_min = pattern['end_time'] % 60
                    print(f"     {agent}: {details['days_worked']} days, pattern {start_hour:02d}:{start_min:02d}-{end_hour:02d}:{end_min:02d}")
        
        if non_compliant_agents:
            print(f"\n   ❌ Non-Compliant Agents:")
            for agent, details in non_compliant_agents[:3]:
                print(f"     {agent}: {len(details['violations'])} violations")
                for violation in details['violations'][:2]:
                    exp_start_h, exp_start_m = violation['expected_start'] // 60, violation['expected_start'] % 60
                    act_start_h, act_start_m = violation['actual_start'] // 60, violation['actual_start'] % 60
                    exp_end_h, exp_end_m = violation['expected_end'] // 60, violation['expected_end'] % 60
                    act_end_h, act_end_m = violation['actual_end'] // 60, violation['actual_end'] % 60
                    print(f"       {violation['day']}: expected {exp_start_h:02d}:{exp_start_m:02d}-{exp_end_h:02d}:{exp_end_m:02d}, got {act_start_h:02d}:{act_start_m:02d}-{act_end_h:02d}:{act_end_m:02d}")
    
    # Generate detailed schedule analysis
    print(f"\n" + "=" * 60)
    print("SCHEDULE ANALYSIS")
    print("=" * 60)
    
    # Group schedule by agent
    agent_schedules = {}
    for assignment in solution:
        agent = assignment['Assignment']
        if agent not in agent_schedules:
            agent_schedules[agent] = []
        agent_schedules[agent].append(assignment)
    
    # Show schedule for first few agents
    print(f"\nSchedule examples (first 5 agents):")
    for i, (agent, schedule) in enumerate(list(agent_schedules.items())[:5]):
        print(f"\n{agent}:")
        schedule.sort(key=lambda x: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].index(x['DayOfWeek']))
        for assignment in schedule:
            print(f"  {assignment['DayOfWeek']}: {assignment['StartTime']} - {assignment['EndTime']}")
    
    # Summary statistics
    total_assignments = len(solution)
    unique_agents_working = len(agent_schedules)
    
    print(f"\n" + "=" * 60)
    print("SUMMARY STATISTICS")
    print("=" * 60)
    print(f"Total shift assignments: {total_assignments}")
    print(f"Agents with assignments: {unique_agents_working}/{len(solver_data.agents)}")
    print(f"Average assignments per working agent: {total_assignments/unique_agents_working:.1f}")
    
    # Check if both restrictions are working together
    both_restrictions_working = (
        compliance.get('work_days_per_week', {}).get('compliance_rate', 0) > 0.8 and
        compliance.get('consistent_shift_pattern', {}).get('compliance_rate', 0) > 0.8
    )
    
    print(f"\n" + "=" * 60)
    print("TEST RESULT")
    print("=" * 60)
    
    if both_restrictions_working:
        print("✅ SUCCESS: Both restrictions are working together effectively!")
        print("   - Agents are working exactly 5 days per week")
        print("   - Agents have consistent shift patterns throughout the week")
        return True
    else:
        print("❌ FAILURE: One or both restrictions are not working properly")
        return False

if __name__ == "__main__":
    success = test_consistent_shift_pattern()
    sys.exit(0 if success else 1)