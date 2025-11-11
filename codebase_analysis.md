# Codebase Analysis: Scheduler Program

## 1. Core Functionality

The primary purpose of this program, identified as a "Scheduler Program," is to facilitate the management and optimization of scheduling configurations and to preprocess data for scheduling operations. It provides a robust command-line interface for configuration management and a dedicated script for data preparation. The overall system appears to support complex scheduling algorithms, simulation runs, and performance analysis, as indicated by the presence of related files and directories (e.g., `outputs/`, `perfect_scheduling_optimized.py`, `optimizer_dashboard.html`).

## 2. Program Components and Data Schemas

### 2.1. Data Preprocessing (formerly `add_day_column.py`)

The functionality of `add_day_column.py` (preprocessing forecast data by adding a 'Day' column and standardizing 'Time') is a core data transformation step. In the new design, this will be consolidated into the `Data Preprocessing Service` (specifically, the `data_processor.py` module).

*   **Original Purpose**: To prepare raw forecast data (CSV) for scheduling algorithms.
*   **Key Operations**: Date conversion, day name extraction, time formatting to "HH:MM".
*   **Input CSV Schema (`idp_forecast.csv`)**:
```csv
Column Name | Data Type | Description                 | Example
----------- | --------- | --------------------------- | --------
Date        | String    | Date of the forecast        | 2023-01-01
Time        | String    | Time of the forecast (HH:MM or H:MM) | 8:00, 14:30
...         | ...       | Other forecast-specific data | ...
```
*   **Output CSV Schema (Processed Forecast Data)**:
```csv
Column Name | Data Type | Description                 | Example
----------- | --------- | --------------------------- | --------
Date        | String    | Original date of the forecast | 2023-01-01
Time        | String    | Formatted time (HH:MM)      | 08:00, 14:30
Day         | String    | Full name of the day of the week | Monday, Tuesday
...         | ...       | All other original columns  | ...
```

### 2.2. Configuration Management (`switch_config.py`)

This script provides a command-line utility for managing various scheduling configuration profiles.

*   **Purpose and Role**: Allows users to switch, save, delete, and create scheduling configuration profiles, centralizing configuration management for different scenarios.
*   **Interactions**:
    *   File System (`os`, `shutil`): Manages `config_profiles/` directory, file existence, creation, copying, and deletion.
    *   JSON (`json`): Reads from and writes to JSON configuration files.
    *   System Arguments (`sys`): Parses command-line arguments.
    *   User Interaction (`input()`): Prompts for confirmation on destructive operations.
*   **Logic**:
    *   Supports `list`, `current`, `use`, `save`, `delete`, `create`, `help` commands.
    *   `ensure_config_dir()`: Creates `config_profiles` if it doesn't exist.
    *   `list_profiles()`: Lists `.json` files in `config_profiles/`.
    *   `show_current()`: Reads `scheduling_config.json`, prints key parameters, and attempts to match it with saved profiles.
    *   `use_profile(profile_name)`: Copies a profile from `config_profiles/` to `scheduling_config.json`, creating a timestamped backup of the old `scheduling_config.json`.
    *   `save_profile(profile_name)`: Copies current `scheduling_config.json` to `config_profiles/` (with overwrite confirmation).
    *   `delete_profile(profile_name)`: Deletes a profile from `config_profiles/` (with confirmation).
    *   `create_profile(profile_name)`: Generates a `default_config` and writes it as a new JSON file in `config_profiles/` (with overwrite confirmation).
*   **Command-line Arguments**:
    *   `[command]`: `list`, `current`, `use`, `save`, `delete`, `create`, `help`.
    *   `[args]`: `profile_name` for `use`, `save`, `delete`, `create`.
*   **Configuration JSON Schema (`scheduling_config.json` and profiles in `config_profiles/`)**:
```json
{
  "constants": {
    "shift_length": { "type": "integer", "description": "Duration of a single shift in minutes." },
    "max_shifts_per_day": { "type": "integer", "description": "Maximum number of shifts an employee can work per day." },
    "min_staff_per_shift": { "type": "integer", "description": "Minimum number of staff required for any shift." }
  },
  "pattern_distribution": {
    "use_dynamic_weights": { "type": "boolean", "description": "Whether to use dynamic weights for pattern distribution." },
    "default_pattern_weights": {
      "type": "object",
      "description": "Default weights for different shift patterns.",
      "properties": {
        "morning": { "type": "number" },
        "afternoon": { "type": "number" },
        "night": { "type": "number" }
      },
      "additionalProperties": { "type": "number" }
    }
  },
  "demand_analysis": {
    "forecast_horizon_days": { "type": "integer", "description": "Number of days to consider for demand forecasting." },
    "demand_smoothing_factor": { "type": "number", "description": "Factor for smoothing demand fluctuations (0.0 to 1.0)." }
  },
  "shift_scoring": {
    "preference_score_weight": { "type": "number", "description": "Weight for employee preference in shift assignment." },
    "cost_score_weight": { "type": "number", "description": "Weight for cost optimization in shift assignment." }
  },
  "optimization": {
    "iterations": { "type": "integer", "description": "Number of optimization iterations to run." },
    "solver_timeout_seconds": { "type": "integer", "description": "Maximum time for the optimization solver to run." },
    "objective_function": { "type": "string", "description": "The objective function to optimize (e.g., 'minimize_cost', 'maximize_coverage')." }
  },
  "additional_parameters": {
    "type": "object",
    "description": "Any other configuration parameters specific to a profile.",
    "additionalProperties": true
  }
}
```

## 3. Overall System Architecture (Inferred)

Based on the analyzed files and the provided file list, the program appears to follow a modular architecture, likely centered around a scheduling optimization engine.

```mermaid
graph TD
    A[User Interaction] --> B(switch_config.py)
    B -- Manages --> C(scheduling_config.json)
    B -- Stores/Retrieves --> D(config_profiles/)
    E[Raw Forecast Data (CSV)] --> F(add_day_column.py)
    F -- Outputs --> G[Processed Forecast Data (CSV)]
    G -- Input to --> H(Scheduling Optimization Engine)
    C -- Configures --> H
    H -- Generates --> I[Optimized Schedules]
    H -- Outputs --> J(outputs/)
    J -- Analyzed by --> K(enhanced_dashboard_fixed.py)
    K -- Visualized by --> L(optimizer_dashboard.html)
    M(clear_simulation_db.py) -- Clears --> N[Simulation Database]
    O(simulation_runner_utils.py) -- Utilized by --> H
```

**Explanation of Inferred Components**:

*   `scheduling_config.json`: The central configuration file that dictates the behavior of the scheduling optimization engine.
*   `config_profiles/`: A repository for various predefined or user-saved scheduling configurations.
*   `add_day_column.py`: A data preprocessing step, essential for preparing input data for the core scheduling logic.
*   Scheduling Optimization Engine (e.g., `perfect_scheduling_optimized.py`): The core component that takes processed forecast data and a configuration to generate optimized schedules.
*   `outputs/`: A directory where the results of scheduling runs and simulations are stored.
*   Dashboard/Reporting (e.g., `enhanced_dashboard_fixed.py`, `optimizer_dashboard.html`): Components for visualizing and analyzing the outputs of the scheduling engine.
*   Simulation Utilities (e.g., `simulation_runner_utils.py`, `clear_simulation_db.py`): Scripts to manage and run simulations, and to clean up simulation-related data.

This comprehensive analysis provides a detailed understanding of the program's current state, its functionalities, and how its various components interact, structured for clear interpretation by AI agents for potential recoding or further development.