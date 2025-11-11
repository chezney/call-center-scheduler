import unittest
import pandas as pd
import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from rebuild_src.data_processor import DataProcessor
from rebuild_src.config_service import ConfigurationService
from rebuild_src.scheduling_solver import SchedulingSolver
from rebuild_src.config_models import (
    SchedulingConfig, ConstantsConfig, OptimizationConfig,
    PatternDistributionConfig, DemandAnalysisConfig,
    ShiftScoringConfig, FTEConfig, TeamConfig
)

class TestPhase1E2E(unittest.TestCase):

    def setUp(self):
        """Set up for the end-to-end test."""
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        self.output_dir = os.path.join(self.base_dir, 'outputs', 'test_e2e')
        os.makedirs(self.output_dir, exist_ok=True)

        # Create test forecast data if it doesn't exist
        self.forecast_path = os.path.join(self.base_dir, 'tests', 'phase1_3.3_scheduling_engine', 'dummy_forecast.csv')
        self._create_test_forecast_if_needed()

    def _create_test_forecast_if_needed(self):
        """Create a minimal test forecast file if it doesn't exist."""
        if not os.path.exists(self.forecast_path):
            os.makedirs(os.path.dirname(self.forecast_path), exist_ok=True)
            
            # Create minimal test data
            test_data = {
                'Date': ['2023-01-01', '2023-01-01', '2023-01-02', '2023-01-02'],
                'Time': ['08:00', '14:00', '08:00', '14:00'],
                'Value': [5, 8, 6, 7]
            }
            test_df = pd.DataFrame(test_data)
            test_df.to_csv(self.forecast_path, index=False)

    def test_phase1_end_to_end_workflow(self):
        """
        Tests the entire Phase 1 workflow from data loading to schedule generation,
        using the new enhanced solver architecture.
        """
        # 1. Create a proper configuration with required fte and team fields
        config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,  # 8 hours in minutes
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=6 * 60,  # 6 AM
                operational_end_time_minutes=22 * 60,   # 10 PM
                min_staff_per_interval=1,
                start_of_week="Sunday"
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=True,
                default_pattern_weights={"morning": 0.4, "afternoon": 0.4, "night": 0.2}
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
                iterations=50,
                solver_timeout_seconds=60,
                objective_function="minimize_understaffing",
                overstaffing_penalty=1.0,
                optimization_strategy="PrioritizeCoverageThenSmooth",
                smoothing_penalty_weight=0.5
            ),
            fte=FTEConfig(
                total_fte=10  # Test with 10 agents
            ),
            team=TeamConfig(
                team_size=5,
                enable_team_constraints=False
            )
        )
        
        self.assertIsInstance(config, SchedulingConfig)
        self.assertEqual(config.fte.total_fte, 10)
        self.assertEqual(config.team.team_size, 5)

        # 2. Process data using the new data processor pipeline
        data_processor = DataProcessor()
        solver_input = data_processor.process_data_pipeline(
            forecast_path=self.forecast_path,
            config=config
        )
        
        # Verify the solver input has the expected structure
        self.assertEqual(len(solver_input.agents), 10)
        self.assertGreater(len(solver_input.shifts), 0)
        self.assertGreater(len(solver_input.days), 0)
        self.assertIsInstance(solver_input.demand_per_interval, dict)

        # 3. Run the enhanced scheduling solver
        solver = SchedulingSolver(solver_input, config)
        solution = solver.solve()

        # 4. Verify the solution structure matches new architecture
        self.assertIsNotNone(solution, "The solver should find a feasible solution.")
        self.assertIn("solution", solution)
        self.assertIn("metrics", solution)
        
        # Verify metrics include the new optimization strategy
        metrics = solution["metrics"]
        self.assertIn("optimization_strategy", metrics)
        self.assertEqual(metrics["optimization_strategy"], "PrioritizeCoverageThenSmooth")
        
        # Verify solution structure
        schedule_data = solution["solution"]
        self.assertIsInstance(schedule_data, list)
        self.assertGreater(len(schedule_data), 0)
        
        # Verify each schedule entry has the expected fields
        for entry in schedule_data:
            self.assertIn("DayOfWeek", entry)
            self.assertIn("StartTime", entry)
            self.assertIn("EndTime", entry)
            self.assertIn("Assignment", entry)

        # 5. Save and verify output
        schedule_df = pd.DataFrame(schedule_data)
        output_file_path = os.path.join(self.output_dir, 'enhanced_schedule.csv')
        schedule_df.to_csv(output_file_path, index=False)

        self.assertTrue(os.path.exists(output_file_path))
        self.assertGreater(os.path.getsize(output_file_path), 0)
        
        # Verify the schedule has assignments for our test agents
        assigned_agents = schedule_df['Assignment'].unique()
        self.assertGreater(len(assigned_agents), 0)
        
        print(f"✓ Phase 1 E2E test completed successfully")
        print(f"✓ Generated schedule with {len(schedule_data)} assignments")
        print(f"✓ Used optimization strategy: {metrics['optimization_strategy']}")
        print(f"✓ Total understaffing: {metrics.get('total_understaffing', 'N/A')}")
        print(f"✓ Total overstaffing: {metrics.get('total_overstaffing', 'N/A')}")

if __name__ == '__main__':
    unittest.main()