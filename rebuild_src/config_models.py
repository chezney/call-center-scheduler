from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional, List, Union
from datetime import datetime

class ConstantsConfig(BaseModel):
    shift_length: int = Field(..., description="Duration of a single shift in minutes.")
    max_shifts_per_day: int = Field(..., description="Maximum number of shifts an employee can work per day.")
    min_staff_per_shift: int = Field(..., description="Minimum number of staff required for any shift.")
    operational_start_time_minutes: int = Field(..., description="Start of operational hours in minutes from midnight (e.g., 6*60 for 6 AM).")
    operational_end_time_minutes: int = Field(..., description="End of operational hours in minutes from midnight (e.g., 22*60 for 10 PM).")
    min_staff_per_interval: int = Field(..., description="Minimum number of staff required for any time interval.")
    start_of_week: str = Field("Sunday", description="Defines the start day of the week for scheduling purposes (e.g., 'Sunday', 'Monday').")

class PatternDistributionConfig(BaseModel):
    use_dynamic_weights: bool = Field(..., description="Whether to use dynamic weights for pattern distribution.")
    default_pattern_weights: Dict[str, float] = Field(..., description="Default weights for different shift patterns.")

class DemandAnalysisConfig(BaseModel):
    forecast_horizon_days: int = Field(..., description="Number of days to consider for demand forecasting.")
    demand_smoothing_factor: float = Field(..., description="Factor for smoothing demand fluctuations (0.0 to 1.0).", ge=0.0, le=1.0)

class ShiftScoringConfig(BaseModel):
    preference_score_weight: float = Field(..., description="Weight for employee preference in shift assignment.")
    cost_score_weight: float = Field(..., description="Weight for cost optimization in shift assignment.")

class OptimizationConfig(BaseModel):
    iterations: int = Field(..., description="Number of optimization iterations to run.", ge=1)
    solver_timeout_seconds: int = Field(..., description="Maximum time for the optimization solver to run.", ge=0)
    objective_function: str = Field(..., description="The objective function to optimize (e.g., 'minimize_cost', 'maximize_coverage').")
    overstaffing_penalty: float = Field(1.0, description="Penalty weight for overstaffing in the objective function.", ge=0.0)
    optimization_strategy: str = Field("MinimizePenalties", description="Strategy: 'MinimizePenalties' (standard) or 'PrioritizeCoverageThenSmooth' (two-stage).")
    smoothing_penalty_weight: float = Field(0.5, description="Penalty weight for the difference between max and min overstaffing.", ge=0.0)
    constraint_relaxation: Optional['ConstraintRelaxationConfig'] = Field(
        None,
        description="Configuration for constraint relaxation when no feasible solution exists."
    )

class FTEConfig(BaseModel):
    total_fte: int = Field(..., description="Total number of Full-Time Equivalents (FTEs) available for scheduling.")

class TeamConfig(BaseModel):
    team_size: int = Field(..., description="Maximum number of agents allowed per team.")
    enable_team_constraints: bool = Field(False, description="Whether to enable team size constraints in the solver.")

class WorkDaysRestriction(BaseModel):
    """Restriction for the number of work days per week."""
    type: str = Field("work_days_per_week", description="Type identifier for this restriction.")
    enabled: bool = Field(True, description="Whether this restriction is active.")
    min_days: int = Field(..., description="Minimum number of days an agent must work per week.", ge=1, le=7)
    max_days: int = Field(..., description="Maximum number of days an agent can work per week.", ge=1, le=7)
    
    @field_validator('max_days')
    @classmethod
    def max_days_must_be_gte_min_days(cls, v, info):
        if info.data.get('min_days') is not None and v < info.data['min_days']:
            raise ValueError('max_days must be greater than or equal to min_days')
        return v

class AgentConsecutiveDaysOverride(BaseModel):
    """Override settings for individual agents in enhanced consecutive days restrictions."""
    agent_id: str = Field(..., description="Unique identifier for the agent.")
    override_consecutive_work_limit: bool = Field(False, description="Allow this agent to work more than max_consecutive_work_days.")
    override_consecutive_days_off: bool = Field(False, description="Allow this agent to work without minimum consecutive days off.")
    max_consecutive_work_days_override: Optional[int] = Field(None, description="Custom consecutive work days limit for this agent.", ge=1, le=14)
    min_consecutive_days_off_override: Optional[int] = Field(None, description="Custom minimum consecutive days off for this agent.", ge=0, le=7)
    notes: Optional[str] = Field(None, description="Reason or notes for the override.")
    effective_date: Optional[str] = Field(None, description="Date when override becomes effective (YYYY-MM-DD).")
    expiry_date: Optional[str] = Field(None, description="Date when override expires (YYYY-MM-DD).")
    
    @field_validator('effective_date', 'expiry_date')
    @classmethod
    def validate_date_format(cls, v):
        """Validate date format if provided."""
        if v is not None:
            try:
                datetime.strptime(v, '%Y-%m-%d')
            except ValueError:
                raise ValueError('Date must be in YYYY-MM-DD format')
        return v
    
    @field_validator('expiry_date')
    @classmethod
    def expiry_after_effective(cls, v, info):
        """Ensure expiry date is after effective date."""
        if v is not None and info.data.get('effective_date') is not None:
            effective = datetime.strptime(info.data['effective_date'], '%Y-%m-%d')
            expiry = datetime.strptime(v, '%Y-%m-%d')
            if expiry <= effective:
                raise ValueError('Expiry date must be after effective date')
        return v

class ConsecutiveDaysRestriction(BaseModel):
    """Enhanced restriction for consecutive working days with comprehensive override capabilities."""
    type: str = Field("consecutive_days", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    max_consecutive_work_days: int = Field(5, description="Maximum consecutive days an agent can work.", ge=1, le=14)
    min_consecutive_days_off: int = Field(1, description="Minimum consecutive days off required.", ge=1, le=7)
    
    # Basic override mechanism
    allow_coverage_override: bool = Field(False, description="Allow override of consecutive days restrictions when coverage demands require.")
    
    # Advanced override mechanisms
    distribute_by_demand: bool = Field(False, description="Distribute consecutive days off based on demand patterns to optimize coverage.")
    enable_distribution_balancing: bool = Field(False, description="Balance consecutive days off distribution among agents over time.")
    
    # Agent-specific overrides
    agent_overrides: List[AgentConsecutiveDaysOverride] = Field(default_factory=list, description="Individual agent override settings.")
    
    # Violation tracking and penalties
    log_violations: bool = Field(True, description="Log when consecutive days restrictions are violated.")
    violation_penalty_weight: float = Field(1.0, description="Penalty weight for violations in objective function.", ge=0.0, le=10.0)
    
    # Coverage thresholds for override triggers
    min_coverage_threshold: float = Field(0.8, description="Minimum coverage ratio that triggers overrides (0.0-1.0).", ge=0.0, le=1.0)
    critical_coverage_threshold: float = Field(0.6, description="Critical coverage ratio for emergency overrides (0.0-1.0).", ge=0.0, le=1.0)
    
    # Constraint relaxation integration
    constraint_relaxation: Optional['ConstraintRelaxationConfig'] = Field(None, description="Constraint relaxation settings for consecutive days.")
    
    @field_validator('critical_coverage_threshold')
    @classmethod
    def critical_threshold_validation(cls, v, info):
        """Ensure critical threshold is less than or equal to minimum threshold."""
        min_threshold = info.data.get('min_coverage_threshold', 0.8)
        if v > min_threshold:
            raise ValueError('Critical coverage threshold must be less than or equal to minimum coverage threshold')
        return v

class ShiftPatternRestriction(BaseModel):
    """Restriction for shift patterns and transitions."""
    type: str = Field("shift_patterns", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    forbidden_transitions: List[Dict[str, str]] = Field(default_factory=list, description="List of forbidden shift transitions (e.g., night to morning).")
    min_hours_between_shifts: int = Field(8, description="Minimum hours required between shifts.", ge=0, le=24)

class WeekendRestriction(BaseModel):
    """Simplified weekend restriction focused on three core patterns for 5-day schedules."""
    type: str = Field("weekend_work", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    
    # Core pattern configuration
    weekend_pattern: str = Field(
        "partial_weekend",
        description="Allowed weekend pattern: 'full_weekend', 'partial_weekend', or 'split_consecutive'"
    )
    weekend_days: List[str] = Field(["Saturday", "Sunday"], description="Days considered as weekend.")
    
    # Simple override for coverage emergencies
    allow_emergency_override: bool = Field(
        False,
        description="Allow override only in critical coverage situations (< 80% staffed)"
    )
    
    # Simple violation tracking
    log_violations: bool = Field(True, description="Log when weekend patterns are violated.")
    violation_penalty_weight: float = Field(100.0, description="Penalty weight for weekend pattern violations.", ge=0.0)
    
    @field_validator('weekend_pattern')
    @classmethod
    def validate_weekend_pattern(cls, v):
        """Validate that weekend pattern is one of the three allowed patterns."""
        valid_patterns = ["full_weekend", "partial_weekend", "split_consecutive"]
        if v not in valid_patterns:
            raise ValueError(f"Weekend pattern must be one of: {valid_patterns}")
        return v

class ConsistentShiftPatternRestriction(BaseModel):
    """Restriction for consistent shift patterns throughout the week."""
    type: str = Field("consistent_shift_pattern", description="Type identifier for this restriction.")
    enabled: bool = Field(False, description="Whether this restriction is active.")
    enforce_same_start_time: bool = Field(True, description="Whether agents must start at the same time every day they work.")
    enforce_same_end_time: bool = Field(True, description="Whether agents must end at the same time every day they work.")
    allow_partial_week_patterns: bool = Field(False, description="Whether to allow different patterns for agents working less than full week.")

class ConstraintRelaxationConfig(BaseModel):
    """Configuration for constraint relaxation hierarchy when no feasible solution exists."""
    enabled: bool = Field(True, description="Enable automatic constraint relaxation when no solution is found.")
    relaxation_priority: List[str] = Field(
        default=["consecutive_days", "weekend_work", "shift_patterns", "work_days_per_week"],
        description="Priority order for constraint relaxation (first = highest priority to relax)."
    )
    max_relaxation_attempts: int = Field(3, description="Maximum number of relaxation attempts before giving up.", ge=1, le=10)
    relaxation_step_size: float = Field(0.2, description="Step size for progressive constraint relaxation (0.0 to 1.0).", ge=0.0, le=1.0)
    min_penalty_weight: float = Field(0.1, description="Minimum penalty weight after relaxation (0.0 to 1.0).", ge=0.0, le=1.0)
    relaxation_penalty_multiplier: float = Field(100.0, description="Penalty multiplier for relaxed constraints in objective function.", ge=1.0)
    log_relaxations: bool = Field(True, description="Log all constraint relaxation attempts and results for analysis.")
    
    @field_validator('relaxation_priority')
    @classmethod
    def validate_relaxation_priority(cls, v):
        """Validate that relaxation priority contains valid constraint types."""
        valid_constraints = ["consecutive_days", "weekend_work", "shift_patterns", "work_days_per_week", "consistent_shift_pattern"]
        for constraint in v:
            if constraint not in valid_constraints:
                raise ValueError(f"Invalid constraint type '{constraint}'. Must be one of: {valid_constraints}")
        return v

class SchedulingRestrictions(BaseModel):
    """Container for all scheduling restrictions."""
    work_days_per_week: WorkDaysRestriction = Field(
        default_factory=lambda: WorkDaysRestriction(min_days=5, max_days=5),
        description="Restriction on the number of work days per week."
    )
    consecutive_days: ConsecutiveDaysRestriction = Field(
        default_factory=ConsecutiveDaysRestriction,
        description="Restriction on consecutive working days."
    )
    shift_patterns: ShiftPatternRestriction = Field(
        default_factory=ShiftPatternRestriction,
        description="Restriction on shift patterns and transitions."
    )
    weekend_work: WeekendRestriction = Field(
        default_factory=WeekendRestriction,
        description="Restriction on weekend work requirements."
    )
    consistent_shift_pattern: ConsistentShiftPatternRestriction = Field(
        default_factory=ConsistentShiftPatternRestriction,
        description="Restriction requiring consistent shift patterns throughout the week."
    )
    
    def get_enabled_restrictions(self) -> List[Union[WorkDaysRestriction, ConsecutiveDaysRestriction, ShiftPatternRestriction, WeekendRestriction, ConsistentShiftPatternRestriction]]:
        """Returns a list of all enabled restrictions."""
        restrictions = []
        if self.work_days_per_week.enabled:
            restrictions.append(self.work_days_per_week)
        if self.consecutive_days.enabled:
            restrictions.append(self.consecutive_days)
        if self.shift_patterns.enabled:
            restrictions.append(self.shift_patterns)
        if self.weekend_work.enabled:
            restrictions.append(self.weekend_work)
        if self.consistent_shift_pattern.enabled:
            restrictions.append(self.consistent_shift_pattern)
        return restrictions

class SchedulingConfig(BaseModel):
    constants: ConstantsConfig
    pattern_distribution: PatternDistributionConfig
    demand_analysis: DemandAnalysisConfig
    shift_scoring: ShiftScoringConfig
    optimization: OptimizationConfig
    fte: FTEConfig
    team: TeamConfig
    restrictions: SchedulingRestrictions = Field(
        default_factory=SchedulingRestrictions,
        description="Scheduling restrictions and constraints."
    )
    additional_parameters: Optional[Dict[str, Any]] = Field(None, description="Any other configuration parameters specific to a profile.")

# Update forward references for proper type resolution
OptimizationConfig.model_rebuild()
WeekendRestriction.model_rebuild()
ConsecutiveDaysRestriction.model_rebuild()