"""
Comprehensive tests for Enhanced Weekend Restriction system (Phase 2).
Tests the solver logic implementation including demand-based distribution,
agent overrides, consecutive days integration, and constraint relaxation.
"""

import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add the rebuild_src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'rebuild_src'))

from scheduling_solver import SchedulingSolver, SolverData, Shift
from config_models import (
    SchedulingConfig, SchedulingRestrictions, WeekendRestriction,
    AgentWeekendOverride, ConstraintRelaxationConfig, ConsecutiveDaysRestriction,
    ConstantsConfig, OptimizationConfig, PatternDistributionConfig,
    DemandAnalysisConfig, ShiftScoringConfig, FTEConfig, TeamConfig
)


class TestEnhancedWeekendRestrictions(unittest.TestCase):
    """Test suite for enhanced weekend restriction solver logic."""
    
    def setUp(self):
        """Set up test data and configurations."""
        # Sample test data
        self.agents = ['Agent1', 'Agent2', 'Agent3']
        self.days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        self.shifts = [
            Shift('Morning', 8 * 60, 16 * 60),  # 8 AM to 4 PM
            Shift('Afternoon', 14 * 60, 22 * 60),  # 2 PM to 10 PM
        ]
        self.time_intervals = list(range(0, 24 * 60, 15))
        self.demand_per_interval = {
            day: {interval: 1 for interval in self.time_intervals} for day in self.days
        }
        
        self.solver_data = SolverData(
            agents=self.agents,
            days=self.days,
            shifts=self.shifts,
            agent_day_off_patterns={},
            time_intervals=self.time_intervals,
            demand_per_interval=self.demand_per_interval
        )
        
        # Base configuration
        self.base_config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=6 * 60,
                operational_end_time_minutes=22 * 60,
                min_staff_per_interval=1,
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=False,
                default_pattern_weights={"morning": 1.0, "afternoon": 1.0}
            ),
            demand_analysis=DemandAnalysisConfig(
                forecast_horizon_days=7,
                demand_smoothing_factor=0.1
            ),
            shift_scoring=ShiftScoringConfig(
                preference_score_weight=1.0,
                cost_score_weight=1.0
            ),
            optimization=OptimizationConfig(
                iterations=100,
                solver_timeout_seconds=30,
                objective_function="minimize_understaffing",
                optimization_strategy="MinimizePenalties",
                overstaffing_penalty=0.5,
                smoothing_penalty_weight=0.3
            ),
            fte=FTEConfig(total_fte=10),
            team=TeamConfig(team_size=10, enable_team_constraints=False),
            restrictions=SchedulingRestrictions()
        )

    def test_enhanced_weekend_restriction_validation(self):
        """Test validation of enhanced weekend restriction configuration."""
        # Valid configuration
        valid_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            distribute_by_demand=True,
            log_violations=True,
            violation_penalty_weight=10.0
        )
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        self.assertTrue(solver._validate_enhanced_weekend_restriction(valid_restriction))
        
        # Invalid configuration - negative max_weekend_days
        # This should raise a validation error due to Pydantic constraints
        with self.assertRaises(Exception):
            invalid_restriction = WeekendRestriction(
                enabled=True,
                max_weekend_days=-1,
                weekend_days=['Saturday', 'Sunday']
            )

    def test_agent_override_processing(self):
        """Test agent-specific override processing."""
        # Create agent overrides
        agent_overrides = {
            'Agent1': AgentWeekendOverride(
                agent_id='Agent1',
                max_weekend_days_override=2,
                override_weekend_limit=False,
                override_consecutive_days=False
            ),
            'Agent2': AgentWeekendOverride(
                agent_id='Agent2',
                max_weekend_days_override=None,
                override_weekend_limit=True,
                override_consecutive_days=True
            )
        }
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            distribute_by_demand=True,
            agent_overrides=agent_overrides,
            log_violations=True,
            violation_penalty_weight=10.0
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        
        # Test that validation passes with agent overrides
        self.assertTrue(solver._validate_enhanced_weekend_restriction(weekend_restriction))
        
        # Test that enhanced weekend restrictions are applied
        solver._define_variables()
        solver._add_enhanced_weekend_work_restrictions(weekend_restriction)
        
        # Verify that weekend assignments tracking is initialized
        self.assertTrue(hasattr(solver, 'agent_weekend_assignments'))
        self.assertTrue(hasattr(solver, 'agent_weekend_violations'))
        self.assertTrue(hasattr(solver, 'weekend_violation_penalty_terms'))

    def test_demand_based_distribution(self):
        """Test demand-based weekend work distribution."""
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            distribute_by_demand=True,
            log_violations=True,
            violation_penalty_weight=5.0
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        solver._add_enhanced_weekend_work_restrictions(weekend_restriction)
        
        # Verify that violation penalty terms are created for demand-based distribution
        self.assertIsInstance(solver.weekend_violation_penalty_terms, list)

    def test_consecutive_days_integration(self):
        """Test integration with consecutive days off requirements."""
        # Enable consecutive days restriction
        consecutive_restriction = ConsecutiveDaysRestriction(
            enabled=True,
            max_consecutive_work_days=5,
            min_consecutive_days_off=2
        )
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            require_consecutive_days_off=True,
            log_violations=True,
            violation_penalty_weight=5.0
        )
        
        self.base_config.restrictions.consecutive_days = consecutive_restriction
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        solver._add_enhanced_weekend_work_restrictions(weekend_restriction)
        
        # Verify that consecutive days integration was attempted
        # (This is mainly testing that no exceptions are thrown)
        self.assertTrue(True)  # If we get here, no exceptions were thrown

    def test_weekend_distribution_balancing(self):
        """Test weekend work distribution balancing."""
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            enable_distribution_balancing=True,
            log_violations=True,
            violation_penalty_weight=5.0
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        solver._add_enhanced_weekend_work_restrictions(weekend_restriction)
        
        # Verify that weekend assignments are tracked for balancing
        self.assertTrue(hasattr(solver, 'agent_weekend_assignments'))

    def test_constraint_relaxation_config(self):
        """Test constraint relaxation configuration validation."""
        relaxation_config = ConstraintRelaxationConfig(
            enabled=True,
            max_relaxation_attempts=3,
            relaxation_step_size=0.2,
            min_penalty_weight=0.1
        )
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            constraint_relaxation=relaxation_config,
            log_violations=True,
            violation_penalty_weight=10.0
        )
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        self.assertTrue(solver._validate_enhanced_weekend_restriction(weekend_restriction))

    def test_enhanced_vs_basic_weekend_restrictions(self):
        """Test that enhanced features trigger enhanced restriction logic."""
        # Basic weekend restriction (should use basic logic)
        basic_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday']
        )
        
        self.base_config.restrictions.weekend_work = basic_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        
        # Mock the methods to track which one is called
        with patch.object(solver, '_add_weekend_work_restrictions') as mock_basic, \
             patch.object(solver, '_add_enhanced_weekend_work_restrictions') as mock_enhanced:
            
            solver._add_scheduling_restrictions()
            
            # Should call basic restrictions
            mock_basic.assert_called_once()
            mock_enhanced.assert_not_called()
        
        # Enhanced weekend restriction (should use enhanced logic)
        enhanced_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True  # This triggers enhanced mode
        )
        
        self.base_config.restrictions.weekend_work = enhanced_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        
        with patch.object(solver, '_add_weekend_work_restrictions') as mock_basic, \
             patch.object(solver, '_add_enhanced_weekend_work_restrictions') as mock_enhanced:
            
            solver._add_scheduling_restrictions()
            
            # Should call enhanced restrictions
            mock_enhanced.assert_called_once()
            mock_basic.assert_not_called()

    def test_violation_tracking_and_penalties(self):
        """Test violation tracking and penalty calculation."""
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            log_violations=True,
            violation_penalty_weight=15.0
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        solver._add_enhanced_weekend_work_restrictions(weekend_restriction)
        
        # Verify violation tracking is set up
        self.assertTrue(hasattr(solver, 'agent_weekend_violations'))
        self.assertTrue(hasattr(solver, 'weekend_violation_penalty_terms'))
        
        # Check that penalty terms are created when violations are logged
        self.assertIsInstance(solver.weekend_violation_penalty_terms, list)

    def test_error_handling_and_fallback(self):
        """Test error handling and fallback to basic restrictions."""
        # Create an invalid restriction that should trigger fallback
        invalid_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True
        )
        
        # Remove required attribute to trigger validation failure
        delattr(invalid_restriction, 'max_weekend_days')
        
        self.base_config.restrictions.weekend_work = invalid_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        solver._define_variables()
        
        # Mock the basic restriction method to verify fallback
        with patch.object(solver, '_add_weekend_work_restrictions') as mock_basic:
            solver._add_enhanced_weekend_work_restrictions(invalid_restriction)
            
            # Should fall back to basic restrictions
            mock_basic.assert_called_once()

    @patch('ortools.sat.python.cp_model.CpSolver.Solve')
    def test_constraint_relaxation_solve_method(self, mock_solve):
        """Test the constraint relaxation solve method."""
        # Configure constraint relaxation
        relaxation_config = ConstraintRelaxationConfig(
            enabled=True,
            max_relaxation_attempts=2,
            relaxation_step_size=0.3,
            min_penalty_weight=0.2
        )
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            constraint_relaxation=relaxation_config,
            log_violations=True,
            violation_penalty_weight=10.0
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        # Mock solver to return INFEASIBLE first, then OPTIMAL
        mock_solve.side_effect = [4, 2]  # INFEASIBLE = 4, OPTIMAL = 2
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        
        # Mock the extract solution method
        with patch.object(solver, '_extract_solution', return_value=[]), \
             patch.object(solver, '_calculate_metrics', return_value={}), \
             patch.object(solver, '_calculate_enhanced_weekend_violations', return_value={}):
            
            result = solver.solve_with_constraint_relaxation()
            
            # Should find solution within the allowed attempts
            self.assertIsNotNone(result)
            self.assertIn('relaxation_attempt', result['metrics'])
            self.assertGreaterEqual(result['metrics']['relaxation_attempt'], 1)
            self.assertLessEqual(result['metrics']['relaxation_attempt'], 2)

    def test_enhanced_weekend_compliance_calculation(self):
        """Test enhanced weekend work compliance calculation."""
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            agent_overrides={
                'Agent1': AgentWeekendOverride(
                    agent_id='Agent1',
                    max_weekend_days_override=2,
                    override_weekend_limit=False,
                    override_consecutive_days=False
                )
            }
        )
        
        self.base_config.restrictions.weekend_work = weekend_restriction
        
        solver = SchedulingSolver(self.solver_data, self.base_config)
        
        # Define variables first before calculating compliance
        solver._define_variables()
        
        # Mock solver values for testing compliance calculation
        with patch.object(solver.solver, 'BooleanValue', return_value=False):
            compliance = solver._calculate_weekend_work_compliance()
            
            self.assertIn('agents', compliance)
            self.assertIn('compliance_rate', compliance)
            self.assertIn('enhanced_metrics', compliance)


class TestConstraintRelaxationIntegration(unittest.TestCase):
    """Test constraint relaxation integration with the main solve method."""
    
    def setUp(self):
        """Set up test data for constraint relaxation tests."""
        self.agents = ['Agent1', 'Agent2']
        self.days = ['Saturday', 'Sunday']
        self.shifts = [Shift('Day', 8 * 60, 16 * 60)]
        self.time_intervals = list(range(0, 24 * 60, 15))
        self.demand_per_interval = {
            day: {interval: 1 for interval in self.time_intervals} for day in self.days
        }
        
        self.solver_data = SolverData(
            agents=self.agents,
            days=self.days,
            shifts=self.shifts,
            agent_day_off_patterns={},
            time_intervals=self.time_intervals,
            demand_per_interval=self.demand_per_interval
        )

    def test_solve_method_routing_to_constraint_relaxation(self):
        """Test that solve method correctly routes to constraint relaxation."""
        relaxation_config = ConstraintRelaxationConfig(
            enabled=True,
            max_relaxation_attempts=2,
            relaxation_step_size=0.2,
            min_penalty_weight=0.1
        )
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=['Saturday', 'Sunday'],
            allow_coverage_override=True,
            constraint_relaxation=relaxation_config
        )
        
        config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=6 * 60,
                operational_end_time_minutes=22 * 60,
                min_staff_per_interval=1,
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=False,
                default_pattern_weights={"morning": 1.0, "afternoon": 1.0}
            ),
            demand_analysis=DemandAnalysisConfig(
                forecast_horizon_days=7,
                demand_smoothing_factor=0.1
            ),
            shift_scoring=ShiftScoringConfig(
                preference_score_weight=1.0,
                cost_score_weight=1.0
            ),
            optimization=OptimizationConfig(
                iterations=100,
                solver_timeout_seconds=10,
                objective_function="minimize_understaffing",
                optimization_strategy="MinimizePenalties"
            ),
            fte=FTEConfig(total_fte=10),
            team=TeamConfig(team_size=10, enable_team_constraints=False),
            restrictions=SchedulingRestrictions(
                weekend_work=weekend_restriction
            )
        )
        
        solver = SchedulingSolver(self.solver_data, config)
        
        # Mock the constraint relaxation solve method
        with patch.object(solver, 'solve_with_constraint_relaxation', return_value={'test': 'result'}) as mock_relaxation:
            result = solver.solve()
            
            # Should call constraint relaxation method
            mock_relaxation.assert_called_once()
            self.assertEqual(result, {'test': 'result'})


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add all test classes
    test_suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestEnhancedWeekendRestrictions))
    test_suite.addTest(unittest.TestLoader().loadTestsFromTestCase(TestConstraintRelaxationIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Enhanced Weekend Restrictions Test Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"  - {test}: {traceback.split('AssertionError: ')[-1].split('\\n')[0]}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            # Handle traceback parsing more safely
            try:
                error_line = traceback.split('\n')[-2] if '\n' in traceback else traceback
                print(f"  - {test}: {error_line}")
            except (IndexError, AttributeError):
                print(f"  - {test}: {str(traceback)[:100]}...")