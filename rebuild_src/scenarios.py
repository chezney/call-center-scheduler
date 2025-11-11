"""
Defines default scenarios for simulation analysis.
"""

from .simulation_service import Scenario

def get_default_scenarios() -> list[Scenario]:
    """
    Returns a list of default scenarios for simulation.
    """
    scenarios = [
        Scenario(
            name="Baseline",
            forecast_data_path="data/forecast_data.csv",
            description="Baseline scenario with standard configuration.",
        ),
        Scenario(
            name="High_FTE",
            forecast_data_path="data/forecast_data.csv",
            config_overrides={"optimization.solver_time_limit_sec": 120},
            description="Scenario with increased FTE.",
        ),
        Scenario(
            name="Low_FTE",
            forecast_data_path="data/forecast_data.csv",
            config_overrides={"optimization.solver_time_limit_sec": 120},
            description="Scenario with decreased FTE.",
        ),
        Scenario(
            name="real_world_test",
            forecast_data_path="rebuild_src/idp_forecast.csv",
            start_times_path="rebuild_src/start_times.csv",
            description="Real-world test scenario using production data and configuration.",
        ),
    ]
    return scenarios