# Modification Plan for `rebuild_src/config_models.py`

This document outlines the plan to modify the `OptimizationConfig` class in `rebuild_src/config_models.py`.

## 1. Objective

The goal is to add two new configuration fields to the `OptimizationConfig` class to support new optimization strategies.

## 2. Proposed Changes

The following fields will be added to the `OptimizationConfig` class:

1.  `optimization_strategy`: A string field to select the optimization strategy.
    -   **Definition:** `optimization_strategy: str = Field("MinimizePenalties", description="Strategy: 'MinimizePenalties' (standard) or 'PrioritizeCoverageThenSmooth' (two-stage).")`
2.  `smoothing_penalty_weight`: A float field for a new penalty weight.
    -   **Definition:** `smoothing_penalty_weight: float = Field(0.5, description="Penalty weight for the difference between max and min overstaffing.", ge=0.0)`

## 3. Preview of Modified Code

Here is how the `OptimizationConfig` class will look after the changes:

```python
class OptimizationConfig(BaseModel):
    iterations: int = Field(..., description="Number of optimization iterations to run.", ge=1)
    solver_timeout_seconds: int = Field(..., description="Maximum time for the optimization solver to run.", ge=0)
    objective_function: str = Field(..., description="The objective function to optimize (e.g., 'minimize_cost', 'maximize_coverage').")
    overstaffing_penalty: float = Field(1.0, description="Penalty weight for overstaffing in the objective function.", ge=0.0)
    optimization_strategy: str = Field("MinimizePenalties", description="Strategy: 'MinimizePenalties' (standard) or 'PrioritizeCoverageThenSmooth' (two-stage).")
    smoothing_penalty_weight: float = Field(0.5, description="Penalty weight for the difference between max and min overstaffing.", ge=0.0)
```

## 4. Next Steps

Once this plan is approved, the next step is to switch to **Code Mode** to apply these changes to the `rebuild_src/config_models.py` file.