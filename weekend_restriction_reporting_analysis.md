# Weekend Restriction Reporting Analysis and Enhancement Plan

## Executive Summary

This document provides a comprehensive analysis of weekend restriction violation reporting requirements and an enhancement plan for the Flask scheduling application. The focus is on making the Flask simulation results screen similar to the `scheduling_report.html` format with dynamic staffing graphs and visualizations, while keeping raw agent schedules as downloadable files rather than displaying them in the main interface.

## Table of Contents

1. [Analysis of Design Requirements](#analysis-of-design-requirements)
2. [Current HTML Report Analysis](#current-html-report-analysis)
3. [Additional Metrics Requirements](#additional-metrics-requirements)
4. [Proposed Structure and Layout](#proposed-structure-and-layout)
5. [Enhancement Implementation Plan](#enhancement-implementation-plan)
6. [Technical Specifications](#technical-specifications)

## Analysis of Design Requirements

### Weekend Restriction Violation Types

Based on the analysis of [`enhanced_weekend_restriction_design.md`](enhanced_weekend_restriction_design.md), the following violation types need to be tracked and reported:

#### 1. Weekend Off Violations
- **Definition**: Agents scheduled to work on weekends when they should have weekend days off
- **Tracking Requirements**:
  - Agent ID and name
  - Violation date(s)
  - Shift details (start time, end time, duration)
  - Violation severity level
  - Override status (if applicable)

#### 2. Consecutive Days Off Violations
- **Definition**: Agents not receiving required consecutive days off, particularly affecting weekend patterns
- **Tracking Requirements**:
  - Agent ID and name
  - Expected consecutive days off period
  - Actual days off pattern
  - Gap analysis (missing consecutive days)
  - Impact on weekend restrictions

#### 3. Agent Override Usage
- **Definition**: Manual overrides applied to weekend restriction constraints
- **Tracking Requirements**:
  - Override timestamp
  - Agent affected
  - Override reason/justification
  - Override authority (who applied it)
  - Duration of override
  - Impact assessment

#### 4. Constraint Relaxation Logging
- **Definition**: Automatic relaxation of weekend constraints when no feasible solution exists
- **Tracking Requirements**:
  - Relaxation timestamp
  - Constraint type relaxed
  - Relaxation magnitude
  - Affected agents
  - Alternative solutions attempted
  - Business impact assessment

#### 5. Compliance Rates
- **Definition**: Overall compliance metrics for weekend restriction adherence
- **Tracking Requirements**:
  - Overall compliance percentage
  - Compliance by agent
  - Compliance by time period
  - Trend analysis
  - Benchmark comparisons

#### 6. Audit Trail and Historical Data
- **Definition**: Complete historical record of weekend restriction decisions and changes
- **Tracking Requirements**:
  - Decision timestamps
  - Decision rationale
  - System state at decision time
  - User actions
  - System responses

## Current HTML Report Analysis

### Existing Report Structure

The current [`scheduling_report.html`](rebuild_src/outputs/simulations/fef875d2-b697-43d9-99cf-b899efe441b8/run_1_Standalone_9Hour_Enhanced_Solver_With_Restrictions/scheduling_report.html) includes:

#### Key Performance Indicators (KPIs)
- **Coverage Ratio**: 100.00%
- **Understaffed Intervals**: 0
- **Overstaffed Intervals**: 0
- **Total Absolute Gap**: 0

#### Visualizations
1. **Staffing Levels vs. Demand** (PNG chart)
   - Shows demand vs actual staffing over time
   - Embedded as base64 image

2. **Staffing Gap Heatmap** (PNG chart)
   - Visual representation of staffing gaps
   - Embedded as base64 image

3. **Day-Off Pattern Distribution** (PNG chart)
   - Shows distribution of day-off patterns
   - Embedded as base64 image

#### Tabular Data
1. **Day-Off Pattern Distribution Table**
   - Columns: Pattern, Count, Percentage
   - Shows frequency of different day-off patterns

2. **Optimized Schedule Details Table**
   - Columns: DayOfWeek, StartTime, EndTime, Assignment, shift_duration_hours
   - Lists individual agent assignments

### Current Report Strengths
- Clean Bootstrap-based design
- Responsive layout
- Embedded visualizations
- Comprehensive schedule details
- Professional appearance

### Current Flask Results Screen Analysis

The current Flask results screen ([`flask_app/templates/results.html`](flask_app/templates/results.html)) includes:

#### Existing Features
- **Performance Metrics Cards**: Total scheduled hours, coverage percentage, understaffing/overstaffing hours
- **Basic Charts**: Coverage chart (line chart) and distribution chart (doughnut chart) using Chart.js
- **Schedule Preview Table**: Shows individual agent assignments with pagination
- **Download Links**: CSV export, metrics JSON, configuration, and HTML report
- **No-Solution Handling**: Displays error messages and suggestions when no feasible solution exists

#### Current Gaps Compared to `scheduling_report.html`
- **Static vs Dynamic Charts**: Flask uses Chart.js (dynamic) but lacks the comprehensive visualizations from the HTML report
- **Missing Staffing Graphs**: No "Staffing Levels vs. Demand" or "Staffing Gap Heatmap" equivalent
- **No Weekend-Specific Metrics**: No weekend restriction violation tracking
- **Limited Compliance Reporting**: No constraint compliance visualization
- **Raw Schedule Display**: Shows individual assignments in table format instead of focusing on aggregate patterns

#### Enhancement Opportunity
The Flask interface should mirror the `scheduling_report.html` structure by:
1. **Replacing the schedule table** with dynamic versions of the HTML report's visualizations
2. **Moving raw schedules to downloads** (already partially implemented)
3. **Adding weekend restriction metrics** and compliance tracking
4. **Implementing dynamic staffing graphs** similar to the embedded PNG charts

## Additional Metrics Requirements

### Weekend-Specific Metrics

#### 1. Weekend Coverage Metrics
- **Weekend Coverage Percentage**: Percentage of weekend shifts filled
- **Weekend Understaffing Events**: Count and duration of weekend understaffing
- **Weekend Overstaffing Events**: Count and duration of weekend overstaffing

#### 2. Agent Weekend Metrics
- **Agent Weekend Shift Percentage**: Percentage of weekend shifts per agent
- **Weekend Shift Distribution**: Even distribution analysis across agents
- **Weekend Preference Compliance**: Adherence to agent weekend preferences

#### 3. Schedule Pattern Metrics
- **Split Days Off Count**: Number of agents with non-consecutive days off
- **Split Days Off Percentage**: Percentage of agents with split days off
- **Consecutive Days Off Compliance**: Percentage meeting consecutive days off requirements

#### 4. Compliance and Violation Metrics
- **Weekend Off Violation Count**: Total weekend restriction violations
- **Weekend Off Violation Rate**: Violations per agent per period
- **Compliance Score**: Overall weekend restriction compliance rating

#### 5. Override and Relaxation Metrics
- **Override Usage Count**: Number of manual overrides applied
- **Override Success Rate**: Percentage of successful override applications
- **Constraint Relaxation Frequency**: How often constraints are automatically relaxed
- **Relaxation Magnitude**: Average degree of constraint relaxation

#### 6. Historical and Trend Metrics
- **Compliance Trend**: Compliance rate over time
- **Violation Trend**: Violation frequency over time
- **Seasonal Patterns**: Weekend restriction patterns by season/period

## Proposed Structure and Layout

### Overall Page Structure

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Scheduling Report with Weekend Restrictions</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <!-- Header/Navigation -->
    <!-- Report Overview/Summary -->
    <!-- Enhanced KPIs Section -->
    <!-- Weekend Restriction Compliance Section -->
    <!-- Visualizations Section -->
    <!-- Detailed Tables Section -->
    <!-- Footer -->
</body>
</html>
```

### Section Breakdown

#### 1. Header/Navigation Section
```html
<nav class="navbar navbar-expand-lg navbar-dark bg-primary">
    <div class="container-fluid">
        <span class="navbar-brand">Enhanced Scheduling Report</span>
        <div class="navbar-nav ms-auto">
            <span class="nav-item nav-link text-light">
                <i class="fas fa-calendar-alt"></i> Generated: {{timestamp}}
            </span>
        </div>
    </div>
</nav>
```

#### 2. Report Overview/Summary Section
```html
<div class="container-fluid mt-4">
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header bg-info text-white">
                    <h4><i class="fas fa-chart-line"></i> Report Summary</h4>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6">
                            <h5>Schedule Period</h5>
                            <p>{{schedule_start_date}} to {{schedule_end_date}}</p>
                        </div>
                        <div class="col-md-6">
                            <h5>Weekend Restriction Compliance</h5>
                            <div class="progress">
                                <div class="progress-bar bg-success" style="width: {{compliance_percentage}}%">
                                    {{compliance_percentage}}%
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 3. Enhanced KPIs Section
```html
<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4><i class="fas fa-tachometer-alt"></i> Key Performance Indicators</h4>
            </div>
            <div class="card-body">
                <div class="row">
                    <!-- Existing KPIs -->
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h5>Coverage Ratio</h5>
                                <h3 class="text-success">{{coverage_ratio}}%</h3>
                            </div>
                        </div>
                    </div>
                    <!-- New Weekend KPIs -->
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h5>Weekend Compliance</h5>
                                <h3 class="text-{{compliance_color}}">{{weekend_compliance}}%</h3>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h5>Weekend Violations</h5>
                                <h3 class="text-{{violation_color}}">{{weekend_violations}}</h3>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h5>Override Usage</h5>
                                <h3 class="text-{{override_color}}">{{override_count}}</h3>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 4. Weekend Restriction Compliance Section
```html
<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header bg-warning text-dark">
                <h4><i class="fas fa-calendar-week"></i> Weekend Restriction Analysis</h4>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <h5>Compliance Breakdown</h5>
                        <canvas id="complianceChart"></canvas>
                    </div>
                    <div class="col-md-6">
                        <h5>Violation Types</h5>
                        <canvas id="violationChart"></canvas>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 5. Enhanced Visualizations Section
```html
<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h4><i class="fas fa-chart-bar"></i> Visualizations</h4>
            </div>
            <div class="card-body">
                <div class="row">
                    <!-- Existing Charts -->
                    <div class="col-md-6 mb-4">
                        <h5>Staffing Levels vs. Demand</h5>
                        <img src="data:image/png;base64,{{staffing_chart}}" class="img-fluid">
                    </div>
                    <!-- New Weekend Charts -->
                    <div class="col-md-6 mb-4">
                        <h5>Weekend Coverage Analysis</h5>
                        <img src="data:image/png;base64,{{weekend_coverage_chart}}" class="img-fluid">
                    </div>
                    <div class="col-md-6 mb-4">
                        <h5>Agent Weekend Distribution</h5>
                        <img src="data:image/png;base64,{{weekend_distribution_chart}}" class="img-fluid">
                    </div>
                    <div class="col-md-6 mb-4">
                        <h5>Compliance Trend</h5>
                        <img src="data:image/png;base64,{{compliance_trend_chart}}" class="img-fluid">
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 6. Enhanced Visualizations Section (Replacing Schedule Table)
```html
<!-- Replace the current schedule table with comprehensive visualizations -->
<div class="row mt-4">
    <div class="col-12">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h4><i class="bi bi-graph-up"></i> Staffing Analysis</h4>
            </div>
            <div class="card-body">
                <div class="row">
                    <!-- Staffing Levels vs Demand (Dynamic Chart.js version) -->
                    <div class="col-lg-6 mb-4">
                        <h5>Staffing Levels vs. Demand</h5>
                        <canvas id="staffingLevelsChart" height="300"></canvas>
                    </div>
                    
                    <!-- Staffing Gap Heatmap (Dynamic Chart.js version) -->
                    <div class="col-lg-6 mb-4">
                        <h5>Staffing Gap Analysis</h5>
                        <canvas id="staffingGapChart" height="300"></canvas>
                    </div>
                    
                    <!-- Day-Off Pattern Distribution (Dynamic Chart.js version) -->
                    <div class="col-lg-6 mb-4">
                        <h5>Day-Off Pattern Distribution</h5>
                        <canvas id="dayOffPatternChart" height="300"></canvas>
                    </div>
                    
                    <!-- Weekend Compliance Analysis -->
                    <div class="col-lg-6 mb-4">
                        <h5>Weekend Restriction Compliance</h5>
                        <canvas id="weekendComplianceChart" height="300"></canvas>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Summary Tables (Replacing detailed violation tables) -->
<div class="row mt-4">
    <div class="col-lg-6">
        <div class="card">
            <div class="card-header bg-info text-white">
                <h5><i class="bi bi-table"></i> Day-Off Pattern Summary</h5>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>Pattern</th>
                                <th>Count</th>
                                <th>Percentage</th>
                            </tr>
                        </thead>
                        <tbody id="dayOffPatternTable">
                            <!-- Populated dynamically -->
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-lg-6">
        <div class="card">
            <div class="card-header bg-warning text-dark">
                <h5><i class="bi bi-exclamation-triangle"></i> Weekend Violations Summary</h5>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>Violation Type</th>
                                <th>Count</th>
                                <th>Severity</th>
                            </tr>
                        </thead>
                        <tbody id="weekendViolationsTable">
                            <!-- Populated dynamically -->
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
```

## Enhancement Implementation Plan

### Phase 1: Backend Data Integration and Processing

#### 1.1 Data Sources Integration
- **Objective**: Integrate weekend restriction data from the CP-SAT solver and constraint system
- **Tasks**:
  - Extend data models to capture weekend restriction violations
  - Integrate with existing constraint tracking systems
  - Implement data collection points in the scheduling engine
- **Deliverables**:
  - Enhanced data models with weekend restriction fields
  - Data collection integration points
  - Validation and testing of data capture

#### 1.2 Model Extension
- **Objective**: Extend Pydantic models to support weekend restriction reporting
- **Tasks**:
  - Add weekend violation tracking fields
  - Implement override and relaxation logging models
  - Create compliance calculation models
- **Deliverables**:
  - Updated Pydantic models
  - Model validation and testing
  - Documentation of new model structures

#### 1.3 Data Retrieval Logic
- **Objective**: Implement logic to retrieve and process weekend restriction data
- **Tasks**:
  - Create data retrieval functions for violations
  - Implement override and relaxation data processing
  - Develop compliance calculation algorithms
- **Deliverables**:
  - Data retrieval functions
  - Processing algorithms
  - Unit tests for data processing logic

#### 1.4 Metric Calculation
- **Objective**: Implement calculation logic for weekend restriction metrics
- **Tasks**:
  - Develop compliance rate calculations
  - Implement violation frequency metrics
  - Create trend analysis algorithms
- **Deliverables**:
  - Metric calculation functions
  - Performance optimization
  - Accuracy validation and testing

#### 1.5 Visualization Data Preparation
- **Objective**: Prepare data for weekend restriction visualizations
- **Tasks**:
  - Create chart data preparation functions
  - Implement data aggregation for visualizations
  - Develop chart configuration logic
- **Deliverables**:
  - Chart data preparation functions
  - Visualization configuration
  - Integration with existing chart generation

### Phase 2: Frontend (Flask Template) Enhancement

#### 2.1 Replace Schedule Table with Dynamic Visualizations
- **Objective**: Replace the current schedule preview table with dynamic Chart.js visualizations matching `scheduling_report.html`
- **Tasks**:
  - Remove the schedule table section from [`flask_app/templates/results.html`](flask_app/templates/results.html)
  - Implement "Staffing Levels vs. Demand" chart using Chart.js
  - Create "Staffing Gap Heatmap" using Chart.js matrix/heatmap plugin
  - Add "Day-Off Pattern Distribution" chart
  - Implement weekend compliance visualization
- **Deliverables**:
  - Updated template with visualization-focused layout
  - Dynamic Chart.js implementations
  - Responsive chart containers

#### 2.2 Enhanced KPI Section
- **Objective**: Extend existing metrics cards with weekend restriction KPIs
- **Tasks**:
  - Add weekend compliance percentage card
  - Include weekend violation count card
  - Add constraint relaxation indicator
  - Implement dynamic color coding based on thresholds
- **Deliverables**:
  - Extended KPI cards in existing metrics section
  - Color-coded status indicators
  - Responsive metric layout

#### 2.3 Chart.js Integration and Data Processing
- **Objective**: Create JavaScript functions to generate dynamic charts from simulation data
- **Tasks**:
  - Implement `createStaffingLevelsChart()` function
  - Create `createStaffingGapChart()` function
  - Add `createDayOffPatternChart()` function
  - Develop `createWeekendComplianceChart()` function
  - Integrate with existing chart creation workflow
- **Deliverables**:
  - Chart creation functions in results.html JavaScript
  - Data processing logic for chart inputs
  - Chart configuration and styling

#### 2.4 Summary Tables Implementation
- **Objective**: Replace detailed violation tables with summary tables matching HTML report format
- **Tasks**:
  - Create day-off pattern summary table
  - Implement weekend violations summary table
  - Add dynamic table population functions
  - Maintain existing download functionality for detailed data
- **Deliverables**:
  - Summary table components
  - Dynamic table population JavaScript
  - Integration with download links for detailed data

### Phase 3: Flask Route and View Logic Enhancement

#### 3.1 Route Enhancement
- **Objective**: Enhance Flask routes to support weekend restriction reporting
- **Tasks**:
  - Modify existing report routes
  - Add weekend restriction data processing
  - Implement error handling and validation
- **Deliverables**:
  - Enhanced Flask routes
  - Error handling implementation
  - Route performance optimization

#### 3.2 Template Context Preparation
- **Objective**: Prepare template context with weekend restriction data
- **Tasks**:
  - Integrate data processing with template rendering
  - Implement context data validation
  - Add performance monitoring
- **Deliverables**:
  - Enhanced template context preparation
  - Data validation and error handling
  - Performance monitoring and optimization

#### 3.3 API Integration
- **Objective**: Integrate with existing simulation and reporting APIs
- **Tasks**:
  - Enhance API endpoints for weekend restriction data
  - Implement data caching for performance
  - Add API documentation
- **Deliverables**:
  - Enhanced API endpoints
  - Caching implementation
  - API documentation and testing

### Phase 4: Testing and Validation

#### 4.1 Unit Testing
- **Objective**: Comprehensive unit testing of new functionality
- **Tasks**:
  - Test data processing functions
  - Validate metric calculations
  - Test template rendering
- **Deliverables**:
  - Comprehensive unit test suite
  - Test coverage reports
  - Automated testing integration

#### 4.2 Integration Testing
- **Objective**: Test integration between components
- **Tasks**:
  - Test end-to-end report generation
  - Validate data flow between components
  - Test performance under load
- **Deliverables**:
  - Integration test suite
  - Performance test results
  - Load testing validation

#### 4.3 User Acceptance Testing
- **Objective**: Validate functionality meets user requirements
- **Tasks**:
  - Conduct user testing sessions
  - Gather feedback on usability
  - Validate reporting accuracy
- **Deliverables**:
  - User testing results
  - Usability feedback incorporation
  - Accuracy validation reports

### Phase 5: Documentation and Deployment

#### 5.1 Code Documentation
- **Objective**: Comprehensive documentation of new functionality
- **Tasks**:
  - Document new functions and classes
  - Create API documentation
  - Update existing documentation
- **Deliverables**:
  - Complete code documentation
  - API documentation
  - Updated system documentation

#### 5.2 User Documentation
- **Objective**: Create user-facing documentation for new features
- **Tasks**:
  - Create user guides for new reporting features
  - Document interpretation of new metrics
  - Create troubleshooting guides
- **Deliverables**:
  - User guide documentation
  - Metric interpretation guides
  - Troubleshooting documentation

#### 5.3 Deployment Preparation
- **Objective**: Prepare for production deployment
- **Tasks**:
  - Create deployment scripts
  - Implement monitoring and logging
  - Prepare rollback procedures
- **Deliverables**:
  - Deployment scripts and procedures
  - Monitoring and logging implementation
  - Rollback and recovery procedures

## Technical Specifications

### Data Models

#### Weekend Violation Model
```python
class WeekendViolation(BaseModel):
    agent_id: str
    agent_name: str
    violation_type: str  # "weekend_off", "consecutive_days", "preference"
    violation_date: datetime
    severity: str  # "low", "medium", "high", "critical"
    details: str
    shift_start: datetime
    shift_end: datetime
    override_applied: bool = False
    override_reason: Optional[str] = None
    status: str  # "active", "resolved", "acknowledged"
```

#### Override Tracking Model
```python
class OverrideEvent(BaseModel):
    override_id: str
    timestamp: datetime
    agent_id: str
    override_type: str  # "weekend_restriction", "consecutive_days"
    reason: str
    applied_by: str
    duration: Optional[timedelta] = None
    impact_assessment: str
    success: bool
```

#### Compliance Metrics Model
```python
class ComplianceMetrics(BaseModel):
    period_start: datetime
    period_end: datetime
    total_agents: int
    compliant_agents: int
    compliance_rate: float
    total_violations: int
    violation_rate: float
    override_count: int
    relaxation_count: int
```

### Chart.js Implementation Functions

#### Staffing Levels vs Demand Chart
```javascript
function createStaffingLevelsChart(staffingData) {
    const ctx = document.getElementById('staffingLevelsChart').getContext('2d');
    
    // Process staffing data to match scheduling_report.html format
    const timeLabels = staffingData.time_intervals || [];
    const demandData = staffingData.demand_by_interval || [];
    const actualData = staffingData.actual_staffing_by_interval || [];
    
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: timeLabels,
            datasets: [{
                label: 'Required Staffing',
                data: demandData,
                borderColor: 'rgb(255, 99, 132)',
                backgroundColor: 'rgba(255, 99, 132, 0.2)',
                tension: 0.1
            }, {
                label: 'Actual Staffing',
                data: actualData,
                borderColor: 'rgb(54, 162, 235)',
                backgroundColor: 'rgba(54, 162, 235, 0.2)',
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Staffing Levels vs. Demand'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Staff'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Time Interval'
                    }
                }
            }
        }
    });
}
```

#### Staffing Gap Heatmap Chart
```javascript
function createStaffingGapChart(gapData) {
    const ctx = document.getElementById('staffingGapChart').getContext('2d');
    
    // Convert gap data to heatmap format
    const heatmapData = gapData.gap_matrix || [];
    
    new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: 'Staffing Gap',
                data: heatmapData,
                backgroundColor: function(context) {
                    const value = context.parsed.v;
                    return value > 0 ? 'rgba(255, 99, 132, 0.8)' : 'rgba(54, 162, 235, 0.8)';
                }
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Staffing Gap Analysis'
                }
            },
            scales: {
                x: {
                    type: 'linear',
                    position: 'bottom',
                    title: {
                        display: true,
                        text: 'Day of Week'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Time Interval'
                    }
                }
            }
        }
    });
}
```

#### Day-Off Pattern Distribution Chart
```javascript
function createDayOffPatternChart(patternData) {
    const ctx = document.getElementById('dayOffPatternChart').getContext('2d');
    
    const patterns = patternData.patterns || [];
    const counts = patternData.counts || [];
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: patterns,
            datasets: [{
                label: 'Number of Agents',
                data: counts,
                backgroundColor: 'rgba(75, 192, 192, 0.6)',
                borderColor: 'rgba(75, 192, 192, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Day-Off Pattern Distribution'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Agents'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Day-Off Pattern'
                    }
                }
            }
        }
    });
}
```

### Flask API Data Structure

#### Enhanced Simulation Data Response
```python
# Updated API response structure to match Chart.js requirements
simulation_response = {
    'success': True,
    'simulation_id': simulation_id,
    'metrics': {
        # Existing metrics
        'total_scheduled_hours': total_hours,
        'coverage_percentage': coverage_pct,
        'total_understaffing_hours': understaffing,
        'total_overstaffing_hours': overstaffing,
        
        # New weekend restriction metrics
        'weekend_compliance_rate': weekend_compliance,
        'weekend_violations_count': violation_count,
        'constraint_relaxations': relaxation_count
    },
    
    # Chart data structures
    'staffing_analysis': {
        'time_intervals': ['Mon 8-9', 'Mon 9-10', ...],
        'demand_by_interval': [25, 28, 30, ...],
        'actual_staffing_by_interval': [24, 27, 29, ...]
    },
    
    'gap_analysis': {
        'gap_matrix': [
            {'x': 1, 'y': 8, 'v': -1},  # Monday 8AM, -1 understaffed
            {'x': 1, 'y': 9, 'v': 0},   # Monday 9AM, perfect match
            ...
        ]
    },
    
    'day_off_patterns': {
        'patterns': ['Sat-Sun', 'Sun-Mon', 'Mon-Tue', ...],
        'counts': [15, 8, 5, ...],
        'percentages': [60, 32, 20, ...]
    },
    
    'weekend_analysis': {
        'compliance_by_agent': [...],
        'violation_types': ['weekend_work', 'split_days_off'],
        'violation_counts': [3, 2]
    },
    
    # Raw schedule moved to downloads only
    'has_detailed_schedule': True,
    'download_links': {
        'schedule_csv': 'optimized_schedule.csv',
        'html_report': 'scheduling_report.html',
        'metrics_json': 'metrics.json'
    }
}
```

## Conclusion

This enhancement plan provides a comprehensive approach to implementing weekend restriction reporting in the Flask scheduling application. The phased implementation ensures systematic development while maintaining system stability and performance. The proposed structure leverages existing Bootstrap styling and extends current functionality to provide detailed insights into weekend restriction compliance and violations.

The implementation will significantly enhance the application's reporting capabilities, providing stakeholders with the visibility needed to monitor and improve weekend scheduling compliance while maintaining operational efficiency.