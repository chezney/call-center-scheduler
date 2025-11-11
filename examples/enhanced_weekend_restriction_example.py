"""
Enhanced Weekend Restriction System - Integration Example

This example demonstrates how to use the enhanced weekend restriction features
including agent overrides, demand-based distribution, and constraint relaxation.
"""

import sys
import os

# Add the rebuild_src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'rebuild_src'))

from scheduling_solver import SchedulingSolver, SolverData, Shift
from config_models import (
    SchedulingConfig, SchedulingRestrictions, WeekendRestriction,
    AgentWeekendOverride, ConstraintRelaxationConfig, ConsecutiveDaysRestriction,
    ConstantsConfig, OptimizationConfig
)


def create_sample_data():
    """Create sample scheduling data for demonstration."""
    agents = ['Alice', 'Bob', 'Charlie', 'Diana']
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    shifts = [
        Shift('Morning', 8 * 60, 16 * 60),    # 8 AM to 4 PM
        Shift('Afternoon', 14 * 60, 22 * 60), # 2 PM to 10 PM
        Shift('Evening', 18 * 60, 2 * 60),    # 6 PM to 2 AM (next day)
    ]
    
    # Create time intervals (15-minute intervals)
    time_intervals = list(range(0, 24 * 60, 15))
    
    # Create demand pattern (higher demand on weekends)
    demand_per_interval = {}
    for day in days:
        demand_per_interval[day] = {}
        for interval in time_intervals:
            # Higher demand during business hours and weekends
            if day in ['Saturday', 'Sunday']:
                demand_per_interval[day][interval] = 2  # Higher weekend demand
            elif 8 * 60 <= interval <= 18 * 60:  # Business hours
                demand_per_interval[day][interval] = 2
            else:
                demand_per_interval[day][interval] = 1
    
    return SolverData(
        agents=agents,
        days=days,
        shifts=shifts,
        agent_day_off_patterns={},
        time_intervals=time_intervals,
        demand_per_interval=demand_per_interval
    )


def create_enhanced_weekend_config():
    """Create configuration with enhanced weekend restrictions."""
    
    # Define agent-specific overrides
    agent_overrides = {
        'Alice': AgentWeekendOverride(
            max_weekend_days_override=2,  # Alice can work 2 weekend days
            override_weekend_limit=False,
            override_consecutive_days=False
        ),
        'Bob': AgentWeekendOverride(
            max_weekend_days_override=None,
            override_weekend_limit=True,   # Bob has no weekend limit
            override_consecutive_days=True # Bob exempt from consecutive days requirement
        )
    }
    
    # Configure constraint relaxation
    relaxation_config = ConstraintRelaxationConfig(
        enabled=True,
        max_relaxation_attempts=3,
        relaxation_step_size=0.25,
        min_penalty_weight=0.1
    )
    
    # Configure enhanced weekend restrictions
    weekend_restriction = WeekendRestriction(
        enabled=True,
        max_weekend_days=1,  # Standard limit: 1 weekend day
        weekend_days=['Saturday', 'Sunday'],
        allow_coverage_override=True,     # Allow violations for coverage
        distribute_by_demand=True,        # Distribute based on demand
        require_consecutive_days_off=True, # Integrate with consecutive days
        enable_distribution_balancing=True, # Balance weekend work distribution
        agent_overrides=agent_overrides,
        constraint_relaxation=relaxation_config,
        log_violations=True,
        violation_penalty_weight=15.0
    )
    
    # Configure consecutive days restriction for integration
    consecutive_restriction = ConsecutiveDaysRestriction(
        enabled=True,
        max_consecutive_work_days=5,
        min_consecutive_days_off=2
    )
    
    # Create full configuration
    return SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=480,
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=6 * 60,
            operational_end_time_minutes=24 * 60,
            min_staff_per_interval=1,
        ),
        optimization=OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=60,
            objective_function="minimize_understaffing",
            optimization_strategy="MinimizePenalties",
            overstaffing_penalty=0.5,
            smoothing_penalty_weight=0.3
        ),
        restrictions=SchedulingRestrictions(
            weekend_work=weekend_restriction,
            consecutive_days=consecutive_restriction
        )
    )


def demonstrate_basic_weekend_restrictions():
    """Demonstrate basic weekend restrictions for comparison."""
    print("=" * 60)
    print("BASIC WEEKEND RESTRICTIONS EXAMPLE")
    print("=" * 60)
    
    data = create_sample_data()
    
    # Basic weekend restriction configuration
    basic_weekend = WeekendRestriction(
        enabled=True,
        max_weekend_days=1,
        weekend_days=['Saturday', 'Sunday']
    )
    
    config = SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=480,
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=6 * 60,
            operational_end_time_minutes=24 * 60,
            min_staff_per_interval=1,
        ),
        optimization=OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=30,
            objective_function="minimize_understaffing",
            optimization_strategy="MinimizePenalties"
        ),
        restrictions=SchedulingRestrictions(
            weekend_work=basic_weekend
        )
    )
    
    solver = SchedulingSolver(data, config)
    print("Solving with basic weekend restrictions...")
    
    try:
        result = solver.solve()
        if result:
            print("✓ Solution found with basic weekend restrictions")
            print(f"  Optimization strategy: {result['metrics']['optimization_strategy']}")
            print(f"  Total understaffing: {result['metrics']['total_understaffing']}")
            print(f"  Total overstaffing: {result['metrics']['total_overstaffing']}")
            
            # Show weekend compliance
            weekend_compliance = result['metrics']['restriction_compliance'].get('weekend_work', {})
            print(f"  Weekend compliance rate: {weekend_compliance.get('compliance_rate', 'N/A'):.1%}")
        else:
            print("✗ No solution found with basic weekend restrictions")
    except Exception as e:
        print(f"✗ Error with basic weekend restrictions: {e}")


def demonstrate_enhanced_weekend_restrictions():
    """Demonstrate enhanced weekend restrictions with all features."""
    print("\n" + "=" * 60)
    print("ENHANCED WEEKEND RESTRICTIONS EXAMPLE")
    print("=" * 60)
    
    data = create_sample_data()
    config = create_enhanced_weekend_config()
    
    solver = SchedulingSolver(data, config)
    print("Solving with enhanced weekend restrictions...")
    print("Features enabled:")
    print("  ✓ Agent-specific overrides (Alice: 2 days, Bob: unlimited)")
    print("  ✓ Demand-based distribution")
    print("  ✓ Consecutive days integration")
    print("  ✓ Distribution balancing")
    print("  ✓ Constraint relaxation (3 attempts)")
    print("  ✓ Violation tracking and penalties")
    
    try:
        result = solver.solve()
        if result:
            print("\n✓ Solution found with enhanced weekend restrictions")
            print(f"  Optimization strategy: {result['metrics']['optimization_strategy']}")
            print(f"  Total understaffing: {result['metrics']['total_understaffing']}")
            print(f"  Total overstaffing: {result['metrics']['total_overstaffing']}")
            
            # Show enhanced metrics if available
            if 'relaxation_attempt' in result['metrics']:
                print(f"  Relaxation attempts used: {result['metrics']['relaxation_attempt']}")
            
            if 'constraint_violations' in result['metrics']:
                violations = result['metrics']['constraint_violations']
                print(f"  Weekend violations: {violations.get('total_violations', 0)}")
                print(f"  Violation rate: {violations.get('violation_rate', 0):.1%}")
            
            # Show weekend compliance with enhanced features
            weekend_compliance = result['metrics']['restriction_compliance'].get('weekend_work', {})
            print(f"  Weekend compliance rate: {weekend_compliance.get('compliance_rate', 'N/A'):.1%}")
            
            # Show agent-specific details
            if 'agents' in weekend_compliance:
                print("\n  Agent-specific weekend work:")
                for agent, details in weekend_compliance['agents'].items():
                    status = "✓" if details['compliant'] else "✗"
                    override_info = " (override)" if details.get('has_override') else ""
                    print(f"    {status} {agent}: {details['weekend_days_worked']}/{details['effective_limit']} days{override_info}")
            
            # Show sample schedule assignments
            print(f"\n  Sample weekend assignments:")
            weekend_assignments = [a for a in result['solution'] if a['DayOfWeek'] in ['Saturday', 'Sunday']]
            for assignment in weekend_assignments[:6]:  # Show first 6 weekend assignments
                print(f"    {assignment['DayOfWeek']} {assignment['StartTime']}-{assignment['EndTime']}: {assignment['Assignment']}")
            if len(weekend_assignments) > 6:
                print(f"    ... and {len(weekend_assignments) - 6} more weekend assignments")
                
        else:
            print("✗ No solution found with enhanced weekend restrictions")
            print("  This might indicate that the constraints are too restrictive")
            print("  Consider adjusting relaxation parameters or constraint settings")
            
    except Exception as e:
        print(f"✗ Error with enhanced weekend restrictions: {e}")


def demonstrate_constraint_relaxation():
    """Demonstrate constraint relaxation with very restrictive settings."""
    print("\n" + "=" * 60)
    print("CONSTRAINT RELAXATION DEMONSTRATION")
    print("=" * 60)
    
    data = create_sample_data()
    
    # Create very restrictive weekend settings that might require relaxation
    restrictive_overrides = {
        agent: AgentWeekendOverride(
            max_weekend_days_override=0,  # No weekend work allowed initially
            override_weekend_limit=False,
            override_consecutive_days=False
        ) for agent in data.agents
    }
    
    relaxation_config = ConstraintRelaxationConfig(
        enabled=True,
        max_relaxation_attempts=4,
        relaxation_step_size=0.3,
        min_penalty_weight=0.05
    )
    
    restrictive_weekend = WeekendRestriction(
        enabled=True,
        max_weekend_days=0,  # Very restrictive: no weekend work
        weekend_days=['Saturday', 'Sunday'],
        allow_coverage_override=True,
        distribute_by_demand=True,
        agent_overrides=restrictive_overrides,
        constraint_relaxation=relaxation_config,
        log_violations=True,
        violation_penalty_weight=50.0  # High penalty initially
    )
    
    config = SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=480,
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=6 * 60,
            operational_end_time_minutes=24 * 60,
            min_staff_per_interval=2,  # Higher minimum staffing
        ),
        optimization=OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=30,
            objective_function="minimize_understaffing",
            optimization_strategy="MinimizePenalties"
        ),
        restrictions=SchedulingRestrictions(
            weekend_work=restrictive_weekend
        )
    )
    
    solver = SchedulingSolver(data, config)
    print("Testing constraint relaxation with very restrictive settings...")
    print("Initial constraints:")
    print("  ✗ No weekend work allowed for any agent")
    print("  ✗ High minimum staffing requirements")
    print("  ✓ Constraint relaxation enabled (4 attempts)")
    
    try:
        result = solver.solve()
        if result:
            print(f"\n✓ Solution found through constraint relaxation")
            print(f"  Relaxation attempts used: {result['metrics'].get('relaxation_attempt', 'N/A')}")
            
            if 'constraint_violations' in result['metrics']:
                violations = result['metrics']['constraint_violations']
                print(f"  Weekend violations accepted: {violations.get('total_violations', 0)}")
                print(f"  Agents with violations: {len(violations.get('agent_violations', {}))}")
            
            print("  → Constraint relaxation successfully found a feasible solution")
        else:
            print("✗ No solution found even with constraint relaxation")
            print("  → Constraints may be fundamentally incompatible")
            
    except Exception as e:
        print(f"✗ Error during constraint relaxation: {e}")


def main():
    """Run all demonstration examples."""
    print("Enhanced Weekend Restriction System - Integration Examples")
    print("This demonstration shows the capabilities of the enhanced weekend restriction system.")
    
    # Run demonstrations
    demonstrate_basic_weekend_restrictions()
    demonstrate_enhanced_weekend_restrictions()
    demonstrate_constraint_relaxation()
    
    print("\n" + "=" * 60)
    print("DEMONSTRATION COMPLETE")
    print("=" * 60)
    print("Key takeaways:")
    print("1. Enhanced weekend restrictions provide flexible agent-specific overrides")
    print("2. Demand-based distribution allows violations when coverage is needed")
    print("3. Constraint relaxation helps find solutions when constraints are too restrictive")
    print("4. Comprehensive violation tracking provides detailed compliance metrics")
    print("5. The system gracefully falls back to basic restrictions when needed")


if __name__ == '__main__':
    main()