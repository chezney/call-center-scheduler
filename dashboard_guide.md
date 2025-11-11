# Scheduling Optimizer Dashboard Guide

## Accessing the Dashboard

The dashboard application is running at: **http://127.0.0.1:5000**

If your browser didn't open automatically:
1. Open your web browser manually
2. Navigate to http://127.0.0.1:5000

To stop the dashboard when finished, press **Ctrl+C** in the terminal where you ran the script.

## Using the Dashboard

### 1. Load Schedule Data

![Load Data Section](https://i.imgur.com/example1.png)

- **Schedule File**: Select one of your generated schedule files (e.g., agent_schedules_perfect_*.csv)
- **Gap Analysis File**: Select the corresponding gap analysis file
- **Forecast File**: Default is idp_forecast.csv
- Click **Load Data** to analyze and visualize the schedule

### 2. Schedule Metrics

This section shows key metrics about your schedule:
- **Coverage Ratio**: How well staffing meets requirements (higher is better)
- **Understaffed Intervals**: Time periods with too few agents
- **Balanced Intervals**: Perfectly balanced periods
- **Overstaffed Intervals**: Time periods with excess agents

You'll also see:
- Worst cases of understaffing and overstaffing
- Pattern distribution visualization showing how agent patterns are distributed

### 3. Staffing Visualization

This section shows graphical charts of:
- Required staff (blue line)
- Actual staff (red line)
- Overstaffed areas (green shading)
- Understaffed areas (red shading)

### 4. Configuration Management

![Configuration Section](https://i.imgur.com/example2.png)

- **Load Configuration Profile**: Select and load saved configurations from previously saved `.json` files. This allows you to quickly switch between different optimization strategies using the file dialog.
- **Save Current Configuration**: Save your current settings as a named profile (a `.json` file). This is useful for reusing configurations or sharing them. You'll be prompted to name your configuration file.

The dashboard provides several tabs for editing different configuration parameters. Below is a detailed explanation of each setting found under these tabs. These settings directly correspond to the `scheduling_config.json` file and can be adjusted via input fields, checkboxes, and selectors within the dashboard.

#### Constants
These are fundamental settings that define basic parameters for scheduling.

-   **`shift_length`**:
    *   **Purpose**: Defines the standard length of a work shift in hours.
    *   **Configuration**: Enter a numerical value (e.g., `9.0` for a 9-hour shift) into the designated input field. This value is used to calculate agent availability.
-   **`intervals_per_day`**:
    *   **Purpose**: Specifies how many intervals a 24-hour day is divided into for scheduling purposes (e.g., 48 for 30-minute slots, 96 for 15-minute slots).
    *   **Configuration**: Enter an integer into the input field. This affects the granularity of the schedule.

#### Pattern Distribution
Settings related to how day-off patterns are distributed among agents.

-   **`use_dynamic_weights`**:
    *   **Purpose**: Determines if the system should dynamically adjust the weighting of day-off patterns.
    *   **Configuration**: Toggle a checkbox. `True` (checked) enables dynamic adjustments, `false` (unchecked) might use predefined or equal weights.

#### Demand Analysis
Parameters for analyzing and categorizing demand levels.

-   **`high_demand_threshold_percentile`**:
    *   **Purpose**: Sets the percentile to define "high demand" periods. Intervals with demand above this percentile are considered high demand.
    *   **Configuration**: Enter a numerical value (0-100) in the input field.
-   **`low_demand_threshold_percentile`**:
    *   **Purpose**: Sets the percentile to define "low demand" periods. Intervals with demand below this percentile are considered low demand.
    *   **Configuration**: Enter a numerical value (0-100) in the input field.

#### Shift Scoring
These settings influence how the desirability or effectiveness of different shifts is calculated.

-   **`peak_coverage_max_boost`**:
    *   **Purpose**: Provides a scoring boost to shifts covering peak demand times.
    *   **Configuration**: Enter a numerical multiplier (e.g., `2.0`) in the input field. Higher values give stronger preference to peak coverage.
-   **`overnight_adjustment`**:
    *   **Purpose**: Adjusts the score for shifts during overnight hours.
    *   **Configuration**: Enter a numerical multiplier in the input field. Values < 1.0 deprioritize, > 1.0 prioritize overnight shifts.
-   **`business_hours_boost`**:
    *   **Purpose**: Provides a scoring boost for shifts within standard business hours.
    *   **Configuration**: Enter a numerical multiplier (e.g., `1.3`) in the input field.

#### Hours of Operation
Defines the operating hours for the business.

-   **`is_24_7`**:
    *   **Purpose**: Indicates if the business operates 24/7.
    *   **Configuration**: Toggle a checkbox. If unchecked, specific daily hours must be defined below.
-   **`days`**:
    *   **Purpose**: Defines operational status and hours for each day if not 24/7.
    *   **Configuration**: For each day of the week (`Monday` through `Sunday`) listed in the dashboard:
        *   Set **`start_time`** using a time input field (e.g., "06:00").
        *   Set **`end_time`** using a time input field (e.g., "22:00").
        *   Toggle **`is_operational`** using a checkbox to mark the day as open or closed.

#### Team Constraints
Settings related to team scheduling and structure.

-   **`enforce_team_start_times`**:
    *   **Purpose**: If enabled, the optimizer tries to schedule entire teams to start simultaneously.
    *   **Configuration**: Toggle a checkbox.
-   **`default_team_size`**:
    *   **Purpose**: Specifies the standard number of agents in a team.
    *   **Configuration**: Enter an integer in the input field.
-   **`allow_partial_teams`**:
    *   **Purpose**: If enabled, allows teams to be scheduled even if they don't meet the `default_team_size`.
    *   **Configuration**: Toggle a checkbox.
-   **`team_start_time_strategy`**:
    *   **Purpose**: Defines how team start times are determined (e.g., "demand_based").
    *   **Configuration**: Select a strategy from a dropdown list or enter text if it's a free-form field.

#### Optimization
Parameters that control the behavior of the scheduling optimization algorithm.

-   **`iterations`**:
    *   **Purpose**: The number of iterations the optimization algorithm will run.
    *   **Configuration**: Enter an integer in the input field.
-   **`phase1_ratio`**:
    *   **Purpose**: Proportion of iterations/effort for the first phase in multi-phase optimization.
    *   **Configuration**: Enter a float (0-1) in the input field.
-   **`high_demand_period_weight`**:
    *   **Purpose**: Weight multiplier for coverage during high demand periods.
    *   **Configuration**: Enter a numerical value in the input field.
-   **`low_demand_period_weight`**:
    *   **Purpose**: Weight multiplier for low demand periods (e.g., to penalize overstaffing).
    *   **Configuration**: Enter a numerical value in the input field.
-   **`overnight_period_weight`**:
    *   **Purpose**: Weight multiplier specifically for overnight periods.
    *   **Configuration**: Enter a numerical value in the input field.
-   **`medium_demand_min_weight`** and **`medium_demand_max_weight`**:
    *   **Purpose**: Define a weight range for medium demand periods.
    *   **Configuration**: Enter numerical values in their respective input fields.
-   **`max_moves_per_iteration`**:
    *   **Purpose**: Limits changes the optimizer can make in one iteration.
    *   **Configuration**: Enter an integer in the input field.
-   **`business_hours_priority`** (may appear as `_comment_business_hours_priority` in `json`):
    *   **Purpose**: Defines a special priority for specific business hours.
    *   **Configuration**:
        *   **`enabled`**: Toggle a checkbox.
        *   **`start_time`**: Set start time via time input (e.g., "10:00").
        *   **`end_time`**: Set end time via time input (e.g., "18:00").
        *   **`weight_multiplier`**: Enter a numerical multiplier.
-   **`weekend_priority`**:
    *   **Purpose**: Defines special weighting for weekend coverage.
    *   **Configuration**:
        *   **`enabled`**: Toggle a checkbox.
        *   **`days`**: Typically configured by selecting days (e.g., "Saturday", "Sunday") via checkboxes or a multi-select tool.
        *   **`weight_multiplier`**: Enter a numerical multiplier.

#### Day Off Patterns
Settings that govern how days off are assigned.

-   **`allow_split_day_offs`**:
    *   **Purpose**: Determines if agents can have non-consecutive days off.
    *   **Configuration**: Toggle a checkbox.
-   **`split_day_offs_percentage`**:
    *   **Purpose**: If split days off are allowed, this sets the max percentage of staff who can have them.
    *   **Configuration**: Enter a numerical value (0-100) in the input field.
-   **`allow_one_weekend_day`**:
    *   **Purpose**: Determines if agents can have only one weekend day off.
    *   **Configuration**: Toggle a checkbox.
-   **`one_weekend_day_percentage`**:
    *   **Purpose**: If one weekend day off is allowed, this sets the max percentage of staff who can have such a pattern.
    *   **Configuration**: Enter a numerical value (0-100) in the input field.

### 5. Running Optimization

1. Adjust configuration parameters as needed in the tabs described above.
2. Click **Run Optimization with Current Configuration**.
3. Wait for the algorithm to complete. This may take some time depending on the complexity and number of iterations.
4. The dashboard will automatically update with the new schedule results, metrics, and visualizations.

### 6. Schedule Advisor

1. Click **Run Schedule Advisor** on the Advisor tab.
2. Review the suggestions provided by the advisor for improving your schedule.
3. Apply individual suggestions or all suggestions at once using the provided buttons.
4. Run optimization again (Step 5) to see the impact of the applied suggestions.

## Example Workflow

1. Load your most recent schedule and gap files.
2. Review the metrics and visualization to understand current performance.
3. Navigate to the Configuration Management tabs and adjust parameters based on your goals (e.g., improve peak coverage, reduce overstaffing during low demand).
4. Optionally, run the Schedule Advisor to identify issues and apply its suggestions.
5. Run optimization with the new configuration.
6. Compare the updated results with the previous schedule.
7. If satisfied, save the configuration using the "Save Current Configuration" button for future use.
8. Repeat steps 3-7 as needed to fine-tune the schedule.

## Troubleshooting

- If the dashboard doesn't load, ensure the Python script (`enhanced_dashboard_fixed.py` or similar) is still running in your terminal.
- If charts don't appear after loading data, try refreshing the web page (Ctrl+R or Cmd+R).
- If a configuration change doesn't seem to take effect after running optimization, double-check that the parameters were correctly entered and consider saving the configuration profile before running.