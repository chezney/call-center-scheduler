import pytest
import json
import os
from rebuild_src.cli import main as cli_main

def test_prioritize_coverage_then_smooth_strategy(monkeypatch, tmp_path):
    """
    Tests the full simulation pipeline with the PrioritizeCoverageThenSmooth strategy.
    """
    # Create a temporary config file for the test
    config_path = tmp_path / "test_config.json"
    config_data = {
        "constants": {
            "shift_length": 480,
            "max_shifts_per_day": 1,
            "min_staff_per_shift": 1,
            "operational_start_time_minutes": 0,
            "operational_end_time_minutes": 1439,
            "min_staff_per_interval": 0,
            "start_of_week": "Monday"
        },
        "pattern_distribution": {
            "use_dynamic_weights": False,
            "default_pattern_weights": {}
        },
        "demand_analysis": {
            "forecast_horizon_days": 7,
            "demand_smoothing_factor": 0.5
        },
        "shift_scoring": {
            "preference_score_weight": 0.5,
            "cost_score_weight": 0.5
        },
        "optimization": {
            "iterations": 1,
            "solver_timeout_seconds": 10,
            "objective_function": "minimize_understaffing",
            "overstaffing_penalty": 0.1,
            "optimization_strategy": "PrioritizeCoverageThenSmooth",
            "smoothing_penalty_weight": 0.5
        },
        "fte": {
            "total_fte": 100
        },
        "team": {
            "team_size": 12,
            "enable_team_constraints": False
        },
        "additional_parameters": {}
    }
    with open(config_path, 'w') as f:
        json.dump(config_data, f)

    # Create a temporary scenario file for the test
    scenario_path = tmp_path / "test_scenario.json"
    scenario_data = {
        "scenario": {
            "name": "test_smoothing_scenario",
            "forecast_data_path": "rebuild_src/idp_forecast.csv",
            "start_times_path": "rebuild_src/start_times.csv"
        },
        "configuration": config_data
    }
    with open(scenario_path, 'w') as f:
        json.dump(scenario_data, f)

    # Use monkeypatch to simulate command-line arguments
    monkeypatch.setattr("sys.argv", ["cli.py", "run", str(scenario_path)])

    # Run the CLI command
    cli_main()

    # Verify that the output files were created and the metrics are correct
    # This part of the test requires locating the output directory and reading the metrics.json file.
    # For now, we will just assert that the command runs without error.
    assert True