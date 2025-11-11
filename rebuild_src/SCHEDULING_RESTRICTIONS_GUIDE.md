# Scheduling Restrictions System Guide

## Overview

The Scheduling Restrictions System provides a flexible framework for implementing various scheduling constraints in the workforce scheduling optimizer. The system is designed to be extensible, allowing for easy addition of new restriction types while maintaining backward compatibility.

## Current Implementation

### 1. Work Days Per Week Restriction ✅ IMPLEMENTED

**Purpose**: Ensures agents work a specific number of days per week.

**Configuration**:
```json
{
  "restrictions": {
    "work_days_per_week": {
      "type": "work_days_per_week",
      "enabled": true,
      "min_days": 5,
      "max_days": 5
    }
  }
}
```

**Parameters**:
- `enabled` (boolean): Whether this restriction is active
- `min_days` (integer, 1-7): Minimum days an agent must work per week
- `max_days` (integer, 1-7): Maximum days an agent can work per week

**Validation**: `max_days` must be greater than or equal to `min_days`

**Use Cases**:
- Full-time employees: `min_days: 5, max_days: 5`
- Part-time employees: `min_days: 3, max_days: 4`
- Flexible schedules: `min_days: 4, max_days: 6`

### 2. Consecutive Days Restriction 🚧 FRAMEWORK READY

**Purpose**: Controls consecutive working days and required rest periods.

**Configuration**:
```json
{
  "restrictions": {
    "consecutive_days": {
      "type": "consecutive_days",
      "enabled": false,
      "max_consecutive_work_days": 5,
      "min_consecutive_days_off": 1
    }
  }
}
```

**Status**: Framework implemented, constraint logic pending

### 3. Shift Pattern Restriction 🚧 FRAMEWORK READY

**Purpose**: Manages shift transitions and patterns.

**Configuration**:
```json
{
  "restrictions": {
    "shift_patterns": {
      "type": "shift_patterns",
      "enabled": false,
      "forbidden_transitions": [
        {"from": "night", "to": "morning"}
      ],
      "min_hours_between_shifts": 8
    }
  }
}
```

**Status**: Framework implemented, constraint logic pending

### 4. Weekend Work Restriction 🚧 FRAMEWORK READY

**Purpose**: Controls weekend work requirements.

**Configuration**:
```json
{
  "restrictions": {
    "weekend_work": {
      "type": "weekend_work",
      "enabled": false,
      "max_weekend_days": 1,
      "weekend_days": ["Saturday", "Sunday"]
    }
  }
}
```

**Status**: Framework implemented, constraint logic pending

## Architecture

### Configuration Models

The restriction system uses Pydantic models for type safety and validation:

```python
class WorkDaysRestriction(BaseModel):
    type: str = Field("work_days_per_week")
    enabled: bool = Field(True)
    min_days: int = Field(..., ge=1, le=7)
    max_days: int = Field(..., ge=1, le=7)

class SchedulingRestrictions(BaseModel):
    work_days_per_week: WorkDaysRestriction
    consecutive_days: ConsecutiveDaysRestriction
    shift_patterns: ShiftPatternRestriction
    weekend_work: WeekendRestriction
```

### Solver Integration

The `SchedulingSolver` class integrates restrictions through:

1. **`_add_scheduling_restrictions()`**: Main entry point for applying restrictions
2. **Individual restriction methods**: Each restriction type has its own implementation method
3. **Compliance tracking**: Metrics calculation includes restriction compliance data

### Constraint Implementation

The 5-day work restriction is implemented using CP-SAT constraints:

```python
def _add_work_days_restriction(self, restriction):
    for agent in self.data.agents:
        days_worked = []
        for day in self.data.days:
            day_worked = self.model.NewBoolVar(f'day_worked_{agent}_{day}')
            shifts_on_day = [self.shifts[(agent, day, shift.id)] for shift in self.data.shifts]
            self.model.Add(day_worked == sum(shifts_on_day))
            days_worked.append(day_worked)
        
        total_days_worked = sum(days_worked)
        self.model.Add(total_days_worked >= restriction.min_days)
        self.model.Add(total_days_worked <= restriction.max_days)
```

## Usage Examples

### Basic 5-Day Restriction

```python
from config_models import SchedulingConfig, SchedulingRestrictions, WorkDaysRestriction

# Create restriction
work_days_restriction = WorkDaysRestriction(
    enabled=True,
    min_days=5,
    max_days=5
)

# Create restrictions container
restrictions = SchedulingRestrictions(work_days_per_week=work_days_restriction)

# Add to config
config = SchedulingConfig(
    # ... other config parameters ...
    restrictions=restrictions
)
```

### Flexible Work Schedule

```python
# Allow 4-6 days per week
work_days_restriction = WorkDaysRestriction(
    enabled=True,
    min_days=4,
    max_days=6
)
```

### Disabling Restrictions

```python
# Disable all restrictions
restrictions = SchedulingRestrictions()
restrictions.work_days_per_week.enabled = False
restrictions.consecutive_days.enabled = False
restrictions.shift_patterns.enabled = False
restrictions.weekend_work.enabled = False
```

## Testing

### Unit Tests

Run the comprehensive test suite:

```bash
cd rebuild_src
python -m pytest tests/test_scheduling_restrictions.py -v
```

### Demo Script

Run the interactive demonstration:

```bash
cd rebuild_src
python demo_restrictions.py
```

### Test Cases Covered

1. **Basic Functionality**: 5-day restriction enforcement
2. **Flexible Restrictions**: Variable day ranges (4-6 days)
3. **High Demand Scenarios**: Restriction compliance under pressure
4. **Validation**: Invalid configuration handling
5. **Integration**: Real-world scenario testing

## Compliance Metrics

The system provides detailed compliance tracking:

```json
{
  "restriction_compliance": {
    "work_days_per_week": {
      "compliance_rate": 1.0,
      "total_compliant": 15,
      "total_agents": 15,
      "agents": {
        "Agent01": {
          "days_worked": 5,
          "compliant": true,
          "target_min": 5,
          "target_max": 5
        }
      }
    }
  }
}
```

## Adding New Restrictions

### Step 1: Define the Restriction Model

```python
class NewRestriction(BaseModel):
    type: str = Field("new_restriction")
    enabled: bool = Field(False)
    # Add specific parameters
    parameter1: int = Field(...)
    parameter2: str = Field(...)
```

### Step 2: Add to SchedulingRestrictions

```python
class SchedulingRestrictions(BaseModel):
    # ... existing restrictions ...
    new_restriction: NewRestriction = Field(default_factory=NewRestriction)
```

### Step 3: Implement Constraint Logic

```python
def _add_new_restriction(self, restriction):
    """Implement the constraint logic using CP-SAT."""
    # Add constraint implementation
    pass
```

### Step 4: Update Main Restriction Method

```python
def _add_scheduling_restrictions(self):
    # ... existing restrictions ...
    if restrictions.new_restriction.enabled:
        self._add_new_restriction(restrictions.new_restriction)
```

### Step 5: Add Compliance Tracking

```python
def _calculate_new_restriction_compliance(self):
    """Calculate compliance metrics for the new restriction."""
    return {'compliance_rate': 1.0, 'violations': 0}
```

## Configuration Examples

### Production Configuration

```json
{
  "restrictions": {
    "work_days_per_week": {
      "type": "work_days_per_week",
      "enabled": true,
      "min_days": 5,
      "max_days": 5
    },
    "consecutive_days": {
      "type": "consecutive_days",
      "enabled": true,
      "max_consecutive_work_days": 6,
      "min_consecutive_days_off": 1
    },
    "weekend_work": {
      "type": "weekend_work",
      "enabled": true,
      "max_weekend_days": 1,
      "weekend_days": ["Saturday", "Sunday"]
    }
  }
}
```

### Development/Testing Configuration

```json
{
  "restrictions": {
    "work_days_per_week": {
      "type": "work_days_per_week",
      "enabled": true,
      "min_days": 3,
      "max_days": 7
    },
    "consecutive_days": {
      "type": "consecutive_days",
      "enabled": false
    },
    "shift_patterns": {
      "type": "shift_patterns",
      "enabled": false
    },
    "weekend_work": {
      "type": "weekend_work",
      "enabled": false
    }
  }
}
```

## Performance Considerations

### Constraint Complexity

- **Work Days Restriction**: O(agents × days) - Low complexity
- **Consecutive Days**: O(agents × days²) - Medium complexity
- **Shift Patterns**: O(agents × days × shifts²) - High complexity

### Optimization Tips

1. **Enable only necessary restrictions** to reduce solver complexity
2. **Use appropriate solver timeouts** for complex restriction combinations
3. **Consider two-stage optimization** for better solution quality
4. **Monitor compliance metrics** to ensure restrictions are effective

### Solver Strategy Recommendations

- **Simple restrictions (work days only)**: Use `MinimizePenalties` strategy
- **Complex restrictions**: Use `PrioritizeCoverageThenSmooth` strategy
- **High demand scenarios**: Increase solver timeout and use enhanced strategy

## Troubleshooting

### Common Issues

1. **No Solution Found**
   - Check if restrictions are too restrictive
   - Verify demand vs. available capacity
   - Consider relaxing some constraints

2. **Poor Compliance Rates**
   - Review restriction parameters
   - Check for conflicting constraints
   - Verify solver timeout is sufficient

3. **Performance Issues**
   - Disable unnecessary restrictions
   - Reduce solver timeout for initial testing
   - Use simpler optimization strategy

### Debug Mode

Enable detailed logging by setting solver timeout to a higher value and monitoring console output for constraint application messages.

## Future Enhancements

### Planned Features

1. **Shift Pattern Constraints**: Full implementation of forbidden transitions
2. **Consecutive Days Logic**: Complete constraint implementation
3. **Weekend Work Balancing**: Fair distribution of weekend shifts
4. **Agent-Specific Restrictions**: Individual constraint overrides
5. **Soft Constraints**: Penalty-based rather than hard constraints
6. **Dynamic Restrictions**: Time-based or condition-based constraints

### Integration Opportunities

1. **Dashboard Integration**: Visual restriction compliance monitoring
2. **API Endpoints**: REST API for restriction management
3. **Configuration UI**: Web interface for restriction configuration
4. **Reporting**: Detailed restriction compliance reports
5. **Alerts**: Notifications for compliance violations

## Conclusion

The Scheduling Restrictions System provides a robust foundation for implementing workforce scheduling constraints. The current implementation successfully enforces the critical "5 days per week" requirement while providing an extensible framework for future enhancements.

The system balances flexibility with performance, ensuring that scheduling constraints can be enforced without significantly impacting solver performance or solution quality.