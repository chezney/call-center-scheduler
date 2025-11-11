import argparse
import json
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config_service import ConfigurationService
from config_models import SchedulingConfig
from simulation_service import SimulationService, Scenario
from data_processor import DataProcessor
from scheduling_solver import SchedulingSolver

def main():
    parser = argparse.ArgumentParser(description="Manage scheduling configurations and run simulations.")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # List command
    list_parser = subparsers.add_parser("list", help="List all available configuration profiles.")

    # Current command
    current_parser = subparsers.add_parser("current", help="Show the currently active configuration.")

    # Use command
    use_parser = subparsers.add_parser("use", help="Set a configuration profile as the current active one.")
    use_parser.add_argument("profile_name", type=str, help="The name of the profile to use.")

    # Save command
    save_parser = subparsers.add_parser("save", help="Save the current configuration as a named profile.")
    save_parser.add_argument("profile_name", type=str, help="The name of the profile to save.")

    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete a configuration profile.")
    delete_parser.add_argument("profile_name", type=str, help="The name of the profile to delete.")

    # Create command
    create_parser = subparsers.add_parser("create", help="Create a new default configuration profile.")
    create_parser.add_argument("profile_name", type=str, help="The name of the new profile to create.")

    # Run Simulation command
    run_simulation_parser = subparsers.add_parser("run_simulation", help="Run a scheduling simulation based on a scenario file.")
    run_simulation_parser.add_argument("scenario_file", type=str, help="Path to the JSON file containing simulation scenarios.")

    # Modify the 'run' command to accept a file path
    run_parser = subparsers.add_parser("run", help="Run a simulation from a template JSON file.")
    run_parser.add_argument("template_path", type=str, help="The path to the simulation template JSON file.")

    args = parser.parse_args()
    config_service = ConfigurationService()

    if args.command == "run":
        try:
            with open(args.template_path, 'r') as f:
                template_data = json.load(f)
            
            scenario_data = template_data.get("scenario")
            config_data = template_data.get("configuration")

            if not scenario_data or not config_data:
                print("Error: The template file must contain 'scenario' and 'configuration' keys.")
                return

            # Create Scenario and SchedulingConfig objects from the template data
            scenario_to_run = Scenario(**scenario_data)
            config_to_run = SchedulingConfig(**config_data)

            # Set the loaded config as the current one for the simulation
            config_service.set_current_config_object(config_to_run)

            data_processor = DataProcessor()
            solver_class = SchedulingSolver
            
            simulation_service = SimulationService(
                config_service=config_service,
                data_processor=data_processor,
                scheduling_solver_class=solver_class
            )
            
            print(f"Running simulation from template: {args.template_path}")
            simulation_service.run_scenario_analysis(scenarios=[scenario_to_run])

        except FileNotFoundError:
            print(f"Error: Template file not found at '{args.template_path}'.")
        except Exception as e:
            print(f"An error occurred during simulation: {e}")
    elif args.command == "list":
        profiles = config_service.list_profiles()
        if profiles:
            print("Available configuration profiles:")
            for profile in profiles:
                print(f"- {profile}")
        else:
            print("No configuration profiles found.")
    elif args.command == "current":
        try:
            current_config = config_service.get_current_config()
            print("Currently active configuration:")
            print(current_config.model_dump_json(indent=2))
        except FileNotFoundError:
            print("No current configuration found. Please create or use a profile.")
        except Exception as e:
            print(f"Error loading current configuration: {e}")
    elif args.command == "use":
        try:
            config_service.set_current_config(args.profile_name)
            print(f"Successfully set '{args.profile_name}' as the current configuration.")
        except FileNotFoundError:
            print(f"Profile '{args.profile_name}' not found.")
        except Exception as e:
            print(f"Error using profile '{args.profile_name}': {e}")
    elif args.command == "save":
        try:
            config_service.save_config(args.profile_name)
            print(f"Current configuration saved as profile '{args.profile_name}'.")
        except FileNotFoundError:
            print("No current configuration to save. Please create or use a profile first.")
        except Exception as e:
            print(f"Error saving current configuration as '{args.profile_name}': {e}")
    elif args.command == "delete":
        try:
            confirm = input(f"Are you sure you want to delete profile '{args.profile_name}'? (yes/no): ").lower()
            if confirm == 'yes':
                config_service.delete_profile(args.profile_name)
                print(f"Profile '{args.profile_name}' deleted successfully.")
            else:
                print("Deletion cancelled.")
        except FileNotFoundError:
            print(f"Profile '{args.profile_name}' not found.")
        except Exception as e:
            print(f"Error deleting profile '{args.profile_name}': {e}")
    elif args.command == "create":
        try:
            # Create a default config instance using the Pydantic model
            default_config = SchedulingConfig.model_validate({}) # This will use default values from the model
            config_service.create_profile(args.profile_name, default_config)
            print(f"New default profile '{args.profile_name}' created successfully.")
        except Exception as e:
            print(f"Error creating profile '{args.profile_name}': {e}")
    elif args.command == "run_simulation":
        try:
            print(f"Running simulation with scenarios from: {args.scenario_file}")
            scenarios = SimulationService.load_scenarios_from_file(args.scenario_file)
            
            data_processor = DataProcessor()
            
            simulation_service = SimulationService(
                config_service=config_service,
                data_processor=data_processor,
                scheduling_solver_class=SchedulingSolver # Pass the class, not an instance
            )
            
            simulation_output_path = simulation_service.run_scenario_analysis(scenarios)
            print(f"Simulation completed. Results saved to: {simulation_output_path}")
        except FileNotFoundError:
            print(f"Error: Scenario file not found at '{args.scenario_file}'.")
        except Exception as e:
            print(f"An error occurred during simulation: {e}")
            import traceback
            traceback.print_exc() # Print full traceback for debugging
    else:
        parser.print_help()

if __name__ == "__main__":
    main()