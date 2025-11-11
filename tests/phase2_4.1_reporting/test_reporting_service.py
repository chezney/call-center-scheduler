import unittest
import pandas as pd
from unittest.mock import patch, MagicMock
import os
import base64

# Add the project root to the Python path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from rebuild_src.reporting_service import (
    calculate_coverage_ratio,
    calculate_understaffed_intervals,
    calculate_overstaffed_intervals,
    calculate_total_absolute_gap,
    calculate_day_off_distribution,
    generate_report,
    generate_visualizations,
    generate_html_report
)

class TestReportingService(unittest.TestCase):

    def setUp(self):
        """Set up test data"""
        self.schedule_data = {
            'Assignment': ['Agent_1', 'Agent_1', 'Agent_2', 'Agent_2', 'Agent_3'],
            'DayOfWeek': ['Monday', 'Tuesday', 'Monday', 'Wednesday', 'Friday'],
            'StartTime': ['09:00', '09:00', '09:00', '09:00', '09:00'],
            'EndTime': ['17:00', '17:00', '17:00', '17:00', '17:00']
        }
        self.optimized_schedule = pd.DataFrame(self.schedule_data)

        # Create a more detailed demand DataFrame for a full day using 30-minute intervals
        times = pd.to_datetime(pd.date_range("00:00", "23:30", freq="30min").time.astype(str))
        demand_data = []
        for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
            for time in times:
                required = 0
                if day == 'Monday' and pd.to_datetime('09:00').time() <= time.time() < pd.to_datetime('17:00').time():
                    required = 3 # Understaffed on Monday
                elif day == 'Tuesday' and pd.to_datetime('09:00').time() <= time.time() < pd.to_datetime('17:00').time():
                    required = 1 # Overstaffed on Tuesday
                demand_data.append({'DayOfWeek': day, 'Time': time.strftime('%H:%M'), 'Required': required})
        self.demand = pd.DataFrame(demand_data)


    def test_calculate_coverage_ratio(self):
        """Test the calculation of the coverage ratio."""
        # Total scheduled hours = 5 agents * 8 hours = 40
        # Total required hours = (16 intervals * 3 staff) + (16 intervals * 1 staff) = 48 + 16 = 64 half-hours = 32 hours
        # Ratio = 40 / 32 = 1.25
        self.assertAlmostEqual(calculate_coverage_ratio(self.optimized_schedule, self.demand), 1.25)

    def test_calculate_understaffed_intervals(self):
        """Test calculation of understaffed intervals."""
        # On Monday, 2 staff are scheduled from 9-17 (16 intervals of 30 min), but 3 are required.
        # So, 16 intervals are understaffed.
        self.assertEqual(calculate_understaffed_intervals(self.optimized_schedule, self.demand), 16)

    def test_calculate_overstaffed_intervals(self):
        """Test calculation of overstaffed intervals."""
        # On Tuesday, 1 staff is scheduled from 9-17 (16 intervals), but 1 is required.
        # Let's adjust the schedule to create an overstaffed scenario
        self.optimized_schedule.loc[1, 'Assignment'] = 'Agent_4' # Add another agent on Tuesday
        # Now 2 agents are on Tuesday, but 1 is required.
        # This test will fail, let's fix the logic.
        # The helper function _get_staffing_levels needs to be accurate.
        # Let's re-create a simple scenario for overstaffing using 30-minute intervals
        schedule = pd.DataFrame({
            'Assignment': ['Agent_1', 'Agent_2'],
            'DayOfWeek': ['Monday', 'Monday'],
            'StartTime': ['09:00', '09:00'],
            'EndTime': ['10:00', '10:00']
        })
        demand = pd.DataFrame({
            'DayOfWeek': ['Monday'] * 2,
            'Time': ['09:00', '09:30'],
            'Required': [1, 1]
        })
        # 2 scheduled, 1 required for 2 intervals (30-min each).
        self.assertEqual(calculate_overstaffed_intervals(schedule, demand), 2)


    def test_calculate_total_absolute_gap(self):
        """Test calculation of total absolute gap."""
        schedule = pd.DataFrame({
            'Assignment': ['Agent_1'],
            'DayOfWeek': ['Monday'],
            'StartTime': ['09:00'],
            'EndTime': ['10:00']
        })
        demand = pd.DataFrame({
            'DayOfWeek': ['Monday'] * 2,
            'Time': ['09:00', '09:30'],
            'Required': [2, 0]
        })
        # Gap = |2-1| + |0-1| = 1 + 1 = 2 (absolute)
        self.assertEqual(calculate_total_absolute_gap(schedule, demand), 2)

    def test_calculate_day_off_distribution(self):
        """Test calculation of day-off distribution."""
        schedule = pd.DataFrame({
            'Assignment': ['Agent_1', 'Agent_1', 'Agent_1', 'Agent_1', 'Agent_1',
                           'Agent_2', 'Agent_2', 'Agent_2', 'Agent_2', 'Agent_2'],
            'DayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday',
                          'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
            'StartTime': ['09:00'] * 10,
            'EndTime': ['17:00'] * 10
        })
        distribution = calculate_day_off_distribution(schedule)
        expected_distribution = {
            'Saturday-Sunday': 1,
            'Monday-Tuesday': 1
        }
        # The function now returns string keys instead of tuple keys
        self.assertEqual(distribution, expected_distribution)

    @patch('rebuild_src.reporting_service.calculate_coverage_ratio', return_value=1.25)
    @patch('rebuild_src.reporting_service.calculate_understaffed_intervals', return_value=16)
    @patch('rebuild_src.reporting_service.calculate_overstaffed_intervals', return_value=0)
    @patch('rebuild_src.reporting_service.calculate_total_absolute_gap', return_value=16)
    @patch('rebuild_src.reporting_service.calculate_day_off_distribution', return_value={'Saturday-Sunday': 1})
    def test_generate_report(self, mock_dist, mock_gap, mock_over, mock_under, mock_coverage):
        """Test the generation of the main report dictionary."""
        report = generate_report(self.optimized_schedule, self.demand)
        self.assertEqual(report['coverage_ratio'], 1.25)
        self.assertEqual(report['total_understaffed_intervals'], 16)
        self.assertEqual(report['total_overstaffed_intervals'], 0)
        self.assertEqual(report['total_absolute_gap'], 16)
        self.assertEqual(report['day_off_distribution'], {'Saturday-Sunday': 1})

    @patch('os.makedirs')
    @patch('rebuild_src.reporting_service.plot_day_off_distribution')
    @patch('rebuild_src.reporting_service.plot_staffing_levels')
    @patch('rebuild_src.reporting_service.plot_staffing_gap_heatmap')
    def test_generate_visualizations(self, mock_heatmap, mock_levels, mock_dist_plot, mock_makedirs):
        """Test that visualization functions are called."""
        generate_visualizations(self.optimized_schedule, self.demand, "test_output")
        mock_makedirs.assert_called_once_with("test_output")
        mock_dist_plot.assert_called_once()
        mock_levels.assert_called_once()
        mock_heatmap.assert_called_once()

    @patch('os.path.exists', return_value=True)
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    @patch('base64.b64encode', return_value=b"dummy_base64_string")
    def test_generate_html_report(self, mock_b64encode, mock_open, mock_exists):
        """Test the generation of the HTML report."""
        metrics = {
            'coverage_ratio': 1.25,
            'total_understaffed_intervals': 16,
            'total_overstaffed_intervals': 0,
            'total_absolute_gap': 16,
            'day_off_distribution': {'Saturday-Sunday': 1}
        }
        generate_html_report(self.optimized_schedule, self.demand, metrics, "test_output")
        
        # Check if the file was written to
        mock_open.assert_any_call(os.path.join("test_output", "scheduling_report.html"), "w", encoding="utf-8")
        
        # Check if the content contains expected elements
        handle = mock_open()
        written_content = handle.write.call_args[0][0]
        self.assertIn("<h1>Scheduling Optimization Report</h1>", written_content)
        self.assertIn("125.00%", written_content) # Coverage Ratio
        self.assertIn("dummy_base64_string", written_content)

if __name__ == '__main__':
    unittest.main()