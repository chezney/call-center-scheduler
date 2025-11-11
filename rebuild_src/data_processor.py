import pandas as pd
from datetime import datetime
from pydantic import BaseModel, Field, ValidationError
from typing import List, Dict, Any, Optional
from rebuild_src.scheduling_solver import SolverData as SolverInput, Shift

# 1. Define Pydantic Schemas for Data Validation

class InputForecastRow(BaseModel):
    """Schema for a single row of raw input forecast data."""
    Date: str = Field(..., description="Date of the forecast (e.g., '2023-01-01')")
    Time: str = Field(..., description="Time of the forecast (e.g., '8:00', '14:30')")
    # Add other expected columns from the raw forecast data if known, or use extra=Allow
    # For now, we'll allow extra fields as the exact schema for '...' is not fully defined.
    class Config:
        extra = "allow"

class ProcessedForecastRow(BaseModel):
    """Schema for a single row of processed forecast data."""
    Date: str = Field(..., description="Original date of the forecast (e.g., '2023-01-01')")
    Time: str = Field(..., description="Formatted time (HH:MM) (e.g., '08:00', '14:30')")
    Day: str = Field(..., description="Full name of the day of the week (e.g., 'Monday', 'Tuesday')")
    class Config:
        extra = "allow"

class OptimizedScheduleRow(BaseModel):
    """Schema for a single row of the optimized schedule output."""
    DayOfWeek: str = Field(..., description="Day of the week (e.g., 'Monday', 'Tuesday')")
    StartTime: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="Start time of the assignment in HH:MM format")
    EndTime: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="End time of the assignment in HH:MM format")
    Assignment: str = Field(..., description="Identifier for the assigned resource (e.g., 'FTE_1', 'Employee_A')")

class OptimizedSchedule(BaseModel):
    """Schema for the complete optimized schedule, a list of OptimizedScheduleRow."""
    schedule: List[OptimizedScheduleRow]

class DataProcessor:
    """
    Handles all data loading, transformation, and initial data validation for the Scheduler Program.
    """

    def __init__(self):
        pass

    def load_data(self, file_path: str, validate_forecast: bool = True) -> pd.DataFrame:
        """
        Loads data from a CSV file into a pandas DataFrame.
        Optionally performs initial validation against InputForecastRow schema.
        """
        print(f"Loading data from {file_path}...")
        try:
            df = pd.read_csv(file_path)
            # Validate each row against the input schema only if requested
            if validate_forecast:
                for index, row in df.iterrows():
                    try:
                        InputForecastRow(**row.to_dict())
                    except ValidationError as e:
                        raise ValueError(f"Input data validation error at row {index}: {e}") from e
                print("Initial input data validation successful.")
            else:
                print("Data loaded without forecast validation.")
            if df.empty: # Added check for empty DataFrame after loading
                raise pd.errors.EmptyDataError(f"Error: The file {file_path} is empty or contains only headers.")
            return df
        except FileNotFoundError:
            raise FileNotFoundError(f"Error: File not found at {file_path}")
        except pd.errors.EmptyDataError:
            raise pd.errors.EmptyDataError(f"Error: The file {file_path} is empty.")
        except pd.errors.ParserError as e:
            raise ValueError(f"Error parsing CSV file {file_path}: {e}")
        except ValueError as e: # Catch specific ValueError from validation and re-raise
            raise e
        except Exception as e:
            raise Exception(f"An unexpected error occurred during data loading: {e}") from e

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transforms the DataFrame by adding a 'Day' column and standardizing the 'Time' column.
        This incorporates functionality from the old add_day_column.py.
        """
        print("Starting data transformation...")
        transformed_df = df.copy()

        # 1. Add 'Day' column
        if 'Date' not in transformed_df.columns:
            raise ValueError("Missing 'Date' column for 'Day' column transformation.")
        
        try:
            transformed_df['Date'] = pd.to_datetime(transformed_df['Date'])
            transformed_df['Day'] = transformed_df['Date'].dt.day_name()
            print("Day column added.")
        except Exception as e:
            raise ValueError(f"Error adding 'Day' column: {e}")

        # 2. Standardize 'Time' column to HH:MM
        if 'Time' not in transformed_df.columns:
            raise ValueError("Missing 'Time' column for time standardization.")

        try:
            # Ensure 'Time' column is string type before processing
            transformed_df['Time'] = transformed_df['Time'].astype(str)
            # Use a more robust method for time formatting to handle various input formats
            # and ensure leading zeros for hours.
            transformed_df['Time'] = transformed_df['Time'].apply(
                lambda x: datetime.strptime(x, '%H:%M').strftime('%H:%M') if ':' in x else 
                          datetime.strptime(x, '%H').strftime('%H:%M') if len(x) <= 2 else
                          datetime.strptime(x, '%H%M').strftime('%H:%M') # Handles cases like '800' for 08:00
            )
            print("Time column standardized to HH:MM.")
        except Exception as e:
            raise ValueError(f"Error standardizing 'Time' column: {e}")
        
        print("Data transformation complete.")
        return transformed_df

    def validate_processed_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validates the transformed DataFrame against the ProcessedForecastRow schema.
        """
        print("Validating processed data...")
        try:
            for index, row in df.iterrows():
                try:
                    # Convert 'Date' back to string for Pydantic validation
                    row_dict = row.to_dict()
                    if 'Date' in row_dict and isinstance(row_dict['Date'], pd.Timestamp):
                        row_dict['Date'] = row_dict['Date'].strftime('%Y-%m-%d')
                    ProcessedForecastRow(**row_dict)
                except ValidationError as e:
                    raise ValueError(f"Processed data validation error at row {index}: {e}") from e
            print("Processed data validation successful.")
            return df
        except ValueError as e: # Catch specific ValueError from validation and re-raise
            raise e
        except Exception as e:
            raise Exception(f"An unexpected error occurred during processed data validation: {e}") from e

    def process_data_pipeline(self, forecast_path: str,
                            start_times_path: str = None, config: Any = None) -> SolverInput:
        """
        Runs the full data processing pipeline and returns a SolverInput object.
        Can handle both individual agent data and aggregate FTE count with additional parameters.
        """
        print(f"Starting full data processing pipeline for {forecast_path}...")
        
        # Load and process forecast data
        raw_forecast_df = self.load_data(forecast_path)
        processed_forecast_df = self.transform_data(raw_forecast_df)
        validated_forecast_df = self.validate_processed_data(processed_forecast_df)

        # Use total_fte from config
        if not config or not hasattr(config, 'fte') or not hasattr(config.fte, 'total_fte'):
            raise ValueError("Config object or config.fte.total_fte is missing, cannot determine total FTE.")
        
        total_fte = config.fte.total_fte
        print(f"Generating {total_fte} synthetic agents from configured FTE count...")
        agents = [f"Agent_{i+1}" for i in range(total_fte)]

        # Generate day-off patterns for agents (assuming 2 consecutive days off per week)
        day_off_patterns = [
            ['Saturday', 'Sunday'],
            ['Sunday', 'Monday'],
            ['Monday', 'Tuesday'],
            ['Tuesday', 'Wednesday'],
            ['Wednesday', 'Thursday'],
            ['Thursday', 'Friday'],
            ['Friday', 'Saturday']
        ]
        
        agent_day_off_patterns = {}
        for i, agent in enumerate(agents):
            pattern_index = i % len(day_off_patterns)
            agent_day_off_patterns[agent] = day_off_patterns[pattern_index]

        # Get start_of_week from config
        start_of_week = config.constants.start_of_week if config and hasattr(config, 'constants') and hasattr(config.constants, 'start_of_week') else "Sunday" # Default to Sunday if config is None or missing attribute

        # Define the full order of days of the week
        full_day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

        # Reorder full_day_order based on start_of_week
        try:
            start_index = full_day_order.index(start_of_week)
        except ValueError:
            print(f"Warning: Invalid start_of_week '{start_of_week}' found in config. Defaulting to 'Sunday'.")
            start_of_week = "Sunday"
            start_index = full_day_order.index(start_of_week)
            
        ordered_days = full_day_order[start_index:] + full_day_order[:start_index]

        # Filter and sort the days present in the forecast data according to the ordered_days
        # Ensure that the 'days' list passed to SolverInput is exactly these 7 ordered days,
        # even if some days are missing from the forecast data.
        # This might require generating missing days in the forecast data if the solver expects all 7 days.
        # For now, let's ensure the 'days' list for SolverInput is the ordered_days.
        days = ordered_days # Use the full ordered 7 days for the solver input
        
        # Generate shifts based on start times if provided
        if start_times_path and config:
            start_times_df = self.load_data(start_times_path, validate_forecast=False)
            shift_length_minutes = config.constants.shift_length
            
            shifts = []
            for idx, row in start_times_df.iterrows():
                start_time_str = row['start_time']
                start_hour, start_minute = map(int, start_time_str.split(':'))
                start_minutes = start_hour * 60 + start_minute
                end_minutes = start_minutes + shift_length_minutes
                
                # Create shift ID based on start time
                shift_id = f"Shift_{start_time_str.replace(':', '')}"
                shifts.append(Shift(shift_id, start_minutes, end_minutes))
        else:
            # Default shifts if no start times provided
            # Default shifts if no start times provided
            shift_length_minutes = config.constants.shift_length if config else 480
            operational_start_time = config.constants.operational_start_time_minutes if config else 0
            operational_end_time = config.constants.operational_end_time_minutes if config else 1439
            
            shifts = []
            # Generate shifts starting every 4 hours within operational hours
            for hour in range(operational_start_time // 60, operational_end_time // 60, 4):
                start_minutes = hour * 60
                end_minutes = start_minutes + shift_length_minutes
                if end_minutes <= operational_end_time:
                    shift_id = f"Shift_{hour:02d}00"
                    shifts.append(Shift(shift_id, start_minutes, end_minutes))

        # After generating the 'shifts' list
        if config:
            shift_length_minutes = config.constants.shift_length
            operational_start_time = config.constants.operational_start_time_minutes
            operational_end_time = config.constants.operational_end_time_minutes

            validated_shifts = []
            for shift in shifts:
                is_valid = True
                if (shift.end_time_minutes - shift.start_time_minutes) != shift_length_minutes:
                    is_valid = False
                if not (operational_start_time <= shift.start_time_minutes < operational_end_time):
                    is_valid = False
                if not (operational_start_time < shift.end_time_minutes <= operational_end_time):
                    is_valid = False
                
                if is_valid:
                    validated_shifts.append(shift)
                else:
                    print(f"Warning: Filtering out invalid shift {shift.id} ({shift.start_time_minutes}-{shift.end_time_minutes}) due to configuration constraints.")
            
            shifts = validated_shifts
        
        # Process team restrictions from config
        team_restrictions = None
        if config and hasattr(config, 'team') and hasattr(config.team, 'enable_team_constraints') and config.team.enable_team_constraints:
            if not hasattr(config.team, 'team_size'):
                raise ValueError("Config.team.team_size is missing, but enable_team_constraints is true.")
            team_restrictions = {'team_size': config.team.team_size}
            print(f"Team restrictions loaded from config: teams of {config.team.team_size} agents with same start times")
        
        time_intervals = sorted(validated_forecast_df['Time'].apply(lambda x: int(x.split(':')[0]) * 60 + int(x.split(':')[1])).unique())
        
        # Convert demand data to use integer minute keys
        demand_per_interval = {}
        for day in days:
            day_data = validated_forecast_df[validated_forecast_df['Day'] == day]
            demand_per_interval[day] = {}
            for _, row in day_data.iterrows():
                time_str = row['Time']
                hour, minute = map(int, time_str.split(':'))
                time_minutes = hour * 60 + minute
                # Look for 'Required' column, or any column that might contain demand data
                demand_value = 0
                for col in ['Required', 'Demand', 'Value', 'Count', 'FTE']:
                    if col in row:
                        try:
                            demand_value = int(row[col])
                            break
                        except (ValueError, TypeError):
                            continue
                demand_per_interval[day][time_minutes] = demand_value

        print("Data processing pipeline completed successfully.")
        return SolverInput(
            agents=agents,
            days=days,
            shifts=shifts,
            agent_day_off_patterns=agent_day_off_patterns,
            time_intervals=time_intervals,
            demand_per_interval=demand_per_interval,
            team_restrictions=team_restrictions
        )

if __name__ == "__main__":
    # Example Usage (for testing purposes, not part of the core service)
    # In a real scenario, this would be called by another service.
    print("Running example usage of DataProcessor...")
    processor = DataProcessor()

    # Create a dummy CSV file for testing
    dummy_csv_content = """Date,Time,Value
2023-01-01,8:00,100
2023-01-01,14:30,150
2023-01-02,9:00,120
2023-01-02,17:00,180
2023-01-03,7:00,90
2023-01-03,23:00,70
2023-01-04,1:00,50
2023-01-04,12:00,130
"""
    dummy_file_path = "rebuild_src/dummy_forecast.csv"
    with open(dummy_file_path, "w") as f:
        f.write(dummy_csv_content)
    print(f"Created dummy CSV at {dummy_file_path}")

    try:
        processed_data = processor.process_data_pipeline(dummy_file_path)
        print("\nProcessed Data Head:")
        print(processed_data.head())
        print("\nProcessed Data Columns:")
        print(processed_data.columns)
        print("\nProcessed Data Dtypes:")
        print(processed_data.dtypes)
    except Exception as e:
        print(f"\nAn error occurred during pipeline execution: {e}")
    finally:
        # Clean up dummy file
        import os
        if os.path.exists(dummy_file_path):
            os.remove(dummy_file_path)
            print(f"Cleaned up dummy CSV at {dummy_file_path}")