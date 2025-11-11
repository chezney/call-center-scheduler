# - [x] Plan for Advanced Schedule Optimization Simulation (Integrated with Dashboard)

## - [x] 1. Objective

- [x] To integrate a hyperparameter simulation system directly into the `optimizer_dashboard.html`, allowing users to define, run, monitor, and analyze multiple scheduling optimization scenarios with varying configurations to identify the settings that produce the best possible schedule based on predefined metrics. This will replace manual trial-and-error and separate script-based simulation.

## - [x] 2. Core Components

### - [x] 2.1. Configuration Space Definition
   - [x] Identify all relevant parameters in `scheduling_config.json` (and potentially `start_times.csv`) that can be tuned.
   - [x] For each parameter, define a default range or a set of discrete values.
   - [x] **This will be configurable by the user through UI elements within `optimizer_dashboard.html`.**
     - Example (defaults, user can override):
       - `high_demand_period_weight`: [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
       - `overnight_period_weight`: [0.1, 0.3, 0.5, 0.8, 1.0, 1.2, 1.5]
       - `allow_split_day_offs`: [true, false]
       - `business_hours_boost`: [1.0, 1.1, 1.2, 1.3]
       - etc.
   - [x] Consider dependencies between parameters for UI representation (e.g., `split_day_offs_percentage` is only relevant if `allow_split_day_offs` is true).

### - [x] 2.2. Backend Simulation Engine & API (Python Web Server)
   - [x] **API Endpoints:**
     - [x] `POST /api/simulations`: To start a new simulation run with user-defined parameters.
     - [x] `GET /api/simulations/{simulation_id}/status`: To get the progress/status of an ongoing simulation.
     - [x] `GET /api/simulations/{simulation_id}/results`: To retrieve results of a completed simulation.
     - [x] `POST /api/simulations/{simulation_id}/stop`: To request stopping an ongoing simulation.
     - [x] `GET /api/simulations`: To list all past and ongoing simulations.
   - [x] **Backend Logic:**
     - [x] Manage the simulation lifecycle (queueing, execution, completion, error handling).
     - [x] Utilize utility functions from `simulation_runner_utils.py` (e.g., `update_config_from_params`, `run_optimization_core`) to:
       - [x] Create temporary `scheduling_config.json` for each simulation iteration.
       - [x] Execute the core optimization logic (from `perfect_scheduling_optimized.py`).
     - [x] Ensure each run is independent and output files/data are managed appropriately.
     - [x] Implement mechanisms for handling potentially long-running simulation tasks without blocking the server (e.g., background workers, asynchronous tasks).
   - [x] **Data Handling:**
     - [x] Storing simulation configurations, parameters, progress, and results.

### - [x] 2.3. Frontend Interface (`optimizer_dashboard.html`)
   - [x] **Parameter Configuration:**
     - [x] UI elements (input fields, sliders, dropdowns) for users to define/select parameter ranges for simulation.
     - [~] Ability to load/save parameter sets (simulation parameters can be baseline-loaded from main config; dedicated simulation parameter set save/load not present).
   - [x] **Simulation Control:**
     - [x] Buttons/controls to "Start Simulation", "Stop Simulation".
   - [x] **Monitoring & Progress:**
     - [x] A section to display a list of current and past simulations.
     - [~] Real-time or polling-based display of status for ongoing simulations (detailed progress like percentage/iteration/ETA not shown).
   - [x] **Results Display:**
     - [x] A dedicated section to display results of completed simulations.
     - [x] Table view of configurations used, scores, and key individual metrics.
     - [x] Basic sorting and filtering capabilities for results.
     - [ ] Potential for simple visualizations of key metrics.

### - [x] 2.4. Evaluation Metrics & Scoring Function
   - [x] Define clear, quantifiable metrics to evaluate schedule quality. These could include:
     - [x] **Primary Metric:** Overall Coverage Ratio (target: as close to 1.00 as possible).
     - [x] **Secondary Metrics (Penalties/Bonuses):**
       - [x] Number of Understaffed Intervals (target: 0).
       - [ ] Severity of Understaffing (sum of negative gaps).
       - [x] Number of Overstaffed Intervals (target: minimize).
       - [ ] Severity of Overstaffing.
       - [x] **Shoulder Balance Metric:** Quantify balance at start vs. end of HOOP.
       - [ ] HOOP Violations.
       - [x] Agent Pattern Distribution.
   - [x] Develop a scoring function that combines these metrics into a single score.
     - Example: `Score = (CoverageRatio * W1) - (UnderstaffedIntervals * W2) - (UnderstaffingSeverity * W3) - (ShoulderImbalance * W4)`
   - [x] **Metrics and scores will be calculated by the backend and displayed in the GUI for user analysis.**

### - [x] 2.5. Results Logging, Storage, and Presentation
   - [x] **Backend:** Store the configuration used, the resulting score, and individual metrics for each run in a structured format (e.g., SQLite database, JSON files).
   - [x] **Frontend:** Results will be fetched from the backend and presented within the `optimizer_dashboard.html` GUI, allowing for interactive viewing and basic analysis.

## - [x] 3. Potential Algorithms/Approaches for Exploring Configuration Space
(These algorithms will be implemented in the backend and potentially selectable via the UI)

### - [x] 3.1. Grid Search
   - [x] Exhaustively tries all possible combinations of the defined discrete parameter values.
   - [x] Simple to implement but can be computationally expensive.
### - [x] 3.2. Random Search
   - [x] Randomly samples a defined number of combinations from the parameter space.
   - [ ] Can be more efficient if only a few parameters are truly influential.
### - [ ] 3.3. Bayesian Optimization (Advanced)
   - [ ] Uses a probabilistic model to focus the search on promising areas.
   - [ ] Libraries: `scikit-optimize` (skopt), `Optuna`.
### - [ ] 3.4. Genetic Algorithms (Advanced)
   - [ ] Simulates evolution of configurations.
   - [ ] Libraries: `DEAP`.

## - [x] 4. Implementation Steps

### - [x] Phase 1: Core Backend API & Basic Frontend for Simulation Control
   1. - [x] **Backend: Initial API Development**
      - [x] Design and implement basic API endpoints:
        - [x] `POST /api/simulations` (to start)
        - [x] `GET /api/simulations/{simulation_id}/status` (basic status)
      - [x] Develop backend logic to receive parameters and initiate a single, synchronous simulation run using existing utilities (`update_config_from_params`, `run_optimization_core` from `simulation_runner_utils.py`).
      - [x] Basic in-memory storage for active simulation status for this phase.
   2. - [x] **Frontend: Basic Simulation Configuration UI**
      - [x] In `optimizer_dashboard.html`, develop UI elements for users to define a few key parameter ranges (e.g., `high_demand_period_weight`, `overnight_period_weight`).
      - [x] Add a "Start Simulation" button.
   3. - [x] **Integration: Basic Frontend-Backend Communication**
      - [x] Connect "Start Simulation" button to call the `POST /api/simulations` endpoint.
      - [x] Display a simple "Simulation Started" confirmation and simulation ID from the backend.
   4. - [x] **Refactor Core Optimization Logic (If Needed)**
      - [x] Ensure `perfect_scheduling_optimized.py` functions are robustly callable as a module by the backend simulation engine. (Re-verify based on original plan's `[x]`)

### - [x] Phase 2: Enhanced Simulation Management, Monitoring, and Results Display
   1. - [x] **Backend: Asynchronous Task Management & Persistent Storage**
      - [x] Implemented asynchronous execution (threading) for starting simulations.
      - [x] Setup SQLite database (`simulations.db`) for metadata, status, and results tracking.
      - [x] Integrated `POST /api/simulations` and `GET /api/simulations/<simulation_id>/status` with SQLite.
      - [x] Implement remaining API endpoints:
        - [x] `GET /api/simulations/{simulation_id}/results`
        - [x] `POST /api/simulations/{simulation_id}/stop`
        - [x] `GET /api/simulations` (list simulations)
   2. - [x] **Frontend: Simulation Monitoring and Progress Display**
      - [x] Develop UI in `optimizer_dashboard.html` to list ongoing and completed simulations (fetches from `GET /api/simulations`).
      - [~] Implement polling or WebSocket-based updates to display status for ongoing simulations (detailed progress like percentage/iteration/ETA not shown).
      - [x] Add UI controls to trigger the "Stop Simulation" API call.
   3. - [x] **Frontend: Results Visualization**
      - [x] Design and implement a section/modal in `optimizer_dashboard.html` to display result file paths (fetched from `GET /api/simulations/{simulation_id}/results`).
      - [x] Design and implement a section in `optimizer_dashboard.html` to display results (table view) fetched from `GET /api/simulations/{simulation_id}/results`.
      - [x] Include configuration parameters, overall score, and key individual metrics.
   4. - [x] **Evaluation & Scoring Integration**
      - [x] Ensure the backend calculates and stores scores using the "Evaluation Metrics & Scoring Function" for each run.
      - [x] Ensure scores and metrics are passed to the frontend for display.

### - [x] Phase 3: Advanced Features & User Experience Refinements
   1. - [x] **UI: Expand Parameter Configuration**
      - [x] Allow more parameters from `scheduling_config.json` to be configured via the UI in `optimizer_dashboard.html`.
      - [x] Implement pre-filled default ranges for simulation parameter inputs.
      - [x] Add "Use Current Settings as Simulation Baseline" button to easily populate simulation inputs.
      - [x] Implement UI support for parameter dependencies.
   2. - [x] **UI: Refine Evaluation Metrics Display**
      - [~] Implement display for the Shoulder Balance Metric (displayed with other metrics); more nuanced scoring visualization not implemented.
   3. - [x] **Backend & UI: Search Algorithm Selection**
      - [x] Implement at least Grid Search and Random Search in the backend.
      - [x] Add UI elements to allow users to select the desired search algorithm and its specific settings (e.g., number of random samples).
   4. - [ ] **UI: Advanced Results Analysis**
      - [x] Add sorting and filtering capabilities to the results table in the GUI.
      - [ ] Consider simple client-side charting for key metrics if feasible.
   5. - [ ] **Backend: Investigate Advanced Optimization Algorithms (Optional)**
      - [ ] Based on performance and need, investigate and implement Bayesian Optimization or Genetic Algorithms.
      - [ ] If implemented, add UI options to select and configure them.

## - [ ] 6. Tools and Technologies
   - [ ] **Backend:**
     - [ ] **Python**
     - [ ] **Python Web Framework** (e.g., Flask, FastAPI - to be decided)
     - [ ] **Pandas:** For data manipulation.
     - [ ] **Asynchronous Task Queue (Optional):** (e.g., Celery, RQ, or built-in asyncio/threading) - for managing long-running simulations.
     - [ ] **Database (Recommended):** (e.g., SQLite for simplicity, or PostgreSQL/MySQL for more robust needs) - for storing simulation data.
     - [ ] **Optimization Libraries (Optional, Phase 3):** `Optuna`, `scikit-optimize`, `DEAP`.
   - [ ] **Frontend:**
     - [ ] **HTML**
     - [ ] **CSS** (potentially a framework like Bootstrap or Tailwind CSS for faster UI development)
     - [ ] **JavaScript** (potentially a framework/library like Vue.js, React, or just vanilla JS with Fetch API for AJAX)
   - [ ] **General:**
     - [ ] **Git:** For version control.

## - [ ] 6. Success Criteria
   - [ ] Users can define, run, monitor, and stop hyperparameter simulations directly from the `optimizer_dashboard.html` interface.
   - [ ] The GUI provides clear feedback on simulation configuration, progress, and results.
   - [ ] The system identifies configuration settings that consistently result in:
     - [ ] Coverage Ratio >= 0.99 (or as high as possible).
     - [ ] Zero understaffed intervals.
     - [ ] Balanced staffing at the start and end of HOOP.
     - [ ] Minimized overstaffing.
   - [ ] The integrated simulation process is significantly more user-friendly and efficient than manual tuning or separate scripts.
   - [ ] The backend can handle multiple concurrent users or simulations (if applicable) and long-running tasks without crashing or becoming unresponsive.

## - [ ] 7. Next Steps for Discussion:
   - [ ] Confirm choice of Python web framework (e.g., Flask, FastAPI).
   - [ ] Decide on the approach for asynchronous task handling (e.g., `asyncio`, `threading`, Celery).
   - [ ] Detail the specific API endpoint request/response schemas.
   - [ ] Choose a database/storage solution for simulation configurations and results (e.g., SQLite, file-based, other RDBMS).
   - [ ] Prioritize UI elements and features for the initial frontend development in Phase 1.
   - [ ] Define the "Shoulder Balance Metric" more concretely for implementation.
   - [ ] Finalize the initial set of parameters to be exposed in the UI for Phase 1.
   - [ ] Discuss choice of CSS framework and JavaScript library/framework for the frontend, if any.