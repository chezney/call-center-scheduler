# Project Understanding: Workforce Scheduling Optimization System

This project is a comprehensive system designed to optimize workforce scheduling, primarily for agent-based environments like call centers. It takes into account forecasted demand, agent availability, various constraints, and configurable preferences to generate efficient and balanced schedules.

## Core Functionality:

1.  **Data Ingestion**:
    *   Loads forecasted demand (e.g., `idp_forecast.csv`).
    *   Loads agent availability/FTE (Full-Time Equivalent) (e.g., `account_fte.csv`).
    *   Loads team-specific restrictions (e.g., `team_restrictions.csv`).
    *   Loads allowed shift start times (e.g., `start_times.csv`).

2.  **Configuration Management**:
    *   Utilizes a central JSON configuration file ([`scheduling_config.json`](c%3A/Python/Scheduler-main/scheduling_config.json:0)) to control nearly every aspect of the scheduling process.
    *   The [`README.md`](c%3A/Python/Scheduler-main/README.md:0) provides an extensive guide to all configuration parameters.
    *   Supports multiple configuration profiles stored in the `config_profiles/` directory, which can be managed via the interactive dashboard or the [`switch_config.py`](c%3A/Python/Scheduler-main/switch_config.py:0) utility.

3.  **Scheduling Logic**:
    *   The core scheduling and optimization logic resides primarily in [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0) and is also integrated into the Flask application [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0).
    *   **Day-Off Patterns**: Supports various day-off patterns:
        *   Consecutive days off (e.g., Sat-Sun).
        *   Split days off (non-consecutive).
        *   One weekend day off.
        The selection and weighting of these patterns are highly configurable.
    *   **Shift Generation**: Creates shifts based on configured lengths and allowed start times.
    *   **Demand-Driven Scheduling**: Aims to align staffing levels with forecasted demand across different times of day and days of the week.
    *   **Team Constraints**: Can enforce team-based scheduling, where agents in a team share the same start time, and manages team sizes.

4.  **Optimization Algorithm**:
    *   Employs a two-phase optimization process:
        *   **Phase 1 (Coverage)**: Focuses on ensuring minimum staffing requirements are met, moving agents from overstaffed to understaffed periods.
        *   **Phase 2 (Distribution)**: Optimizes the distribution of any surplus staff based on configurable weights and priorities (e.g., business hours, weekends, demand levels).
    *   The number of iterations and the ratio between Phase 1 and Phase 2 are configurable.

5.  **Output & Reporting**:
    *   Generates detailed CSV output files for:
        *   Agent schedules (e.g., `agent_schedules_perfect_YYYYMMDD_HHMMSS.csv`).
        *   Staffing gap analysis (e.g., `staffing_gap_analysis_perfect_YYYYMMDD_HHMMSS.csv`).
    *   Produces HTML reports for visualizing staffing levels versus requirements (e.g., `idp_schedule_view_perfect_YYYYMMDD_HHMMSS.html`, `optimizer_dashboard_complete.html`).

6.  **Interactive Dashboard**:
    *   [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) provides a Flask-based web interface ([`optimizer_dashboard.html`](c%3A/Python/Scheduler-main/optimizer_dashboard.html:0)) for:
        *   Loading and viewing schedule data and forecasts.
        *   Modifying and saving scheduling configurations (including managing profiles).
        *   Running the optimization process.
        *   Visualizing staffing gaps and metrics.
        *   Running a [`schedule_advisor.py`](c%3A/Python/Scheduler-main/schedule_advisor.py:0) tool to get recommendations for configuration changes.

7.  **Data Preprocessing**:
    *   Includes utilities like [`add_day_column.py`](c%3A/Python/Scheduler-main/add_day_column.py:0) to add a 'Day' of the week column to forecast data if it's missing, ensuring compatibility with the rest of the system.

## Key Files and Their Roles:

*   **Core Logic & Dashboard**:
    *   [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0): The main Flask application providing the interactive UI and integrating much of the scheduling and optimization logic.
    *   [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0): A standalone Python script containing the most advanced version of the scheduling and optimization algorithms. It seems much of this logic is also present in `enhanced_dashboard_fixed.py`.
*   **Configuration**:
    *   [`scheduling_config.json`](c%3A/Python/Scheduler-main/scheduling_config.json:0): The primary configuration file used by the system.
    *   `config_profiles/`: Directory storing different named configuration profiles.
    *   [`README.md`](c%3A/Python/Scheduler-main/README.md:0): Detailed documentation for `scheduling_config.json`.
    *   [`scheduling_config_guide.txt`](c%3A/Python/Scheduler-main/scheduling_config_guide.txt:0): Likely an older or alternative text-based guide for configuration.
*   **Utilities & Helpers**:
    *   [`add_day_column.py`](c%3A/Python/Scheduler-main/add_day_column.py:0): Adds the 'Day' column to forecast CSVs.
    *   [`schedule_advisor.py`](c%3A/Python/Scheduler-main/schedule_advisor.py:0): Analyzes schedules and suggests configuration improvements.
    *   [`switch_config.py`](c%3A/Python/Scheduler-main/switch_config.py:0): Command-line tool for managing configuration profiles.
*   **Batch Scripts (for running the system)**:
    *   [`run_enhanced_dashboard_fixed.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard_fixed.bat:0): Runs `add_day_column.py` then starts the dashboard.
    *   [`run_enhanced_dashboard.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard.bat:0): Starts the dashboard directly.
    *   [`run_fixed_dashboard.bat`](c%3A/Python/Scheduler-main/run_fixed_dashboard.bat:0): Starts the dashboard, implying a "fixed" configuration state.
*   **Input Data (Examples)**:
    *   `idp_forecast.csv`, `idp_forecast - Copy.csv`, `idp_forecast_with_day.csv`: Forecasted demand data.
    *   `account_fte.csv`: Agent availability data.
    *   `team_restrictions.csv`: Team constraint data.
    *   `start_times.csv`: Allowed shift start times.
*   **Output Data (Examples)**:
    *   `agent_schedules_perfect_YYYYMMDD_HHMMSS.csv`: Generated agent schedules.
    *   `staffing_gap_analysis_perfect_YYYYMMDD_HHMMSS.csv`: Analysis of staffing gaps.
    *   `scheduled_fte_per_interval.csv`: Scheduled FTE per interval.
    *   Various `.html` files (e.g., `optimizer_dashboard_complete.html`, `scheduling_report.html`): HTML reports and dashboard templates.
*   **Documentation**:
    *   [`dashboard_fix_documentation.md`](c%3A/Python/Scheduler-main/dashboard_fix_documentation.md:0), [`dashboard_guide.md`](c%3A/Python/Scheduler-main/dashboard_guide.md:0), [`scheduling_optimization_tutorial.md`](c%3A/Python/Scheduler-main/scheduling_optimization_tutorial.md:0): Markdown files providing guidance and documentation.
    *   [`README.MD.md`](c%3A/Python/Scheduler-main/README.MD.md:0): Likely a duplicate or variant of `README.md`.

# Redundant Files and Potential Removals:

Based on the analysis, the following files appear to be redundant or older versions and could potentially be removed after careful review and confirmation:

1.  **[`perfect_scheduling.py`](c%3A/Python/Scheduler-main/perfect_scheduling.py:0)**:
    *   **Reason**: [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0) seems to be a more feature-rich and later version of this script. The "optimized" version includes more complex day-off patterns and team-based logic. Furthermore, the core logic is also heavily integrated into [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0).
    *   **Action**: Review if any unique, critical functionality exists in `perfect_scheduling.py` that isn't covered by `perfect_scheduling_optimized.py` or `enhanced_dashboard_fixed.py`. If not, it can likely be removed.

2.  **[`preprocess_forecast.py`](c%3A/Python/Scheduler-main/preprocess_forecast.py:0)**:
    *   **Reason**: This script's functionality (adding a 'Day' column to `idp_forecast.csv` and saving as `idp_forecast_with_day.csv`) is identical to [`add_day_column.py`](c%3A/Python/Scheduler-main/add_day_column.py:0). [`add_day_column.py`](c%3A/Python/Scheduler-main/add_day_column.py:0) is more robust as it accepts command-line arguments and is actively used by [`run_enhanced_dashboard_fixed.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard_fixed.bat:0).
    *   **Action**: Remove [`preprocess_forecast.py`](c%3A/Python/Scheduler-main/preprocess_forecast.py:0).

3.  **[`fix_day_column.py`](c%3A/Python/Scheduler-main/fix_day_column.py:0)**:
    *   **Reason**: This script is designed to patch a file named `schedule_optimizer_dashboard.py` to handle a missing 'Day' column. The current main dashboard script, [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) (lines 1935-1953), already contains the logic to handle this scenario (by calling [`add_day_column.py`](c%3A/Python/Scheduler-main/add_day_column.py:0) or its function). If `schedule_optimizer_dashboard.py` was an older version of the dashboard, this fix script is no longer necessary.
    *   **Action**: Confirm that `schedule_optimizer_dashboard.py` is not in use or has been replaced by [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0). If so, remove [`fix_day_column.py`](c%3A/Python/Scheduler-main/fix_day_column.py:0).

4.  **[`test_day_column_fix.py`](c%3A/Python/Scheduler-main/test_day_column_fix.py:0)**:
    *   **Reason**: While useful for testing, this script primarily tests the 'Day' column handling logic that is now integrated into [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0). If automated tests are part of a CI/CD pipeline or a more formal testing suite, this standalone script might be redundant for operational purposes. However, it can be kept if it serves as a quick local test.
    *   **Action**: Evaluate if this script is still needed for development or testing workflows. It's less critical for removal than the others if it still provides value.

5.  **Duplicate/Similar HTML Output Files**:
    *   Files like `optimizer_dashboard_complete.html`, `optimizer_dashboard_tabs.html`, `optimizer_dashboard_updated.html`, `optimizer_dashboard.html`, `simple_dashboard.html`, `scheduling_report.html`.
    *   **Reason**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) uses [`optimizer_dashboard.html`](c%3A/Python/Scheduler-main/optimizer_dashboard.html:0) as its main template (see line 35 and 157). Other HTML files might be older versions, test outputs, or specific report formats that are either superseded by the interactive dashboard or by the dynamically generated HTML reports (e.g., `idp_schedule_view_perfect_YYYYMMDD_HHMMSS.html`).
    *   **Action**: Identify which HTML files are actively used as templates or are the standard output format. Remove older or unused HTML files. `optimizer_dashboard.html` is critical.

6.  **[`README.MD.md`](c%3A/Python/Scheduler-main/README.MD.md:0)**:
    *   **Reason**: This appears to be a duplicate or a slightly different version of [`README.md`](c%3A/Python/Scheduler-main/README.md:0).
    *   **Action**: Compare with [`README.md`](c%3A/Python/Scheduler-main/README.md:0) and consolidate into a single, authoritative README file. Remove the redundant one.

7.  **Potentially Redundant Batch Files**:
    *   [`run_enhanced_dashboard.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard.bat:0) and [`run_fixed_dashboard.bat`](c%3A/Python/Scheduler-main/run_fixed_dashboard.bat:0).
    *   **Reason**: [`run_enhanced_dashboard_fixed.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard_fixed.bat:0) includes the `add_day_column.py` preprocessing step, which seems more robust. The other two batch files run the dashboard directly. Their necessity depends on whether there are common scenarios where the preprocessing step is intentionally skipped. The "fixed" in `run_fixed_dashboard.bat` doesn't seem to change the script's execution parameters, relying on the persisted config.
    *   **Action**: Evaluate if distinct workflows necessitate these separate batch files. If [`run_enhanced_dashboard_fixed.bat`](c%3A/Python/Scheduler-main/run_enhanced_dashboard_fixed.bat:0) covers the primary use case, the others might be simplified or removed.

8.  **`idp_forecast - Copy.csv`**:
    *   **Reason**: Likely a manual backup or test file.
    *   **Action**: Confirm if it's actively used or if it was a temporary copy. Can likely be removed.

9.  **`scheduling_config_guide.txt`**:
    *   **Reason**: [`README.md`](c%3A/Python/Scheduler-main/README.md:0) provides a comprehensive guide to the JSON configuration. This `.txt` file might be an older, less detailed, or superseded version.
    *   **Action**: Compare with [`README.md`](c%3A/Python/Scheduler-main/README.md:0). If all information is covered and better presented in the Markdown file, this text file can be removed.

**Caution**: Before deleting any files, ensure they are not critical for any specific edge cases, historical reference, or parts of the development/testing workflow not immediately apparent. Backups are always recommended.

# Product Requirements Document (PRD) - Scheduling Optimizer Enhancements

## 1. Introduction

The Workforce Scheduling Optimization System is a powerful tool for generating efficient agent schedules. This document outlines proposed enhancements to further improve its functionality, usability, and robustness.

## 2. Goals

*   Enhance user experience and ease of configuration.
*   Improve the intelligence and adaptability of the scheduling advisor.
*   Streamline the codebase by removing redundancies.
*   Introduce more sophisticated scheduling features.
*   Improve reporting and analytics.

## 3. Proposed Features & Improvements

### 3.1. Configuration Management & UI

*   [ ] **Visual Configuration Editor**:
    *   **Description**: Enhance the dashboard UI to provide a more visual and intuitive way to edit all sections of the `scheduling_config.json`. Instead of direct JSON editing for complex parts, use forms, sliders, and selectors with clear explanations for each parameter.
    *   **User Story**: As a scheduler, I want to easily understand and modify configuration settings through a user-friendly interface without needing to directly edit JSON, so I can make changes more quickly and with fewer errors.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0), [`optimizer_dashboard.html`](c%3A/Python/Scheduler-main/optimizer_dashboard.html:0).
*   [ ] **Real-time Configuration Validation**:
    *   **Description**: Implement real-time validation in the UI as configuration values are changed (e.g., ensuring `static_weights` sum to 1.0, percentages are within 0-100).
    *   **User Story**: As a scheduler, I want immediate feedback if I enter an invalid configuration value, so I can correct it before running an optimization.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) (JavaScript within `optimizer_dashboard.html`).
*   [ ] **Configuration Profile Comparison**:
    *   **Description**: Add a feature to the dashboard to compare two selected configuration profiles side-by-side, highlighting the differences.
    *   **User Story**: As a scheduler, I want to compare different configuration profiles to understand their differences easily, so I can choose the best one or create new variants.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0), [`optimizer_dashboard.html`](c%3A/Python/Scheduler-main/optimizer_dashboard.html:0).

### 3.2. Scheduling Advisor Enhancements

*   [ ] **More Granular Suggestions from Advisor**:
    *   **Description**: Improve [`schedule_advisor.py`](c%3A/Python/Scheduler-main/schedule_advisor.py:0) to provide more specific parameter change suggestions (e.g., "Suggest increasing `high_demand_period_weight` from 0.5 to 0.3" instead of a general statement).
    *   **User Story**: As a scheduler, I want the advisor to give me precise, actionable suggestions for configuration changes, so I can directly apply them or understand the impact better.
    *   **Affected Files**: [`schedule_advisor.py`](c%3A/Python/Scheduler-main/schedule_advisor.py:0).
*   [ ] **Advisor Impact Preview (Optional)**:
    *   **Description**: Explore the possibility for the advisor to simulate the impact of its suggested changes on key metrics (e.g., "Applying this change might improve coverage ratio by X%"). This is a more advanced feature.
    *   **User Story**: As a scheduler, I want to understand the potential impact of an advisor's suggestion before applying it, so I can make more informed decisions.
    *   **Affected Files**: [`schedule_advisor.py`](c%3A/Python/Scheduler-main/schedule_advisor.py:0), potentially parts of the optimization logic for simulation.

### 3.3. Core Scheduling Logic

*   [ ] **Agent-Specific Constraints**:
    *   **Description**: Allow defining agent-specific constraints, such as maximum consecutive workdays, preferred shift times, or skill-based assignments (if skill data can be incorporated). This would likely require changes to input file formats (e.g., `account_fte.csv` or a new file) and the optimization logic.
    *   **User Story**: As a scheduler, I want to define specific constraints or preferences for individual agents, so the generated schedule is more realistic and fair.
    *   **Affected Files**: [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0), [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0), input data handling.
*   [ ] **Multi-Skilled Agent Scheduling (Advanced)**:
    *   **Description**: If applicable to the use case, extend the system to handle agents with multiple skills and assign them to tasks/queues based on demand for those skills.
    *   **User Story**: As a scheduler in a multi-skill environment, I want the system to assign agents with appropriate skills to meet varying demand across different skill sets.
    *   **Affected Files**: Major changes to core logic and data structures.
*   [ ] **Consideration of Breaks/Lunches**:
    *   **Description**: Integrate break and lunch scheduling into the optimization, ensuring they are placed according to rules (e.g., not at the very start/end of shifts, distributed to maintain coverage).
    *   **User Story**: As a scheduler, I want breaks and lunches to be automatically and optimally placed within shifts, so I don't have to do it manually and coverage is maintained.
    *   **Affected Files**: [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0), [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0).

### 3.4. Reporting & Analytics

*   [ ] **Historical Performance Tracking**:
    *   **Description**: Add functionality to save key metrics from each optimization run and allow viewing trends over time (e.g., how coverage ratio has changed with different configurations).
    *   **User Story**: As a manager, I want to track scheduling performance over time, so I can identify trends and the impact of configuration changes.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) (for data storage and new UI views).
*   [ ] **Export Schedule to Calendar Format (iCal/ICS)**:
    *   **Description**: Allow exporting agent schedules in a standard calendar format so agents can easily import them into their personal calendars.
    *   **User Story**: As an agent, I want to easily import my work schedule into my calendar app.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) (for export functionality).

### 3.5. Codebase & Maintainability

*   [ ] **Consolidate Scheduling Logic**:
    *   **Description**: Refactor to ensure that the core scheduling and optimization logic is centralized, ideally in [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0) (or a dedicated module), and that [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0) calls this module rather than duplicating large parts of the logic. This will improve maintainability.
    *   **User Story**: As a developer, I want the core scheduling logic to be in one place, so it's easier to understand, maintain, and update.
    *   **Affected Files**: [`enhanced_dashboard_fixed.py`](c%3A/Python/Scheduler-main/enhanced_dashboard_fixed.py:0), [`perfect_scheduling_optimized.py`](c%3A/Python/Scheduler-main/perfect_scheduling_optimized.py:0).
*   [ ] **Remove Redundant Files**:
    *   **Description**: Systematically review and remove the identified redundant files (listed in the "Redundant Files" section above) after confirming they are not needed.
    *   **User Story**: As a developer, I want a clean codebase without unused or outdated files, so it's easier to navigate and manage.
    *   **Affected Files**: Various (see list in previous section).
*   [ ] **Add Unit/Integration Tests**:
    *   **Description**: Develop a suite of automated tests for the core scheduling logic and key utility functions to ensure reliability and catch regressions.
    *   **User Story**: As a developer, I want automated tests, so I can refactor and add features with confidence that I haven't broken existing functionality.
    *   **Affected Files**: New test files, potentially modifications to existing scripts to improve testability.

## 4. Success Metrics

*   Reduction in time spent manually adjusting schedules.
*   Improved agent satisfaction due to fairer or more preferred schedules (if agent constraints are added).
*   Improved coverage ratio and reduction in over/understaffing.
*   Positive feedback from schedulers on UI/UX enhancements.
*   Reduced complexity and improved maintainability of the codebase.

This PRD provides a roadmap for future development. Each item should be further detailed into specific tasks and prioritized based on impact and effort.