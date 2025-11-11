"""
Test cases for scheduling restrictions system.
Tests the implementation of the 5 days per week restriction and other scheduling constraints.
"""

import unittest
import sys
import os

# Add the rebuild_src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config_models import (
    SchedulingConfig, ConstantsConfig, OptimizationConfig, 
    PatternDistributionConfig, DemandAnalysisConfig, ShiftScoringConfig,
    FTEConfig, TeamConfig, SchedulingRestrictions, WorkDaysRestriction
)
from scheduling_solver import SchedulingSolver, SolverData, Shift


class TestSchedulingRestrictions(unittest.TestCase):
    """Test cases for scheduling restrictions."""

    def setUp(self):
        """Set up test data and configuration."""
        # Sample test data
        self.agents = ['Agent1', 'Agent2', 'Agent3', 'Agent4', 'Agent5']
        self.days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        self.shifts = [
            Shift('Morning', 8 * 60, 17 * 60),  # 8 AM to 5 PM (9 hours)
        ]
        self.agent_day_off_patterns = {}
        self.time_intervals = list(range(8 * 60, 17 * 60, 15))  # 15-minute intervals from 8 AM to 5 PM
        
        # Create demand that requires all agents to work
        self.demand_per_interval = {}
        for day in self.days:
            self.demand_per_interval[day] = {}
            for interval in self.time_intervals:
                self.demand_per_interval[day][interval] = 3  # Require 3 agents per interval

        self.solver_data = SolverData(
            agents=self.agents,
            days=self.days,
            shifts=self.shifts,
            agent_day_off_patterns=self.agent_day_off_patterns,
            time_intervals=self.time_intervals,
            demand_per_interval=self.demand_per_interval
        )

    def create_config_with_restrictions(self, work_days_restriction=None):
        """Create a scheduling config with specified restrictions."""
        if work_days_restriction is None:
            work_days_restriction = WorkDaysRestriction(min_days=5, max_days=5)
        
        restrictions = SchedulingRestrictions(work_days_per_week=work_days_restriction)
        
        return SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=540,  # 9 hours
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=8 * 60,
                operational_end_time_minutes=17 * 60,
                min_staff_per_interval=0,
                start_of_week="Monday"
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=False,
                default_pattern_weights={}
            ),
            demand_analysis=DemandAnalysisConfig(
                forecast_horizon_days=7,
                demand_smoothing_factor=0.5
            ),
            shift_scoring=ShiftScoringConfig(
                preference_score_weight=0.5,
                cost_score_weight=0.5
            ),
            optimization=OptimizationConfig(
                iterations=1,
                solver_timeout_seconds=30,
                objective_function="minimize_understaffing",
                overstaffing_penalty=0.1,
                optimization_strategy="MinimizePenalties",
                smoothing_penalty_weight=0.5
            ),
            fte=FTEConfig(total_fte=5),
            team=TeamConfig(team_size=12, enable_team_constraints=False),
            restrictions=restrictions
        )

    def test_five_days_per_week_restriction_enabled(self):
        """Test that the 5 days per week restriction is properly enabled and configured."""
        config = self.create_config_with_restrictions()
        
        # Verify restriction is enabled
        self.assertTrue(config.restrictions.work_days_per_week.enabled)
        self.assertEqual(config.restrictions.work_days_per_week.min_days, 5)
        self.assertEqual(config.restrictions.work_days_per_week.max_days, 5)

    def test_five_days_per_week_enforcement(self):
        """Test that agents are scheduled for exactly 5 days per week."""
        config = self.create_config_with_restrictions()
        solver = SchedulingSolver(self.solver_data, config)
        
        result = solver.solve()
        
        # Verify solution was found
        self.assertIsNotNone(result, "No solution found - the 5-day restriction may be too strict")
        
        if result:
            solution = result['solution']
            metrics = result['metrics']
            
            # Verify restriction compliance metrics exist
            self.assertIn('restriction_compliance', metrics)
            self.assertIn('work_days_per_week', metrics['restriction_compliance'])
            
            compliance = metrics['restriction_compliance']['work_days_per_week']
            
            # Verify all agents work exactly 5 days
            for agent in self.agents:
                self.assertIn(agent, compliance['agents'])
                agent_data = compliance['agents'][agent]
                self.assertEqual(agent_data['days_worked'], 5, 
                               f"Agent {agent} works {agent_data['days_worked']} days, expected 5")
                self.assertTrue(agent_data['compliant'], 
                              f"Agent {agent} is not compliant with 5-day restriction")
            
            # Verify overall compliance rate
            self.assertEqual(compliance['compliance_rate'], 1.0, 
                           "Not all agents comply with 5-day restriction")
            self.assertEqual(compliance['total_compliant'], len(self.agents))

    def test_flexible_work_days_restriction(self):
        """Test that flexible work days restrictions (e.g., 4-6 days) work correctly."""
        flexible_restriction = WorkDaysRestriction(min_days=4, max_days=6)
        config = self.create_config_with_restrictions(flexible_restriction)
        solver = SchedulingSolver(self.solver_data, config)
        
        result = solver.solve()
        
        self.assertIsNotNone(result, "No solution found for flexible work days restriction")
        
        if result:
            metrics = result['metrics']
            compliance = metrics['restriction_compliance']['work_days_per_week']
            
            # Verify all agents work between 4-6 days
            for agent in self.agents:
                agent_data = compliance['agents'][agent]
                self.assertGreaterEqual(agent_data['days_worked'], 4)
                self.assertLessEqual(agent_data['days_worked'], 6)
                self.assertTrue(agent_data['compliant'])

    def test_restriction_with_high_demand(self):
        """Test that restrictions are maintained even with high demand."""
        # Create high demand scenario
        high_demand_data = SolverData(
            agents=self.agents,
            days=self.days,
            shifts=self.shifts,
            agent_day_off_patterns=self.agent_day_off_patterns,
            time_intervals=self.time_intervals,
            demand_per_interval={
                day: {interval: 5 for interval in self.time_intervals}  # Demand all 5 agents
                for day in self.days
            }
        )
        
        config = self.create_config_with_restrictions()
        solver = SchedulingSolver(high_demand_data, config)
        
        result = solver.solve()
        
        if result:  # Solution may not be found due to high demand, but if found, should comply
            metrics = result['metrics']
            compliance = metrics['restriction_compliance']['work_days_per_week']
            
            # Even with high demand, agents should still work exactly 5 days
            for agent in self.agents:
                agent_data = compliance['agents'][agent]
                self.assertEqual(agent_data['days_worked'], 5)

    def test_restriction_validation(self):
        """Test that restriction validation works correctly."""
        # Test invalid restriction (max < min)
        with self.assertRaises(ValueError):
            WorkDaysRestriction(min_days=6, max_days=4)
        
        # Test valid restrictions
        valid_restriction = WorkDaysRestriction(min_days=3, max_days=5)
        self.assertEqual(valid_restriction.min_days, 3)
        self.assertEqual(valid_restriction.max_days, 5)

    def test_disabled_restriction(self):
        """Test that disabled restrictions are not enforced."""
        disabled_restriction = WorkDaysRestriction(min_days=5, max_days=5, enabled=False)
        config = self.create_config_with_restrictions(disabled_restriction)
        solver = SchedulingSolver(self.solver_data, config)
        
        result = solver.solve()
        
        if result:
            metrics = result['metrics']
            # When restriction is disabled, compliance metrics should not be calculated
            self.assertNotIn('work_days_per_week', metrics.get('restriction_compliance', {}))

    def test_multiple_restrictions_enabled(self):
        """Test that multiple restrictions can be enabled simultaneously."""
        restrictions = SchedulingRestrictions()
        restrictions.work_days_per_week.enabled = True
        restrictions.work_days_per_week.min_days = 5
        restrictions.work_days_per_week.max_days = 5
        restrictions.consecutive_days.enabled = True
        restrictions.weekend_work.enabled = True
        
        enabled_restrictions = restrictions.get_enabled_restrictions()
        self.assertEqual(len(enabled_restrictions), 3)
        self.assertTrue(any(r.type == "work_days_per_week" for r in enabled_restrictions))
        self.assertTrue(any(r.type == "consecutive_days" for r in enabled_restrictions))
        self.assertTrue(any(r.type == "weekend_work" for r in enabled_restrictions))


class TestRestrictionIntegration(unittest.TestCase):
    """Integration tests for the restriction system with real-world scenarios."""

    def test_idp_forecast_with_restrictions(self):
        """Test restrictions with IDP forecast data and 9-hour shifts."""
        # This test would use actual IDP forecast data
        # For now, we'll simulate a realistic scenario
        
        agents = [f'Agent{i:02d}' for i in range(1, 21)]  # 20 agents
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        shifts = [Shift('9Hour', 8 * 60, 17 * 60)]  # 9-hour shift
        
        # Simulate realistic demand pattern
        time_intervals = list(range(8 * 60, 17 * 60, 15))
        demand_per_interval = {}
        
        for day in days:
            demand_per_interval[day] = {}
            for interval in time_intervals:
                # Higher demand during business hours
                if 9 * 60 <= interval <= 16 * 60:  # 9 AM to 4 PM
                    demand_per_interval[day][interval] = 15
                else:
                    demand_per_interval[day][interval] = 8
        
        solver_data = SolverData(
            agents=agents,
            days=days,
            shifts=shifts,
            agent_day_off_patterns={},
            time_intervals=time_intervals,
            demand_per_interval=demand_per_interval
        )
        
        # Create config with 5-day restriction
        restrictions = SchedulingRestrictions()
        restrictions.work_days_per_week.enabled = True
        restrictions.work_days_per_week.min_days = 5
        restrictions.work_days_per_week.max_days = 5
        
        config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=540,  # 9 hours
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=8 * 60,
                operational_end_time_minutes=17 * 60,
                min_staff_per_interval=0,
                start_of_week="Monday"
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=False,
                default_pattern_weights={}
            ),
            demand_analysis=DemandAnalysisConfig(
                forecast_horizon_days=7,
                demand_smoothing_factor=0.5
            ),
            shift_scoring=ShiftScoringConfig(
                preference_score_weight=0.5,
                cost_score_weight=0.5
            ),
            optimization=OptimizationConfig(
                iterations=1,
                solver_timeout_seconds=60,  # Longer timeout for complex scenario
                objective_function="minimize_understaffing",
                overstaffing_penalty=0.1,
                optimization_strategy="PrioritizeCoverageThenSmooth",
                smoothing_penalty_weight=0.5
            ),
            fte=FTEConfig(total_fte=20),
            team=TeamConfig(team_size=12, enable_team_constraints=False),
            restrictions=restrictions
        )
        
        solver = SchedulingSolver(solver_data, config)
        result = solver.solve()
        
        if result:
            metrics = result['metrics']
            
            # Verify restriction compliance
            self.assertIn('restriction_compliance', metrics)
            compliance = metrics['restriction_compliance']['work_days_per_week']
            
            # All agents should work exactly 5 days
            self.assertEqual(compliance['compliance_rate'], 1.0)
            
            # Verify solution quality
            self.assertGreaterEqual(metrics.get('total_understaffing', 0), 0)
            
            print(f"Integration test results:")
            print(f"- Total agents: {len(agents)}")
            print(f"- Compliance rate: {compliance['compliance_rate']:.2%}")
            print(f"- Total understaffing: {metrics.get('total_understaffing', 0)}")
            print(f"- Total overstaffing: {metrics.get('total_overstaffing', 0)}")


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)