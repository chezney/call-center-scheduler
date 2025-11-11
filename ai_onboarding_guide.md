# AI Onboarding Guide: Scheduler Program Rebuild

## 1. Welcome and Project Overview

Welcome to the Scheduler Program Rebuild project! This guide provides all the necessary context and documentation to get started. The goal of this project is to completely overhaul and rebuild the existing Scheduler Program, addressing its complexities and inefficiencies, and implementing a more robust, modular, and efficient solution using modern best practices and Google OR-Tools' CP-SAT solver.

We are adopting a phased waterfall development approach, emphasizing continuous testing and iterative improvement ("fly the plane and build it").

## 2. Key Project Documentation

The following documents are crucial for understanding and executing the project. They are designed to be consumed by AI agents and provide a complete blueprint for the rebuild:

### 2.1. [`project_plan.md`](project_plan.md)

*   **Purpose**: This is the **primary and most dynamic document** for the project. It outlines the entire rebuild process in a phased waterfall approach, providing detailed, actionable items with checkboxes and comment sections for tracking progress. It also contains the definitive "Coding Guidelines for AI Agents" and an "Instruction Guide for AI Agents" on how to interact with the project.
*   **How to Use**: **Start here.** Always refer to this document for the current phase, specific tasks, and to update your progress. Follow the "Instruction Guide for AI Agents" within this document for operational procedures.

### 2.2. [`codebase_analysis.md`](codebase_analysis.md)

*   **Purpose**: This document provides a comprehensive analysis of the **existing, legacy codebase**. It details the current program's functionalities, inputs, outputs, and features, including explicit data schemas. It highlights areas of improvement that the new design aims to address.
*   **How to Use**: Reference this document to understand the *current state* of the program. It's essential for comprehending the context behind the redesign decisions and ensuring that all existing functionalities are accounted for in the new implementation.

### 2.3. [`new_design_document.md`](new_design_document.md)

*   **Purpose**: This document serves as the **blueprint for the redesigned program**. It details the proposed new architecture, redesigned features, data models, and overall system flow. It explicitly specifies the use of Google OR-Tools' CP-SAT solver for the core optimization engine and explains how the new design addresses the limitations of the old system.
*   **How to Use**: This is your **technical specification** for implementation. Refer to this document for detailed architectural decisions, service responsibilities, proposed data models, and algorithmic choices.

## 3. Codebase Management and Referencing Old Code

All new code for the Scheduler Program rebuild will reside in a dedicated new directory: `rebuild_src/`. This ensures a clean separation from the legacy codebase.

**Strategy for Referencing Old Code**:

*   **Primary Reference: Documentation**: AI agents must primarily rely on [`codebase_analysis.md`](codebase_analysis.md) (for understanding existing functionality) and [`new_design_document.md`](new_design_document.md) (for implementing the new design). These documents abstract away "bad" implementation details and provide a clean blueprint.
*   **Secondary Reference: Old Code (Strictly for Functional Understanding)**: The old codebase will remain accessible in its current location. AI agents may *reference* these files *only* to understand *what* a specific function or module *did* in the old system, or to verify that no functionality has been overlooked. **You are strictly forbidden from copying code patterns, logic, or direct implementations from the old code.** Always prioritize the new design and coding guidelines.

## 4. Getting Started for AI Agents

To begin working on the Scheduler Program Rebuild, follow these steps:

1.  **Read this `ai_onboarding_guide.md`**: Understand the purpose of each core document and the codebase management strategy.
2.  **Create `rebuild_src/`**: Create a new directory named `rebuild_src/` in the project root. All new code will be written here.
3.  **Open and Review [`project_plan.md`](project_plan.md)**: This is your main task list. Pay close attention to the "Coding Guidelines for AI Agents" and the "Instruction Guide for AI Agents" sections within it.
4.  **Familiarize Yourself with Design**: Read [`new_design_document.md`](new_design_document.md) to grasp the new architecture and technical decisions.
5.  **Understand Legacy Context**: Review [`codebase_analysis.md`](codebase_analysis.md) to understand the existing system that is being replaced.
6.  **Begin Phase 1 Implementation**: Refer back to `project_plan.md` and start working on the first actionable item under "Phase 1: Core Scheduling Engine Implementation."
7.  **Regularly Update Progress**: As you complete tasks, update the checkboxes and comment sections in `project_plan.md` as per its instructions.
8.  **Communicate**: If you encounter any ambiguities, blockers, or need clarification, use the `ask_followup_question` tool to communicate with the Orchestrator.

This structured approach will ensure a smooth and efficient rebuild process.