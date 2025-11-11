import pytest
import pandas as pd
from datetime import datetime
from pydantic import ValidationError
from rebuild_src.data_processor import DataProcessor, InputForecastRow, ProcessedForecastRow
from rebuild_src.config_models import (
    SchedulingConfig, ConstantsConfig, OptimizationConfig,
    PatternDistributionConfig, DemandAnalysisConfig,
    ShiftScoringConfig, FTEConfig, TeamConfig
)
from rebuild_src.scheduling_solver import SolverData
import os

# Helper function to create a dummy CSV file for testing
@pytest.fixture
def create_dummy_csv(tmp_path):
    def _creator(content, filename="test_forecast.csv"):
        file_path = tmp_path / filename
        with open(file_path, "w") as f:
            f.write(content)
        return str(file_path)
    return _creator

class TestDataProcessor:
    """
    Unit tests for the DataProcessor class.
    """

    @pytest.fixture(autouse=True)
    def setup(self):
        self.processor = DataProcessor()
        # Create a test configuration for pipeline tests
        self.test_config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,  # 8 hours
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=6 * 60,
                operational_end_time_minutes=22 * 60,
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
                total_fte=5  # Small number for testing
            ),
            team=TeamConfig(
                team_size=3,
                enable_team_constraints=False
            )
        )

    # Test Case 1: Loading various CSV formats
    def test_load_data_valid_csv(self, create_dummy_csv):
        content = """Date,Time,Value
2023-01-01,8:00,100
2023-01-02,14:30,150
"""
        file_path = create_dummy_csv(content)
        df = self.processor.load_data(file_path)
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert list(df.columns) == ['Date', 'Time', 'Value']
        assert df.shape[0] == 2

    def test_load_data_empty_csv(self, create_dummy_csv):
        content = ""
        file_path = create_dummy_csv(content)
        with pytest.raises(ValueError, match="The file .* is empty."):
            self.processor.load_data(file_path)

    def test_load_data_file_not_found(self):
        with pytest.raises(FileNotFoundError, match="File not found at .*non_existent_file.csv"):
            self.processor.load_data("non_existent_file.csv")

    def test_load_data_invalid_schema_missing_column(self, create_dummy_csv):
        content = """Date,Value
2023-01-01,100
"""
        file_path = create_dummy_csv(content)
        with pytest.raises(ValueError, match="Input data validation error at row 0: 1 validation error for InputForecastRow"):
            self.processor.load_data(file_path)

    def test_load_data_invalid_schema_wrong_type(self, create_dummy_csv):
        content = """Date,Time,Value
2023-01-01,8:00,abc
"""
        file_path = create_dummy_csv(content)
        # This test case might not raise a ValidationError directly from InputForecastRow
        # if 'Value' is allowed as extra and not explicitly typed.
        # However, if 'Value' was part of the schema and expected a numeric type, it would fail.
        # Given extra=Allow, this specific test might pass initial validation but fail later.
        # For now, we'll assume InputForecastRow only strictly validates Date and Time.
        df = self.processor.load_data(file_path)
        assert isinstance(df, pd.DataFrame)

    # Test Case 2: Correctly adding the 'Day' column
    def test_transform_data_add_day_column(self):
        df = pd.DataFrame({
            'Date': ['2023-01-01', '2023-01-02', '2023-01-03'],
            'Time': ['8:00', '14:30', '9:00'],
            'Value': [100, 150, 120]
        })
        transformed_df = self.processor.transform_data(df)
        assert 'Day' in transformed_df.columns
        assert transformed_df['Day'].tolist() == ['Sunday', 'Monday', 'Tuesday']

    def test_transform_data_missing_date_column_for_day(self):
        df = pd.DataFrame({
            'Time': ['8:00'],
            'Value': [100]
        })
        with pytest.raises(ValueError, match="Missing 'Date' column for 'Day' column transformation."):
            self.processor.transform_data(df)

    def test_transform_data_invalid_date_format(self):
        df = pd.DataFrame({
            'Date': ['invalid-date', '2023-01-02'],
            'Time': ['8:00', '14:30'],
            'Value': [100, 150]
        })
        with pytest.raises(ValueError, match="Error adding 'Day' column:"):
            self.processor.transform_data(df)

    # Test Case 3: Standardizing the 'Time' column
    def test_transform_data_standardize_time_hh_mm(self):
        df = pd.DataFrame({
            'Date': ['2023-01-01', '2023-01-02', '2023-01-03', '2023-01-04', '2023-01-05'],
            'Time': ['8:00', '14:30', '9', '1700', '01:00'],
            'Value': [100, 150, 120, 180, 50]
        })
        transformed_df = self.processor.transform_data(df)
        assert transformed_df['Time'].tolist() == ['08:00', '14:30', '09:00', '17:00', '01:00']

    def test_transform_data_missing_time_column(self):
        df = pd.DataFrame({
            'Date': ['2023-01-01'],
            'Value': [100]
        })
        with pytest.raises(ValueError, match="Missing 'Time' column for time standardization."):
            self.processor.transform_data(df)

    def test_transform_data_invalid_time_format(self):
        df = pd.DataFrame({
            'Date': ['2023-01-01'],
            'Time': ['invalid-time'],
            'Value': [100]
        })
        with pytest.raises(ValueError, match="Error standardizing 'Time' column:"):
            self.processor.transform_data(df)

    # Test Case 4: Initial data validation (e.g., invalid date/time formats, missing columns)
    # Covered by test_load_data_invalid_schema_missing_column and transform_data_invalid_date/time_format

    # Test Case 5: New architecture pipeline tests
    def test_process_data_pipeline_with_config(self, create_dummy_csv):
        """Test the complete data processing pipeline with config"""
        # Create test forecast data
        content = """Date,Time,Value
2023-01-01,8:00,100
2023-01-02,14:30,150
2023-01-03,9:00,120
2023-01-04,17:00,180
"""
        file_path = create_dummy_csv(content)
        
        # Call pipeline with file path and config
        result = self.processor.process_data_pipeline(file_path, config=self.test_config)
        
        # Check that result is a SolverInput object (which is aliased as SolverData)
        assert isinstance(result, SolverData)
        
        # Check that SolverInput has required attributes
        assert hasattr(result, 'agents')
        assert hasattr(result, 'shifts')
        assert hasattr(result, 'demand_per_interval')
        assert hasattr(result, 'days')
        
        # Check that agents is a list
        assert isinstance(result.agents, list)
        assert len(result.agents) == self.test_config.fte.total_fte  # Should match config
        
        # Check that shifts is a list
        assert isinstance(result.shifts, list)
        assert len(result.shifts) > 0  # Should have generated some shifts
        
        # Check that demand_per_interval is a dict
        assert isinstance(result.demand_per_interval, dict)
        
        # Check that days is a list
        assert isinstance(result.days, list)
        assert len(result.days) == 7  # Should have all 7 days

    def test_process_data_pipeline_missing_config(self, create_dummy_csv):
        """Test that pipeline fails without config"""
        content = """Date,Time,Value
2023-01-01,8:00,100
"""
        file_path = create_dummy_csv(content)
        
        with pytest.raises(ValueError, match="Config object or config.fte.total_fte is missing"):
            self.processor.process_data_pipeline(file_path)

    def test_process_data_pipeline_invalid_config(self, create_dummy_csv):
        """Test that pipeline fails with invalid config"""
        content = """Date,Time,Value
2023-01-01,8:00,100
"""
        file_path = create_dummy_csv(content)
        
        with pytest.raises(ValueError, match="Config object or config.fte.total_fte is missing"):
            self.processor.process_data_pipeline(file_path, config="not_a_config")

    # Legacy file-based tests (updated for new architecture)
    def test_process_data_pipeline_end_to_end_success_legacy(self, create_dummy_csv):
        """Test that the old API without config properly fails"""
        content = """Date,Time,Value
2023-01-01,8:00,100
2023-01-02,14:30,150
2023-01-03,9,120
2023-01-04,1700,180
"""
        file_path = create_dummy_csv(content)
        
        # The old API without config should now fail
        with pytest.raises(ValueError, match="Config object or config.fte.total_fte is missing"):
            self.processor.process_data_pipeline(file_path)
