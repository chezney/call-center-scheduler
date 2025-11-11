import json
import copy
import itertools
import random

def update_config_from_params(original_config_path, params_to_update, simulation_id=None):
    """
    Reads a JSON configuration file, updates it with new parameters, saves it to a temporary file,
    and returns the path to the temporary file.

    Args:
        original_config_path (str): Path to the master JSON configuration file.
        params_to_update (dict): Dictionary of parameters to update.
                                 Keys are dot-separated paths (e.g., 'optimization.high_demand_period_weight'),
                                 and values are the new parameter values.
        simulation_id (str, optional): An identifier for the simulation. If provided, it's used
                                       to create a uniquely named temporary config file. Defaults to None.

    Returns:
        str: The path to the newly created unique temporary configuration file.
    """
    # Read the scheduling_config.json file
    try:
        with open(original_config_path, 'r') as f:
            config_data = json.load(f)
    except FileNotFoundError:
        # Re-raise the error after printing a message, or handle as per specific project requirements
        print(f"Error: Configuration file not found at {original_config_path}")
        raise
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {original_config_path}")
        raise

    # Create a deep copy of the loaded configuration data
    updated_config = copy.deepcopy(config_data)

    # Iterate through params_to_update and update the copied configuration
    for param_path, value in params_to_update.items():
        keys = param_path.split('.')
        current_level = updated_config
        for i, key in enumerate(keys):
            if i == len(keys) - 1:  # Last key, assign value
                current_level[key] = value
            else:  # Navigate deeper or create/overwrite if necessary
                if key not in current_level or not isinstance(current_level.get(key), dict):
                    current_level[key] = {}
                current_level = current_level[key]

    # Handle user_defined_optimization_iterations specifically
    # This comes from the `params_for_run` in the simulation loop, not directly from `params_to_update` in this function's context
    # but the logic is similar for how it would modify the config.
    # This specific logic should be in `update_config_from_params` as requested.
    if 'user_defined_optimization_iterations' in params_to_update:
        iterations_str = params_to_update.get('user_defined_optimization_iterations')
        if iterations_str is not None and str(iterations_str).strip():
            try:
                iterations_int = int(iterations_str)
                if 'optimization_settings' not in updated_config:
                    updated_config['optimization_settings'] = {}
                updated_config['optimization_settings']['num_iterations'] = iterations_int
                logging.info(f"Updated num_iterations to {iterations_int} from user_defined_optimization_iterations.")
            except ValueError:
                logging.warning(f"Could not convert user_defined_optimization_iterations '{iterations_str}' to int. Using default.")
        # Remove it from params_to_update so it's not processed by the generic loop again if it was passed directly
        # Though, typically it's handled before this function if it's a direct config override.
        # For the simulation flow, this key will be in `params_for_run` which is then used to update the config.
        # The prompt implies this function `update_config_from_params` is called with `params_for_run`
        # which *would* contain `user_defined_optimization_iterations`.

    # Determine the output path for the temporary configuration file
    if simulation_id:
        temp_config_filename = f"scheduling_config_temp_{simulation_id}.json"
    else:
        temp_config_filename = "scheduling_config_temp.json" # Default if no ID

    # Write the updated configuration to the temporary file
    try:
        with open(temp_config_filename, 'w') as temp_f:
            json.dump(updated_config, temp_f, indent=4)
    except IOError as e:
        print(f"Error writing temporary configuration file {temp_config_filename}: {e}")
        raise

    # Return the path to the newly created temporary configuration file
    return temp_config_filename
import logging
import os
import traceback # For logging full traceback
# Attempt to import the refactored optimization logic
try:
    from perfect_scheduling_optimized import run_optimization_logic
except ImportError as e:
    logging.error(f"Could not import run_optimization_logic from perfect_scheduling_optimized.py: {e}")
    # Depending on requirements, you might want to make this a fatal error
    # or allow the module to load with a placeholder/warning.
    # For now, we'll define a placeholder if the import fails to allow the rest of the module to be used.
    def run_optimization_logic(config_data_override=None, output_dir="outputs", simulation_id=None, stop_flags_ref=None): # Ensure placeholder matches expected signature
        logging.error("run_optimization_logic is not available due to import error.")
        # Check stop flag even in placeholder
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.warning(f"Placeholder run_optimization_logic: Stop requested for {simulation_id}.")
            return None, None, None, None, "Simulation stopped by user (placeholder logic)."
        return None, None, None, None, "run_optimization_logic not available" # Adjusted to return 5 Nones for error

def run_optimization_core(config_data, simulation_id=None, output_dir_override=None, stop_flags_ref=None): # Added stop_flags_ref
    """
    Executes the core scheduling optimization logic using a given configuration.

    Args:
        config_data (dict): A Python dictionary representing the scheduling configuration.
        simulation_id (str, optional): Identifier for the simulation run.
        output_dir_override (str, optional): Specific directory to save outputs to, overriding default logic.
        stop_flags_ref (dict, optional): Reference to the SIMULATION_STOP_FLAGS dictionary.

    Returns:
        tuple: A tuple containing four file paths (schedule_file, gap_file, metrics_file, html_file)
               if successful.
               If an error occurs, or if stopped, returns (None, None, None, None, error_message_string).
    """
    logging.info(f"Attempting to run core optimization logic. Simulation ID: {simulation_id}, Output Override: {output_dir_override}")

    # Initial check for stop signal before doing much work
    if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
        logging.info(f"[{simulation_id}] Stop signal detected at the beginning of run_optimization_core. Halting.")
        return None, None, None, None, "Simulation stopped by user at core entry."

    if not isinstance(config_data, dict):
        logging.error("Invalid config_data: Expected a dictionary.")
        return None, None, None, None, "Invalid config_data: Expected a dictionary."

    try:
        # Determine the output directory path
        if output_dir_override:
            output_dir_for_run = output_dir_override
            logging.info(f"Using output_dir_override: {output_dir_for_run}")
        elif simulation_id:
            output_dir_for_run = os.path.join('outputs', simulation_id)
            logging.info(f"Constructed output directory for simulation: {output_dir_for_run}")
        else:
            # This case is for main "Run Full Optimization" when no override is given
            output_dir_for_run = 'outputs'
            logging.info(f"Using default 'outputs' directory for main optimization run.")
        
        # Ensure the output directory exists
        if not os.path.exists(output_dir_for_run):
            try:
                os.makedirs(output_dir_for_run, exist_ok=True)
                logging.info(f"Created output directory: {output_dir_for_run}")
            except OSError as e:
                logging.error(f"Failed to create output directory {output_dir_for_run}: {e}")
                return None, None, None, None, f"Failed to create output directory: {e}"

        # Call the refactored main logic from perfect_scheduling_optimized.py
        # This function is expected to return four file paths:
        # (schedule_file, gap_file, metrics_file, html_file)
        # Or five if an error occurs within it: (None, None, None, None, error_message)
        results = run_optimization_logic(
            config_data_override=config_data,
            output_dir=output_dir_for_run, # Pass the determined output directory
            simulation_id=simulation_id, # Pass through simulation_id
            stop_flags_ref=stop_flags_ref # Pass through stop_flags_ref
        )
        
        # Check for stop signal immediately after run_optimization_logic returns
        if simulation_id and stop_flags_ref and stop_flags_ref.get(simulation_id):
            logging.info(f"[{simulation_id}] Stop signal detected after run_optimization_logic call. Reporting as stopped.")
            # Return values consistent with an error/stopped state
            s_file, g_file, m_file, h_file = None, None, None, None
            if len(results) == 4: # if logic completed and returned files, preserve them
                s_file, g_file, m_file, h_file = results
            elif len(results) == 5: # if logic itself errored, preserve its outputs
                 s_file, g_file, m_file, h_file, _ = results
            return s_file, g_file, m_file, h_file, "Simulation stopped by user during/after optimization logic."

        if len(results) == 5: # Error case from run_optimization_logic
            schedule_file, gap_file, metrics_file, html_file, error_message_from_logic = results
            logging.error(f"Optimization logic returned an error: {error_message_from_logic}")
            return None, None, None, None, error_message_from_logic
        elif len(results) == 4: # Success case
            schedule_file, gap_file, metrics_file, html_file = results
            error_message_from_logic = None
        else:
            error_message_from_logic = "Unexpected number of return values from run_optimization_logic."
            logging.error(error_message_from_logic)
            return None, None, None, None, error_message_from_logic

        # Check if all essential files were generated (gap_file is a good indicator)
        if gap_file and not error_message_from_logic: # Assuming gap_file is critical for success
            logging.info(f"Optimization core logic completed. Schedule: {schedule_file}, Gap: {gap_file}, Metrics: {metrics_file}, HTML: {html_file}")
            return schedule_file, gap_file, metrics_file, html_file
        else:
            err_msg = error_message_from_logic if error_message_from_logic else "Optimization core logic did not return an output gap file path. Other files might also be missing."
            logging.error(err_msg)
            return None, None, None, None, err_msg
            
    except Exception as e:
        error_msg = f"An error occurred while running the optimization core logic: {e}"
        logging.error(error_msg)
        logging.error(traceback.format_exc()) # Log the full traceback
        return None, None, None, None, str(e)
def generate_parameter_combinations(param_options, search_strategy, num_combinations=None):
    """
    Generates combinations of parameters based on the specified search strategy.

    Args:
        param_options (dict): A dictionary where keys are parameter names and values are lists
                              of possible options for that parameter.
                              e.g., {'param1': [1, 2], 'param2': ['a', 'b']}
        search_strategy (str): The strategy to use, either "grid" or "random".
        num_combinations (int, optional): The number of combinations to generate for "random"
                                          search. Required if search_strategy is "random".

    Returns:
        list: A list of dictionaries, where each dictionary represents a unique
              parameter combination.
              e.g., [{'param1': 1, 'param2': 'a'}, {'param1': 1, 'param2': 'b'}, ...]
              Returns an empty list if inputs are invalid or strategy is unknown.
    """
    parameter_sets = []

    if not isinstance(param_options, dict):
        logging.error("param_options must be a dictionary.")
        return parameter_sets

    if search_strategy == "grid":
        if not param_options:
            return [{}] # Return a list with one empty dict if no params, representing one run with defaults

        param_names = list(param_options.keys())
        value_lists = [param_options[name] for name in param_names]

        # Ensure all value lists are non-empty for itertools.product, or handle appropriately
        # For now, assume valid inputs as per initial instructions.
        # If a list could be empty, itertools.product would yield nothing if any list is empty.
        for combination_values in itertools.product(*value_lists):
            param_set = dict(zip(param_names, combination_values))
            # Rename user_defined_optimization_iterations_options to user_defined_optimization_iterations for the run
            if 'user_defined_optimization_iterations_options' in param_set:
                param_set['user_defined_optimization_iterations'] = param_set.pop('user_defined_optimization_iterations_options')
            parameter_sets.append(param_set)

    elif search_strategy == "random":
        if num_combinations is None or not isinstance(num_combinations, int) or num_combinations <= 0:
            logging.error("num_combinations must be a positive integer for random search.")
            return parameter_sets
        
        if not param_options: # No parameters to choose from:
            # If no params, but random search is asked for N times, return N empty dicts.
            return [{} for _ in range(num_combinations)]


        param_names = list(param_options.keys())
        for _ in range(num_combinations):
            param_set = {}
            for name in param_names:
                options = param_options[name]
                if options:  # Ensure the list of options is not empty
                    param_set[name] = random.choice(options)
                else:
                    # Handle empty option list: skip, use default, or raise error
                    # For now, skipping as per "handled gracefully (e.g., skipped)"
                    logging.warning(f"Parameter '{name}' has an empty list of options. Skipping for this combination.")
            
            # Rename user_defined_optimization_iterations_options to user_defined_optimization_iterations for the run
            if 'user_defined_optimization_iterations_options' in param_set:
                param_set['user_defined_optimization_iterations'] = param_set.pop('user_defined_optimization_iterations_options')

            # Only add if param_set is not empty, or if it's okay to have empty dicts if all params were skipped
            if param_set or not param_names: # Add if params were chosen, or if there were no params to begin with
                parameter_sets.append(param_set)
            elif not param_set and param_names:
                 logging.warning("A random combination resulted in an empty parameter set because all parameters had empty option lists.")

    else:
        logging.error(f"Unknown search_strategy: {search_strategy}")

    return parameter_sets