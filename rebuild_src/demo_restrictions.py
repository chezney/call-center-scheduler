"""
Demonstration script for the scheduling restrictions system.
Shows how the 5 days per week restriction works with real scheduling scenarios.
"""

import json
import sys
import os
from datetime import datetime

# Add the rebuild_src directory to the path
sys.path.insert(0, os.path.dirname(__file__))

from config_models import SchedulingConfig
from scheduling_solver import SchedulingSolver, SolverData, Shift


def load_config_from_file(config_path="scheduling_config.json"):
    """Load scheduling configuration from JSON file."""
    try:
        with open(config_path, 'r') as f:
            config_data = json.load(f)
        return SchedulingConfig(**config_data)
    except Exception as e:
        print(f"Error loading config: {e}")
        return None


def create_demo_scenario():
    """Create a demonstration scenario with realistic data."""
    # Create agents
    agents = [f'Agent{i:02d}' for i in range(1, 16)]  # 15 agents
    
    # Create days (full week)
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    
    # Create 9-hour shifts
    shifts = [
        Shift('9Hour_Morning', 8 * 60, 17 * 60),  # 8 AM to 5 PM
    ]
    
    # No predefined day-off patterns (let the solver decide)
    agent_day_off_patterns = {}
    
    # Create time intervals (15-minute intervals during operational hours)
    time_intervals = list(range(8 * 60, 17 * 60, 15))
    
    # Create realistic demand pattern
    demand_per_interval = {}
    for day in days:
        demand_per_interval[day] = {}
        for interval in time_intervals:
            # Higher demand during core business hours
            hour = interval // 60
            if 9 <= hour <= 15:  # 9 AM to 3 PM
                if day in ['Saturday', 'Sunday']:
                    demand_per_interval[day][interval] = 6  # Lower weekend demand
                else:
                    demand_per_interval[day][interval] = 10  # Peak weekday demand
            else:
                if day in ['Saturday', 'Sunday']:
                    demand_per_interval[day][interval] = 3  # Minimal weekend demand
                else:
                    demand_per_interval[day][interval] = 7   # Regular weekday demand
    
    return SolverData(
        agents=agents,
        days=days,
        shifts=shifts,
        agent_day_off_patterns=agent_day_off_patterns,
        time_intervals=time_intervals,
        demand_per_interval=demand_per_interval
    )


def print_schedule_summary(solution, agents, days):
    """Print a summary of the generated schedule."""
    print("\n" + "="*80)
    print("SCHEDULE SUMMARY")
    print("="*80)
    
    # Create a schedule matrix
    schedule_matrix = {}
    for agent in agents:
        schedule_matrix[agent] = {day: False for day in days}
    
    # Fill the matrix
    for assignment in solution:
        agent = assignment['Assignment']
        day = assignment['DayOfWeek']
        schedule_matrix[agent][day] = True
    
    # Print the matrix
    print(f"{'Agent':<10}", end="")
    for day in days:
        print(f"{day[:3]:<4}", end="")
    print("Total")
    print("-" * 50)
    
    for agent in agents:
        print(f"{agent:<10}", end="")
        total_days = 0
        for day in days:
            if schedule_matrix[agent][day]:
                print("X   ", end="")
                total_days += 1
            else:
                print("-   ", end="")
        print(f"{total_days}")


def print_restriction_compliance(metrics):
    """Print detailed restriction compliance information."""
    print("\n" + "="*80)
    print("RESTRICTION COMPLIANCE ANALYSIS")
    print("="*80)
    
    if 'restriction_compliance' not in metrics:
        print("No restriction compliance data available.")
        return
    
    compliance_data = metrics['restriction_compliance']
    
    if 'work_days_per_week' in compliance_data:
        work_days_compliance = compliance_data['work_days_per_week']
        
        print(f"\n📊 WORK DAYS PER WEEK RESTRICTION")
        print(f"   Overall Compliance Rate: {work_days_compliance['compliance_rate']:.2%}")
        print(f"   Compliant Agents: {work_days_compliance['total_compliant']}/{work_days_compliance['total_agents']}")
        
        print(f"\n   Agent Details:")
        for agent, data in work_days_compliance['agents'].items():
            status = "✅ COMPLIANT" if data['compliant'] else "❌ NON-COMPLIANT"
            print(f"   {agent}: {data['days_worked']} days (Target: {data['target_min']}-{data['target_max']}) {status}")
    
    # Add other restriction compliance reports here as they're implemented
    if 'consecutive_days' in compliance_data:
        print(f"\n📊 CONSECUTIVE DAYS RESTRICTION")
        print(f"   Compliance Rate: {compliance_data['consecutive_days']['compliance_rate']:.2%}")
    
    if 'weekend_work' in compliance_data:
        print(f"\n📊 WEEKEND WORK RESTRICTION")
        print(f"   Compliance Rate: {compliance_data['weekend_work']['compliance_rate']:.2%}")


def run_demo_with_restrictions():
    """Run the main demonstration with restrictions enabled."""
    print("🚀 SCHEDULING RESTRICTIONS SYSTEM DEMONSTRATION")
    print("="*80)
    print("Testing the 5 days per week restriction with realistic scheduling scenario")
    
    # Load configuration
    config = load_config_from_file()
    if not config:
        print("❌ Failed to load configuration. Exiting.")
        return
    
    # Verify restrictions are enabled
    print(f"\n📋 CONFIGURATION SUMMARY")
    print(f"   Work Days Restriction: {'✅ ENABLED' if config.restrictions.work_days_per_week.enabled else '❌ DISABLED'}")
    if config.restrictions.work_days_per_week.enabled:
        restriction = config.restrictions.work_days_per_week
        print(f"   Required Days per Week: {restriction.min_days}-{restriction.max_days}")
    
    print(f"   Optimization Strategy: {config.optimization.optimization_strategy}")
    print(f"   Solver Timeout: {config.optimization.solver_timeout_seconds}s")
    
    # Create demo scenario
    print(f"\n🏗️  CREATING DEMO SCENARIO")
    solver_data = create_demo_scenario()
    print(f"   Agents: {len(solver_data.agents)}")
    print(f"   Days: {len(solver_data.days)}")
    print(f"   Shifts: {len(solver_data.shifts)} (9-hour shifts)")
    print(f"   Time Intervals: {len(solver_data.time_intervals)}")
    
    # Initialize solver
    print(f"\n⚙️  INITIALIZING SOLVER")
    solver = SchedulingSolver(solver_data, config)
    
    # Solve the scheduling problem
    print(f"\n🔄 SOLVING SCHEDULING PROBLEM...")
    start_time = datetime.now()
    result = solver.solve()
    end_time = datetime.now()
    solve_duration = (end_time - start_time).total_seconds()
    
    if not result:
        print("❌ No solution found. The constraints may be too restrictive.")
        return
    
    print(f"✅ Solution found in {solve_duration:.2f} seconds")
    
    # Extract results
    solution = result['solution']
    metrics = result['metrics']
    
    # Print results
    print(f"\n📊 SOLUTION METRICS")
    print(f"   Total Assignments: {len(solution)}")
    print(f"   Total Understaffing: {metrics.get('total_understaffing', 0)}")
    print(f"   Total Overstaffing: {metrics.get('total_overstaffing', 0)}")
    print(f"   Objective Value: {metrics.get('objective_value', 0)}")
    print(f"   Optimization Strategy: {metrics.get('optimization_strategy', 'Unknown')}")
    
    # Print schedule summary
    print_schedule_summary(solution, solver_data.agents, solver_data.days)
    
    # Print restriction compliance
    print_restriction_compliance(metrics)
    
    # Verify the 5-day restriction
    print(f"\n🎯 VERIFICATION: 5 DAYS PER WEEK RESTRICTION")
    if 'restriction_compliance' in metrics and 'work_days_per_week' in metrics['restriction_compliance']:
        compliance = metrics['restriction_compliance']['work_days_per_week']
        if compliance['compliance_rate'] == 1.0:
            print("✅ SUCCESS: All agents work exactly 5 days per week!")
        else:
            print(f"⚠️  WARNING: Only {compliance['compliance_rate']:.2%} of agents comply with the 5-day restriction")
    else:
        print("❌ ERROR: Restriction compliance data not available")
    
    print(f"\n🏁 DEMONSTRATION COMPLETED")
    print("="*80)


def run_comparison_demo():
    """Run a comparison between restricted and unrestricted scheduling."""
    print("\n🔄 RUNNING COMPARISON: WITH vs WITHOUT RESTRICTIONS")
    print("="*80)
    
    # Load base config
    config = load_config_from_file()
    if not config:
        return
    
    solver_data = create_demo_scenario()
    
    # Test 1: With 5-day restriction
    print("\n1️⃣  TESTING WITH 5-DAY RESTRICTION")
    config.restrictions.work_days_per_week.enabled = True
    config.restrictions.work_days_per_week.min_days = 5
    config.restrictions.work_days_per_week.max_days = 5
    
    solver1 = SchedulingSolver(solver_data, config)
    result1 = solver1.solve()
    
    if result1:
        metrics1 = result1['metrics']
        compliance1 = metrics1.get('restriction_compliance', {}).get('work_days_per_week', {})
        print(f"   ✅ Solution found")
        print(f"   📊 Compliance Rate: {compliance1.get('compliance_rate', 0):.2%}")
        print(f"   📊 Understaffing: {metrics1.get('total_understaffing', 0)}")
        print(f"   📊 Overstaffing: {metrics1.get('total_overstaffing', 0)}")
    else:
        print("   ❌ No solution found with restrictions")
    
    # Test 2: Without restrictions
    print("\n2️⃣  TESTING WITHOUT RESTRICTIONS")
    config.restrictions.work_days_per_week.enabled = False
    
    solver2 = SchedulingSolver(solver_data, config)
    result2 = solver2.solve()
    
    if result2:
        metrics2 = result2['metrics']
        print(f"   ✅ Solution found")
        print(f"   📊 Understaffing: {metrics2.get('total_understaffing', 0)}")
        print(f"   📊 Overstaffing: {metrics2.get('total_overstaffing', 0)}")
        
        # Manually calculate work days distribution
        solution2 = result2['solution']
        agent_days = {}
        for assignment in solution2:
            agent = assignment['Assignment']
            if agent not in agent_days:
                agent_days[agent] = set()
            agent_days[agent].add(assignment['DayOfWeek'])
        
        days_distribution = {}
        for agent, days_worked in agent_days.items():
            day_count = len(days_worked)
            if day_count not in days_distribution:
                days_distribution[day_count] = 0
            days_distribution[day_count] += 1
        
        print(f"   📊 Work Days Distribution:")
        for days, count in sorted(days_distribution.items()):
            print(f"      {days} days: {count} agents")
    else:
        print("   ❌ No solution found without restrictions")
    
    # Comparison summary
    if result1 and result2:
        print(f"\n📈 COMPARISON SUMMARY")
        print(f"   With Restrictions    - Understaffing: {metrics1.get('total_understaffing', 0)}, Overstaffing: {metrics1.get('total_overstaffing', 0)}")
        print(f"   Without Restrictions - Understaffing: {metrics2.get('total_understaffing', 0)}, Overstaffing: {metrics2.get('total_overstaffing', 0)}")


if __name__ == "__main__":
    try:
        # Run the main demonstration
        run_demo_with_restrictions()
        
        # Run comparison demo
        run_comparison_demo()
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        import traceback
        traceback.print_exc()