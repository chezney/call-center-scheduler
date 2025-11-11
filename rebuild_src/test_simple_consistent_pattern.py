#!/usr/bin/env python3
"""
Simple test for the consistent shift pattern restriction with minimal synthetic data.
"""

import sys
import os

# Add the parent directory to the Python path to access rebuild_src as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rebuild_src.scheduling_solver import SchedulingSolver, SolverData, Shift
from rebuild_src.config_models import (
    SchedulingConfig, ConstantsConfig, OptimizationConfig, 
    PatternDistributionConfig, DemandAnalysisConfig, ShiftScoringConfig, 
    FTEConfig, TeamConfig, SchedulingRestrictions, WorkDaysRestriction,
    ConsistentShiftPatternRestriction
)

def test_simple_consistent_pattern():
    """
    Test the consistent shift pattern restriction with simple synthetic data.
    """
    print("=" * 80)
    print("SIMPLE CONSISTENT SHIFT PATTERN TEST")
    print("=" * 80)
    
    # Create simple test data
    agents = ['Agent_1', 'Agent_2', 'Agent_3']
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    
    # Create two shift patterns
    shifts = [
        Shift('Morning', 8 * 60, 17 * 60),    # 8 AM to 5 PM (9 hours)
        Shift('Afternoon', 12 * 60, 21 * 60), # 12 PM to 9 PM (9 hours)
    ]
    
    # No day-off patterns for simplicity
    agent_day_off_patterns = {agent: [] for agent in agents}
    
    # Simple time intervals (every hour from 8 AM to 9 PM)
    time_intervals = list(range(8 * 60, 22 * 60, 60))  # Every hour
    
    # Simple demand: need 1 person for each interval
    demand_per_interval = {}
    for day in days:
        demand_per_interval[day] = {}
        for interval in time_intervals:
            demand_per_interval[day][interval] = 1
    
    solver_data = SolverData(
        agents=agents,
        days=days,
        shifts=shifts,
        agent_day_off_patterns=agent_day_off_patterns,
        time_intervals=time_intervals,
        demand_per_interval=demand_per_interval
    )
    
    print(f"Test data created:")
    print(f"- Agents: {len(agents)}")
    print(f"- Days: {days}")
    print(f"- Shifts: {len(shifts)}")
    for shift in shifts:
        start_hour = shift.start_time_minutes // 60
        end_hour = shift.end_time_minutes // 60
        print(f"  - {shift.id}: {start_hour:02d}:00 - {end_hour:02d}:00")
    
    # Test 1: Without consistent shift pattern restriction
    print(f"\n" + "=" * 60)
    print("TEST 1: WITHOUT CONSISTENT SHIFT PATTERN RESTRICTION")
    print("=" * 60)
    
    config1 = SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=540,  # 9 hours
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=8 * 60,
            operational_end_time_minutes=21 * 60,
            min_staff_per_interval=0,
        ),
        pattern_distribution=PatternDistributionConfig(
            use_dynamic_weights=False,
            default_pattern_weights={},
        ),
        demand_analysis=DemandAnalysisConfig(
            forecast_horizon_days=7,
            demand_smoothing_factor=0.5,
        ),
        shift_scoring=ShiftScoringConfig(
            preference_score_weight=0.5,
            cost_score_weight=0.5,
        ),
        optimization=OptimizationConfig(
            iterations=1,
            solver_timeout_seconds=30,
            objective_function="minimize_understaffing",
            optimization_strategy="MinimizePenalties",
        ),
        fte=FTEConfig(total_fte=3),
        team=TeamConfig(team_size=10, enable_team_constraints=False),
        restrictions=SchedulingRestrictions(
            work_days_per_week=WorkDaysRestriction(
                enabled=True,
                min_days=3,
                max_days=5
            ),
            consistent_shift_pattern=ConsistentShiftPatternRestriction(
                enabled=False
            )
        )
    )
    
    solver1 = SchedulingSolver(solver_data, config1)
    result1 = solver1.solve()
    
    if result1:
        print("✅ Solution found without consistent shift pattern restriction!")
        solution1 = result1['solution']
        print(f"Total assignments: {len(solution1)}")
        
        # Analyze agent schedules
        agent_schedules = {}
        for assignment in solution1:
            agent = assignment['Assignment']
            if agent not in agent_schedules:
                agent_schedules[agent] = []
            agent_schedules[agent].append(assignment)
        
        print(f"\nAgent schedules:")
        for agent, schedule in agent_schedules.items():
            print(f"{agent}:")
            schedule.sort(key=lambda x: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'].index(x['DayOfWeek']))
            for assignment in schedule:
                print(f"  {assignment['DayOfWeek']}: {assignment['StartTime']} - {assignment['EndTime']}")
    else:
        print("❌ No solution found without consistent shift pattern restriction!")
        return False
    
    # Test 2: With consistent shift pattern restriction
    print(f"\n" + "=" * 60)
    print("TEST 2: WITH CONSISTENT SHIFT PATTERN RESTRICTION")
    print("=" * 60)
    
    config2 = SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=540,  # 9 hours
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=8 * 60,
            operational_end_time_minutes=21 * 60,
            min_staff_per_interval=0,
        ),
        pattern_distribution=PatternDistributionConfig(
            use_dynamic_weights=False,
            default_pattern_weights={},
        ),
        demand_analysis=DemandAnalysisConfig(
            forecast_horizon_days=7,
            demand_smoothing_factor=0.5,
        ),
        shift_scoring=ShiftScoringConfig(
            preference_score_weight=0.5,
            cost_score_weight=0.5,
        ),
        optimization=OptimizationConfig(
            iterations=1,
            solver_timeout_seconds=30,
            objective_function="minimize_understaffing",
            optimization_strategy="MinimizePenalties",
        ),
        fte=FTEConfig(total_fte=3),
        team=TeamConfig(team_size=10, enable_team_constraints=False),
        restrictions=SchedulingRestrictions(
            work_days_per_week=WorkDaysRestriction(
                enabled=True,
                min_days=3,
                max_days=5
            ),
            consistent_shift_pattern=ConsistentShiftPatternRestriction(
                enabled=True,
                enforce_same_start_time=True,
                enforce_same_end_time=True
            )
        )
    )
    
    solver2 = SchedulingSolver(solver_data, config2)
    result2 = solver2.solve()
    
    if result2:
        print("✅ Solution found with consistent shift pattern restriction!")
        solution2 = result2['solution']
        metrics2 = result2['metrics']
        
        print(f"Total assignments: {len(solution2)}")
        
        # Analyze compliance
        compliance = metrics2['restriction_compliance']
        if 'consistent_shift_pattern' in compliance:
            pattern_compliance = compliance['consistent_shift_pattern']
            print(f"\nConsistent Shift Pattern Compliance:")
            print(f"- Compliance Rate: {pattern_compliance['compliance_rate']:.1%}")
            print(f"- Compliant Agents: {pattern_compliance['total_compliant']}/{pattern_compliance['total_agents']}")
            print(f"- Total Violations: {pattern_compliance['total_violations']}")
        
        # Analyze agent schedules
        agent_schedules = {}
        for assignment in solution2:
            agent = assignment['Assignment']
            if agent not in agent_schedules:
                agent_schedules[agent] = []
            agent_schedules[agent].append(assignment)
        
        print(f"\nAgent schedules with consistent shift patterns:")
        for agent, schedule in agent_schedules.items():
            print(f"{agent}:")
            schedule.sort(key=lambda x: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'].index(x['DayOfWeek']))
            for assignment in schedule:
                print(f"  {assignment['DayOfWeek']}: {assignment['StartTime']} - {assignment['EndTime']}")
        
        # Verify consistency manually
        print(f"\nManual consistency verification:")
        for agent, schedule in agent_schedules.items():
            if len(schedule) > 1:
                first_shift = schedule[0]
                is_consistent = all(
                    s['StartTime'] == first_shift['StartTime'] and s['EndTime'] == first_shift['EndTime']
                    for s in schedule
                )
                status = "✅" if is_consistent else "❌"
                print(f"{status} {agent}: {'Consistent' if is_consistent else 'Inconsistent'} shift pattern")
        
        return True
    else:
        print("❌ No solution found with consistent shift pattern restriction!")
        return False

if __name__ == "__main__":
    success = test_simple_consistent_pattern()
    sys.exit(0 if success else 1)