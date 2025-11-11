# Rebuild Action Items

## Coding Guidelines for Implementation

These rules must be strictly followed during the implementation phase to ensure code quality, maintainability, and alignment with project goals:

*   **Server Management**: After making changes, ALWAYS make sure to start up a new server so I can test it. Always kill all existing related servers that may have been created in previous testing before trying to start a new server.
*   **Code Reusability**: Always look for existing code to iterate on instead of creating new code. Avoid duplication of code whenever possible, which means checking for other areas of the codebase that might already have similar code and functionality.
*   **Pattern Adherence**: Do not drastically change the patterns before trying to iterate on existing patterns. Avoid making major changes to the patterns and architecture of how a feature works, after it has shown to work well, unless explicitly instructed.
*   **Simplicity**: Always prefer simple solutions.
*   **Environment Awareness**: Write code that takes into account the different environments: dev, test, and prod.
*   **Targeted Changes**: Be careful to only make changes that are requested or you are confident are well understood and related to the change being requested. Do not touch code that is unrelated to the task.
*   **Bug Fixing**: When fixing an issue or bug, do not introduce a new pattern or technology without first exhausting all options for the existing implementation. If a new approach is necessary, make sure to remove the old implementation afterwards to avoid duplicate logic.
*   **Code Cleanliness**: Keep the codebase very clean and organized.
*   **File Size**: Avoid having files over 200-300 lines of code. Refactor at that point.
*   **Scripting**: Avoid writing scripts in files if possible, especially if the script is likely only to be run once.
*   **Data Handling**: Mocking data is only needed for tests, never mock data for dev or prod. Never add stubbing or fake data patterns to code that affects the dev or prod environments.
*   **Configuration Safety**: Never overwrite my `.env` file without first asking and confirming.
*   **Testing**: Write thorough tests for all major functionality.
*   **Impact Assessment**: Always think about what other methods and areas of code might be affected by code changes.

---

This file serves as the central action item list for the complete overhaul and rebuild of the current codebase, structured into phases for focused development.

## Phase 1: Core Scheduling Engine (Minimum Viable Product)

The primary focus of Phase 1 is to build and solidify the core scheduling engine and its direct inputs/outputs. This phase aims to deliver a functional and robust scheduling solution based on the new design principles.

1.  **Comprehensive Codebase Analysis and Documentation**:
    *   **Objective**: Go through every line of code in the existing program to understand its functionality, inputs, and outputs.
    *   **Deliverable**: `codebase_analysis.md` - A detailed design document outlining the current program's capabilities, inputs, outputs, and a comprehensive list of all existing features. This documentation is structured to be easily consumable by AI agents for recoding.
    *   **Instructions**: This task involved a deep dive into the codebase, documenting each module, function, and significant code block, explaining its purpose, interactions, and data processing. Implicit features and behaviors were explicitly noted.

2.  **Feature Redesign and New Design Document**:
    *   **Objective**: Based on the comprehensive analysis, redesign features to improve functionality, simplify complexity, and align with modern best practices, specifically focusing on the core scheduling logic.
    *   **Deliverable**: `new_design_document.md` - A new design document detailing the proposed architecture, redesigned features, data models, and overall system flow for the rebuilt program. This document serves as the blueprint for AI agents to recode the entire application, explicitly incorporating Google OR-Tools' CP-SAT solver for the core optimization.
    *   **Instructions**: This task focused on clarity, modularity, and efficiency in the new design, addressing the "overcomplicated and badly written" aspects of the current program, particularly within the core scheduling engine.

3.  **AI Agent Recoding Preparation**:
    *   **Objective**: Ensure all documentation and design specifications are clear, concise, and structured in a manner that facilitates automated code generation by AI agents.
    *   **Deliverable**: Optimized `codebase_analysis.md` and `new_design_document.md`.
    *   **Instructions**: This involved reviewing and refining the documentation to minimize ambiguity for AI agents, including explicit data schemas and consolidated information.

4.  **Core Scheduling Engine Implementation (Phase 1)**:
    *   **Objective**: Implement the core scheduling engine based on the `new_design_document.md`, utilizing Google OR-Tools' CP-SAT solver. This includes the Data Preprocessing Service, Configuration Service, and the Scheduling Optimization Engine, along with their direct inputs and outputs.
    *   **Deliverable**: Functional Python modules for the core services, capable of taking raw forecast data and FTE numbers, applying configurations, and generating optimized schedules.
    *   **Instructions**: Focus on robust implementation of the core logic, ensuring data integrity, efficient optimization, and adherence to the defined data models. Initial outputs should be structured for easy consumption by a basic reporting mechanism.

## Phase 2: Enhancements and Advanced Services

Phase 2 will focus on building out the more complex services and enhancements, leveraging the stable core scheduling engine from Phase 1.

1.  **Reporting & Visualization Service Implementation**:
    *   **Objective**: Develop the Reporting & Visualization Service to generate professional visual output and recommendations from the optimized schedules.
    *   **Deliverable**: Modules capable of creating interactive dashboards or comprehensive reports, replacing the existing HTML report generation.
    *   **Instructions**: Prioritize user experience and clarity in presenting scheduling insights.

2.  **Simulation Management Service Implementation**:
    *   **Objective**: Implement the Simulation Management Service to enable running multiple scheduling scenarios and collecting detailed simulation results.
    *   **Deliverable**: Modules for orchestrating simulations, managing parameters, and logging results for analysis.
    *   **Instructions**: Focus on flexibility for scenario definition and efficient data collection for post-simulation analysis.

3.  **Refinement and Integration**:
    *   **Objective**: Integrate all services seamlessly, perform comprehensive testing, and refine the overall system based on feedback and performance analysis.
    *   **Deliverable**: A fully integrated and tested Scheduler Program.
    *   **Instructions**: Address any remaining complexities, optimize performance, and ensure the system meets all original objectives.