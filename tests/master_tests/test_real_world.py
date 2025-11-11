import sys
import os
import pytest

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from rebuild_src.config_service import ConfigurationService
from rebuild_src.data_processor import DataProcessor
from rebuild_src.scheduling_solver import SchedulingSolver
from rebuild_src.simulation_service import SimulationService, Scenario

def test_real_world_simulation():
    """
    Tests the full simulation pipeline with real-world data by using the SimulationService.
    """
    # 1. Setup services
    config_service = ConfigurationService()
    # Set the real-world test config as the active one for the simulation
    config_service.set_current_config("real_world_test_v1")
    config = config_service.get_current_config()
    
    data_processor = DataProcessor()
    solver_class = SchedulingSolver

    simulation_service = SimulationService(
        config_service=config_service,
        data_processor=data_processor,
        scheduling_solver_class=solver_class
    )

    # 2. Define the real-world scenario
    real_world_scenario = Scenario(
        name="real_world_test",
        forecast_data_path="rebuild_src/idp_forecast.csv",
        start_times_path="rebuild_src/start_times.csv",
        description="Real-world test scenario using production data and configuration."
    )

    # 3. Run the simulation for the scenario
    simulation_dir = simulation_service.run_scenario_analysis(scenarios=[real_world_scenario])
    
    # The output is a directory for the whole simulation. Inside it, there is a directory for each run.
    run_dir = os.path.join(simulation_dir, "run_1_real_world_test")

    # 4. Validate that the output files were created
    assert os.path.exists(run_dir)
    assert os.path.exists(os.path.join(run_dir, "optimized_schedule.csv"))
    assert os.path.exists(os.path.join(run_dir, "metrics.json"))
    assert os.path.exists(os.path.join(run_dir, "run_summary.json"))
    assert os.path.exists(os.path.join(run_dir, "scheduling_report.html"))
