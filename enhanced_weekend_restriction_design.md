# Enhanced Weekend Restriction System Design Document

## 1. Executive Summary

The Enhanced Weekend Restriction system represents a significant advancement in the Scheduler Program's constraint management capabilities, introducing sophisticated weekend work distribution algorithms with intelligent override mechanisms. This feature addresses the critical need for balanced weekend coverage while maintaining agent work-life balance through configurable restrictions and demand-responsive assignment logic.

### Key Features
- **Consecutive Days Off Enforcement**: Ensures agents receive adequate rest periods with configurable minimum consecutive days off requirements
- **Intelligent Weekend Distribution**: Maximum 1 weekend day per agent with automatic demand-based distribution when coverage requirements exceed normal capacity
- **Individual Override System**: Granular control allowing specific restriction relaxation for individual agents when operational demands require flexibility
- **Constraint Relaxation Hierarchy**: Configurable priority system for systematic constraint relaxation when no feasible solution exists
- **Comprehensive Logging**: Detailed tracking of restriction violations and override usage for compliance and optimization analysis

### Business Value
This enhancement directly addresses operational challenges in maintaining adequate weekend coverage while respecting agent preferences and regulatory requirements. The system provides automated decision-making for weekend assignments while maintaining transparency and control through override mechanisms.

## 2. Current State Analysis

### 2.1. Existing Weekend Restriction Implementation

The current weekend restriction system in [`rebuild_src/config_models.py`](rebuild_src/config_models.py:68-74) provides basic weekend work limitations:

```python
class WeekendRestriction(BaseModel):
    """Restriction for weekend work requirements."""
    type: str = Field("weekend_work", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    max_weekend_days: int = Field(1, description="Maximum weekend days an agent can work.", ge=0, le=2)
    weekend_days: List[str] = Field(["Saturday", "Sunday"], description="Days considered as weekend.")
```

### 2.2. Current Solver Implementation

The existing solver in [`rebuild_src/scheduling_solver.py`](rebuild_src/scheduling_solver.py:249-278) implements basic weekend restrictions:

```python
def _add_weekend_work_restrictions(self, restriction):
    """Enforces weekend work restrictions."""
    print(f"Applying weekend work restrictions: max {restriction.max_weekend_days} weekend days")
    
    weekend_days = restriction.weekend_days
    available_weekend_days = [day for day in self.data.days if day in weekend_days]
    
    for agent in self.data.agents:
        weekend_days_worked = []
        
        for day in available_weekend_days:
            day_worked = self.model.NewBoolVar(f'weekend_day_worked_{agent}_{day}')
            shifts_on_day = [
                self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
            ]
            if shifts_on_day:
                self.model.Add(day_worked == sum(shifts_on_day))
            else:
                self.model.Add(day_worked == 0)
            weekend_days_worked.append(day_worked)
        
        # Enforce maximum weekend days constraint
        if weekend_days_worked:
            self.model.Add(sum(weekend_days_worked) <= restriction.max_weekend_days)
```

### 2.3. Limitations of Current Implementation

1. **Rigid Constraint Enforcement**: No mechanism for demand-based override when coverage is insufficient
2. **No Consecutive Days Off Logic**: Missing integration with consecutive days off requirements
3. **Limited Flexibility**: Cannot handle individual agent overrides or exceptions
4. **No Constraint Relaxation**: System fails when constraints cannot be satisfied rather than intelligently relaxing restrictions
5. **Insufficient Logging**: No tracking of when and why restrictions are violated or overridden

## 3. Requirements

### 3.1. Functional Requirements

#### 3.1.1. Consecutive Days Off Enforcement
- **REQ-001**: System shall enforce configurable minimum consecutive days off requirements
- **REQ-002**: System shall integrate consecutive days off logic with weekend restrictions
- **REQ-003**: System shall provide override capability for consecutive days off requirements on a per-agent basis

#### 3.1.2. Weekend Day Distribution
- **REQ-004**: System shall limit agents to maximum 1 weekend day per scheduling period by default
- **REQ-005**: System shall automatically assign additional weekend days when demand exceeds capacity
- **REQ-006**: System shall distribute weekend work fairly among available agents
- **REQ-007**: System shall log all instances where agents exceed the 1-weekend-day limit

#### 3.1.3. Individual Override System
- **REQ-008**: System shall provide individual override toggles for each restriction type per agent
- **REQ-009**: System shall support the following override types:
  - Consecutive days off override
  - Weekend day limit override
  - Combined restriction override
- **REQ-010**: System shall maintain audit trail of all override activations and usage

#### 3.1.4. Constraint Relaxation
- **REQ-011**: System shall implement configurable constraint relaxation hierarchy
- **REQ-012**: System shall attempt constraint relaxation in priority order when no feasible solution exists
- **REQ-013**: System shall provide detailed reporting on which constraints were relaxed and why

### 3.2. Non-Functional Requirements

#### 3.2.1. Performance
- **REQ-014**: Enhanced restrictions shall not increase solver time by more than 25%
- **REQ-015**: System shall handle up to 100 agents with enhanced restrictions within 5-minute solve time

#### 3.2.2. Maintainability
- **REQ-016**: All restriction logic shall be modular and independently testable
- **REQ-017**: Configuration changes shall not require code modifications

#### 3.2.3. Compatibility
- **REQ-018**: Enhanced restrictions shall be backward compatible with existing configurations
- **REQ-019**: System shall integrate seamlessly with existing solver architecture

## 4. Technical Design

### 4.1. Configuration Model Changes

#### 4.1.1. Enhanced Weekend Restriction Model

```python
class EnhancedWeekendRestriction(BaseModel):
    """Enhanced restriction for weekend work requirements with demand-based distribution."""
    type: str = Field("enhanced_weekend_work", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    max_weekend_days: int = Field(1, description="Default maximum weekend days per agent.", ge=0, le=2)
    weekend_days: List[str] = Field(["Saturday", "Sunday"], description="Days considered as weekend.")
    
    # Enhanced features
    enable_demand_based_distribution: bool = Field(True, description="Allow automatic assignment beyond max_weekend_days when demand requires.")
    consecutive_days_off_integration: bool = Field(True, description="Integrate with consecutive days off requirements.")
    min_consecutive_days_off: int = Field(2, description="Minimum consecutive days off required.", ge=1, le=7)
    
    # Override system
    agent_overrides: Dict[str, AgentWeekendOverride] = Field(
        default_factory=dict, 
        description="Per-agent override settings."
    )
    
    # Logging and tracking
    log_violations: bool = Field(True, description="Log when agents exceed normal weekend limits.")
    violation_penalty_weight: float = Field(10.0, description="Penalty weight for weekend limit violations in objective function.", ge=0.0)

class AgentWeekendOverride(BaseModel):
    """Override settings for individual agents."""
    agent_id: str = Field(..., description="Unique identifier for the agent.")
    override_weekend_limit: bool = Field(False, description="Allow this agent to work more than max_weekend_days.")
    override_consecutive_days: bool = Field(False, description="Allow this agent to work without minimum consecutive days off.")
    max_weekend_days_override: Optional[int] = Field(None, description="Custom weekend day limit for this agent.", ge=0, le=2)
    notes: Optional[str] = Field(None, description="Reason or notes for the override.")
    effective_date: Optional[str] = Field(None, description="Date when override becomes effective (YYYY-MM-DD).")
    expiry_date: Optional[str] = Field(None, description="Date when override expires (YYYY-MM-DD).")
```

#### 4.1.2. Constraint Relaxation Configuration

```python
class ConstraintRelaxationConfig(BaseModel):
    """Configuration for constraint relaxation hierarchy."""
    enabled: bool = Field(True, description="Enable automatic constraint relaxation.")
    relaxation_priority: List[str] = Field(
        default=["consecutive_days", "weekend_work", "shift_patterns", "work_days_per_week"],
        description="Priority order for constraint relaxation (first = highest priority to relax)."
    )
    max_relaxation_attempts: int = Field(3, description="Maximum number of relaxation attempts.", ge=1, le=10)
    relaxation_penalty_multiplier: float = Field(100.0, description="Penalty multiplier for relaxed constraints.", ge=1.0)
    log_relaxations: bool = Field(True, description="Log all constraint relaxation attempts and results.")

class OptimizationConfig(BaseModel):
    # ... existing fields ...
    constraint_relaxation: ConstraintRelaxationConfig = Field(
        default_factory=ConstraintRelaxationConfig,
        description="Configuration for constraint relaxation when no feasible solution exists."
    )
```

### 4.2. Solver Logic Modifications

#### 4.2.1. Enhanced Weekend Restriction Implementation

```python
def _add_enhanced_weekend_work_restrictions(self, restriction: EnhancedWeekendRestriction):
    """
    Enforces enhanced weekend work restrictions with demand-based distribution.
    """
    print(f"Applying enhanced weekend work restrictions: max {restriction.max_weekend_days} weekend days with demand-based distribution")
    
    weekend_days = restriction.weekend_days
    available_weekend_days = [day for day in self.data.days if day in weekend_days]
    
    if not available_weekend_days:
        return  # No weekend days in the schedule
    
    # Track weekend assignments for each agent
    agent_weekend_assignments = {}
    agent_weekend_violations = {}
    
    for agent in self.data.agents:
        weekend_days_worked = []
        
        # Get agent-specific override settings
        agent_override = restriction.agent_overrides.get(agent, AgentWeekendOverride(agent_id=agent))
        effective_max_weekend_days = (
            agent_override.max_weekend_days_override 
            if agent_override.max_weekend_days_override is not None 
            else restriction.max_weekend_days
        )
        
        for day in available_weekend_days:
            day_worked = self.model.NewBoolVar(f'weekend_day_worked_{agent}_{day}')
            shifts_on_day = [
                self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
            ]
            if shifts_on_day:
                self.model.Add(day_worked == sum(shifts_on_day))
            else:
                self.model.Add(day_worked == 0)
            weekend_days_worked.append(day_worked)
        
        agent_weekend_assignments[agent] = weekend_days_worked
        
        # Create violation tracking variable
        weekend_violation = self.model.NewIntVar(0, len(available_weekend_days), f'weekend_violation_{agent}')
        
        if weekend_days_worked:
            total_weekend_days = sum(weekend_days_worked)
            
            # If agent has override enabled, use relaxed constraint
            if agent_override.override_weekend_limit:
                # Allow up to maximum possible weekend days
                self.model.Add(total_weekend_days <= len(available_weekend_days))
                self.model.Add(weekend_violation == 0)  # No violation for override agents
            else:
                # Standard constraint with violation tracking
                if restriction.enable_demand_based_distribution:
                    # Soft constraint: prefer to stay within limit but allow violations
                    self.model.Add(weekend_violation >= total_weekend_days - effective_max_weekend_days)
                    self.model.Add(weekend_violation >= 0)
                else:
                    # Hard constraint: must stay within limit
                    self.model.Add(total_weekend_days <= effective_max_weekend_days)
                    self.model.Add(weekend_violation == 0)
        
        agent_weekend_violations[agent] = weekend_violation
    
    # Add consecutive days off integration if enabled
    if restriction.consecutive_days_off_integration:
        self._add_weekend_consecutive_days_integration(restriction, agent_weekend_assignments)
    
    # Add violation penalties to objective function
    if restriction.log_violations and restriction.enable_demand_based_distribution:
        violation_penalty = sum(
            var * restriction.violation_penalty_weight 
            for var in agent_weekend_violations.values()
        )
        self.weekend_violation_penalty = violation_penalty
        # This will be added to the main objective function
```

#### 4.2.2. Consecutive Days Off Integration

```python
def _add_weekend_consecutive_days_integration(self, restriction: EnhancedWeekendRestriction, agent_weekend_assignments: Dict):
    """
    Integrates weekend restrictions with consecutive days off requirements.
    """
    for agent in self.data.agents:
        agent_override = restriction.agent_overrides.get(agent, AgentWeekendOverride(agent_id=agent))
        
        if agent_override.override_consecutive_days:
            continue  # Skip consecutive days enforcement for this agent
        
        # Create day worked variables for the entire week
        days_worked = []
        for day in self.data.days:
            day_worked = self.model.NewBoolVar(f'consec_day_worked_{agent}_{day}')
            shifts_on_day = [
                self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
            ]
            if shifts_on_day:
                self.model.Add(day_worked == sum(shifts_on_day))
            else:
                self.model.Add(day_worked == 0)
            days_worked.append(day_worked)
        
        # Enforce minimum consecutive days off
        min_consecutive_off = restriction.min_consecutive_days_off
        
        # For each possible starting position, check if we have enough consecutive days off
        for start_idx in range(len(self.data.days) - min_consecutive_off + 1):
            consecutive_days_off = []
            for offset in range(min_consecutive_off):
                day_idx = start_idx + offset
                # Day off = NOT working
                day_off = self.model.NewBoolVar(f'day_off_{agent}_{self.data.days[day_idx]}')
                self.model.Add(day_off == 1 - days_worked[day_idx])
                consecutive_days_off.append(day_off)
            
            # If any agent works, they must have at least one period of consecutive days off
            agent_works_any_day = self.model.NewBoolVar(f'agent_works_{agent}')
            self.model.Add(agent_works_any_day <= sum(days_worked))
            self.model.Add(sum(days_worked) <= len(days_worked) * agent_works_any_day)
            
            # Create a variable to track if this period satisfies consecutive days off requirement
            satisfies_consecutive = self.model.NewBoolVar(f'satisfies_consecutive_{agent}_{start_idx}')
            self.model.Add(satisfies_consecutive <= sum(consecutive_days_off) / min_consecutive_off)
            self.model.Add(sum(consecutive_days_off) >= min_consecutive_off * satisfies_consecutive)
        
        # At least one period must satisfy the consecutive days off requirement if agent works
        if len(self.data.days) >= min_consecutive_off:
            satisfaction_vars = [
                self.model.NewBoolVar(f'satisfies_consecutive_{agent}_{i}')
                for i in range(len(self.data.days) - min_consecutive_off + 1)
            ]
            self.model.Add(sum(satisfaction_vars) >= agent_works_any_day)
```

#### 4.2.3. Constraint Relaxation Implementation

```python
def solve_with_constraint_relaxation(self):
    """
    Attempts to solve the model with progressive constraint relaxation.
    """
    relaxation_config = self.config.optimization.constraint_relaxation
    
    if not relaxation_config.enabled:
        return self.solve()  # Use standard solve method
    
    print("--- Attempting solve with constraint relaxation ---")
    
    # First attempt: solve with all constraints
    self._define_variables()
    self._add_hard_constraints()
    
    status = self.solver.Solve(self.model)
    
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("Solution found without constraint relaxation")
        return self._extract_solution_with_metrics()
    
    # Progressive constraint relaxation
    relaxation_log = []
    
    for attempt in range(relaxation_config.max_relaxation_attempts):
        print(f"\n--- Relaxation Attempt {attempt + 1} ---")
        
        # Determine which constraint to relax based on priority
        if attempt < len(relaxation_config.relaxation_priority):
            constraint_to_relax = relaxation_config.relaxation_priority[attempt]
            print(f"Relaxing constraint: {constraint_to_relax}")
            
            # Apply constraint relaxation
            relaxation_applied = self._apply_constraint_relaxation(constraint_to_relax, relaxation_config)
            
            if relaxation_applied:
                relaxation_log.append({
                    'attempt': attempt + 1,
                    'constraint_relaxed': constraint_to_relax,
                    'relaxation_type': 'soft_constraint'
                })
                
                # Try solving again
                status = self.solver.Solve(self.model)
                
                if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                    print(f"Solution found after relaxing {constraint_to_relax}")
                    solution = self._extract_solution_with_metrics()
                    solution['metrics']['constraint_relaxation_log'] = relaxation_log
                    return solution
        
        print(f"Relaxation attempt {attempt + 1} failed")
    
    print("No solution found even after all relaxation attempts")
    return None

def _apply_constraint_relaxation(self, constraint_type: str, config: ConstraintRelaxationConfig) -> bool:
    """
    Applies relaxation to a specific constraint type.
    """
    penalty_multiplier = config.relaxation_penalty_multiplier
    
    if constraint_type == "weekend_work":
        return self._relax_weekend_constraints(penalty_multiplier)
    elif constraint_type == "consecutive_days":
        return self._relax_consecutive_days_constraints(penalty_multiplier)
    elif constraint_type == "work_days_per_week":
        return self._relax_work_days_constraints(penalty_multiplier)
    elif constraint_type == "shift_patterns":
        return self._relax_shift_pattern_constraints(penalty_multiplier)
    
    return False

def _relax_weekend_constraints(self, penalty_multiplier: float) -> bool:
    """
    Converts hard weekend constraints to soft constraints with penalties.
    """
    if not hasattr(self, 'weekend_violation_penalty'):
        return False
    
    # Add weekend violation penalty to objective with increased weight
    relaxed_penalty = self.weekend_violation_penalty * penalty_multiplier
    
    # Update objective function to include relaxed constraint penalty
    current_objective = self.model.Objective()
    self.model.Minimize(current_objective.Proto().linear.vars + relaxed_penalty)
    
    return True
```

### 4.3. Integration with Existing Architecture

#### 4.3.1. Configuration Service Updates

The [`rebuild_src/config_service.py`](rebuild_src/config_service.py) will be updated to handle the new enhanced weekend restriction configurations:

```python
def create_default_enhanced_weekend_profile(self, name: str) -> SchedulingConfig:
    """
    Creates a default configuration profile with enhanced weekend restrictions.
    """
    enhanced_weekend_restriction = EnhancedWeekendRestriction(
        enabled=True,
        max_weekend_days=1,
        weekend_days=["Saturday", "Sunday"],
        enable_demand_based_distribution=True,
        consecutive_days_off_integration=True,
        min_consecutive_days_off=2,
        log_violations=True,
        violation_penalty_weight=10.0
    )
    
    # Create configuration with enhanced restrictions
    config = self._create_base_config()
    config.restrictions.enhanced_weekend_work = enhanced_weekend_restriction
    
    return config
```

#### 4.3.2. Reporting Service Integration

The [`rebuild_src/reporting_service.py`](rebuild_src/reporting_service.py) will be enhanced to track and report on weekend restriction compliance:

```python
def calculate_weekend_restriction_compliance(self, schedule_data: pd.DataFrame, config: SchedulingConfig) -> Dict[str, Any]:
    """
    Calculates compliance metrics for enhanced weekend restrictions.
    """
    if not config.restrictions.enhanced_weekend_work.enabled:
        return {'enabled': False}
    
    restriction = config.restrictions.enhanced_weekend_work
    weekend_days = restriction.weekend_days
    
    # Filter schedule for weekend days
    weekend_schedule = schedule_data[schedule_data['DayOfWeek'].isin(weekend_days)]
    
    # Calculate per-agent weekend day counts
    agent_weekend_counts = weekend_schedule.groupby('Assignment').size()
    
    # Identify violations
    violations = []
    for agent, count in agent_weekend_counts.items():
        agent_override = restriction.agent_overrides.get(agent, AgentWeekendOverride(agent_id=agent))
        max_allowed = (
            agent_override.max_weekend_days_override
            if agent_override.max_weekend_days_override is not None
            else restriction.max_weekend_days
        )
        
        if count > max_allowed and not agent_override.override_weekend_limit:
            violations.append({
                'agent': agent,
                'weekend_days_worked': count,
                'max_allowed': max_allowed,
                'excess_days': count - max_allowed
            })
    
    return {
        'enabled': True,
        'total_agents': len(agent_weekend_counts),
        'agents_working_weekends': len(agent_weekend_counts),
        'violations': violations,
        'violation_count': len(violations),
        'compliance_rate': (len(agent_weekend_counts) - len(violations)) / len(agent_weekend_counts) if agent_weekend_counts else 1.0,
        'average_weekend_days_per_agent': agent_weekend_counts.mean() if not agent_weekend_counts.empty else 0,
        'weekend_coverage_distribution': agent_weekend_counts.to_dict()
    }
```

## 4.4. User Interface Specifications

### 4.4.1. Enhanced Weekend Restriction Configuration Interface

The Flask web interface will be extended to support comprehensive configuration of enhanced weekend restrictions. This section details the exact UI components and integration points with the existing [`flask_app/templates/configuration.html`](flask_app/templates/configuration.html).

#### 4.4.1.1. Configuration Form Layout

**Location**: Insert after existing "Weekend Work Restriction" section (lines 325-350 in configuration.html)

**Enhanced Weekend Restriction Panel**:
```html
<!-- Enhanced Weekend Work Restrictions -->
<div class="col-lg-12 mb-4">
    <div class="card">
        <div class="card-header">
            <h5 class="mb-0">
                <i class="bi bi-calendar-week me-2"></i>Enhanced Weekend Restrictions
                <span class="badge bg-info ms-2">Advanced</span>
            </h5>
        </div>
        <div class="card-body">
            <!-- Main Enable Toggle -->
            <div class="form-check mb-4">
                <input class="form-check-input" type="checkbox" id="enableEnhancedWeekend">
                <label class="form-check-label fw-bold" for="enableEnhancedWeekend">
                    Enable Enhanced Weekend Restrictions
                </label>
                <div class="form-text">Advanced weekend work management with demand-based distribution and individual overrides</div>
            </div>
            
            <!-- Basic Settings Row -->
            <div class="row mb-4" id="enhancedWeekendSettings" style="display: none;">
                <div class="col-md-4">
                    <label for="enhancedMaxWeekendDays" class="form-label">Default Max Weekend Days</label>
                    <input type="number" class="form-control" id="enhancedMaxWeekendDays" min="0" max="2" value="1">
                    <div class="form-text">Default limit per agent</div>
                </div>
                <div class="col-md-4">
                    <label for="minConsecutiveDaysOff" class="form-label">Min Consecutive Days Off</label>
                    <input type="number" class="form-control" id="minConsecutiveDaysOff" min="1" max="7" value="2">
                    <div class="form-text">Required consecutive rest days</div>
                </div>
                <div class="col-md-4">
                    <label for="violationPenaltyWeight" class="form-label">Violation Penalty Weight</label>
                    <input type="number" class="form-control" id="violationPenaltyWeight" min="0" max="100" step="0.1" value="10.0">
                    <div class="form-text">Penalty for exceeding limits</div>
                </div>
            </div>
            
            <!-- Feature Toggles -->
            <div class="row mb-4" id="enhancedWeekendFeatures" style="display: none;">
                <div class="col-md-6">
                    <div class="form-check mb-2">
                        <input class="form-check-input" type="checkbox" id="enableDemandDistribution" checked>
                        <label class="form-check-label" for="enableDemandDistribution">
                            Enable Demand-Based Distribution
                        </label>
                        <div class="form-text">Automatically assign extra weekend days when demand requires</div>
                    </div>
                    <div class="form-check mb-2">
                        <input class="form-check-input" type="checkbox" id="enableConsecutiveIntegration" checked>
                        <label class="form-check-label" for="enableConsecutiveIntegration">
                            Integrate Consecutive Days Off
                        </label>
                        <div class="form-text">Coordinate weekend restrictions with consecutive days off requirements</div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="form-check mb-2">
                        <input class="form-check-input" type="checkbox" id="logWeekendViolations" checked>
                        <label class="form-check-label" for="logWeekendViolations">
                            Log Violations
                        </label>
                        <div class="form-text">Track when agents exceed weekend limits</div>
                    </div>
                    <div class="form-check mb-2">
                        <input class="form-check-input" type="checkbox" id="enableConstraintRelaxation" checked>
                        <label class="form-check-label" for="enableConstraintRelaxation">
                            Enable Constraint Relaxation
                        </label>
                        <div class="form-text">Automatically relax constraints when no solution exists</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 4.4.1.2. Agent Override Management Interface

**Implementation Tasks**:
- [ ] Create agent override management modal dialog
- [ ] Implement agent search and selection functionality
- [ ] Add override type selection (weekend limit, consecutive days, combined)
- [ ] Include effective date and expiry date controls
- [ ] Implement notes/reason field for audit trail
- [ ] Add bulk override operations for multiple agents
- [ ] Create override summary table with edit/delete actions

**Agent Override Modal Structure**:
```html
<!-- Agent Override Management Modal -->
<div class="modal fade" id="agentOverrideModal" tabindex="-1">
    <div class="modal-dialog modal-lg">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Manage Agent Overrides</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <!-- Agent Selection -->
                <div class="mb-3">
                    <label for="agentSelect" class="form-label">Select Agent</label>
                    <select class="form-select" id="agentSelect">
                        <option value="">Choose an agent...</option>
                        <!-- Populated dynamically -->
                    </select>
                </div>
                
                <!-- Override Types -->
                <div class="row mb-3">
                    <div class="col-md-6">
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="overrideWeekendLimit">
                            <label class="form-check-label" for="overrideWeekendLimit">
                                Override Weekend Day Limit
                            </label>
                        </div>
                        <div class="mt-2" id="weekendLimitOverride" style="display: none;">
                            <label for="customWeekendLimit" class="form-label">Custom Weekend Day Limit</label>
                            <input type="number" class="form-control" id="customWeekendLimit" min="0" max="2" value="2">
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="overrideConsecutiveDays">
                            <label class="form-check-label" for="overrideConsecutiveDays">
                                Override Consecutive Days Off
                            </label>
                        </div>
                    </div>
                </div>
                
                <!-- Date Range -->
                <div class="row mb-3">
                    <div class="col-md-6">
                        <label for="overrideEffectiveDate" class="form-label">Effective Date</label>
                        <input type="date" class="form-control" id="overrideEffectiveDate">
                    </div>
                    <div class="col-md-6">
                        <label for="overrideExpiryDate" class="form-label">Expiry Date (Optional)</label>
                        <input type="date" class="form-control" id="overrideExpiryDate">
                    </div>
                </div>
                
                <!-- Notes -->
                <div class="mb-3">
                    <label for="overrideNotes" class="form-label">Reason/Notes</label>
                    <textarea class="form-control" id="overrideNotes" rows="3" placeholder="Enter reason for override..."></textarea>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                <button type="button" class="btn btn-primary" onclick="saveAgentOverride()">Save Override</button>
            </div>
        </div>
    </div>
</div>
```

#### 4.4.1.3. Constraint Relaxation Configuration

**Implementation Tasks**:
- [ ] Add constraint relaxation priority configuration interface
- [ ] Implement drag-and-drop priority ordering
- [ ] Create relaxation attempt limit controls
- [ ] Add penalty multiplier configuration
- [ ] Include relaxation logging toggle
- [ ] Implement relaxation strategy selection

**Constraint Relaxation Panel**:
```html
<!-- Constraint Relaxation Configuration -->
<div class="col-lg-12 mb-4" id="constraintRelaxationPanel" style="display: none;">
    <div class="card">
        <div class="card-header">
            <h5 class="mb-0">
                <i class="bi bi-gear-wide-connected me-2"></i>Constraint Relaxation Settings
            </h5>
        </div>
        <div class="card-body">
            <div class="row">
                <div class="col-md-6">
                    <label class="form-label">Relaxation Priority Order</label>
                    <div class="form-text mb-2">Drag to reorder (first = highest priority to relax)</div>
                    <ul id="relaxationPriorityList" class="list-group">
                        <li class="list-group-item d-flex justify-content-between align-items-center" data-constraint="consecutive_days">
                            <span><i class="bi bi-grip-vertical me-2"></i>Consecutive Days Off</span>
                            <span class="badge bg-primary rounded-pill">1</span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center" data-constraint="weekend_work">
                            <span><i class="bi bi-grip-vertical me-2"></i>Weekend Work Limits</span>
                            <span class="badge bg-primary rounded-pill">2</span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center" data-constraint="shift_patterns">
                            <span><i class="bi bi-grip-vertical me-2"></i>Shift Patterns</span>
                            <span class="badge bg-primary rounded-pill">3</span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center" data-constraint="work_days_per_week">
                            <span><i class="bi bi-grip-vertical me-2"></i>Work Days per Week</span>
                            <span class="badge bg-primary rounded-pill">4</span>
                        </li>
                    </ul>
                </div>
                <div class="col-md-6">
                    <div class="mb-3">
                        <label for="maxRelaxationAttempts" class="form-label">Max Relaxation Attempts</label>
                        <input type="number" class="form-control" id="maxRelaxationAttempts" min="1" max="10" value="3">
                        <div class="form-text">Maximum number of constraint relaxation attempts</div>
                    </div>
                    <div class="mb-3">
                        <label for="relaxationPenaltyMultiplier" class="form-label">Penalty Multiplier</label>
                        <input type="number" class="form-control" id="relaxationPenaltyMultiplier" min="1" max="1000" step="1" value="100">
                        <div class="form-text">Penalty weight for relaxed constraints</div>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" id="logRelaxations" checked>
                        <label class="form-check-label" for="logRelaxations">
                            Log Relaxation Attempts
                        </label>
                        <div class="form-text">Track all constraint relaxation decisions</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 4.4.1.4. Weekend Restriction Monitoring Dashboard

**Implementation Tasks**:
- [ ] Create weekend restriction compliance monitoring interface
- [ ] Implement real-time violation tracking display
- [ ] Add agent weekend assignment visualization
- [ ] Create override usage summary
- [ ] Implement violation history timeline
- [ ] Add compliance rate metrics display
- [ ] Create export functionality for compliance reports

**Monitoring Dashboard Integration**:
```html
<!-- Weekend Restriction Monitoring Panel -->
<div class="row mb-4" id="weekendMonitoringPanel">
    <div class="col-12">
        <div class="card">
            <div class="card-header">
                <h5 class="mb-0">
                    <i class="bi bi-graph-up me-2"></i>Weekend Restriction Monitoring
                    <button class="btn btn-sm btn-outline-primary float-end" onclick="refreshMonitoring()">
                        <i class="bi bi-arrow-clockwise me-1"></i>Refresh
                    </button>
                </h5>
            </div>
            <div class="card-body">
                <!-- Compliance Metrics -->
                <div class="row mb-4">
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h4 class="text-success" id="complianceRate">--</h4>
                                <small class="text-muted">Compliance Rate</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h4 class="text-warning" id="activeViolations">--</h4>
                                <small class="text-muted">Active Violations</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h4 class="text-info" id="activeOverrides">--</h4>
                                <small class="text-muted">Active Overrides</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="card bg-light">
                            <div class="card-body text-center">
                                <h4 class="text-primary" id="avgWeekendDays">--</h4>
                                <small class="text-muted">Avg Weekend Days</small>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Violation Details Table -->
                <div class="table-responsive">
                    <table class="table table-striped" id="violationTable">
                        <thead>
                            <tr>
                                <th>Agent</th>
                                <th>Weekend Days Worked</th>
                                <th>Limit</th>
                                <th>Excess Days</th>
                                <th>Override Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            <!-- Populated dynamically -->
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</div>
```

#### 4.4.1.5. JavaScript Integration Requirements

**Implementation Tasks**:
- [ ] Extend existing configuration.html JavaScript to handle enhanced weekend restrictions
- [ ] Implement form validation for enhanced weekend settings
- [ ] Add agent override management functions
- [ ] Create constraint relaxation priority management
- [ ] Implement monitoring dashboard data loading
- [ ] Add real-time validation feedback
- [ ] Create configuration export/import for enhanced features

**Key JavaScript Functions to Implement**:
```javascript
// Enhanced weekend restriction management
function toggleEnhancedWeekendSettings() { /* Show/hide enhanced settings */ }
function validateEnhancedWeekendConfig() { /* Validate configuration */ }
function saveAgentOverride() { /* Save individual agent override */ }
function loadAgentOverrides() { /* Load existing overrides */ }
function updateRelaxationPriority() { /* Handle drag-and-drop priority */ }
function refreshMonitoring() { /* Update monitoring dashboard */ }
function exportComplianceReport() { /* Export compliance data */ }
```

#### 4.4.1.6. Backend API Integration Points

**Implementation Tasks**:
- [ ] Extend Flask app.py with enhanced weekend restriction API endpoints
- [ ] Implement agent override CRUD operations
- [ ] Add constraint relaxation configuration endpoints
- [ ] Create monitoring data API endpoints
- [ ] Implement compliance reporting endpoints
- [ ] Add validation endpoints for enhanced configurations

**Required API Endpoints**:
```python
# Enhanced weekend restriction endpoints
@app.route('/api/enhanced_weekend/config', methods=['GET', 'POST'])
@app.route('/api/enhanced_weekend/overrides', methods=['GET', 'POST', 'PUT', 'DELETE'])
@app.route('/api/enhanced_weekend/monitoring', methods=['GET'])
@app.route('/api/enhanced_weekend/compliance_report', methods=['GET'])
@app.route('/api/constraint_relaxation/config', methods=['GET', 'POST'])
@app.route('/api/constraint_relaxation/priority', methods=['PUT'])
```

### 4.4.2. User Experience Flow

#### 4.4.2.1. Configuration Workflow

**Implementation Tasks**:
- [ ] Design intuitive configuration wizard for first-time setup
- [ ] Implement progressive disclosure for advanced features
- [ ] Create configuration validation with helpful error messages
- [ ] Add configuration preview before saving
- [ ] Implement configuration templates for common scenarios
- [ ] Create guided tour for new users

**Configuration Steps**:
1. **Basic Setup**: Enable enhanced weekend restrictions and set default limits
2. **Feature Selection**: Choose demand-based distribution and consecutive days integration
3. **Agent Overrides**: Configure individual agent exceptions
4. **Constraint Relaxation**: Set up fallback strategies for infeasible scenarios
5. **Monitoring Setup**: Configure violation tracking and reporting preferences
6. **Validation & Save**: Validate configuration and save as profile

#### 4.4.2.2. Monitoring Workflow

**Implementation Tasks**:
- [ ] Create real-time monitoring dashboard with auto-refresh
- [ ] Implement violation alert system
- [ ] Add drill-down capability for detailed violation analysis
- [ ] Create historical trend analysis
- [ ] Implement automated compliance reporting
- [ ] Add integration with existing results page

#### 4.4.2.3. Error Handling and Validation

**Implementation Tasks**:
- [ ] Implement comprehensive client-side validation
- [ ] Add server-side validation with detailed error messages
- [ ] Create user-friendly error recovery suggestions
- [ ] Implement validation for constraint conflicts
- [ ] Add warnings for potentially problematic configurations
- [ ] Create validation summary with actionable recommendations

## 5. Implementation Plan

### 5.1. Phase 1: Configuration Model Updates (Week 1)

**Objective**: Implement enhanced configuration models and validation

**Deliverables**:
- Enhanced weekend restriction models in [`rebuild_src/config_models.py`](rebuild_src/config_models.py)
- Constraint relaxation configuration models
- Agent override data structures
- Pydantic validation for all new models

**Tasks**:
1. **Day 1-2**: Design and implement `EnhancedWeekendRestriction` model
2. **Day 3-4**: Implement `AgentWeekendOverride` and `ConstraintRelaxationConfig` models
3. **Day 5**: Update `SchedulingRestrictions` container class
4. **Day 6-7**: Add comprehensive validation and unit tests

**Success Criteria**:
- All new models pass Pydantic validation
- Backward compatibility with existing configurations maintained
- Unit tests achieve 95% code coverage

### 5.2. Phase 2: Solver Logic Implementation (Week 2-3)

**Objective**: Implement enhanced weekend restriction logic in the CP-SAT solver

**Deliverables**:
- Enhanced weekend restriction enforcement in [`rebuild_src/scheduling_solver.py`](rebuild_src/scheduling_solver.py)
- Consecutive days off integration
- Constraint relaxation mechanism
- Demand-based distribution logic

**Tasks**:
1. **Week 2, Day 1-3**: Implement `_add_enhanced_weekend_work_restrictions` method
2. **Week 2, Day 4-5**: Develop consecutive days off integration logic
3. **Week 2, Day 6-7**: Create constraint relaxation framework
4. **Week 3, Day 1-3**: Implement demand-based distribution algorithm
5. **Week 3, Day 4-5**: Add violation tracking and penalty system
6. **Week 3, Day 6-7**: Integration testing with existing solver components

**Success Criteria**:
- Solver successfully handles enhanced weekend restrictions
- Constraint relaxation works for infeasible scenarios
- Performance impact remains under 25% increase in solve time
- All integration tests pass

### 5.3. Phase 3: Testing and Validation (Week 4)

**Objective**: Comprehensive testing of the enhanced weekend restriction system

**Deliverables**:
- Unit tests for all new components
- Integration tests for solver logic
- Scenario-based testing with various demand patterns
- Performance benchmarking

**Tasks**:
1. **Day 1-2**: Develop unit tests for configuration models
2. **Day 3-4**: Create integration tests for solver enhancements
3. **Day 5**: Implement scenario-based testing framework
4. **Day 6**: Performance testing and optimization
5. **Day 7**: Documentation and test result analysis

**Success Criteria**:
- All tests pass with 95% code coverage
- Performance benchmarks meet requirements
- Edge cases handled correctly
- Documentation complete and accurate

### 5.4. Phase 4: Web Interface Updates (Week 5)

**Objective**: Update web interface to support enhanced weekend restrictions

**Deliverables**:
- Configuration interface for enhanced weekend restrictions
- Agent override management interface
- Violation reporting and monitoring
- Updated dashboard visualizations

**Tasks**:
1. **Day 1-2**: Design configuration interface mockups
2. **Day 3-4**: Implement enhanced restriction configuration forms
3. **Day 5**: Develop agent override management interface
4. **Day 6**: Create violation reporting dashboard
5. **Day 7**: Integration testing and user acceptance testing

**Success Criteria**:
- Web interface supports all enhanced features
- User experience is intuitive and efficient
- Real-time violation monitoring works correctly
- Integration with backend services is seamless

## 6. Testing Strategy

### 6.1. Unit Testing

**Configuration Models Testing**:
```python
# tests/phase1_3.2_config_management/test_enhanced_weekend_restrictions.py

def test_enhanced_weekend_restriction_validation():
    """Test validation of enhanced weekend restriction model."""
    # Valid configuration
    valid_config = EnhancedWeekendRestriction(
        enabled=True,
        max_weekend_days=1,
        weekend_days=["Saturday", "Sunday"],
        enable_demand_based_distribution=True,
        min_consecutive_days_off=2
    )
    assert valid_config.enabled is True
    assert valid_config.max_weekend_days == 1

def test_agent_override_validation():
    """Test agent override model validation."""
    override = AgentWeekendOverride(
        agent_id="AGENT001",
        override_weekend_limit=True,
        max_weekend_days_override=2,
        notes="Medical accommodation"
    )
    assert override.agent_id == "AGENT001"
    assert override.override_weekend_limit is True

def test_constraint_relaxation_config():
    """Test constraint relaxation configuration."""
    config = ConstraintRelaxationConfig(
        enabled=True,
        relaxation_priority=["weekend_work", "consecutive_days"],
        max_relaxation_attempts=3
    )
    assert len(config.relaxation_priority) == 2
    assert config.max_relaxation_attempts == 3
```

**Solver Logic Testing**:
```python
# tests/phase1_3.3_scheduling_engine/test_enhanced_weekend_solver.py

def test_weekend_restriction_enforcement():
    """Test basic weekend restriction enforcement."""
    # Setup test data with weekend demand
    solver = create_test_solver_with_weekend_restrictions()
    solution = solver.solve()
    
    # Verify no agent works more than 1 weekend day
    weekend_assignments = get_weekend_assignments(solution)
    for agent, days in weekend_assignments.items():
        assert len(days) <= 1

def test_demand_based_distribution():
    """Test automatic assignment when demand exceeds capacity."""
    # Create scenario where weekend demand requires >1 day per agent
    solver = create_high_weekend_demand_scenario()
    solution = solver.solve()
    
    # Verify some agents work >1 weekend day and violations are logged
    assert solution['metrics']['weekend_violations'] > 0
    assert solution['solution'] is not None  # Solution found despite violations

def test_agent_override_functionality():
    """Test individual agent override system."""
    # Setup agent with weekend limit override
    config = create_config_with_agent_override("AGENT001", override_weekend_limit=True)
    solver = SchedulingSolver(test_data, config)
    solution = solver.solve()
    
    # Verify override agent can work >1 weekend day without penalty
    agent_assignments = get_agent_assignments(solution, "AGENT001")
    weekend_days = get_weekend_days(agent_assignments)
    # Should be allowed to work multiple weekend days
    assert len(weekend_days) >= 0  # No hard limit for override agent

def test_consecutive_days_off_integration():
    """Test integration with consecutive days off requirements."""
    config = create_config_with_consecutive_days_integration()
    solver = SchedulingSolver(test_data, config)
    solution = solver.solve()
    
    # Verify all agents have required consecutive days off
    for agent in test_data.agents:
        agent_schedule = get_agent_schedule(solution, agent)
        consecutive_off_periods = find_consecutive_off_periods(agent_schedule)
        assert any(period >= config.restrictions.enhanced_weekend_work.min_consecutive_days_off 
                  for period in consecutive_off_periods)
```

### 6.2. Integration Testing

**End-to-End Workflow Testing**:
```python
# tests/master_tests/test_enhanced_weekend_e2e.py

def test_enhanced_weekend_restriction_e2e():
    """Test complete enhanced weekend restriction workflow."""
    # Load configuration with enhanced weekend restrictions
    config_service = ConfigurationService()
    config = config_service.load_config("enhanced_weekend_test_profile")
    
    # Process test data
    data_processor = DataProcessor()
    processed_data = data_processor.process_data_pipeline("test_forecast.csv")
    
    # Run solver with enhanced restrictions
    solver_data = build_solver_data(processed_data, config)
    solver = SchedulingSolver(solver_data, config)
    solution = solver.solve()
    
    # Verify solution quality and compliance
    assert solution is not None
    assert solution['metrics']['weekend_restriction_compliance']['compliance_rate'] >= 0.8
    
    # Generate reports
    reporting_service = ReportingService()
    report = reporting_service.generate_report(solution, config)
    
    # Verify reporting includes weekend restriction metrics
    assert 'weekend_restriction_compliance' in report['metrics']
    assert 'violation_log' in report['metrics']
```

### 6.3. Scenario-Based Testing

**High Demand Weekend Scenarios**:
- Test with weekend demand requiring 150% of normal capacity
- Verify automatic distribution and violation logging
- Ensure solution feasibility maintained

**Agent Override Scenarios**:
- Test various override combinations
- Verify override expiry date handling
- Test override audit trail functionality

**Constraint Relaxation Scenarios**:
- Test infeasible scenarios requiring relaxation
- Verify relaxation priority order respected
- Test maximum relaxation attempt limits

### 6.4. Edge Case Testing

**Boundary Conditions**:
- Single agent scenarios
- All weekend days off scenarios
- Maximum override scenarios
- Minimum consecutive days off edge cases

**Error Handling**:
- Invalid configuration handling
- Malformed override data
- Solver timeout scenarios
- Memory constraint
**Error Handling**:
- Invalid configuration handling
- Malformed override data
- Solver timeout scenarios

#### 6.3.3. Constraint Relaxation Scenarios

- [ ] **Test Case 6.3.3.1**: Progressive Constraint Relaxation
  ```python
  def test_progressive_constraint_relaxation():
      """Test progressive relaxation of multiple constraints."""
      config = create_config_with_relaxation_priority(['consecutive_days', 'weekend_work', 'shift_patterns'])
      solver = create_extremely_constrained_scenario()
      solution = solver.solve_with_constraint_relaxation()
      
      # Should progressively relax constraints in order
      relaxation_log = solution['metrics']['constraint_relaxation_log']
      assert len(relaxation_log) >= 2
      assert relaxation_log[0]['constraint_relaxed'] == 'consecutive_days'
      assert relaxation_log[1]['constraint_relaxed'] == 'weekend_work'
  ```
  **Expected Result**: Constraints relaxed in configured priority order
  **Acceptance Criteria**: Multiple constraints relaxed progressively as needed

- [ ] **Test Case 6.3.3.2**: No Solution Even After Relaxation
  ```python
  def test_no_solution_after_relaxation():
      """Test scenario where no solution exists even after all relaxations."""
      config = create_config_with_max_relaxation_attempts(3)
      solver = create_impossible_scenario()
      solution = solver.solve_with_constraint_relaxation()
      
      # Should return None after exhausting all relaxation attempts
      assert solution is None
      assert len(solver.relaxation_log) == 3
      
      # Should provide diagnostic information
      assert solver.diagnostic_info['status'] == 'NO_SOLUTION_AFTER_RELAXATION'
      assert 'suggestions' in solver.diagnostic_info
  ```
  **Expected Result**: No solution returned with diagnostic information
  **Acceptance Criteria**: Clear indication of failure with helpful suggestions

#### 6.3.4. "No Solution" Scenarios Testing

- [ ] **Test Case 6.3.4.1**: Insufficient Agent Capacity
  ```python
  def test_insufficient_agent_capacity():
      """Test scenario with insufficient agents for demand."""
      test_data = create_scenario_with_insufficient_agents(agents=5, required_coverage=20)
      config = create_standard_enhanced_weekend_config()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      if solution is None:
          # Should provide clear diagnostic
          assert solver.diagnostic_info['reason'] == 'INSUFFICIENT_CAPACITY'
          assert 'increase_agents' in solver.diagnostic_info['suggestions']
      else:
          # If solution found, should use constraint relaxation
          assert solution['metrics']['constraint_relaxation_log']
  ```
  **Expected Result**: Clear diagnostic for capacity issues
  **Acceptance Criteria**: Helpful suggestions for resolving capacity problems

- [ ] **Test Case 6.3.4.2**: Conflicting Constraints
  ```python
  def test_conflicting_constraints():
      """Test scenario with mutually exclusive constraints."""
      config = create_conflicting_constraints_config(
          max_weekend_days=0,  # No weekend work allowed
          weekend_coverage_required=True  # But weekend coverage needed
      )
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      if solution is None:
          assert solver.diagnostic_info['reason'] == 'CONFLICTING_CONSTRAINTS'
          assert 'relax_weekend_restrictions' in solver.diagnostic_info['suggestions']
  ```
  **Expected Result**: Conflict detection with resolution suggestions
  **Acceptance Criteria**: Clear identification of constraint conflicts

### 6.4. Manual Testing Procedures

#### 6.4.1. Web Interface Testing Checklist

**Enhanced Weekend Configuration Interface**:

- [ ] **Test Case 6.4.1.1**: Basic Configuration Setup
  - [ ] Navigate to configuration page
  - [ ] Enable enhanced weekend restrictions checkbox
  - [ ] Verify enhanced settings panel appears
  - [ ] Set max weekend days to 1
  - [ ] Set min consecutive days off to 2
  - [ ] Enable demand-based distribution
  - [ ] Save configuration successfully
  **Expected Result**: Configuration saved without errors
  **Acceptance Criteria**: All settings persist after page reload

- [ ] **Test Case 6.4.1.2**: Agent Override Management
  - [ ] Click "Manage Agent Overrides" button
  - [ ] Modal dialog opens correctly
  - [ ] Select agent from dropdown
  - [ ] Enable weekend limit override
  - [ ] Set custom weekend day limit to 2
  - [ ] Add notes explaining override reason
  - [ ] Set effective and expiry dates
  - [ ] Save override successfully
  **Expected Result**: Override saved and appears in summary table
  **Acceptance Criteria**: Override can be edited and deleted

- [ ] **Test Case 6.4.1.3**: Constraint Relaxation Configuration
  - [ ] Enable constraint relaxation checkbox
  - [ ] Relaxation settings panel appears
  - [ ] Drag and drop to reorder relaxation priorities
  - [ ] Set max relaxation attempts to 3
  - [ ] Set penalty multiplier to 100
  - [ ] Enable relaxation logging
  - [ ] Save configuration
  **Expected Result**: Relaxation settings saved correctly
  **Acceptance Criteria**: Priority order and settings persist

**Monitoring Dashboard Testing**:

- [ ] **Test Case 6.4.1.4**: Real-time Monitoring Display
  - [ ] Navigate to monitoring dashboard
  - [ ] Verify compliance rate displays correctly
  - [ ] Check active violations count
  - [ ] Verify active overrides count
  - [ ] Review violation details table
  - [ ] Click refresh button to update data
  **Expected Result**: All metrics display current data
  **Acceptance Criteria**: Data updates correctly on refresh

- [ ] **Test Case 6.4.1.5**: Violation Management
  - [ ] Identify agent with weekend violation
  - [ ] Click "Create Override" action
  - [ ] Override creation modal opens
  - [ ] Create temporary override for agent
  - [ ] Verify violation status updates
  - [ ] Export compliance report
  **Expected Result**: Violation resolved through override
  **Acceptance Criteria**: Report exports successfully

#### 6.4.2. Error Handling and Validation Testing

**Client-Side Validation**:

- [ ] **Test Case 6.4.2.1**: Invalid Configuration Values
  - [ ] Set max weekend days to 3 (invalid)
  - [ ] Verify validation error appears
  - [ ] Set min consecutive days off to 0 (invalid)
  - [ ] Verify validation error appears
  - [ ] Set negative penalty weight
  - [ ] Verify validation error appears
  **Expected Result**: Clear validation errors for all invalid inputs
  **Acceptance Criteria**: Form cannot be submitted with invalid data

- [ ] **Test Case 6.4.2.2**: Agent Override Validation
  - [ ] Set expiry date before effective date
  - [ ] Verify date validation error
  - [ ] Leave required agent ID empty
  - [ ] Verify required field error
  - [ ] Set custom weekend limit to 3 (invalid)
  - [ ] Verify range validation error
  **Expected Result**: All validation errors display clearly
  **Acceptance Criteria**: Helpful error messages guide user correction

**Server-Side Error Handling**:

- [ ] **Test Case 6.4.2.3**: API Error Responses
  - [ ] Submit malformed configuration JSON
  - [ ] Verify 400 error with descriptive message
  - [ ] Submit configuration with missing required fields
  - [ ] Verify validation error response
  - [ ] Test with invalid agent ID in override
  - [ ] Verify agent not found error
  **Expected Result**: Appropriate HTTP status codes and error messages
  **Acceptance Criteria**: Error responses help identify and fix issues

### 6.5. Performance Testing Procedures

#### 6.5.1. Solver Performance Testing

- [ ] **Test Case 6.5.1.1**: Baseline Performance Measurement
  ```python
  def test_baseline_solver_performance():
      """Measure baseline solver performance without enhanced restrictions."""
      test_data = create_standard_test_scenario(agents=50, days=7)
      config = create_basic_config()
      
      start_time = time.time()
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      end_time = time.time()
      
      baseline_time = end_time - start_time
      assert solution is not None
      assert baseline_time < 60  # Should solve within 1 minute
      
      return baseline_time
  ```
  **Expected Result**: Baseline performance established
  **Acceptance Criteria**: Solution found within reasonable time

- [ ] **Test Case 6.5.1.2**: Enhanced Restrictions Performance Impact
  ```python
  def test_enhanced_restrictions_performance_impact():
      """Measure performance impact of enhanced weekend restrictions."""
      test_data = create_standard_test_scenario(agents=50, days=7)
      config = create_enhanced_weekend_config()
      
      start_time = time.time()
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      end_time = time.time()
      
      enhanced_time = end_time - start_time
      baseline_time = test_baseline_solver_performance()
      
      # Enhanced restrictions should not increase solve time by more than 25%
      performance_impact = (enhanced_time - baseline_time) / baseline_time
      assert performance_impact <= 0.25
      assert solution is not None
  ```
  **Expected Result**: Performance impact within acceptable limits
  **Acceptance Criteria**: Solve time increase ≤ 25% over baseline

- [ ] **Test Case 6.5.1.3**: Scalability Testing
  ```python
  def test_scalability_with_enhanced_restrictions():
      """Test scalability with enhanced weekend restrictions."""
      agent_counts = [25, 50, 75, 100]
      solve_times = []
      
      for agent_count in agent_counts:
          test_data = create_standard_test_scenario(agents=agent_count, days=7)
          config = create_enhanced_weekend_config()
          
          start_time = time.time()
          solver = SchedulingSolver(test_data, config)
          solution = solver.solve()
          end_time = time.time()
          
          solve_time = end_time - start_time
          solve_times.append(solve_time)
          
          # Should handle 100 agents within 5 minutes
          if agent_count == 100:
              assert solve_time < 300
          
          assert solution is not None
      
      # Verify reasonable scaling behavior
      assert all(t < 300 for t in solve_times)  # All under 5 minutes
  ```
  **Expected Result**: Acceptable performance at all scale levels
  **Acceptance Criteria**: 100 agents solved within 5 minutes

#### 6.5.2. Memory Usage Testing

- [ ] **Test Case 6.5.2.1**: Memory Consumption Monitoring
  ```python
  def test_memory_consumption():
      """Monitor memory usage during enhanced weekend restriction solving."""
      import psutil
      import os
      
      process = psutil.Process(os.getpid())
      initial_memory = process.memory_info().rss / 1024 / 1024  # MB
      
      test_data = create_large_test_scenario(agents=100, days=7)
      config = create_enhanced_weekend_config_with_many_overrides()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      peak_memory = process.memory_info().rss / 1024 / 1024  # MB
      memory_increase = peak_memory - initial_memory
      
      # Memory increase should be reasonable
      assert memory_increase < 500  # Less than 500MB increase
      assert solution is not None
  ```
  **Expected Result**: Memory usage within acceptable limits
  **Acceptance Criteria**: Memory increase < 500MB for large scenarios

### 6.6. User Acceptance Testing Procedures

#### 6.6.1. Configuration Workflow Testing

- [ ] **Test Case 6.6.1.1**: First-Time User Configuration
  - [ ] New user accesses configuration page
  - [ ] Guided tour explains enhanced weekend features
  - [ ] User follows configuration wizard
  - [ ] User successfully creates first enhanced weekend profile
  - [ ] User runs simulation with new configuration
  - [ ] User reviews results and compliance metrics
  **Expected Result**: Smooth first-time user experience
  **Acceptance Criteria**: User completes configuration without assistance

- [ ] **Test Case 6.6.1.2**: Advanced User Workflow
  - [ ] Experienced user creates complex configuration
  - [ ] User sets up multiple agent overrides
  - [ ] User configures constraint relaxation priorities
  - [ ] User tests configuration with various scenarios
  - [ ] User exports configuration for backup
  - [ ] User shares configuration with team
  **Expected Result**: Advanced features accessible and useful
  **Acceptance Criteria**: Complex configurations created efficiently

#### 6.6.2. Monitoring and Reporting Testing

- [ ] **Test Case 6.6.2.1**: Compliance Monitoring Workflow
  - [ ] User runs simulation with weekend restrictions
  - [ ] User accesses monitoring dashboard
  - [ ] User identifies compliance issues
  - [ ] User creates targeted overrides to resolve issues
  - [ ] User verifies compliance improvement
  - [ ] User generates compliance report for management
  **Expected Result**: Effective compliance management workflow
  **Acceptance Criteria**: Issues identified and resolved efficiently

### 6.7. Automated Test Execution Checklist

#### 6.7.1. Continuous Integration Testing

- [ ] **Test Case 6.7.1.1**: Automated Test Suite Execution
  - [ ] All unit tests pass (6.1.x test cases)
  - [ ] All integration tests pass (6.2.x test cases)
  - [ ] All scenario tests pass (6.3.x test cases)
  - [ ] Performance tests meet benchmarks (6.5.x test cases)
  - [ ] Code coverage ≥ 95% for new components
  - [ ] No regression in existing functionality
  **Expected Result**: Complete test suite passes
  **Acceptance Criteria**: All automated tests pass consistently

- [ ] **Test Case 6.7.1.2**: Test Data Management
  - [ ] Test data sets created for all scenarios
  - [ ] Test configurations validated
  - [ ] Test results archived for analysis
  - [ ] Performance benchmarks updated
  - [ ] Test documentation maintained
  **Expected Result**: Comprehensive test data management
  **Acceptance Criteria**: All test scenarios have appropriate data

#### 6.7.2. Release Validation Testing

- [ ] **Test Case 6.7.2.1**: Pre-Release Validation
  - [ ] All critical path tests pass
  - [ ] Performance regression tests pass
  - [ ] Security validation tests pass
  - [ ] Backward compatibility tests pass
  - [ ] Documentation accuracy verified
  - [ ] User acceptance criteria met
  **Expected Result**: Release ready for deployment
  **Acceptance Criteria**: All validation criteria satisfied

### 6.8. Edge Case Testing Procedures

#### 6.8.1. Boundary Conditions Testing

- [ ] **Test Case 6.8.1.1**: Single Agent Scenarios
  ```python
  def test_single_agent_weekend_restrictions():
      """Test enhanced restrictions with only one agent."""
      test_data = create_single_agent_scenario()
      config = create_enhanced_weekend_config()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      # Should handle single agent gracefully
      assert solution is not None
      agent_schedule = get_agent_schedule(solution, test_data.agents[0])
      weekend_days = count_weekend_days(agent_schedule)
      
      # Single agent may need to work multiple weekend days
      assert weekend_days >= 0
  ```
  **Expected Result**: Single agent scenarios handled correctly
  **Acceptance Criteria**: Solution found with appropriate weekend distribution

- [ ] **Test Case 6.8.1.2**: All Weekend Days Off Scenarios
  ```python
  def test_all_weekend_days_off():
      """Test scenario where no weekend work is required."""
      test_data = create_no_weekend_demand_scenario()
      config = create_enhanced_weekend_config()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      # Should assign zero weekend days to all agents
      assert solution is not None
      for agent in test_data.agents:
          agent_schedule = get_agent_schedule(solution, agent)
          weekend_days = count_weekend_days(agent_schedule)
          assert weekend_days == 0
  ```
  **Expected Result**: No weekend assignments when not needed
  **Acceptance Criteria**: All agents have zero weekend days

- [ ] **Test Case 6.8.1.3**: Maximum Override Scenarios
  ```python
  def test_maximum_override_scenarios():
      """Test scenario with all agents having overrides."""
      test_data = create_standard_test_scenario()
      config = create_config_with_all_agent_overrides()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      # Should handle all agents having overrides
      assert solution is not None
      # Verify override settings are respected
      for agent in test_data.agents:
          agent_override = config.restrictions.enhanced_weekend_work.agent_overrides[agent]
          if agent_override.override_weekend_limit:
              # Agent can work more than standard limit
              agent_schedule = get_agent_schedule(solution, agent)
              weekend_days = count_weekend_days(agent_schedule)
              assert weekend_days <= 2  # Maximum possible
  ```
  **Expected Result**: All agent overrides processed correctly
  **Acceptance Criteria**: Override settings respected for all agents

- [ ] **Test Case 6.8.1.4**: Minimum Consecutive Days Off Edge Cases
  ```python
  def test_minimum_consecutive_days_edge_cases():
      """Test edge cases for consecutive days off requirements."""
      # Test with minimum possible consecutive days (1 day)
      config = create_config_with_min_consecutive_days(1)
      test_data = create_standard_test_scenario()
      
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      assert solution is not None
      
      # Test with maximum consecutive days (7 days - full week off)
      config = create_config_with_min_consecutive_days(7)
      solver = SchedulingSolver(test_data, config)
      solution = solver.solve()
      
      # May not be feasible with 7-day requirement
      if solution is not None:
          for agent in test_data.agents:
              agent_schedule = get_agent_schedule(solution, agent)
              consecutive_periods = find_consecutive_off_periods(agent_schedule)
              assert any(period >= 7 for period in consecutive_periods)
  ```
  **Expected Result**: Edge cases for consecutive days handled appropriately
  **Acceptance Criteria**: Solutions respect consecutive day requirements when feasible

#### 6.8.2. Error Handling Edge Cases

- [ ] **Test Case 6.8.2.1**: Invalid Configuration Handling
  ```python
  def test_invalid_configuration_handling():
      """Test handling of invalid configuration values."""
      # Test negative max weekend days
      with pytest.raises(ValidationError):
          config = EnhancedWeekendRestriction(max_weekend_days=-1)
      
      # Test invalid consecutive days off
      with pytest.raises(ValidationError):
          config = EnhancedWeekendRestriction(min_consecutive_days_off=0)
      
      # Test invalid penalty weight
      with pytest.raises(ValidationError):
          config = EnhancedWeekendRestriction(violation_penalty_weight=-1.0)
  ```
  **Expected Result**: Invalid configurations rejected with clear errors
  **Acceptance Criteria**: Validation errors provide helpful guidance

- [ ] **Test Case 6.8.2.2**: Malformed Override Data Handling
  ```python
  def test_malformed_override_data():
      """Test handling of malformed agent override data."""
      # Test invalid agent ID
      with pytest.raises(ValidationError):
          override = AgentWeekendOverride(agent_id="", override_weekend_limit=True)
      
      # Test invalid date format
      with pytest.raises(ValidationError):
          override = AgentWeekendOverride(
              agent_id="AGENT001",
              effective_date="invalid-date"
          )
      
      # Test expiry before effective date
      with pytest.raises(ValidationError):
          override = AgentWeekendOverride(
              agent_id="AGENT001",
              effective_date="2025-02-01",
              expiry_date="2025-01-01"
          )
  ```
  **Expected Result**: Malformed data rejected with validation errors
  **Acceptance Criteria**: Clear error messages for data format issues

- [ ] **Test Case 6.8.2.3**: Solver Timeout Scenarios
  ```python
  def test_solver_timeout_handling():
      """Test handling of solver timeout scenarios."""
      test_data = create_extremely_complex_scenario()
      config = create_enhanced_weekend_config()
      
      solver = SchedulingSolver(test_data, config)
      solver.set_timeout(5)  # 5 second timeout
      
      solution = solver.solve()
      
      # Should handle timeout gracefully
      if solution is None:
          assert solver.status == 'TIMEOUT'
          assert 'timeout' in solver.diagnostic_info['reason'].lower()
      else:
          # If solution found, should be valid
          assert validate_solution(solution, test_data, config)
  ```
  **Expected Result**: Timeout scenarios handled gracefully
  **Acceptance Criteria**: Clear timeout indication with diagnostic information

- [ ] **Test Case 6.8.2.4**: Memory Constraint Scenarios
  ```python
  def test_memory_constraint_handling():
      """Test handling of memory constraint scenarios."""
      # Create scenario that may approach memory limits
      test_data = create_large_scale_scenario(agents=200, days=14)
      config = create_enhanced_weekend_config()
      
      try:
          solver = SchedulingSolver(test_data, config)
          solution = solver.solve()
          
          # Should either succeed or fail gracefully
          if solution is None:
              assert 'memory' in solver.diagnostic_info.get('reason', '').lower() or \
                     solver.status in ['TIMEOUT', 'INFEASIBLE']
      except MemoryError:
          # Memory error should be caught and handled
          pytest.fail("MemoryError should be caught and handled gracefully")
  ```
  **Expected Result**: Memory constraints handled without crashes
  **Acceptance Criteria**: Graceful degradation under memory pressure

#### 6.8.3. Network and Connectivity Edge Cases

- [ ] **Test Case 6.8.3.1**: Network Connectivity Issues
  - [ ] Simulate network disconnection during configuration save
  - [ ] Verify appropriate error message displayed
  - [ ] Test automatic retry mechanism
  - [ ] Verify configuration data preserved locally
  - [ ] Test reconnection and sync functionality
  **Expected Result**: Network issues handled gracefully
  **Acceptance Criteria**: No data loss during network interruptions

- [ ] **Test Case 6.8.3.2**: Database Connection Failures
  - [ ] Simulate database connection failure
  - [ ] Verify fallback to local storage
  - [ ] Test error recovery mechanisms
  - [ ] Verify data consistency after reconnection
  - [ ] Test transaction rollback on failure
  **Expected Result**: Database failures handled without data corruption
  **Acceptance Criteria**: System remains functional with degraded capabilities

- [ ] **Test Case 6.8.3.3**: File System Permission Issues
  - [ ] Test configuration save with insufficient permissions
  - [ ] Verify appropriate error messages
  - [ ] Test alternative storage locations
  - [ ] Verify user guidance for permission issues
  - [ ] Test recovery after permission restoration
  **Expected Result**: Permission issues clearly communicated
  **Acceptance Criteria**: Helpful guidance for resolving permission problems

### 6.9. Test Execution Summary

#### 6.9.1. Test Coverage Requirements

- [ ] **Unit Test Coverage**: ≥ 95% code coverage for all new components
- [ ] **Integration Test Coverage**: All API endpoints and data flows tested
- [ ] **Scenario Test Coverage**: All business scenarios and edge cases covered
- [ ] **Performance Test Coverage**: All performance requirements validated
- [ ] **User Acceptance Test Coverage**: All user workflows tested

#### 6.9.2. Test Automation Requirements

- [ ] **Continuous Integration**: All tests automated in CI/CD pipeline
- [ ] **Regression Testing**: Automated regression test suite for existing functionality
- [ ] **Performance Monitoring**: Automated performance benchmarking
- [ ] **Test Data Management**: Automated test data generation and cleanup
- [ ] **Test Reporting**: Automated test result reporting and analysis

#### 6.9.3. Test Environment Requirements

- [ ] **Development Environment**: Local testing environment for developers
- [ ] **Integration Environment**: Shared environment for integration testing
- [ ] **Performance Environment**: Dedicated environment for performance testing
- [ ] **User Acceptance Environment**: Production-like environment for UAT
- [ ] **Production Environment**: Final validation in production environment

**Final Testing Validation Checklist**:
- [ ] All test cases documented with clear acceptance criteria
- [ ] Test data sets created and validated for all scenarios
- [ ] Test automation implemented for critical test cases
- [ ] Performance benchmarks established and validated
- [ ] User acceptance criteria defined and testable
- [ ] Error handling tested for all failure modes
- [ ] Edge cases identified and tested comprehensively
- [ ] Test results documented and analyzed for quality assurance
- Memory constraint scenarios

## 7. Risk Assessment

### 7.1. Technical Risks

#### 7.1.1. No Solution Scenarios
**Risk**: Enhanced restrictions may create over-constrained scenarios where no feasible solution exists.

**Impact**: High - System failure to generate schedules
**Probability**: Medium - Complex constraint interactions increase infeasibility risk

**Mitigation Strategies**:
- Implement robust constraint relaxation hierarchy
- Provide clear diagnostic messages when constraints conflict
- Create fallback modes with progressively relaxed restrictions
- Implement constraint conflict detection and reporting

**Monitoring**: Track solver failure rates and constraint relaxation frequency

#### 7.1.2. Performance Impact
**Risk**: Enhanced weekend restrictions may significantly increase solver computation time.

**Impact**: Medium - Slower schedule generation affects user experience
**Probability**: Medium - Additional constraints and variables increase complexity

**Mitigation Strategies**:
- Optimize constraint formulation for CP-SAT solver efficiency
- Implement timeout mechanisms with partial solution extraction
- Use constraint preprocessing to eliminate redundant variables
- Profile and optimize critical solver paths

**Monitoring**: Continuous performance benchmarking against baseline solver times

#### 7.1.3. Memory Consumption
**Risk**: Large numbers of agents with individual overrides may cause memory issues.

**Impact**: Medium - System instability or crashes with large datasets
**Probability**: Low - Current architecture handles moderate scale well

**Mitigation Strategies**:
- Implement lazy loading for agent override configurations
- Use efficient data structures for constraint representation
- Add memory usage monitoring and alerts
- Implement data pagination for large agent populations

**Monitoring**: Memory usage tracking during solver execution

### 7.2. Functional Risks

#### 7.2.1. Backward Compatibility
**Risk**: Enhanced restrictions may break existing configurations or workflows.

**Impact**: High - Disruption to current operations
**Probability**: Low - Design emphasizes backward compatibility

**Mitigation Strategies**:
- Maintain separate enhanced restriction models alongside existing ones
- Implement configuration migration utilities
- Provide comprehensive testing with existing configurations
- Create rollback mechanisms for configuration changes

**Monitoring**: Automated testing of existing configuration profiles

#### 7.2.2. User Experience Complexity
**Risk**: Enhanced features may overwhelm users with too many configuration options.

**Impact**: Medium - Reduced adoption and increased support burden
**Probability**: Medium - Feature richness can lead to complexity

**Mitigation Strategies**:
- Implement progressive disclosure in user interfaces
- Provide configuration templates and wizards
- Create comprehensive documentation and tutorials
- Implement smart defaults that work for most scenarios

**Monitoring**: User feedback and support ticket analysis

### 7.3. Operational Risks

#### 7.3.1. Data Quality Issues
**Risk**: Poor quality agent override data may lead to unexpected scheduling behavior.

**Impact**: Medium - Suboptimal schedules or constraint violations
**Probability**: Medium - Manual data entry prone to errors

**Mitigation Strategies**:
- Implement comprehensive data validation
- Provide data import/export utilities with validation
- Create audit trails for all override changes
- Implement data quality monitoring and alerts

**Monitoring**: Regular data quality assessments and validation reports

#### 7.3.2. Compliance and Audit Requirements
**Risk**: Enhanced restrictions may not meet regulatory or organizational compliance needs.

**Impact**: High - Legal or policy violations
**Probability**: Low - Design includes comprehensive logging and audit features

**Mitigation Strategies**:
- Implement detailed audit logging for all restriction decisions
- Provide compliance reporting capabilities
- Create configurable compliance rules and validation
- Maintain historical records of all scheduling decisions

**Monitoring**: Regular compliance audits and reporting

## 8. Success Criteria

### 8.1. Functional Success Metrics

#### 8.1.1. Core Functionality
- **Weekend Distribution Accuracy**: 95% of schedules respect 1-weekend-day limit when feasible
- **Demand Response**: System successfully handles 100% of high-demand weekend scenarios
- **Override Effectiveness**: Agent overrides work correctly in 100% of test cases
- **Consecutive Days Integration**: 98% compliance with consecutive days off requirements

#### 8.1.2. Constraint Relaxation
- **Relaxation Success Rate**: 90% of infeasible scenarios resolved through constraint relaxation
- **Relaxation Accuracy**: Constraint relaxation follows configured priority order in 100% of cases
- **Solution Quality**: Relaxed solutions maintain 80% of original constraint compliance

### 8.2. Performance Success Metrics

#### 8.2.1. Solver Performance
- **Solve Time Impact**: Enhanced restrictions increase solve time by maximum 25%
- **Scalability**: System handles 100 agents with enhanced restrictions within 5-minute timeout
- **Memory Usage**: Memory consumption increases by maximum 30% over baseline

#### 8.2.2. System Reliability
- **Solution Success Rate**: 95% of scheduling requests produce valid solutions
- **Error Recovery**: 100% of solver failures provide meaningful diagnostic information
- **Stability**: Zero system crashes during normal operation

### 8.3. User Experience Success Metrics

#### 8.3.1. Usability
- **Configuration Ease**: Users can configure enhanced restrictions in under 10 minutes
- **Override Management**: Agent override setup completed in under 2 minutes per agent
- **Error Understanding**: 90% of configuration errors resolved without support

#### 8.3.2. Adoption
- **Feature Utilization**: 70% of active users adopt enhanced weekend restrictions within 3 months
- **User Satisfaction**: 85% user satisfaction rating for enhanced restriction features
- **Support Reduction**: 50% reduction in weekend scheduling-related support tickets

### 8.4. Business Impact Success Metrics

#### 8.4.1. Operational Efficiency
- **Schedule Quality**: 20% improvement in weekend coverage consistency
- **Compliance**: 95% compliance with organizational weekend work policies
- **Flexibility**: 80% reduction in manual schedule adjustments for weekend coverage

#### 8.4.2. Cost Effectiveness
- **Development ROI**: Feature development costs recovered within 6 months through efficiency gains
- **Operational Savings**: 15% reduction in weekend scheduling administrative overhead
- **Compliance Cost**: 90% reduction in compliance-related rework and corrections

## 9. Timeline and Milestones

### 9.1. Project Timeline Overview

```mermaid
gantt
    title Enhanced Weekend Restriction Implementation Timeline
    dateFormat  YYYY-MM-DD
    section Phase 1: Configuration Models
    Design Models           :active, p1-design, 2025-01-13, 2d
    Implement Models        :p1-impl, after p1-design, 3d
    Unit Testing           :p1-test, after p1-impl, 2d
    
    section Phase 2: Solver Logic
    Weekend Restrictions    :p2-weekend, after p1-test, 3d
    Consecutive Days       :p2-consec, after p2-weekend, 2d
    Constraint Relaxation  :p2-relax, after p2-consec, 3d
    Integration Testing    :p2-test, after p2-relax, 2d
    
    section Phase 3: Testing & Validation
    Unit Tests             :p3-unit, after p2-test, 2d
    Integration Tests      :p3-integ, after p3-unit, 2d
    Scenario Testing       :p3-scenario, after p3-integ, 2d
    Performance Testing    :p3-perf, after p3-scenario, 1d
    
    section Phase 4: Web Interface
    UI Design              :p4-design, after p3-perf, 2d
    Implementation         :p4-impl, after p4-design, 3d
    Integration & UAT      :p4-test, after p4-impl, 2d
```

### 9.2. Detailed Milestones

#### 9.2.1. Phase 1 Milestones (Week 1)

**Milestone 1.1: Configuration Model Design Complete** (Day 2)
- Enhanced weekend restriction models designed
- Agent override structures defined
- Constraint relaxation configuration specified
- Pydantic schemas validated

**Milestone 1.2: Model Implementation Complete** (Day 5)
- All new models implemented in [`rebuild_src/config_models.py`](rebuild_src/config_models.py)
- Backward compatibility maintained
- Configuration validation working
- Integration with existing `SchedulingRestrictions` complete

**Milestone 1.3: Phase 1 Testing Complete** (Day 7)
- Unit tests for all new models passing
- Configuration validation tests complete
- Backward compatibility tests passing
- Code coverage >95% for new components

#### 9.2.2. Phase 2 Milestones (Week 2-3)

**Milestone 2.1: Weekend Restriction Logic Complete** (Week 2, Day 3)
- Enhanced weekend restriction enforcement implemented
- Demand-based distribution algorithm working
- Agent override system functional
- Violation tracking and logging operational

**Milestone 2.2: Consecutive Days Integration Complete** (Week 2, Day 5)
- Weekend restrictions integrated with consecutive days off
- Cross-constraint validation working
- Agent-specific override handling complete
- Integration testing passing

**Milestone 2.3: Constraint Relaxation Complete** (Week 3, Day 3)
- Constraint relaxation framework implemented
- Priority-based relaxation working
- Relaxation logging and reporting functional
- Fallback mechanisms operational

**Milestone 2.4: Solver Integration Complete** (Week 3, Day 7)
- All enhanced restrictions integrated into main solver
- Performance optimization complete
- Integration tests passing
- Solver stability verified

#### 9.2.3. Phase 3 Milestones (Week 4)

**Milestone 3.1: Comprehensive Testing Complete** (Day 4)
- Unit tests for all components passing
- Integration tests covering all scenarios
- Edge case testing complete
- Test coverage >95% achieved

**Milestone 3.2: Performance Validation Complete** (Day 6)
- Performance benchmarks meeting requirements
- Scalability testing complete
- Memory usage optimization verified
- Performance regression testing passing

**Milestone 3.3: Quality Assurance Complete** (Day 7)
- All tests passing consistently
- Documentation complete and accurate
- Code review and quality gates passed
- Release readiness verified

#### 9.2.4. Phase 4 Milestones (Week 5)

**Milestone 4.1: UI Design Complete** (Day 2)
- Configuration interface designs approved
- Agent override management interface designed
- Violation reporting dashboard designed
- User experience flow validated

**Milestone 4.2: Web Interface Implementation Complete** (Day 5)
- Enhanced restriction configuration interface working
- Agent override management functional
- Violation monitoring and reporting operational
- Backend integration complete

**Milestone 4.3: User Acceptance Testing Complete** (Day 7)
- User acceptance testing passed
- Performance testing in web interface complete
- Documentation and training materials ready
- Production deployment ready

### 9.3. Critical Path Dependencies

#### 9.3.1. Technical Dependencies
- **Configuration Models → Solver Logic**: Solver implementation depends on completed configuration models
- **Solver Logic → Testing**: Comprehensive testing requires completed solver implementation
- **Backend → Web Interface**: Web interface depends on stable backend API

#### 9.3.2. Resource Dependencies
- **Development Team**: Requires 2 senior developers for solver logic implementation
- **Testing Team**: Requires 1 QA engineer for comprehensive testing
- **UI/UX Team**: Requires 1 frontend developer for web interface implementation

#### 9.3.3. External Dependencies
- **OR-Tools Library**: Ensure compatibility with latest CP-SAT solver features
- **Pydantic Library**: Verify compatibility with enhanced validation requirements
- **Testing Infrastructure**: Ensure adequate test environment capacity

### 9.4. Risk Mitigation Timeline

#### 9.4.1. Early Risk Detection (Week 1-2)
- Daily performance monitoring during solver implementation
- Weekly constraint complexity assessment
- Continuous integration testing for backward compatibility

#### 9.4.2. Mid-Project Risk Assessment (Week 3)
- Comprehensive performance evaluation
- Constraint relaxation effectiveness review
- User experience preliminary assessment

#### 9.4.3. Pre-Release Risk Validation (Week 4-5)
- Full system stress testing
- Production environment validation
- User acceptance testing and feedback incorporation

---

This comprehensive design document provides a complete roadmap for implementing the Enhanced Weekend Restriction system, ensuring systematic development, thorough testing, and successful integration with the existing Scheduler Program architecture. The design maintains consistency with the shared foundation architecture, specifically leveraging the dependency relationship between [`flask_app`](flask_app) and [`rebuild_src`](rebuild_src), while introducing sophisticated constraint management capabilities that will significantly enhance the system's scheduling flexibility and compliance capabilities.