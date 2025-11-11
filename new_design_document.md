# New Design Document: Scheduler Program Rebuild

## 1. Introduction and Objectives

This document outlines the redesigned architecture and features for the Scheduler Program, aiming to improve functionality, simplify complexity, and align with modern best practices. The existing codebase, as analyzed in `codebase_analysis.md`, has been identified as "overcomplicated and badly written" in certain areas, exhibiting issues such as unclear logic, inefficient algorithms, and poor separation of concerns.

The primary objectives of this redesign are:
*   To simplify the implementation of existing features.
*   To improve the efficiency and robustness of data processing and configuration management.
*   To enhance modularity and maintainability, making the system easier to extend and debug.
*   To align the program with modern software design principles, including clear API boundaries and explicit data validation.
*   To provide a clear, concise, and unambiguous blueprint for AI agents to recode the entire application.

## 2. Identified Areas for Improvement in the Existing Program

Based on the `codebase_analysis.md`, the following areas have been identified for significant improvement:

### 2.1. Data Preprocessing (`add_day_column.py`)
*   **Implicit Data Assumptions**: The current script implicitly assumes the presence and format of `Date` and `Time` columns. Lack of explicit validation can lead to runtime errors with malformed input.
*   **Limited Robustness**: Error handling is generic (`try-except Exception`) and does not differentiate between specific data parsing issues or file I/O problems.
*   **Monolithic Functionality**: The script combines file loading, data transformation, and file saving into a single flow, limiting reusability of individual components.
*   **Time Formatting Logic**: The time formatting logic is somewhat rigid and could be more flexible or leverage standard datetime formatting more effectively.

### 2.2. Configuration Management (`switch_config.py`)
*   **Lack of Schema Validation**: Configuration files (`scheduling_config.json` and profiles) lack a defined schema, making them prone to errors if parameters are missing, misspelled, or have incorrect types.
*   **File-based Profile Management**: While functional, managing profiles as individual JSON files in a directory can become cumbersome for a large number of profiles or when more complex metadata (e.g., profile descriptions, versioning) is required.
*   **Tight Coupling of CLI and Logic**: The command-line interface logic is tightly coupled with the core configuration management functions, making it harder to reuse the configuration logic independently (e.g., for a GUI or an API).
*   **Large Default Configuration**: The `default_config` in `create_profile` is hardcoded and extensive, making it less flexible for dynamic initialization or partial profile creation.
*   **Backup Mechanism**: The timestamped backup mechanism is simple but could be improved with a more robust versioning system or integration with a proper database.

### 2.3. Current Optimization Algorithm Limitations

Based on the analysis of `perfect_scheduling_optimized.py`, the current scheduling algorithm primarily employs a heuristic, iterative improvement approach. While functional, it presents several limitations:

*   **Heuristic Nature**: The algorithm relies on iterative "moves" of agents (changing start times or day-off patterns) to improve staffing gaps. This approach does not guarantee global optimality and may get stuck in local optima, meaning it might not find the absolute best possible schedule.
*   **Greedy Approach in Phase 1**: Phase 1 focuses on addressing the "worst understaffed intervals" by moving agents from overstaffed areas. While effective for initial coverage, this greedy approach might not consider the broader impact of moves on overall schedule quality or future iterations.
*   **Limited Constraint Handling**: Hard constraints (e.g., maximum shifts per day, minimum rest) are implicitly handled or assumed by the input data (e.g., `allowed_start_times`, `DAY_OFF_PATTERNS`). The algorithm doesn't explicitly model and enforce complex constraints, which can lead to suboptimal solutions or invalid schedules if inputs are not perfectly curated.
*   **Scalability Concerns**: For a very large number of agents, complex shift patterns, or longer planning horizons, the iterative search space can become vast. The current approach might struggle to find good solutions efficiently as the problem size grows.
*   **Lack of Explicit Objective Function Optimization**: While it aims to reduce gaps, the algorithm doesn't explicitly define and optimize a clear mathematical objective function (e.g., minimizing total cost, maximizing coverage percentage) in a way that a formal optimization solver would. The "improvement" metric is a simple heuristic.
*   **Team Constraint Application**: Team constraints are applied during initial schedule creation and during Phase 1 optimization (moving entire teams). However, the individual pattern changes in Phase 1 and Phase 2 do not directly consider team-level impacts beyond the initial assignment, which could lead to sub-optimal team cohesion.
*   **Parameter Tuning**: The effectiveness of the heuristic relies heavily on parameters like `iterations`, `phase1_ratio`, and `max_moves_per_iteration`. Tuning these for optimal performance can be challenging and problem-specific.

**Addressing Limitations in the New Design**:

The proposed new design, particularly the **Scheduling Optimization Engine** (Section 4), aims to address these limitations by shifting towards a more formal optimization approach, likely leveraging **Integer Linear Programming (ILP)** as the primary solver. This will allow for:

*   **Guaranteed Optimality (or Near-Optimality)**: ILP solvers can find globally optimal solutions for well-formulated problems, ensuring the "best" schedule according to the defined objective.
*   **Explicit Constraint Modeling**: Hard and soft constraints can be precisely defined as mathematical inequalities, allowing the solver to enforce them rigorously.
*   **Scalability with Dedicated Solvers**: Leveraging mature ILP solvers (e.g., PuLP, GLPK) can handle larger problem instances more efficiently than custom heuristics.
*   **Clear Objective Function**: The optimization will be driven by a precisely defined mathematical objective (e.g., minimizing total gap, minimizing cost, maximizing coverage), providing a quantifiable measure of schedule quality.
*   **Integrated Team Constraints**: Team-based constraints can be directly incorporated into the ILP model, ensuring that team cohesion and restrictions are respected throughout the optimization process.
*   **Reduced Heuristic Dependence**: While heuristics can still be used for pre-processing or post-processing, the core optimization will rely on a more robust mathematical framework.

## 3. Redesigned Features

### 3.1. Data Preprocessing Service

**Objective**: To provide a robust, modular, and extensible service for preparing raw forecast data, ensuring data quality and consistency for downstream scheduling processes.

**Proposed Approach**:
*   **Consolidated Functionality**: The core data preprocessing logic, including reading input data, performing transformations (like adding the 'Day' column and standardizing 'Time' from `add_day_column.py`), and initial data validation, will be encapsulated within a single, cohesive `data_processor.py` module. This streamlines the data flow and reduces file overhead for simpler operations. For more complex transformations or diverse input/output formats, internal functions within `data_processor.py` can be expanded or external helper modules can be introduced as needed, adhering to the 200-300 line limit.
*   **Explicit Data Validation**: Implement data validation using a library like `Pydantic` or `Pandera` to define expected schemas for input and output DataFrames. This ensures data integrity and provides clear error messages.
*   **Configurable Transformations**: Allow transformations to be configured (e.g., which columns to process, target formats) via the Configuration Service.
*   **Improved Error Handling**: Implement specific exception types for data parsing errors, file I/O errors, and validation failures, providing more informative feedback.

**Example Flow**:
```mermaid
graph TD
    A[Raw Forecast Data] --> B{Data Loader}
    B --> C{Data Validator (Input Schema)}
    C -- Validated Data --> D{Data Transformer}
    D -- Transformed Data --> E{Data Validator (Output Schema)}
    E -- Validated Output --> F{Data Exporter}
    F --> G[Processed Forecast Data]
```

### 3.2. Configuration Management Service

**Objective**: To provide a centralized, schema-validated, and easily manageable system for application configurations and scheduling profiles, decoupled from the CLI.

**Proposed Approach**:
*   **Configuration Schema Definition**: Define a comprehensive configuration schema using `Pydantic` (or similar) to enforce data types, required fields, and valid ranges for all parameters. This will prevent malformed configurations.
*   **Abstracted Storage Layer**: Decouple configuration storage from the file system. Initially, it can still use JSON files, but the service should be designed to easily switch to a database (e.g., SQLite) for profiles in the future without changing core logic.
*   **`ConfigurationService` Class**: A dedicated class to encapsulate all configuration operations:
    *   `load_config(name: str) -> ConfigModel`: Loads a specific configuration profile by name.
    *   `save_config(name: str, config: ConfigModel)`: Saves a configuration.
    *   `get_current_config() -> ConfigModel`: Retrieves the currently active configuration.
    *   `set_current_config(name: str)`: Sets an existing profile as the active configuration.
    *   `list_profiles() -> List[str]`: Lists available profile names.
    *   `delete_profile(name: str)`: Deletes a profile.
    *   `create_default_profile(name: str) -> ConfigModel`: Creates a new profile with default values based on the schema.
*   **CLI as a Thin Layer**: The command-line interface (`switch_config.py` equivalent) will become a thin wrapper around the `ConfigurationService`, handling argument parsing and user interaction, but delegating all core logic to the service.
*   **Versioning/Backup**: Implement a more robust versioning system for the active configuration, potentially by storing historical configurations in a dedicated `history` table if a database is used, or by maintaining a limited number of timestamped backups.

**Example `ConfigModel` Structure (Pydantic)**:
```python
from pydantic import BaseModel, Field
from typing import Dict, Any

class ConstantsConfig(BaseModel):
    shift_length: int = Field(..., description="Duration of a single shift in hours.")
    # ... other constants

class OptimizationConfig(BaseModel):
    iterations: int = Field(..., ge=1, description="Number of optimization iterations.")
    # ... other optimization parameters

class SchedulingConfig(BaseModel):
    constants: ConstantsConfig
    pattern_distribution: Dict[str, Any] # Placeholder, define detailed schema later
    demand_analysis: Dict[str, Any] # Placeholder
    shift_scoring: Dict[str, Any] # Placeholder
    optimization: OptimizationConfig
    # ... other top-level configuration sections
```

## 4. New Overall System Architecture

The redesigned system will adopt a more service-oriented or layered architecture, promoting clear separation of concerns, reusability, and scalability. The high-level flow involves user input of forecast data and FTE numbers, optimization based on configured algorithms, and professional visual output including recommendations and detailed shift assignments.

```mermaid
graph TD
    A[User Interface (CLI/Future GUI)] --> B(Configuration Service)
    A -- Forecast IDP & FTE --> C(Data Preprocessing Service)
    A --> D(Simulation Management Service)

    C -- Processed Data & FTE --> E(Scheduling Optimization Engine)
    B -- Configuration (Altgro Settings) --> E
    D -- Simulation Parameters --> E

    E -- Optimized Schedules & Recommendations --> F(Reporting & Visualization Service)
    E -- Simulation Results --> F
    E -- Outputs --> G[Data Persistence Layer]

    F -- Professional Visualizations & Recommendations --> H[Dashboard/Reports]
    G -- Stores --> I[Raw Data]
    G -- Stores --> J[Processed Data]
    G -- Stores --> K[Configurations]
    G -- Stores --> L[Optimized Schedules]
    G -- Stores --> M[Simulation Logs/Results]

    subgraph Core Services
        B
        C
        D
        E
        F
    end

    subgraph Data Layer
        G
        I
        J
        K
        L
        M
    end
```

**Explanation of Redesigned Components**:

*   **User Interface (UI)**: This layer handles user interaction, specifically taking the "forecast IDP with the number of FTE" as input. Initially, it will be the existing CLI (`switch_config.py` and `add_day_column.py` equivalents), but designed to be a thin client that interacts with the underlying services. This allows for easy integration of future GUIs or APIs to provide a "more professional looking" interface.

*   **Configuration Service**:
    *   **Responsibility**: Manages all application configurations and scheduling profiles. Provides an API for loading, saving, switching, and validating configurations. This service will store the "altgro settings" mentioned by the user.
    *   **Key Features**: Schema validation, abstracted storage (file-based initially, easily migratable to DB), versioning.
    *   **Technology**: Python with `Pydantic` for schema definition, `json` for file storage.

*   **Data Preprocessing Service**:
    *   **Responsibility**: Handles all data ingestion, validation, transformation, and export. This includes processing the "forecast IDP" and integrating the "number of FTE" for use by the optimization engine.
    *   **Key Features**: Modular data loaders/transformers/exporters, explicit data validation, configurable transformations.
    *   **Technology**: Python with `pandas` for data manipulation, `argparse` for CLI, `Pandera` or `Pydantic` for data schema validation.

*   **Scheduling Optimization Engine**:
    *   **Responsibility**: The core logic for generating optimized schedules. This component will "best assign the FTE to the most optimized" based on the "altgro settings" provided by the Configuration Service and the processed forecast data.
    *   **Key Features**: Takes validated inputs, applies scheduling algorithms, and produces structured outputs including detailed shift assignments.
    *   **Technology**: Python (e.g., `perfect_scheduling_optimized.py` equivalent), potentially `SciPy`, `PuLP`, or custom optimization algorithms.

*   **Simulation Management Service**:
    *   **Responsibility**: Manages the execution of scheduling simulations, including setting up simulation environments, running multiple scenarios, and collecting results.
    *   **Key Features**: Orchestrates simulation runs, manages input parameters, logs simulation progress.
    *   **Technology**: Python, potentially leveraging multiprocessing or asynchronous programming for parallel simulations.

*   **Reporting & Visualization Service**:
    *   **Responsibility**: Processes raw simulation outputs and optimized schedules to generate "visual output and recommendations" and present the "shift as coded as DOW, Start and end Time, I.e SUN, OFF, Mon, TUE,WED etc... 10am, 19am." This service is key to making the program "more professional looking."
    *   **Key Features**: Data aggregation, metric calculation, generation of actionable recommendations, and integration with visualization libraries for polished outputs.
    *   **Technology**: Python with `pandas` for data analysis, `Matplotlib`/`Seaborn`/`Plotly` for plotting, potentially `Flask`/`Dash` for interactive dashboards (replacing `optimizer_dashboard.html` and `enhanced_dashboard_fixed.py`).

*   **Data Persistence Layer**:
    *   **Responsibility**: Centralized storage for all persistent data, including raw input data, processed data, configuration profiles, optimized schedules, and simulation results.
    *   **Proposed Data Models**:
        *   **`ForecastData`**: Schema for raw and processed forecast data (Date, Time, Day, etc.).
        *   **`SchedulingConfig`**: Schema for configuration parameters (as defined by `Pydantic` models).
        *   **`OptimizedSchedule`**: Schema for the output of the scheduling engine, including `DayOfWeek`, `StartTime`, `EndTime`, and `Assignment` details.
        *   **`SimulationResult`**: Schema for simulation metadata and performance metrics.
    *   **Technology**: Initially, structured directories and JSON/CSV files. For a more robust solution, consider `SQLite` for local development/small deployments, or a more scalable database (e.g., PostgreSQL) for larger applications.

## 5. Structure for AI Consumption

This document is structured with clear headings and subheadings to facilitate parsing by AI agents. Key terms are defined, and relationships between components are illustrated using Mermaid diagrams.

*   **Clear Headings**: Each section and subsection has a descriptive heading.
*   **Bullet Points**: Used for lists of features, responsibilities, and improvements.
*   **Mermaid Diagrams**: Provide visual representations of data flow and architectural components.
*   **Explicit Technology Suggestions**: Where applicable, specific libraries or technologies are suggested to guide implementation.
*   **Schema Examples**: Python `Pydantic` examples are provided to illustrate proposed data models.

The goal is to minimize ambiguity and provide a precise blueprint for automated code generation. Each service should be implemented as a distinct module or package, with clearly defined interfaces (functions, classes, API endpoints).

## 6. Mathematical Problem of the Scheduler Solver and Solutions

The core of the Scheduler Program is a resource allocation and scheduling optimization problem. Mathematically, this can be characterized as follows:

### 6.1. Problem Definition

Given:
*   **Demand Forecast (IDP)**: A time-series dataset representing the expected workload or demand at various time intervals (e.g., 15-minute, hourly) over a planning horizon (e.g., daily, weekly). This includes the "forecast IDP" input.
*   **Available Resources (FTE)**: The number of Full-Time Equivalents (or equivalent units of labor/capacity) available for assignment. This is the "number of FTE" input.
*   **Shift Patterns**: A set of predefined or configurable shift types, each with a start time, end time, and associated breaks.
*   **Constraints**:
    *   **Hard Constraints**: Must be satisfied for a valid schedule. Examples include:
        *   Total assigned FTE for any time interval must not exceed available FTE.
        *   Each assigned FTE must adhere to a valid shift pattern.
        *   Legal working hour limits (e.g., maximum daily/weekly hours).
        *   Minimum rest periods between shifts.
    *   **Soft Constraints**: Desirable but can be violated at a cost. Examples include:
        *   Minimizing overstaffing or understaffing at any given time.
        *   Maximizing coverage during peak demand periods.
        *   Balancing workload distribution among FTEs.
        *   Employee preferences (if applicable).
*   **Objective Function**: A mathematical expression to be minimized or maximized, representing the "most optimized" assignment. Common objectives include:
    *   Minimizing the total cost (e.g., labor cost, overtime cost, cost of understaffing/overstaffing).
    *   Maximizing service level (e.g., percentage of demand covered).
    *   Minimizing variance between demand and assigned capacity.

The problem is to assign the available FTEs to specific shift patterns over the planning horizon such that all hard constraints are met, and the objective function is optimized (e.g., minimized cost, maximized coverage), while considering the soft constraints.

This is typically a **Mixed-Integer Programming (MIP)** problem, specifically a type of **Staff Scheduling Problem** or **Workforce Scheduling Problem**.

### 6.2. Potential Solution Approaches (Algorithms)

Given the nature of this optimization problem, several algorithmic approaches can be considered for the "altgro" (algorithm) settings:

1.  **Linear Programming (LP) / Integer Linear Programming (ILP)**:
    *   **Concept**: Formulate the problem as a set of linear equations and inequalities (constraints) and an objective function, where decision variables are integers (e.g., 0 or 1 for assigning an FTE to a shift).
    *   **Pros**: Can find globally optimal solutions for well-defined problems. Mature solvers (e.g., GLPK, CPLEX, Gurobi, PuLP, SciPy's `linprog`) are available.
    *   **Cons**: Can be computationally intensive for very large instances (many FTEs, long planning horizons, complex shift patterns). Requires precise mathematical formulation.
    *   **Relevance**: Highly suitable for the core optimization engine, especially if the problem can be accurately linearized.

2.  **Constraint Programming (CP)**:
    *   **Concept**: Focuses on defining variables and constraints, and then using a solver to find values for the variables that satisfy all constraints. More flexible for non-linear or complex logical constraints than pure ILP.
    *   **Pros**: Good for problems with many logical constraints. Can handle complex relationships more naturally.
    *   **Cons**: May not always find optimal solutions as efficiently as ILP for purely linear problems.
    *   **Relevance**: Useful if the scheduling rules involve intricate logical dependencies that are hard to express linearly.

3.  **Heuristic and Metaheuristic Algorithms**:
    *   **Concept**: These algorithms do not guarantee optimality but aim to find "good enough" solutions within a reasonable time, especially for very large or complex problems where exact methods are intractable. Examples include Genetic Algorithms, Simulated Annealing, Tabu Search, Ant Colony Optimization.
    *   **Pros**: Can handle large-scale problems and complex, non-linear objective functions or constraints. More flexible in modeling real-world complexities.
    *   **Cons**: Do not guarantee optimality. Performance can vary and requires careful tuning.
    *   **Relevance**: Can be used as a fallback or complementary approach when exact solvers are too slow, or for exploring a wider range of solutions. The existing `perfect_scheduling_optimized.py` might already employ some heuristic elements.

4.  **Simulation-Based Optimization**:
    *   **Concept**: Combines simulation with an optimization algorithm. The simulation model evaluates the performance of a given schedule, and the optimizer iteratively adjusts the schedule based on simulation feedback.
    *   **Pros**: Excellent for problems with uncertainty or dynamic elements (e.g., fluctuating demand, employee absenteeism).
    *   **Cons**: Can be very computationally expensive due to repeated simulations.
    *   **Relevance**: The presence of `simulation_runner_utils.py` suggests this might already be a part of the current system or a desired future capability.

### 6.3. Recommended Approach for the Rebuild

For the rebuilt program, a hybrid approach is often most effective:

*   **Primary Solver**: We will use **Google OR-Tools' CP-SAT solver** for the core assignment problem. This provides a powerful and flexible framework for finding optimal or near-optimal solutions, especially well-suited for problems with complex logical constraints and integer variables.
*   **Heuristics/Post-processing**: Implement **heuristics** for handling complex soft constraints or for fine-tuning solutions generated by the CP-SAT solver. For example, after generating a base schedule, a heuristic could adjust shifts slightly to improve employee satisfaction without violating hard constraints.
*   **Configuration-Driven Algorithm Selection**: The "altgro settings" in the Configuration Service should allow users to select different optimization strategies or tune parameters for the chosen algorithms. This could include:
    *   Setting time limits for the solver.
    *   Adjusting weights for different soft constraints in the objective function.

This approach balances the need for optimal solutions with computational feasibility and flexibility for real-world scenarios. The `OptimizedSchedule` data model should clearly capture the output of this solver, including `DayOfWeek`, `StartTime`, `EndTime`, and `Assignment` details, as requested.