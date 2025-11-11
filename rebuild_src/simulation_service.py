"""
Service for orchestrating and managing scheduling simulations.

This service allows for running multiple simulation scenarios by systematically
varying configuration parameters, executing the core scheduling solver for each
scenario, and saving the results for later analysis.
"""

import os
import json
import uuid
import copy
import logging
import itertools
import random
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import pandas as pd

from config_service import ConfigurationService
from data_processor import DataProcessor
from scheduling_solver import SchedulingSolver, SolverData
import reporting_service as reporting_service_module


class Scenario(BaseModel):
    """
    Defines a single simulation scenario with all its inputs.
    """
    name: str
    forecast_data_path: str
    start_times_path: Optional[str] = None
    config_overrides: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None


class SimulationService:
    """
    Orchestrates simulation runs for the scheduling engine.
    """

    def __init__(
        self,
        config_service: ConfigurationService,
        data_processor: DataProcessor,
        scheduling_solver_class: type[SchedulingSolver], # Accept the class
        base_output_dir: str = "outputs/simulations",
    ):
        """
        Initializes the SimulationService.

        Args:
            config_service: An instance of ConfigurationService.
            data_processor: An instance of DataProcessor.
            scheduling_solver_class: The class of SchedulingSolver to be instantiated.
            base_output_dir: The root directory to save simulation results.
        """
        self.config_service = config_service
        self.data_processor = data_processor
        self.scheduling_solver_class = scheduling_solver_class
        self.base_output_dir = base_output_dir
        os.makedirs(self.base_output_dir, exist_ok=True)

    def run_scenario_analysis(self, scenarios: List[Scenario]) -> str:
        """
        Runs a full simulation experiment for a list of scenarios.

        Args:
            scenarios: A list of Scenario objects to run.

        Returns:
            The path to the main simulation results directory.
        """
        simulation_id = str(uuid.uuid4())
        simulation_dir = os.path.join(self.base_output_dir, simulation_id)
        os.makedirs(simulation_dir, exist_ok=True)

        for i, scenario in enumerate(scenarios):
            run_id = f"run_{i+1}_{scenario.name}"
            run_dir = os.path.join(simulation_dir, run_id)
            os.makedirs(run_dir, exist_ok=True)

            print(f"--- Running Scenario: {scenario.name} ---")
            self._execute_single_scenario(run_dir, scenario)

        print(f"Simulation {simulation_id} completed. Results in {simulation_dir}")
        return simulation_dir

    def _execute_single_scenario(self, run_dir: str, scenario: Scenario):
        """Executes a single simulation scenario with detailed logging."""
        log_path = os.path.join(run_dir, "simulation.log")
        logger = self._setup_logger(scenario.name, log_path)
        summary = {
            "scenario_name": scenario.name,
            "description": scenario.description,
            "status": "STARTED",
            "results": {}
        }

        try:
            logger.info(f"Starting scenario: {scenario.name}")
            logger.info(f"Output directory: {run_dir}")

            # 1. Configure scenario
            logger.info("Configuring scenario...")
            current_config = self.config_service.get_current_config()
            updated_config_dict = self._update_config(
                current_config.model_dump(), scenario.config_overrides
            )
            config_path = os.path.join(run_dir, "config.json")
            with open(config_path, "w") as f:
                json.dump(updated_config_dict, f, indent=4)
            run_config = self.config_service.config_model(**updated_config_dict)
            logger.info(f"Configuration saved to {config_path}")

            # 2. Load and process data
            logger.info("Loading and processing data...")
            # Check if scenario has additional data paths
            start_times_path = getattr(scenario, 'start_times_path', None)
            
            solver_input = self.data_processor.process_data_pipeline(
                forecast_path=scenario.forecast_data_path,
                start_times_path=start_times_path,
                config=run_config
            )
            # Load and process the demand data for reporting (needs Day column)
            raw_demand_df = self.data_processor.load_data(scenario.forecast_data_path)
            processed_demand_df = self.data_processor.transform_data(raw_demand_df)
            logger.info("Data processing complete.")

            # 3. Run the solver
            logger.info("Invoking the scheduling solver...")
            solver = self.scheduling_solver_class(solver_input, run_config) # Instantiate here
            solution_data = solver.solve()
            logger.info("Solver execution finished.")

            # 4. Save results
            if solution_data and solution_data.get("solution"):
                logger.info("Solution found. Saving results...")
                schedule_df = pd.DataFrame(solution_data["solution"])
                solver_metrics = solution_data["metrics"]

                schedule_path = os.path.join(run_dir, "optimized_schedule.csv")
                metrics_path = os.path.join(run_dir, "metrics.json")
                
                schedule_df.to_csv(schedule_path, index=False)
                
                # Generate comprehensive reporting metrics
                reporting_metrics = reporting_service_module.generate_report(schedule_df, processed_demand_df)
                # Include solver metrics as well
                reporting_metrics["solver_metrics"] = solver_metrics
                
                with open(metrics_path, "w") as f:
                    json.dump(reporting_metrics, f, indent=4)

                reporting_service_module.export_staffing_analysis_to_csv(schedule_df, processed_demand_df, run_dir)
                reporting_service_module.generate_visualizations(schedule_df, processed_demand_df, run_dir)
                reporting_service_module.generate_html_report(schedule_df, processed_demand_df, reporting_metrics, run_dir)
                
                summary["status"] = "SUCCESS"
                summary["results"] = {
                    "schedule_file": schedule_path,
                    "metrics_file": metrics_path,
                    "report_file": os.path.join(run_dir, "scheduling_report.html"),
                    "metrics_summary": reporting_metrics
                }
                logger.info(f"Successfully saved results for scenario '{scenario.name}'.")
            else:
                logger.warning("Solver did not find a feasible solution.")
                summary["status"] = "NO_SOLUTION"
                with open(os.path.join(run_dir, "NO_SOLUTION.txt"), "w") as f:
                    f.write("The solver could not find a feasible solution with the given configuration.")

        except Exception as e:
            logger.error(f"An unhandled exception occurred: {e}", exc_info=True)
            summary["status"] = "ERROR"
            summary["error_message"] = str(e)
            with open(os.path.join(run_dir, "ERROR.txt"), "w") as f:
                f.write(f"An error occurred: {e}\n")
                f.write(f"Scenario details: {scenario}")
        
        finally:
            logger.info("Scenario run finished.")
            summary_path = os.path.join(run_dir, "run_summary.json")
            with open(summary_path, "w") as f:
                json.dump(summary, f, indent=4)
            logging.shutdown()


    def _update_config(self, base_config: Dict, params: Dict) -> Dict:
        """Updates a config dictionary with new parameters."""
        config = copy.deepcopy(base_config)
        for path, value in params.items():
            keys = path.split('.')
            d = config
            for key in keys[:-1]:
                d = d.setdefault(key, {})
            d[keys[-1]] = value
        return config

    def _setup_logger(self, name: str, log_file: str) -> logging.Logger:
        """Configures and returns a logger for a simulation run."""
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        
        # Prevent handlers from being added multiple times
        if logger.hasHandlers():
            logger.handlers.clear()
            
        handler = logging.FileHandler(log_file)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger

    @staticmethod
    def load_scenarios_from_file(filepath: str) -> List[Scenario]:
        """Loads a list of scenarios from a JSON file."""
        with open(filepath, 'r') as f:
            scenarios_data = json.load(f)
        
        return [Scenario(**data) for data in scenarios_data]
