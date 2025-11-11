# Consistent Shift Pattern Restriction Guide

## Overview

The **Consistent Shift Pattern Restriction** ensures that agents work the same start and end times for all days they work during the week. This creates predictable, consistent schedules that are beneficial for both workforce management and employee work-life balance.

## How It Works

When enabled, this restriction enforces that:
- If an agent works on any day, they must work the same shift pattern on ALL days they work
- An agent cannot work different shift patterns throughout the week
- This applies to both start times and end times

## Configuration

### JSON Configuration

Add the following to your `scheduling_config.json`:

```json
{
  "restrictions": {
    "consistent_shift_pattern": {
      "type": "consistent_shift_pattern",
      "enabled": true,
      "enforce_same_start_time": true,
      "enforce_same_end_time": true,
      "allow_partial_week_patterns": false
    }
  }
}
```

### Configuration Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | boolean | `false` | Whether this restriction is active |
| `enforce_same_start_time` | boolean | `true` | Whether agents must start at the same time every day they work |
| `enforce_same_end_time` | boolean | `true` | Whether agents must end at the same time every day they work |
| `allow_partial_week_patterns` | boolean | `false` | Whether to allow different patterns for agents working less than full week |

## Examples

### Example 1: Without Consistent Shift Pattern

```
Agent_1:
  Monday: 08:00 - 17:00    (Morning shift)
  Tuesday: 12:00 - 21:00   (Afternoon shift)  ❌ Different pattern
  Wednesday: 08:00 - 17:00 (Morning shift)
```

### Example 2: With Consistent Shift Pattern

```
Agent_1:
  Monday: 08:00 - 17:00    (Morning shift)
  Tuesday: 08:00 - 17:00   (Morning shift)    ✅ Same pattern
  Wednesday: 08:00 - 17:00 (Morning shift)
```

## Implementation Details

### Solver Constraints

The restriction is implemented using CP-SAT constraints that:

1. **Pattern Selection**: Each agent can use at most one shift pattern for the entire week
2. **Pattern Enforcement**: If an agent is assigned a shift on any day, they must be using that shift pattern for the week
3. **Consistency Check**: If an agent uses a pattern and works on a day, they must work that specific shift on that day

### Compliance Calculation

The system tracks compliance by:
- Analyzing each agent's weekly schedule
- Checking if all working days use the same shift pattern
- Reporting violations with specific details about expected vs. actual times
- Calculating overall compliance rates

## Benefits

### For Workforce Management
- **Predictable Staffing**: Easier to predict which agents will be available at specific times
- **Simplified Scheduling**: Reduces complexity in shift assignments
- **Better Coverage Planning**: Clearer understanding of coverage patterns

### For Employees
- **Work-Life Balance**: Consistent schedules allow better personal planning
- **Routine Establishment**: Regular start/end times help establish daily routines
- **Reduced Confusion**: No need to remember different schedules each day

## Working with Other Restrictions

The consistent shift pattern restriction works well with other restrictions:

### With Work Days Per Week Restriction
```json
{
  "work_days_per_week": {
    "enabled": true,
    "min_days": 5,
    "max_days": 5
  },
  "consistent_shift_pattern": {
    "enabled": true
  }
}
```

This combination ensures agents work exactly 5 days AND have consistent shift patterns.

### With Weekend Work Restrictions
```json
{
  "weekend_work": {
    "enabled": true,
    "max_weekend_days": 1
  },
  "consistent_shift_pattern": {
    "enabled": true
  }
}
```

This ensures limited weekend work while maintaining consistent patterns.

## Testing and Validation

### Test Results

The implementation has been tested with:
- ✅ Simple 3-agent, 5-day scenarios
- ✅ Multiple shift patterns (morning, afternoon)
- ✅ Integration with work days restrictions
- ✅ Compliance calculation and reporting

### Sample Test Output

```
Consistent Shift Pattern Compliance:
- Compliance Rate: 100.0%
- Compliant Agents: 3/3
- Total Violations: 0

Agent schedules with consistent shift patterns:
Agent_1:
  Monday: 12:00 - 21:00
  Tuesday: 12:00 - 21:00
  Thursday: 12:00 - 21:00

Manual consistency verification:
✅ Agent_1: Consistent shift pattern
✅ Agent_2: Consistent shift pattern
✅ Agent_3: Consistent shift pattern
```

## Troubleshooting

### No Solution Found

If the solver cannot find a solution with consistent shift patterns:

1. **Check Demand Requirements**: Ensure demand can be met with available shift patterns
2. **Increase Solver Timeout**: Allow more time for the solver to find solutions
3. **Reduce Agent Count**: Start with fewer agents to test feasibility
4. **Relax Other Restrictions**: Temporarily disable other restrictions to isolate issues

### Poor Performance

If solving takes too long:

1. **Reduce Problem Size**: Use fewer agents or days
2. **Simplify Shift Patterns**: Use fewer available shift types
3. **Adjust Solver Strategy**: Try different optimization strategies

## Future Enhancements

Potential improvements to the restriction:

1. **Flexible Patterns**: Allow different patterns for different parts of the week
2. **Pattern Preferences**: Allow agents to specify preferred shift patterns
3. **Gradual Transitions**: Support for changing patterns over time
4. **Team-Based Patterns**: Ensure teams work similar patterns

## Code References

- **Configuration Model**: [`ConsistentShiftPatternRestriction`](config_models.py:75)
- **Solver Implementation**: [`_add_consistent_shift_pattern_restriction()`](scheduling_solver.py:279)
- **Compliance Calculation**: [`_calculate_consistent_shift_pattern_compliance()`](scheduling_solver.py:558)
- **Test Examples**: [`test_simple_consistent_pattern.py`](test_simple_consistent_pattern.py)