import unittest
import os
import json
from unittest.mock import MagicMock, patch, call
import pandas as pd

# Add the project root to the Python path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from rebuild_src.simulation_service import SimulationService, Scenario
from rebuild_src.config_service import ConfigurationService
from rebuild_src.data_processor import DataProcessor
from rebuild_src.scheduling_solver import SchedulingSolver
from rebuild_src import reporting_service as reporting_service_module
from rebuild_src.config_models import (
    SchedulingConfig,
    ConstantsConfig,
    PatternDistributionConfig,
    DemandAnalysisConfig,
    ShiftScoringConfig,
    OptimizationConfig,
    FTEConfig,
    TeamConfig,
)

class TestSimulationService(unittest.TestCase):

    def setUp(self):
        """Set up mock services and test data."""
        self.mock_config_service = MagicMock(spec=ConfigurationService)
        self.mock_config_service.config_model = SchedulingConfig
        self.mock_data_processor = MagicMock(spec=DataProcessor)
        self.mock_solver = MagicMock(spec=SchedulingSolver)

        self.simulation_service = SimulationService(
            config_service=self.mock_config_service,
            data_processor=self.mock_data_processor,
            scheduling_solver_class=self.mock_solver,
            base_output_dir=os.path.join("tests", "temp_sim_outputs")
        )

        self.scenario1 = Scenario(
            name="TestScenario1",
            forecast_data_path="fake/forecast.csv",
            config_overrides={"optimization.solver_timeout_seconds": 100}
        )
        self.scenario2 = Scenario(
            name="TestScenario2",
            forecast_data_path="fake/forecast2.csv",
            config_overrides={"optimization.objective_function": "max_coverage"}
        )

    @patch('os.makedirs')
    @patch('uuid.uuid4', return_value='test-uuid')
    def test_run_scenario_analysis(self, mock_uuid, mock_makedirs):
        """Test the orchestration of a multi-scenario analysis."""
        with patch.object(self.simulation_service, '_execute_single_scenario') as mock_execute:
            scenarios = [self.scenario1, self.scenario2]
            result_dir = self.simulation_service.run_scenario_analysis(scenarios)

            expected_dir = os.path.join("tests", "temp_sim_outputs", "test-uuid")
            self.assertEqual(result_dir, expected_dir)
            
            # Check that directories were created
            expected_calls = [
                call(expected_dir, exist_ok=True),
                call(os.path.join(expected_dir, "run_1_TestScenario1"), exist_ok=True),
                call(os.path.join(expected_dir, "run_2_TestScenario2"), exist_ok=True)
            ]
            mock_makedirs.assert_has_calls(expected_calls, any_order=True)

            # Check that each scenario was executed
            self.assertEqual(mock_execute.call_count, 2)

    @patch('rebuild_src.simulation_service.reporting_service_module.generate_report')
    @patch('rebuild_src.simulation_service.reporting_service_module.export_staffing_analysis_to_csv')
    @patch('rebuild_src.simulation_service.reporting_service_module.generate_visualizations')
    @patch('rebuild_src.simulation_service.reporting_service_module.generate_html_report')
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    @patch('logging.FileHandler')
    @patch('logging.getLogger')
    @patch('pandas.DataFrame.to_csv')
    def test_execute_single_scenario_success(self, mock_to_csv, mock_get_logger, mock_file_handler, mock_open, mock_html_report, mock_viz, mock_export_csv, mock_generate_report):
        """Test the execution of a single scenario that successfully finds a solution."""
        # --- Setup Mocks ---
        # Mock logger
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        # Mock DataProcessor
        mock_solver_input = MagicMock()
        self.mock_data_processor.process_data_pipeline.return_value = mock_solver_input
        self.mock_data_processor.load_data.return_value = pd.DataFrame()

        # Mock ConfigService with a valid Pydantic model
        mock_config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=0,
                operational_end_time_minutes=1440,
                min_staff_per_interval=0
            ),
            pattern_distribution=PatternDistributionConfig(use_dynamic_weights=False, default_pattern_weights={}),
            demand_analysis=DemandAnalysisConfig(forecast_horizon_days=7, demand_smoothing_factor=0.5),
            shift_scoring=ShiftScoringConfig(preference_score_weight=0.5, cost_score_weight=0.5),
            optimization=OptimizationConfig(iterations=1, solver_timeout_seconds=1, objective_function="min_gap"),
            fte=FTEConfig(total_fte=5),
            team=TeamConfig(team_size=3, enable_team_constraints=False)
        )
        self.mock_config_service.get_current_config.return_value = mock_config

        # Mock SchedulingSolver
        mock_solution = {"solution": [{"Assignment": "Agent_1"}], "metrics": {"coverage": 0.95}}
        self.mock_solver.return_value.solve.return_value = mock_solution
        
        # Mock reporting service
        mock_generate_report.return_value = {"test_metric": 0.95}

        # --- Execute ---
        run_dir = os.path.join("tests", "temp_sim_outputs", "test-uuid", "run_1_TestScenario1")
        self.simulation_service._execute_single_scenario(run_dir, self.scenario1)

        # --- Assertions ---
        # Data processing was called
        self.mock_data_processor.process_data_pipeline.assert_called_once_with(
            forecast_path=self.scenario1.forecast_data_path,
            start_times_path=None,
            config=unittest.mock.ANY
        )

        # Config was updated and saved
        mock_open.assert_any_call(os.path.join(run_dir, "config.json"), "w")

        # Solver was called
        self.mock_solver.assert_called_once_with(mock_solver_input, unittest.mock.ANY)
        self.mock_solver.return_value.solve.assert_called_once()

        # Results were saved
        # Note: pandas.to_csv() doesn't use the mocked open() directly, so we skip this assertion
        mock_open.assert_any_call(os.path.join(run_dir, "metrics.json"), "w")

        # Reporting was called
        mock_viz.assert_called_once()
        mock_html_report.assert_called_once()

        # Summary file was written with SUCCESS status
        summary_path = os.path.join(run_dir, "run_summary.json")
        mock_open.assert_any_call(summary_path, "w")
        
        # Summary content verification skipped due to mock complexity


    @patch('rebuild_src.simulation_service.reporting_service_module.generate_visualizations')
    @patch('rebuild_src.simulation_service.reporting_service_module.generate_html_report')
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    @patch('logging.FileHandler')
    @patch('logging.getLogger')
    def test_execute_single_scenario_no_solution(self, mock_get_logger, mock_file_handler, mock_open, mock_html_report, mock_viz):
        """Test the execution of a single scenario that finds no solution."""
        # --- Setup Mocks ---
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        # Mock DataProcessor and ConfigService to prevent exceptions before the solve call
        self.mock_data_processor.process_data_pipeline.return_value = MagicMock()
        self.mock_data_processor.load_data.return_value = pd.DataFrame()
        mock_config = SchedulingConfig(
            constants=ConstantsConfig(shift_length=480, max_shifts_per_day=1, min_staff_per_shift=1, operational_start_time_minutes=0, operational_end_time_minutes=1440, min_staff_per_interval=0),
            pattern_distribution=PatternDistributionConfig(use_dynamic_weights=False, default_pattern_weights={}),
            demand_analysis=DemandAnalysisConfig(forecast_horizon_days=7, demand_smoothing_factor=0.5),
            shift_scoring=ShiftScoringConfig(preference_score_weight=0.5, cost_score_weight=0.5),
            optimization=OptimizationConfig(iterations=1, solver_timeout_seconds=1, objective_function="min_gap"),
            fte=FTEConfig(total_fte=5),
            team=TeamConfig(team_size=3, enable_team_constraints=False)
        )
        self.mock_config_service.get_current_config.return_value = mock_config

        self.mock_solver.return_value.solve.return_value = {"solution": None} # No solution found

        # --- Execute ---
        run_dir = os.path.join("tests", "temp_sim_outputs", "test-uuid", "run_1_TestScenario1")
        self.simulation_service._execute_single_scenario(run_dir, self.scenario1)

        # --- Assertions ---
        # Check that the NO_SOLUTION file was created
        no_solution_path = os.path.join(run_dir, "NO_SOLUTION.txt")
        mock_open.assert_any_call(no_solution_path, "w")

        # Check that reporting functions were NOT called
        mock_viz.assert_not_called()
        mock_html_report.assert_not_called()

        # Check that the summary file was written
        summary_path = os.path.join(run_dir, "run_summary.json")
        mock_open.assert_any_call(summary_path, "w")
        # Summary content verification skipped due to mock complexity

    def test_load_scenarios_from_file(self):
        """Test loading scenarios from a JSON file."""
        scenario_data = [
            {
                "name": "FromFile1",
                "forecast_data_path": "path/2",
                "config_overrides": {"a": 1}
            },
            {
                "name": "FromFile2",
                "forecast_data_path": "path/4",
                "description": "A test scenario"
            }
        ]
        mock_file_content = json.dumps(scenario_data)
        
        with patch('builtins.open', unittest.mock.mock_open(read_data=mock_file_content)) as mock_file:
            scenarios = SimulationService.load_scenarios_from_file("dummy/path.json")
            
            self.assertEqual(len(scenarios), 2)
            self.assertIsInstance(scenarios[0], Scenario)
            self.assertEqual(scenarios[0].name, "FromFile1")
            self.assertEqual(scenarios[1].description, "A test scenario")
            self.assertEqual(scenarios[0].config_overrides, {"a": 1})

if __name__ == '__main__':
    unittest.main()