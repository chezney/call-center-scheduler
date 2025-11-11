# Scheduling Optimization Profile Settings - Comprehensive Guide

## Introduction

The scheduling optimization system uses profile configurations to control how agent schedules are created and optimized. This guide explains all available settings, their purpose, and how they affect scheduling outcomes.

## Basic Configuration Structure

The optimization profile is organized into several sections:

```json
{
  "constants": { ... },
  "pattern_distribution": { ... },
  "demand_analysis": { ... },
  "shift_scoring": { ... },
  "team_constraints": { ... },
  "optimization": { ... }
}
```

Each section controls a specific aspect of the scheduling process.

## Constants Section

```json
"constants": {
  "shift_length": 8.5,
  "intervals_per_day": 48
}
```

- **shift_length**: The duration of each agent's shift in hours. Default is 8.5 hours.
  - **Effect**: Longer shifts mean each agent covers more time periods but fewer agents may be available per day.
  - **Optimization impact**: Values between 8-9 hours are typical for full-time staff.

- **intervals_per_day**: The number of scheduling intervals in 24 hours.
  - **Effect**: With default of 48, each interval is 30 minutes (24 hours * 60 minutes / 48 intervals = 30 minutes).
  - **Optimization impact**: Higher granularity (more intervals) allows for more precise scheduling but increases complexity.

## Pattern Distribution Section

```json
"pattern_distribution": {
  "use_dynamic_weights": true,
  "static_weights": [0.10, 0.10, 0.10, 0.10, 0.10, 0.25, 0.25]
}
```

- **use_dynamic_weights**: When true, the system calculates day-off pattern weights based on demand. When false, it uses static_weights.
  - **Effect**: Dynamic weights will favor patterns that work high-demand days.
  - **Optimization impact**: Dynamic weights help align staffing with demand patterns.

- **static_weights**: Array of weights for each day-off pattern (must sum to 1.0):
  - Index 0: Off Sat-Sun (Traditional weekend off)
  - Index 1: Off Sun-Mon
  - Index 2: Off Mon-Tue
  - Index 3: Off Tue-Wed
  - Index 4: Off Wed-Thu
  - Index 5: Off Thu-Fri
  - Index 6: Off Fri-Sat
  - **Effect**: Higher weight means more agents will be assigned that pattern.
  - **Example**: The weights [0.10, 0.10, 0.10, 0.10, 0.10, 0.25, 0.25] put more emphasis on patterns 5 and 6, which provide weekend coverage.

## Day-Off Patterns Section

```json
"day_off_patterns": {
  "allow_split_day_offs": true,
  "split_day_offs_percentage": 30,
  "allow_one_weekend_day": true,
  "one_weekend_day_percentage": 40
}
```

The day-off patterns section controls how agents' days off are scheduled, offering options beyond the standard consecutive days off.

- **allow_split_day_offs**: When true, enables non-consecutive day-off patterns.
  - **Effect**: Allows more flexible scheduling with days off spread throughout the week.
  - **Optimization impact**: Improves coverage across all days, especially useful when certain days have higher demand.

- **split_day_offs_percentage**: Percentage of patterns that will be split (non-consecutive) day-off patterns.
  - **Effect**: Higher values increase the proportion of agents with split days off.
  - **Optimization impact**: Values between 30-50% provide good balance for most operations.

- **allow_one_weekend_day**: When true, enables patterns where agents have only one weekend day off.
  - **Effect**: Provides more coverage on weekends while still giving agents some weekend time off.
  - **Optimization impact**: Substantially improves weekend coverage while maintaining work-life balance.

- **one_weekend_day_percentage**: Percentage of patterns that will have exactly one weekend day off.
  - **Effect**: Controls how many agents will work one weekend day but have the other off.
  - **Optimization impact**: When set to 100%, ensures no agent has both weekend days off, maximizing weekend coverage.
  - **Special behavior**: When set to 100%, the system will only use patterns where agents have either Saturday OR Sunday off, but never both.

### Available Day-Off Pattern Types

The system supports three types of day-off patterns:

1. **Consecutive Patterns**: Two consecutive days off (e.g., Sat-Sun, Sun-Mon, etc.)
   - Traditional scheduling approach
   - Predictable structure for agents
   - Seven possible patterns (one starting on each day of the week)

2. **Split Patterns**: Two non-consecutive days off (e.g., Mon+Wed, Tue+Fri, etc.)
   - More flexible coverage throughout the week
   - Can target specific high-demand days
   - Multiple possible combinations

3. **One Weekend Day Patterns**: Patterns ensuring agents have exactly one weekend day off
   - "Off Sat Only": Saturday plus one weekday off
   - "Off Sun Only": Sunday plus one weekday off
   - Maximizes weekend coverage while maintaining some weekend time off

### Example: Optimizing Weekend Coverage

To maximize weekend coverage:

```json
"day_off_patterns": {
  "allow_split_day_offs": true,
  "split_day_offs_percentage": 30,
  "allow_one_weekend_day": true,
  "one_weekend_day_percentage": 100
}
```

With this configuration:
- No agent will have both Saturday and Sunday off
- 30% of agents will have split weekday days off
- All agents will have either Saturday or Sunday off, plus one weekday
- Weekend coverage is maximized while ensuring every agent gets one weekend day off

## Demand Analysis Section

```json
"demand_analysis": {
  "high_demand_threshold_percentile": 80,
  "low_demand_threshold_percentile": 20
}
```

- **high_demand_threshold_percentile**: Percentile threshold for classifying periods as "high demand" (0-100).
  - **Effect**: Higher value means fewer periods will be classified as high demand.
  - **Optimization impact**: Affects how the system prioritizes coverage during peak times.

- **low_demand_threshold_percentile**: Percentile threshold for classifying periods as "low demand" (0-100).
  - **Effect**: Higher value means more periods will be classified as low demand.
  - **Optimization impact**: Affects how the system handles off-peak times.

## Shift Scoring Section

```json
"shift_scoring": {
  "peak_coverage_max_boost": 2.0,
  "overnight_adjustment": 0.5,
  "business_hours_boost": 1.8
}
```

- **peak_coverage_max_boost**: Multiplier for start times that cover high-demand periods.
  - **Effect**: Higher values prioritize shifts that cover peak demand times.
  - **Optimization impact**: Values above 1.5 strongly favor coverage during peak periods.

- **overnight_adjustment**: Multiplier for overnight shifts (typically 10pm-6am).
  - **Effect**: Lower values (below 1.0) de-emphasize overnight shifts.
  - **Optimization impact**: Set to 0.5-0.7 to reduce overnight staffing when demand is lower.

- **business_hours_boost**: Multiplier for shifts covering standard business hours.
  - **Effect**: Higher values (above 1.0) prioritize business hour coverage.
  - **Optimization impact**: Setting to 1.8 strongly favors daytime shifts.

## Team Constraints Section

```json
"team_constraints": {
  "enforce_team_start_times": true,
  "default_team_size": 12,
  "allow_partial_teams": true,
  "team_start_time_strategy": "weighted_distribution"
}
```

- **enforce_team_start_times**: When true, all agents in a team must have the same start time.
  - **Effect**: Creates consistency within teams but may reduce scheduling flexibility.
  - **Optimization impact**: Essential for team-based operations where coordination is important.

- **default_team_size**: Target number of agents per team.
  - **Effect**: Larger teams can be more efficient but may reduce scheduling flexibility.
  - **Optimization impact**: Values from 8-15 are typical depending on supervision ratios.

- **allow_partial_teams**: When true, the final team may have fewer agents than default_team_size.
  - **Effect**: More efficient use of headcount but creates unbalanced team sizes.
  - **Optimization impact**: Setting to true generally improves scheduling outcomes.

- **team_start_time_strategy**: Strategy for assigning start times to teams.
  - Options: "weighted_distribution" (based on demand), "uniform" (evenly spaced), "fixed" (specified times)
  - **Effect**: Controls how team start times are distributed throughout the day.
  - **Optimization impact**: "weighted_distribution" typically provides the best coverage alignment.

## Optimization Section

```json
"optimization": {
  "iterations": 80,
  "phase1_ratio": 0.6,
  "high_demand_period_weight": 0.3,
  "low_demand_period_weight": 1.8,
  "overnight_period_weight": 3.5,
  "medium_demand_min_weight": 1.0,
  "medium_demand_max_weight": 1.5,
  "max_moves_per_iteration": 4,
  "business_hours_priority": {
    "enabled": true,
    "start_time": "10:00",
    "end_time": "18:00",
    "weight_multiplier": 0.6
  },
  "weekend_priority": {
    "enabled": true,
    "days": ["Saturday", "Sunday"],
    "weight_multiplier": 0.5
  }
}
```

- **iterations**: Total number of improvement iterations to run.
  - **Effect**: Higher values produce better schedules but take longer to compute.
  - **Optimization impact**: Values between 60-100 typically provide good results.

- **phase1_ratio**: Fraction of iterations dedicated to Phase 1 (coverage) vs Phase 2 (distribution).
  - **Effect**: Higher values focus more on coverage, lower values on distribution.
  - **Optimization impact**: Values between 0.5-0.7 provide good balance.

- **high_demand_period_weight**: Weight multiplier for high-demand periods during Phase 2.
  - **Effect**: Lower values (below 1.0) prioritize these periods more strongly.
  - **Optimization impact**: Set to 0.3-0.5 to strongly ensure coverage during high demand.

- **low_demand_period_weight**: Weight multiplier for low-demand periods during Phase 2.
  - **Effect**: Higher values (above 1.0) de-prioritize these periods.
  - **Optimization impact**: Set to 1.5-2.5 to reduce overstaffing during low demand.

- **overnight_period_weight**: Weight multiplier for overnight periods during Phase 2.
  - **Effect**: Higher values (above 1.0) de-prioritize overnight staffing.
  - **Optimization impact**: Set to 2.5-3.5 to minimize overnight overstaffing.

- **medium_demand_min_weight** and **medium_demand_max_weight**: Range of weights for medium demand periods.
  - **Effect**: Controls how weight scales based on demand level for medium periods.
  - **Optimization impact**: Default values typically work well.

- **max_moves_per_iteration**: Maximum number of agent moves allowed per iteration.
  - **Effect**: Higher values allow more changes per iteration but may lead to instability.
  - **Optimization impact**: Values between 3-5 provide good balance.

- **business_hours_priority**: Special priority settings for business hours.
  - **enabled**: When true, applies special handling to business hours.
  - **start_time** and **end_time**: Define the business hours window.
  - **weight_multiplier**: Lower values prioritize coverage during business hours.
  - **Optimization impact**: Crucial for business-hour focused operations.

- **weekend_priority**: Special priority settings for weekends.
  - **enabled**: When true, applies special handling to weekend days.
  - **days**: Array of days considered as weekend.
  - **weight_multiplier**: Lower values prioritize coverage during weekends.
  - **Optimization impact**: Essential for ensuring weekend coverage.

## Optimization Process Explained

The optimization occurs in two phases:

### Phase 1: Ensuring Minimum Coverage
- Goal: Fill understaffed periods first
- Duration: Controlled by phase1_ratio
- Focus: Moving agents from overstaffed to understaffed periods
- Team constraints: Respected (entire teams moved together)
- Key settings: iterations, phase1_ratio, max_moves_per_iteration

### Phase 2: Distribution Optimization
- Goal: Distribute excess staff efficiently
- Duration: Remaining iterations after Phase 1
- Focus: Prioritizing periods based on weights
- Key settings: All demand weights, business_hours_priority, weekend_priority

### Why Two Phases Are Necessary

The scheduling system uses a two-phase approach for several critical reasons:

#### 1. Conflicting Objectives

Scheduling optimization involves two fundamentally different and sometimes conflicting objectives:
- **Coverage**: Ensuring minimum staffing requirements are met across all time periods
- **Efficiency**: Eliminating waste by redistributing excess staff where they're most needed

A single-phase approach would force these competing objectives to be addressed simultaneously, resulting in suboptimal solutions for both. By separating them, each objective gets dedicated focus.

#### 2. Priority Hierarchy

Not all scheduling goals are equally important. In virtually all contact centers:
- Meeting minimum staffing requirements is non-negotiable (Phase 1)
- Optimizing excess staff distribution is important but secondary (Phase 2)

The two-phase approach explicitly enforces this priority hierarchy, ensuring critical coverage needs are addressed before efficiency improvements.

#### 3. Different Optimization Techniques

Each phase uses different optimization techniques:
- **Phase 1** uses a "gap-filling" approach where the worst understaffed periods are addressed first
- **Phase 2** uses a weighted distribution approach based on business priorities

These techniques would interfere with each other if combined in a single phase.

#### 4. Problem Complexity Reduction

Staff scheduling is an extremely complex optimization problem. Breaking it into phases significantly reduces computational complexity:
- Phase 1 focuses just on meeting minimum requirements
- Phase 2 only needs to optimize around the foundation established in Phase 1

#### 5. Better Convergence

Starting with coverage (Phase 1) creates a stable foundation for distribution optimization (Phase 2). Without this foundation, the algorithm would constantly shift between addressing coverage issues and distribution issues, potentially never converging on a good solution.

### Practical Example

Consider this common scenario:
1. Initial schedule has severe understaffing during peak hours but overstaffing during early morning
2. **In Phase 1**: The system moves staff from early morning to peak hours until minimum coverage is achieved
3. **In Phase 2**: The system fine-tunes the distribution of any remaining excess staff based on business priorities

Without Phase 1, the algorithm might get stuck in local optima where it's redistributing excess staff while critical coverage gaps remain unaddressed.

### Control with phase1_ratio

The `phase1_ratio` setting controls the balance between these phases:
- Higher values (e.g., 0.7-0.8) prioritize coverage at the expense of optimal distribution
- Lower values (e.g., 0.3-0.4) prioritize distribution efficiency but may not fully address all coverage gaps
- Balanced values (e.g., 0.5-0.6) provide good coverage while still allowing meaningful distribution optimization

## Profile Examples for Different Scenarios

### Business Hours Focus Profile

```json
{
  "constants": {
    "shift_length": 8.5,
    "intervals_per_day": 48
  },
  "pattern_distribution": {
    "use_dynamic_weights": true
  },
  "demand_analysis": {
    "high_demand_threshold_percentile": 80,
    "low_demand_threshold_percentile": 20
  },
  "shift_scoring": {
    "peak_coverage_max_boost": 2.0,
    "overnight_adjustment": 0.6,
    "business_hours_boost": 1.3
  },
  "optimization": {
    "iterations": 60,
    "phase1_ratio": 0.6,
    "high_demand_period_weight": 0.3,
    "low_demand_period_weight": 2.5,
    "overnight_period_weight": 3.0,
    "business_hours_priority": {
      "enabled": true,
      "start_time": "08:00",
      "end_time": "17:00",
      "weight_multiplier": 0.4
    }
  }
}
```

- This profile strongly prioritizes business hours (8am-5pm)
- Lower business hours weight multiplier (0.4) means stronger priority
- High overnight_period_weight (3.0) minimizes overnight staffing

### Weekend Coverage Profile

```json
{
  "constants": {
    "shift_length": 8.5,
    "intervals_per_day": 48
  },
  "pattern_distribution": {
    "use_dynamic_weights": false,
    "static_weights": [0.05, 0.15, 0.15, 0.15, 0.15, 0.20, 0.15]
  },
  "day_off_patterns": {
    "allow_split_day_offs": true,
    "split_day_offs_percentage": 40,
    "allow_one_weekend_day": true,
    "one_weekend_day_percentage": 100
  },
  "shift_scoring": {
    "peak_coverage_max_boost": 1.5,
    "overnight_adjustment": 0.7,
    "business_hours_boost": 1.0
  },
  "optimization": {
    "weekend_priority": {
      "enabled": true,
      "days": ["Saturday", "Sunday"],
      "weight_multiplier": 0.3
    }
  }
}
```

- This profile maximizes weekend coverage using multiple approaches:
  - Static pattern weights favor patterns with weekend workdays
  - One weekend day pattern setting ensures no agent has both weekend days off
  - Setting one_weekend_day_percentage to 100% guarantees every agent works at least one weekend day
  - Split day-offs at 40% enables more flexible scheduling throughout the week
  - Very low weekend weight multiplier (0.3) in optimization ensures strong weekend coverage

### Balanced 24/7 Coverage Profile

```json
{
  "constants": {
    "shift_length": 8.0,
    "intervals_per_day": 48
  },
  "pattern_distribution": {
    "use_dynamic_weights": true
  },
  "demand_analysis": {
    "high_demand_threshold_percentile": 70,
    "low_demand_threshold_percentile": 30
  },
  "shift_scoring": {
    "peak_coverage_max_boost": 1.3,
    "overnight_adjustment": 0.9,
    "business_hours_boost": 1.1
  },
  "optimization": {
    "iterations": 100,
    "phase1_ratio": 0.5,
    "high_demand_period_weight": 0.5,
    "low_demand_period_weight": 1.5,
    "overnight_period_weight": 1.8
  }
}
```

- This profile aims for balanced coverage at all times
- More moderate weight adjustments across the board
- Higher iteration count (100) for better optimization
- Overnight adjustment closer to 1.0 for better overnight coverage

## Troubleshooting Common Issues

### Understaffing During Peak Hours
- Decrease high_demand_period_weight
- Increase business_hours_boost
- Enable business_hours_priority with lower weight_multiplier
- Increase peak_coverage_max_boost

### Overstaffing During Off-Hours
- Increase low_demand_period_weight
- Increase overnight_period_weight
- Decrease overnight_adjustment

### Poor Weekend Coverage
- Enable weekend_priority with lower weight_multiplier
- Adjust static_weights to favor weekend patterns

### Inconsistent Team Scheduling
- Ensure enforce_team_start_times is true
- Adjust team_size as needed
- Use weighted_distribution for team_start_time_strategy

## Best Practices

1. **Start with defaults** and make incremental changes
2. **Target specific issues** rather than changing everything at once
3. **Save different profiles** for different scenarios (weekday business hours, weekend focus, etc.)
4. **Increase iterations** for more stubborn optimization problems
5. **Balance coverage and efficiency** using phase1_ratio

## Conclusion

The scheduling optimization profile provides powerful control over how agent schedules are created and optimized. By understanding these settings and their effects, you can fine-tune the scheduling system to meet your specific business needs while efficiently utilizing your workforce.
