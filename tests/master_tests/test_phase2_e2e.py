import unittest
import pandas as pd
import os
import sys
import tempfile
import shutil
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from rebuild_src.simulation_service import SimulationService, Scenario
from rebuild_src.data_processor import DataProcessor
from rebuild_src.config_service import ConfigurationService
from rebuild_src.scheduling_solver import SchedulingSolver
from rebuild_src import reporting_service as reporting_service_module


class TestPhase2E2E(unittest.TestCase):

    def setUp(self):
        """Set up for the end-to-end test."""
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        self.output_dir = os.path.join(self.base_dir, 'tests', 'master_tests', 'phase2_e2e_output')
        os.makedirs(self.output_dir, exist_ok=True)

        # Create temporary test data files
        self.temp_dir = tempfile.mkdtemp()
        self._create_test_data_files()

    def tearDown(self):
        """Clean up temporary files."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def _create_test_data_files(self):
        """Create realistic sample data files for testing."""
        
        # Create sample forecast data
        forecast_data = []
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        base_date = datetime(2024, 1, 1)  # Start with a Monday
        
        for day_offset in range(7):  # One week of data
            current_date = base_date + pd.Timedelta(days=day_offset)
            day_name = days[day_offset]
            
            # Create hourly demand data from 6:00 to 22:00 (operational hours)
            for hour in range(6, 23):
                for minute in [0, 15, 30, 45]:  # 15-minute intervals
                    time_str = f"{hour:02d}:{minute:02d}"
                    
                    # Simulate realistic demand patterns
                    if day_name in ['Saturday', 'Sunday']:
                        # Lower weekend demand
                        base_demand = 3
                    else:
                        # Higher weekday demand
                        base_demand = 5
                    
                    # Peak hours (9-11 AM and 2-4 PM)
                    if hour in [9, 10, 14, 15]:
                        demand = base_demand + 3
                    # Lunch hour (12-1 PM)
                    elif hour == 12:
                        demand = base_demand + 2
                    # Early morning and evening
                    elif hour in [6, 7, 21, 22]:
                        demand = max(1, base_demand - 2)
                    else:
                        demand = base_demand
                    
                    forecast_data.append({
                        'Date': current_date.strftime('%Y-%m-%d'),
                        'Time': time_str,
                        'Required': demand,
                        'Value': demand  # For compatibility with existing code
                    })
        
        self.forecast_path = os.path.join(self.temp_dir, 'test_forecast.csv')
        pd.DataFrame(forecast_data).to_csv(self.forecast_path, index=False)
        
        # Create sample FTE data
        fte_data = []
        for i in range(12):  # 12 agents
            agent_id = f'Agent_{i+1}'
            # Assign different day-off patterns
            if i % 3 == 0:
                day_off_pattern = 'Saturday,Sunday'  # Weekend off
            elif i % 3 == 1:
                day_off_pattern = 'Monday,Tuesday'  # Monday-Tuesday off
            else:
                day_off_pattern = 'Wednesday,Thursday'  # Wednesday-Thursday off
            
            fte_data.append({
                'agent_id': agent_id,
                'day_off_pattern': day_off_pattern,
                'Current_FTE': 1  # For compatibility with existing code
            })
        
        self.fte_path = os.path.join(self.temp_dir, 'test_fte.csv')
        pd.DataFrame(fte_data).to_csv(self.fte_path, index=False)

    def test_phase2_end_to_end_workflow(self):
        """
        Tests the entire Phase 2 workflow including SimulationService and ReportingService,
        ensuring comprehensive integration of all Phase 2 components.
        """
        print("Starting Phase 2 End-to-End Test...")
        
        # 1. Initialize services
        config_service = ConfigurationService()
        data_processor = DataProcessor()
        
        # Create simulation service with proper initialization
        simulation_service = SimulationService(
            config_service=config_service,
            data_processor=data_processor,
            scheduling_solver_class=SchedulingSolver,  # Pass the class, not an instance
            base_output_dir=self.output_dir
        )
        
        # 2. Create a realistic test scenario
        test_scenario = Scenario(
            name="Phase2_E2E_Test",
            forecast_data_path=self.forecast_path,
            config_overrides={
                "optimization.solver_timeout_seconds": 30,  # Shorter time for testing
                "constants.min_staff_per_interval": 1,  # Ensure feasible solution
                "constants.shift_length": 480,  # 8-hour shifts
                "fte.total_fte": 12  # Match the number of agents we created
            },
            description="End-to-end test scenario for Phase 2 validation"
        )
        
        # 3. Run the simulation using SimulationService
        print("Running simulation scenario...")
        simulation_results_dir = simulation_service.run_scenario_analysis([test_scenario])
        
        # 4. Verify simulation results
        self.assertTrue(os.path.exists(simulation_results_dir), 
                       "Simulation results directory should exist")
        
        # Find the run directory (should be the only subdirectory)
        run_dirs = [d for d in os.listdir(simulation_results_dir) 
                   if os.path.isdir(os.path.join(simulation_results_dir, d))]
        self.assertEqual(len(run_dirs), 1, "Should have exactly one run directory")
        
        run_dir = os.path.join(simulation_results_dir, run_dirs[0])
        
        # 5. Verify key output files exist
        expected_files = [
            'simulation.log',
            'run_summary.json',
            'config.json',
            'optimized_schedule.csv',
            'metrics.json',
            'scheduling_report.html'
        ]
        
        for expected_file in expected_files:
            file_path = os.path.join(run_dir, expected_file)
            self.assertTrue(os.path.exists(file_path), 
                           f"Expected file {expected_file} should exist in {run_dir}")
            self.assertGreater(os.path.getsize(file_path), 0, 
                              f"File {expected_file} should not be empty")
        
        # 6. Verify visualization files exist
        expected_visualizations = [
            'day_off_distribution.png',
            'staffing_levels_comparison.png',
            'staffing_gap_heatmap.png'
        ]
        
        for viz_file in expected_visualizations:
            viz_path = os.path.join(run_dir, viz_file)
            self.assertTrue(os.path.exists(viz_path), 
                           f"Visualization {viz_file} should exist")
            self.assertGreater(os.path.getsize(viz_path), 0, 
                              f"Visualization {viz_file} should not be empty")
        
        # 7. Load and validate the generated schedule
        schedule_path = os.path.join(run_dir, 'optimized_schedule.csv')
        schedule_df = pd.read_csv(schedule_path)
        
        self.assertFalse(schedule_df.empty, "Generated schedule should not be empty")
        
        # Verify schedule has required columns
        required_columns = ['DayOfWeek', 'StartTime', 'EndTime', 'Assignment']
        for col in required_columns:
            self.assertIn(col, schedule_df.columns, 
                         f"Schedule should contain {col} column")
        
        # Verify schedule contains valid data
        self.assertTrue(len(schedule_df) > 0, "Schedule should have at least one assignment")
        
        # 8. Load and validate metrics
        metrics_path = os.path.join(run_dir, 'metrics.json')
        import json
        with open(metrics_path, 'r') as f:
            metrics = json.load(f)
        
        # Verify key metrics are present
        expected_metrics = [
            'coverage_ratio',
            'total_understaffed_intervals', 
            'total_overstaffed_intervals',
            'total_absolute_gap'
        ]
        
        for metric in expected_metrics:
            self.assertIn(metric, metrics, f"Metrics should contain {metric}")
            self.assertIsInstance(metrics[metric], (int, float), 
                                f"Metric {metric} should be numeric")
        
        # 9. Validate HTML report content
        html_report_path = os.path.join(run_dir, 'scheduling_report.html')
        with open(html_report_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # Check for key HTML elements
        self.assertIn('<title>Scheduling Optimization Report</title>', html_content,
                     "HTML report should have proper title")
        self.assertIn('Coverage Ratio', html_content,
                     "HTML report should contain coverage ratio metric")
        self.assertIn('data:image/png;base64,', html_content,
                     "HTML report should contain embedded visualizations")
        
        # 10. Test ReportingService functions directly
        print("Testing ReportingService functions directly...")
        
        # Load and process the demand data for reporting (needs Day column)
        raw_demand_df = pd.read_csv(self.forecast_path)
        processed_demand_df = data_processor.transform_data(raw_demand_df)
        
        # Test individual reporting functions
        coverage_ratio = reporting_service_module.calculate_coverage_ratio(schedule_df, processed_demand_df)
        self.assertIsInstance(coverage_ratio, float, "Coverage ratio should be a float")
        self.assertGreaterEqual(coverage_ratio, 0, "Coverage ratio should be non-negative")
        
        understaffed = reporting_service_module.calculate_understaffed_intervals(schedule_df, processed_demand_df)
        self.assertIsInstance(understaffed, int, "Understaffed intervals should be an integer")
        self.assertGreaterEqual(understaffed, 0, "Understaffed intervals should be non-negative")
        
        overstaffed = reporting_service_module.calculate_overstaffed_intervals(schedule_df, processed_demand_df)
        self.assertIsInstance(overstaffed, int, "Overstaffed intervals should be an integer")
        self.assertGreaterEqual(overstaffed, 0, "Overstaffed intervals should be non-negative")
        
        total_gap = reporting_service_module.calculate_total_absolute_gap(schedule_df, processed_demand_df)
        self.assertIsInstance(total_gap, int, "Total absolute gap should be an integer")
        self.assertGreaterEqual(total_gap, 0, "Total absolute gap should be non-negative")
        
        day_off_dist = reporting_service_module.calculate_day_off_distribution(schedule_df)
        self.assertIsInstance(day_off_dist, dict, "Day-off distribution should be a dictionary")
        
        # 11. Test comprehensive report generation
        comprehensive_report = reporting_service_module.generate_report(schedule_df, processed_demand_df)
        self.assertIsInstance(comprehensive_report, dict, "Comprehensive report should be a dictionary")
        
        for metric in expected_metrics + ['day_off_distribution']:
            self.assertIn(metric, comprehensive_report, 
                         f"Comprehensive report should contain {metric}")
        
        print("Phase 2 End-to-End Test completed successfully!")
        print(f"Test results saved in: {run_dir}")
        
        # Print summary of results for verification
        print("\n=== Test Results Summary ===")
        print(f"Schedule entries: {len(schedule_df)}")
        print(f"Coverage ratio: {coverage_ratio:.2%}")
        print(f"Understaffed intervals: {understaffed}")
        print(f"Overstaffed intervals: {overstaffed}")
        print(f"Total absolute gap: {total_gap}")
        print(f"Day-off patterns: {len(day_off_dist)}")
        print("============================")


if __name__ == '__main__':
    unittest.main()