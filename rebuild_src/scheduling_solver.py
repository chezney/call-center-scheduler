"""
This module encapsulates the CP-SAT model formulation for the scheduling problem.
It defines decision variables and implements hard constraints based on the project design.
"""

from ortools.sat.python import cp_model
from datetime import datetime, timedelta

from config_models import SchedulingConfig, ConstantsConfig, OptimizationConfig, PatternDistributionConfig, DemandAnalysisConfig, ShiftScoringConfig, SchedulingRestrictions
from typing import List, Dict, Any, Optional

class Shift: # Renamed from MockShift
    def __init__(self, id: str, start_time_minutes: int, end_time_minutes: int):
        self.id = id
        self.start_time_minutes = start_time_minutes
        self.end_time_minutes = end_time_minutes

class SolverData: # Renamed from MockData
    def __init__(self, agents: List[str], days: List[str], shifts: List[Shift], agent_day_off_patterns: Dict[str, List[str]], time_intervals: List[int], demand_per_interval: Dict[str, Dict[int, int]], team_restrictions: Optional[Dict[str, Any]] = None):
        self.agents = agents
        self.days = days
        self.shifts = shifts
        self.agent_day_off_patterns = agent_day_off_patterns
        self.time_intervals = time_intervals
        self.demand_per_interval = demand_per_interval
        self.team_restrictions = team_restrictions


class SchedulingSolver:
    """
    Formulates and solves the core scheduling problem using Google OR-Tools' CP-SAT solver.
    """

    def __init__(self, data: SolverData, config: SchedulingConfig): # Type hint config as SchedulingConfig
        """
        Initializes the SchedulingSolver with processed data and configuration.

        Args:
            data: Processed input data (e.g., demand, agent availability).
            config: Scheduling configuration (Pydantic model).
        """
        self.data = data
        self.config = config
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        self.shifts = {}  # Decision variables for agent-shift assignments
        self._shift_id_to_object = {shift.id: shift for shift in self.data.shifts}
        self.all_understaffing_vars = []
        self.all_overstaffing_vars = []
        max_possible_staff = len(self.data.agents)
        self.max_overstaffing_var = self.model.NewIntVar(0, max_possible_staff, 'max_overstaffing')
        self.min_overstaffing_var = self.model.NewIntVar(0, max_possible_staff, 'min_overstaffing')


    def _define_variables(self):
        """
        Defines the decision variables for the CP-SAT model.
        A binary variable shifts[(agent, day, shift_id)] is true if an agent is assigned
        a specific shift on a specific day.
        """
        for agent in self.data.agents:
            for day in self.data.days:
                for shift in self.data.shifts:
                    self.shifts[(agent, day, shift.id)] = self.model.NewBoolVar(
                        f'shift_{agent}_{day}_{shift.id}'
                    )
        
        # Add variable to track if each agent is used at all (works any day)
        self.agent_used = {}
        for agent in self.data.agents:
            self.agent_used[agent] = self.model.NewBoolVar(f'agent_used_{agent}')
            
            # Agent is used if they work any shift on any day
            all_agent_shifts = [
                self.shifts[(agent, day, shift.id)]
                for day in self.data.days
                for shift in self.data.shifts
            ]
            
            if all_agent_shifts:
                # If any shift is assigned, agent_used = 1
                self.model.Add(self.agent_used[agent] <= sum(all_agent_shifts))
                self.model.Add(sum(all_agent_shifts) <= len(all_agent_shifts) * self.agent_used[agent])
            else:
                self.model.Add(self.agent_used[agent] == 0)

    def _add_hard_constraints(self):
        """
        Implements the hard constraints for the CP-SAT model.
        """
        # Retrieve constants from config
        min_staff_per_interval = self.config.constants.min_staff_per_interval

        # 3. Agent availability (based on day-off patterns)
        # If an agent has a day off, they cannot be assigned any shift on that day.
        for agent in self.data.agents:
            for day in self.data.days:
                # if day in self.data.agent_day_off_patterns.get(agent, []):
                #     # Agent has a day off, cannot be assigned any shift
                #     for shift in self.data.shifts:
                #         self.model.Add(self.shifts[(agent, day, shift.id)] == 0)
                pass  # Placeholder since we commented out the day-off constraints

        # 4. Ensuring each agent is assigned at most one shift per day
        # For each agent and each day, the sum of assigned shifts must be at most 1.
        for agent in self.data.agents:
            for day in self.data.days:
                assigned_shifts_on_day = [
                    self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
                ]
                self.model.Add(sum(assigned_shifts_on_day) <= 1)
        
        # 5. Apply scheduling restrictions
        self._add_scheduling_restrictions()

        # 6. Staffing vs. Demand and Objective Function Population
        # For each time interval, calculate the difference between assigned staff and demand.
        # This difference is captured by understaffing and overstaffing variables,
        # which are then used to build the objective function.
        max_possible_staff = len(self.data.agents)
        # Assuming a 15-minute interval based on sample data. This should ideally come from config.
        interval_length_minutes = 15

        for day in self.data.days:
            for interval_start_minutes in self.data.time_intervals:
                demand = self.data.demand_per_interval.get(day, {}).get(interval_start_minutes, 0)
                
                staff_count_at_interval = []
                for agent in self.data.agents:
                    for shift in self.data.shifts:
                        is_assigned = self.shifts[(agent, day, shift.id)]
                        
                        interval_end_minutes = interval_start_minutes + interval_length_minutes
                        
                        if (shift.start_time_minutes < interval_end_minutes) and \
                           (shift.end_time_minutes > interval_start_minutes):
                            staff_count_at_interval.append(is_assigned)
                
                if not staff_count_at_interval:
                    # If no agents can work this interval, we can't meet demand.
                    # This case should be handled based on problem specification.
                    # For now, we assume it doesn't happen or is handled by other constraints.
                    continue

                actual_staff = self.model.NewIntVar(0, max_possible_staff, f'actual_staff_{day}_{interval_start_minutes}')
                self.model.Add(actual_staff == sum(staff_count_at_interval))

                # Hard constraint for minimum staffing
                self.model.Add(actual_staff >= min_staff_per_interval)

                # Understaffing/Overstaffing variables
                understaffing = self.model.NewIntVar(0, max_possible_staff, f'understaffing_{day}_{interval_start_minutes}')
                overstaffing = self.model.NewIntVar(0, max_possible_staff, f'overstaffing_{day}_{interval_start_minutes}')
                
                # Link actual staff to demand
                self.model.Add(actual_staff + understaffing - overstaffing == demand)
                
                self.all_understaffing_vars.append(understaffing)
                self.all_overstaffing_vars.append(overstaffing)

        self.model.AddMaxEquality(self.max_overstaffing_var, self.all_overstaffing_vars)
        self.model.AddMinEquality(self.min_overstaffing_var, self.all_overstaffing_vars)

    def _calculate_shift_distribution_penalty(self):
        """
        Calculates a penalty term to encourage distributing agents across different shift start times.
        This prevents the solver from assigning all agents to a single shift (e.g., 18:00).

        For call centers, we need coverage distributed across operational hours, not everyone
        working the same shift even if that shift technically covers all demand periods.
        """
        # Count how many agents are assigned to each unique shift start time
        shift_start_times = {}

        for shift in self.data.shifts:
            start_time = shift.start_time_minutes
            if start_time not in shift_start_times:
                shift_start_times[start_time] = []

        # Create variables to count agents per shift start time
        agents_per_shift_start = {}
        max_possible_agents = len(self.data.agents)

        for start_time in shift_start_times:
            # Count how many agents work shifts starting at this time on any day
            agents_working_this_start_time = []

            for agent in self.data.agents:
                # Create a boolean: does this agent work ANY shift with this start time on ANY day?
                agent_works_this_start = self.model.NewBoolVar(f'agent_{agent}_works_start_{start_time}')

                # Collect all shifts for this agent that start at this time
                matching_shifts = []
                for day in self.data.days:
                    for shift in self.data.shifts:
                        if shift.start_time_minutes == start_time:
                            matching_shifts.append(self.shifts[(agent, day, shift.id)])

                if matching_shifts:
                    # If agent works any of these shifts, agent_works_this_start = 1
                    self.model.Add(agent_works_this_start <= sum(matching_shifts))
                    self.model.Add(sum(matching_shifts) <= len(matching_shifts) * agent_works_this_start)
                else:
                    self.model.Add(agent_works_this_start == 0)

                agents_working_this_start_time.append(agent_works_this_start)

            # Sum to get total count
            count_var = self.model.NewIntVar(0, max_possible_agents, f'count_agents_start_{start_time}')
            self.model.Add(count_var == sum(agents_working_this_start_time))
            agents_per_shift_start[start_time] = count_var

        if len(agents_per_shift_start) <= 1:
            # Only one shift start time available, no distribution needed
            return 0

        # Calculate distribution penalty using the range (max - min)
        # This encourages balancing agents across shift times
        count_vars = list(agents_per_shift_start.values())

        max_agents_on_shift = self.model.NewIntVar(0, max_possible_agents, 'max_agents_on_any_shift_start')
        min_agents_on_shift = self.model.NewIntVar(0, max_possible_agents, 'min_agents_on_any_shift_start')

        self.model.AddMaxEquality(max_agents_on_shift, count_vars)
        self.model.AddMinEquality(min_agents_on_shift, count_vars)

        # The penalty is the range multiplied by a weight
        # Weight set to 500 - lower than unused agents (5000) but higher than overstaffing (1)
        distribution_range = self.model.NewIntVar(0, max_possible_agents, 'shift_distribution_range')
        self.model.Add(distribution_range == max_agents_on_shift - min_agents_on_shift)

        distribution_penalty_weight = 500  # Moderate priority - distribute agents across shifts
        return distribution_range * distribution_penalty_weight

        # Objective: Minimize the sum of all understaffing and weighted overstaffing
        # CALL CENTER REQUIREMENT: Schedule ALL agents, even if overstaffed
        # PRIORITY HIERARCHY:
        # 1. Understaffing: HIGHEST PRIORITY - must have zero understaffing in all intervals
        # 2. Unused agents: HIGH priority - must use all agents
        # 3. Work days violations: MEDIUM priority - try to meet work days but allow violations
        # 4. Overstaffing: LOWEST priority - acceptable to achieve the above goals
        
        # Make understaffing cost extremely high to ensure zero understaffing is mandatory
        understaffing_cost = 10000  # VERY HIGH - ensures zero understaffing
        
        # Make unused agents cost very high to ensure ALL agents are scheduled
        unused_agent_cost = 5000  # VERY HIGH - ensures all agents are used
        
        # Work days violation cost - medium priority
        work_days_violation_cost = 100  # MEDIUM - try to meet work days but allow violations
        
        # Make overstaffing cost low - acceptable to achieve the above goals
        overstaffing_cost = 1  # LOW - overstaffing is acceptable

        # Calculate unused agents (total agents - used agents)
        total_agents = len(self.data.agents)
        used_agents = sum(self.agent_used[agent] for agent in self.data.agents)
        unused_agents = total_agents - used_agents

        # Add shift distribution logic to prevent all agents being assigned to one shift
        # This is CRITICAL for call center operations - need coverage across all shift times
        shift_distribution_penalty = self._calculate_shift_distribution_penalty()

        # Start with base objective terms
        objective_terms = [
            sum(var * understaffing_cost for var in self.all_understaffing_vars),  # HIGHEST: Zero understaffing
            (unused_agents * unused_agent_cost),                                   # HIGH: Use all agents
            shift_distribution_penalty,                                             # MEDIUM: Distribute agents across shifts
            sum(var * overstaffing_cost for var in self.all_overstaffing_vars)     # LOW: Accept overstaffing
        ]
        
        # Add work days violation penalties if they exist
        if hasattr(self, 'work_days_violation_penalties') and self.work_days_violation_penalties:
            objective_terms.append(sum(self.work_days_violation_penalties))
        
        # Add consecutive days violation penalties if they exist
        if hasattr(self, 'consecutive_violation_penalty_terms') and self.consecutive_violation_penalty_terms:
            objective_terms.append(sum(self.consecutive_violation_penalty_terms))
        
        # Add weekend violation penalties if they exist
        if hasattr(self, 'weekend_violation_penalty_terms') and self.weekend_violation_penalty_terms:
            objective_terms.append(sum(self.weekend_violation_penalty_terms))

        # Set the combined objective
        self.model.Minimize(sum(objective_terms))

    def _add_scheduling_restrictions(self):
        """
        Applies scheduling restrictions based on the configuration.
        """
        restrictions = self.config.restrictions
        
        # Apply work days per week restriction
        if restrictions.work_days_per_week.enabled:
            self._add_work_days_restriction(restrictions.work_days_per_week)
        
        # Apply consecutive days restriction (enhanced or basic)
        if restrictions.consecutive_days.enabled:
            # Check if enhanced features are enabled
            if (restrictions.consecutive_days.allow_coverage_override or
                restrictions.consecutive_days.distribute_by_demand or
                restrictions.consecutive_days.enable_distribution_balancing or
                restrictions.consecutive_days.agent_overrides):
                self._add_enhanced_consecutive_days_restrictions(restrictions.consecutive_days)
            else:
                self._add_consecutive_days_restriction(restrictions.consecutive_days)
        
        # Apply shift pattern restrictions
        if restrictions.shift_patterns.enabled:
            self._add_shift_pattern_restrictions(restrictions.shift_patterns)
        
        # Apply weekend work restrictions (simplified pattern-based)
        if restrictions.weekend_work.enabled:
            self._add_simple_weekend_pattern_restrictions(restrictions.weekend_work)
        
        # Apply consistent shift pattern restrictions
        if restrictions.consistent_shift_pattern.enabled:
            self._add_consistent_shift_pattern_restriction(restrictions.consistent_shift_pattern)

    def _add_work_days_restriction(self, restriction):
        """
        Enforces the work days per week restriction.
        Each agent must work between min_days and max_days per week.
        CALL CENTER MODE: This is a hard constraint - all agents must meet work days requirement.
        """
        print(f"Applying work days restriction: {restriction.min_days}-{restriction.max_days} days per week")
        
        for agent in self.data.agents:
            days_worked = []
            for day in self.data.days:
                day_worked = self.model.NewBoolVar(f'day_worked_{agent}_{day}')
                shifts_on_day = [
                    self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
                ]
                if shifts_on_day:
                    self.model.Add(day_worked == sum(shifts_on_day))
                else:
                    self.model.Add(day_worked == 0)
                days_worked.append(day_worked)
            
            total_days_worked = sum(days_worked)
            self.model.Add(total_days_worked >= restriction.min_days)
            self.model.Add(total_days_worked <= restriction.max_days)

    def _add_consecutive_days_restriction(self, restriction):
        """
        Enforces consecutive working days restrictions.
        """
        print(f"Applying consecutive days restriction: max {restriction.max_consecutive_work_days} consecutive work days")
        
        for agent in self.data.agents:
            # Create day worked variables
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
            
            # Add constraints for maximum consecutive working days
            for i in range(len(self.data.days) - restriction.max_consecutive_work_days):
                consecutive_days = days_worked[i:i + restriction.max_consecutive_work_days + 1]
                self.model.Add(sum(consecutive_days) <= restriction.max_consecutive_work_days)

    def _validate_enhanced_consecutive_days_restriction(self, restriction):
        """
        Validates the enhanced consecutive days restriction configuration.
        Returns True if valid, False otherwise.
        """
        try:
            # Check basic required fields
            if not hasattr(restriction, 'max_consecutive_work_days') or restriction.max_consecutive_work_days < 1:
                print("    Validation error: Invalid max_consecutive_work_days")
                return False
            
            if not hasattr(restriction, 'min_consecutive_days_off') or restriction.min_consecutive_days_off < 1:
                print("    Validation error: Invalid min_consecutive_days_off")
                return False
            
            # Validate agent overrides if they exist
            if hasattr(restriction, 'agent_overrides') and restriction.agent_overrides:
                for override in restriction.agent_overrides:
                    if not hasattr(override, 'agent_id') or not override.agent_id:
                        print("    Validation error: Agent override missing agent_id")
                        return False
                    
                    if (hasattr(override, 'max_consecutive_work_days_override') and
                        override.max_consecutive_work_days_override is not None and
                        override.max_consecutive_work_days_override < 1):
                        print(f"    Validation error: Agent {override.agent_id} has invalid consecutive work days override")
                        return False
                    
                    if (hasattr(override, 'min_consecutive_days_off_override') and
                        override.min_consecutive_days_off_override is not None and
                        override.min_consecutive_days_off_override < 0):
                        print(f"    Validation error: Agent {override.agent_id} has invalid consecutive days off override")
                        return False
            
            # Validate coverage thresholds
            if hasattr(restriction, 'min_coverage_threshold') and restriction.min_coverage_threshold:
                if restriction.min_coverage_threshold < 0 or restriction.min_coverage_threshold > 1:
                    print("    Validation error: Invalid min_coverage_threshold (must be 0.0-1.0)")
                    return False
            
            if hasattr(restriction, 'critical_coverage_threshold') and restriction.critical_coverage_threshold:
                if restriction.critical_coverage_threshold < 0 or restriction.critical_coverage_threshold > 1:
                    print("    Validation error: Invalid critical_coverage_threshold (must be 0.0-1.0)")
                    return False
            
            # Validate constraint relaxation config if it exists
            if hasattr(restriction, 'constraint_relaxation') and restriction.constraint_relaxation:
                relaxation = restriction.constraint_relaxation
                if hasattr(relaxation, 'enabled') and relaxation.enabled:
                    if not hasattr(relaxation, 'max_relaxation_attempts') or relaxation.max_relaxation_attempts <= 0:
                        print("    Validation error: Invalid max_relaxation_attempts")
                        return False
                    
                    if not hasattr(relaxation, 'relaxation_step_size') or relaxation.relaxation_step_size <= 0:
                        print("    Validation error: Invalid relaxation_step_size")
                        return False
            
            # Validate violation penalty settings
            if hasattr(restriction, 'log_violations') and restriction.log_violations:
                if not hasattr(restriction, 'violation_penalty_weight') or restriction.violation_penalty_weight < 0:
                    print("    Validation error: Invalid violation_penalty_weight")
                    return False
            
            print("    Enhanced consecutive days restriction configuration validated successfully")
            return True
            
        except Exception as e:
            print(f"    Validation error: {e}")
            return False

    def _add_enhanced_consecutive_days_restrictions(self, restriction):
        """
        Enforces enhanced consecutive days restrictions with demand-based distribution,
        agent overrides, and coverage-based override logic.
        """
        try:
            print(f"Applying enhanced consecutive days restrictions: max {restriction.max_consecutive_work_days} consecutive work days, "
                  f"min {restriction.min_consecutive_days_off} consecutive days off with advanced features")
            print(f"  Features enabled: coverage_override={restriction.allow_coverage_override}, "
                  f"demand_distribution={restriction.distribute_by_demand}, "
                  f"distribution_balancing={restriction.enable_distribution_balancing}")
            
            # Validate restriction configuration
            if not self._validate_enhanced_consecutive_days_restriction(restriction):
                print("  Error: Invalid enhanced consecutive days restriction configuration, falling back to basic restrictions")
                self._add_consecutive_days_restriction(restriction)
                return
            
            print(f"  Agent overrides configured: {len(restriction.agent_overrides) if restriction.agent_overrides else 0}")
            
            # Track consecutive days assignments and violations for each agent
            self.agent_consecutive_assignments = {}
            self.agent_consecutive_violations = {}
            self.consecutive_violation_penalty_terms = []
            
        except Exception as e:
            print(f"  Error in enhanced consecutive days restrictions setup: {e}")
            print("  Falling back to basic consecutive days restrictions")
            self._add_consecutive_days_restriction(restriction)
            return
        
        for agent in self.data.agents:
            print(f"  Processing agent: {agent}")
            
            # Get agent-specific override settings
            agent_override = None
            if restriction.agent_overrides:
                for override in restriction.agent_overrides:
                    if override.agent_id == agent:
                        agent_override = override
                        break
            
            effective_max_consecutive_work = restriction.max_consecutive_work_days
            effective_min_consecutive_off = restriction.min_consecutive_days_off
            
            # Apply agent-specific overrides if they exist
            if agent_override:
                print(f"    Agent has override configuration")
                if agent_override.max_consecutive_work_days_override is not None:
                    effective_max_consecutive_work = agent_override.max_consecutive_work_days_override
                    print(f"    Override max consecutive work days: {effective_max_consecutive_work}")
                if agent_override.min_consecutive_days_off_override is not None:
                    effective_min_consecutive_off = agent_override.min_consecutive_days_off_override
                    print(f"    Override min consecutive days off: {effective_min_consecutive_off}")
            
            # Create day worked variables
            days_worked = []
            for day in self.data.days:
                day_worked = self.model.NewBoolVar(f'enhanced_consec_day_worked_{agent}_{day}')
                shifts_on_day = [
                    self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
                ]
                if shifts_on_day:
                    self.model.Add(day_worked == sum(shifts_on_day))
                else:
                    self.model.Add(day_worked == 0)
                days_worked.append(day_worked)
            
            self.agent_consecutive_assignments[agent] = days_worked
            
            # Create violation tracking variables
            consecutive_work_violation = self.model.NewIntVar(0, len(self.data.days), f'consecutive_work_violation_{agent}')
            consecutive_off_violation = self.model.NewIntVar(0, len(self.data.days), f'consecutive_off_violation_{agent}')
            
            # Check if agent has consecutive work limit override
            if agent_override and agent_override.override_consecutive_work_limit:
                # Agent with override can work up to maximum possible consecutive days
                print(f"  Agent {agent}: Consecutive work limit override enabled")
                self.model.Add(consecutive_work_violation == 0)  # No violation for override agents
            else:
                # Apply consecutive work days constraints
                self._add_consecutive_work_constraints(agent, days_worked, effective_max_consecutive_work,
                                                    consecutive_work_violation, restriction)
            
            # Check if agent has consecutive days off override
            if agent_override and agent_override.override_consecutive_days_off:
                # Agent with override doesn't need minimum consecutive days off
                print(f"  Agent {agent}: Consecutive days off override enabled")
                self.model.Add(consecutive_off_violation == 0)  # No violation for override agents
            else:
                # Apply minimum consecutive days off constraints
                self._add_consecutive_off_constraints(agent, days_worked, effective_min_consecutive_off,
                                                    consecutive_off_violation, restriction)
            
            # Store violation variables
            self.agent_consecutive_violations[agent] = {
                'work_violation': consecutive_work_violation,
                'off_violation': consecutive_off_violation
            }
            
            # Add violation penalties to objective function terms if logging is enabled
            if restriction.log_violations:
                work_penalty = consecutive_work_violation * restriction.violation_penalty_weight
                off_penalty = consecutive_off_violation * restriction.violation_penalty_weight
                self.consecutive_violation_penalty_terms.extend([work_penalty, off_penalty])
        
        # Add distribution balancing if enabled
        if restriction.enable_distribution_balancing:
            self._add_consecutive_days_distribution_balancing(restriction)

    def _add_consecutive_work_constraints(self, agent, days_worked, max_consecutive_work, violation_var, restriction):
        """
        Adds constraints for maximum consecutive working days with violation tracking.
        """
        if len(self.data.days) <= max_consecutive_work:
            # If schedule is shorter than max consecutive work days, no constraint needed
            self.model.Add(violation_var == 0)
            return
        
        # Track violations for consecutive work periods that exceed the limit
        violation_periods = []
        
        for i in range(len(self.data.days) - max_consecutive_work):
            # Check consecutive work period starting at day i
            consecutive_period = days_worked[i:i + max_consecutive_work + 1]
            
            if restriction.allow_coverage_override or restriction.distribute_by_demand:
                # Soft constraint: prefer to stay within limit but allow violations
                period_violation = self.model.NewIntVar(0, 1, f'consec_work_period_violation_{agent}_{i}')
                
                # If all days in the period are worked, it's a violation
                all_days_worked = self.model.NewBoolVar(f'all_consec_days_worked_{agent}_{i}')
                self.model.Add(all_days_worked * (max_consecutive_work + 1) <= sum(consecutive_period))
                self.model.Add(sum(consecutive_period) <= (max_consecutive_work + 1) * all_days_worked + max_consecutive_work)
                
                self.model.Add(period_violation >= all_days_worked)
                violation_periods.append(period_violation)
            else:
                # Hard constraint: must stay within limit
                self.model.Add(sum(consecutive_period) <= max_consecutive_work)
        
        if violation_periods:
            self.model.Add(violation_var == sum(violation_periods))
        else:
            self.model.Add(violation_var == 0)

    def _add_consecutive_off_constraints(self, agent, days_worked, min_consecutive_off, violation_var, restriction):
        """
        Adds constraints for minimum consecutive days off with violation tracking.
        """
        if len(self.data.days) < min_consecutive_off or min_consecutive_off <= 0:
            # If schedule is too short or no minimum required, no constraint needed
            self.model.Add(violation_var == 0)
            return
        
        # Create day off variables (complement of days worked)
        days_off = []
        for i, day_worked in enumerate(days_worked):
            day_off = self.model.NewBoolVar(f'day_off_{agent}_{self.data.days[i]}')
            self.model.Add(day_off == 1 - day_worked)
            days_off.append(day_off)
        
        if restriction.allow_coverage_override or restriction.distribute_by_demand:
            # Soft constraint: track violations when minimum consecutive days off is not met
            # Agent must have at least one period of min_consecutive_off consecutive days off
            consecutive_off_satisfied = []
            
            for start_idx in range(len(self.data.days) - min_consecutive_off + 1):
                # Check if we have min_consecutive_off consecutive days off starting at start_idx
                consecutive_days_off = days_off[start_idx:start_idx + min_consecutive_off]
                
                # This period satisfies consecutive off requirement if all days are off
                period_satisfies = self.model.NewBoolVar(f'consec_off_period_satisfies_{agent}_{start_idx}')
                self.model.Add(period_satisfies * min_consecutive_off <= sum(consecutive_days_off))
                self.model.Add(sum(consecutive_days_off) >= min_consecutive_off * period_satisfies)
                consecutive_off_satisfied.append(period_satisfies)
            
            # Check if agent works any day (if they don't work, no consecutive off requirement)
            agent_works_any_day = self.model.NewBoolVar(f'consec_agent_works_{agent}')
            if days_worked:
                self.model.Add(agent_works_any_day <= sum(days_worked))
                self.model.Add(sum(days_worked) <= len(days_worked) * agent_works_any_day)
                
                # Violation occurs if agent works but doesn't have required consecutive days off
                has_required_off = self.model.NewBoolVar(f'has_required_off_{agent}')
                if consecutive_off_satisfied:
                    self.model.Add(has_required_off <= sum(consecutive_off_satisfied))
                    self.model.Add(sum(consecutive_off_satisfied) <= len(consecutive_off_satisfied) * has_required_off)
                else:
                    self.model.Add(has_required_off == 0)
                
                # Violation = agent works but doesn't have required consecutive off
                self.model.Add(violation_var >= agent_works_any_day - has_required_off)
                self.model.Add(violation_var <= agent_works_any_day)
            else:
                self.model.Add(violation_var == 0)
        else:
            # Hard constraint: must have minimum consecutive days off if working
            agent_works_any_day = self.model.NewBoolVar(f'consec_agent_works_hard_{agent}')
            if days_worked:
                self.model.Add(agent_works_any_day <= sum(days_worked))
                self.model.Add(sum(days_worked) <= len(days_worked) * agent_works_any_day)
                
                # If agent works, they must have at least one satisfying consecutive off period
                consecutive_off_satisfied = []
                for start_idx in range(len(self.data.days) - min_consecutive_off + 1):
                    consecutive_days_off = days_off[start_idx:start_idx + min_consecutive_off]
                    period_satisfies = self.model.NewBoolVar(f'consec_off_hard_period_satisfies_{agent}_{start_idx}')
                    self.model.Add(period_satisfies * min_consecutive_off <= sum(consecutive_days_off))
                    self.model.Add(sum(consecutive_days_off) >= min_consecutive_off * period_satisfies)
                    consecutive_off_satisfied.append(period_satisfies)
                
                if consecutive_off_satisfied:
                    self.model.Add(sum(consecutive_off_satisfied) >= agent_works_any_day)
            
            self.model.Add(violation_var == 0)

    def _add_consecutive_days_distribution_balancing(self, restriction):
        """
        Adds constraints to balance consecutive days work distribution among agents.
        """
        try:
            print("  Adding consecutive days distribution balancing constraints")
            
            # Validate that consecutive assignments have been created
            if not hasattr(self, 'agent_consecutive_assignments'):
                print("    Error: Consecutive assignments not initialized, skipping distribution balancing")
                return
            
            # Calculate total work days for each agent
            agent_work_totals = []
            for agent in self.data.agents:
                if agent in self.agent_consecutive_assignments:
                    agent_total = self.model.NewIntVar(0, len(self.data.days), f'agent_consec_work_total_{agent}')
                    self.model.Add(agent_total == sum(self.agent_consecutive_assignments[agent]))
                    agent_work_totals.append(agent_total)
            
            if len(agent_work_totals) > 1:
                # Create min and max variables for distribution balancing
                min_work_assignments = self.model.NewIntVar(0, len(self.data.days), 'min_consec_work_assignments')
                max_work_assignments = self.model.NewIntVar(0, len(self.data.days), 'max_consec_work_assignments')
                
                self.model.AddMinEquality(min_work_assignments, agent_work_totals)
                self.model.AddMaxEquality(max_work_assignments, agent_work_totals)
                
                # Add balancing penalty to objective (minimize the range)
                consecutive_distribution_range = self.model.NewIntVar(0, len(self.data.days), 'consecutive_distribution_range')
                self.model.Add(consecutive_distribution_range == max_work_assignments - min_work_assignments)
                
                # Store for use in objective function
                self.consecutive_distribution_penalty = consecutive_distribution_range * 3.0  # Configurable weight
                
                print(f"    Balancing consecutive days distribution across {len(agent_work_totals)} agents")
            
        except Exception as e:
            print(f"    Error in consecutive days distribution balancing: {e}")
            return

    def _add_shift_pattern_restrictions(self, restriction):
        """
        Enforces shift pattern and transition restrictions.
        """
        print(f"Applying shift pattern restrictions: {len(restriction.forbidden_transitions)} forbidden transitions")
        
        # Implementation for forbidden shift transitions would go here
        # This is a placeholder for future enhancement
        pass

    def _add_simple_weekend_pattern_restrictions(self, restriction):
        """
        Enforces simplified weekend pattern restrictions based on three core patterns.
        """
        print(f"Applying simplified weekend pattern restrictions: pattern={restriction.weekend_pattern}")
        
        weekend_days = restriction.weekend_days
        available_weekend_days = [day for day in self.data.days if day in weekend_days]
        
        if not available_weekend_days:
            print("  Warning: No weekend days found in schedule")
            return
        
        if len(available_weekend_days) < 2:
            print("  Warning: Less than 2 weekend days available, pattern restrictions may not apply fully")
        
        # Get day indices for weekend days (assuming Saturday=5, Sunday=6 in 0-6 week)
        saturday_idx = None
        sunday_idx = None
        friday_idx = None
        monday_idx = None
        
        for i, day in enumerate(self.data.days):
            if day.lower() == 'saturday':
                saturday_idx = i
            elif day.lower() == 'sunday':
                sunday_idx = i
            elif day.lower() == 'friday':
                friday_idx = i
            elif day.lower() == 'monday':
                monday_idx = i
        
        for agent in self.data.agents:
            print(f"  Processing agent: {agent}")
            
            # Create weekend work variables
            weekend_work_vars = []
            saturday_work = None
            sunday_work = None
            friday_work = None
            monday_work = None
            
            for day_idx, day in enumerate(self.data.days):
                if day in available_weekend_days:
                    day_worked = self.model.NewBoolVar(f'weekend_day_worked_{agent}_{day}')
                    shifts_on_day = [
                        self.shifts[(agent, day, shift.id)] for shift in self.data.shifts
                    ]
                    if shifts_on_day:
                        self.model.Add(day_worked == sum(shifts_on_day))
                    else:
                        self.model.Add(day_worked == 0)
                    weekend_work_vars.append(day_worked)
                    
                    # Store specific day variables for pattern logic
                    if day_idx == saturday_idx:
                        saturday_work = day_worked
                    elif day_idx == sunday_idx:
                        sunday_work = day_worked
                
                # Also track Friday and Monday for split consecutive pattern
                if day_idx == friday_idx:
                    friday_work = self.model.NewBoolVar(f'friday_worked_{agent}')
                    friday_shifts = [self.shifts[(agent, day, shift.id)] for shift in self.data.shifts]
                    if friday_shifts:
                        self.model.Add(friday_work == sum(friday_shifts))
                    else:
                        self.model.Add(friday_work == 0)
                elif day_idx == monday_idx:
                    monday_work = self.model.NewBoolVar(f'monday_worked_{agent}')
                    monday_shifts = [self.shifts[(agent, day, shift.id)] for shift in self.data.shifts]
                    if monday_shifts:
                        self.model.Add(monday_work == sum(monday_shifts))
                    else:
                        self.model.Add(monday_work == 0)
            
            if not weekend_work_vars:
                continue
            
            total_weekend_work = self.model.NewIntVar(0, len(weekend_work_vars), f'total_weekend_work_{agent}')
            self.model.Add(total_weekend_work == sum(weekend_work_vars))
            
            # Apply pattern-specific constraints
            if restriction.weekend_pattern == "full_weekend":
                # Must work both Saturday and Sunday if working weekends
                if saturday_work is not None and sunday_work is not None:
                    works_weekend = self.model.NewBoolVar(f'works_weekend_{agent}')
                    self.model.Add(total_weekend_work >= 1).OnlyEnforceIf(works_weekend)
                    self.model.Add(total_weekend_work == 0).OnlyEnforceIf(works_weekend.Not())
                    
                    # If working any weekend, must work both days
                    self.model.Add(saturday_work >= 1).OnlyEnforceIf(works_weekend)
                    self.model.Add(sunday_work >= 1).OnlyEnforceIf(works_weekend)
                    print(f"    Applied full weekend pattern for {agent}")
                else:
                    # Fallback: work all available weekend days if working weekends
                    works_weekend = self.model.NewBoolVar(f'works_weekend_{agent}')
                    self.model.Add(total_weekend_work >= 1).OnlyEnforceIf(works_weekend)
                    self.model.Add(total_weekend_work == 0).OnlyEnforceIf(works_weekend.Not())
                    self.model.Add(total_weekend_work == len(weekend_work_vars)).OnlyEnforceIf(works_weekend)
                    
            elif restriction.weekend_pattern == "partial_weekend":
                # Can work either Saturday OR Sunday, but not both
                self.model.Add(total_weekend_work <= 1)
                print(f"    Applied partial weekend pattern for {agent}")
                
            elif restriction.weekend_pattern == "split_consecutive":
                # Must work Friday and Monday if working 5 days, weekend off
                if friday_work is not None and monday_work is not None:
                    # Count total work days for this agent
                    total_work_days = []
                    for day in self.data.days:
                        day_worked = self.model.NewBoolVar(f'day_worked_{agent}_{day}')
                        shifts_on_day = [self.shifts[(agent, day, shift.id)] for shift in self.data.shifts]
                        if shifts_on_day:
                            self.model.Add(day_worked == sum(shifts_on_day))
                        else:
                            self.model.Add(day_worked == 0)
                        total_work_days.append(day_worked)
                    
                    total_days_worked = self.model.NewIntVar(0, len(self.data.days), f'total_days_worked_{agent}')
                    self.model.Add(total_days_worked == sum(total_work_days))
                    
                    # If working 5 days, must work Friday and Monday, no weekends
                    works_five_days = self.model.NewBoolVar(f'works_five_days_{agent}')
                    self.model.Add(total_days_worked == 5).OnlyEnforceIf(works_five_days)
                    self.model.Add(total_days_worked != 5).OnlyEnforceIf(works_five_days.Not())
                    
                    self.model.Add(friday_work >= 1).OnlyEnforceIf(works_five_days)
                    self.model.Add(monday_work >= 1).OnlyEnforceIf(works_five_days)
                    self.model.Add(total_weekend_work == 0).OnlyEnforceIf(works_five_days)
                    print(f"    Applied split consecutive pattern for {agent}")
                else:
                    # Fallback: no weekend work
                    self.model.Add(total_weekend_work == 0)
                    print(f"    Applied split consecutive fallback (no weekends) for {agent}")
            
            # Simple emergency override
            if restriction.allow_emergency_override:
                # Create violation variable for emergency situations
                violation_var = self.model.NewIntVar(0, len(weekend_work_vars), f'weekend_violation_{agent}')
                
                # Calculate violation based on pattern
                if restriction.weekend_pattern == "partial_weekend":
                    # Violation if working more than 1 weekend day
                    self.model.Add(violation_var >= total_weekend_work - 1)
                    self.model.Add(violation_var >= 0)
                elif restriction.weekend_pattern == "split_consecutive":
                    # Violation if working any weekend days when should be split consecutive
                    self.model.Add(violation_var >= total_weekend_work)
                # For full_weekend, violations are handled by the pattern constraints
                
                # Add high penalty for violations (emergency override)
                if restriction.log_violations:
                    violation_penalty = violation_var * restriction.violation_penalty_weight
                    if not hasattr(self, 'weekend_violation_penalty_terms'):
                        self.weekend_violation_penalty_terms = []
                    self.weekend_violation_penalty_terms.append(violation_penalty)

    def _add_consistent_shift_pattern_restriction(self, restriction):
        """
        Enforces consistent shift pattern restrictions.
        Each agent must work the same start and end times for all days they work.
        """
        print(f"Applying consistent shift pattern restriction: enforce_same_start_time={restriction.enforce_same_start_time}, enforce_same_end_time={restriction.enforce_same_end_time}")
        
        for agent in self.data.agents:
            # For each agent, we need to ensure that if they work on any day,
            # they work the same shift pattern on all days they work
            
            # Create variables to track which shift pattern the agent uses
            # (if any) throughout the week
            agent_shift_patterns = {}
            
            for shift in self.data.shifts:
                # Binary variable: does this agent use this shift pattern for the week?
                agent_shift_patterns[shift.id] = self.model.NewBoolVar(
                    f'agent_{agent}_uses_shift_pattern_{shift.id}'
                )
            
            # Constraint: Agent can use at most one shift pattern for the entire week
            self.model.Add(sum(agent_shift_patterns.values()) <= 1)
            
            # For each day and shift combination
            for day in self.data.days:
                for shift in self.data.shifts:
                    shift_assignment = self.shifts[(agent, day, shift.id)]
                    pattern_used = agent_shift_patterns[shift.id]
                    
                    # If the agent is assigned this shift on this day,
                    # then they must be using this shift pattern for the week
                    self.model.Add(shift_assignment <= pattern_used)
            
            # Additional constraint: If an agent works any day, they must use exactly one pattern
            # First, create a variable to track if the agent works at all
            agent_works_any_day = self.model.NewBoolVar(f'agent_{agent}_works_any_day')
            
            # Calculate if agent works on any day
            all_agent_shifts = []
            for day in self.data.days:
                for shift in self.data.shifts:
                    all_agent_shifts.append(self.shifts[(agent, day, shift.id)])
            
            # If agent has any shift assignment, then agent_works_any_day = 1
            if all_agent_shifts:
                # agent_works_any_day should be 1 if any shift is assigned
                self.model.Add(agent_works_any_day <= sum(all_agent_shifts))
                self.model.Add(sum(all_agent_shifts) <= len(all_agent_shifts) * agent_works_any_day)
                
                # If agent works any day, they must use exactly one shift pattern
                self.model.Add(sum(agent_shift_patterns.values()) >= agent_works_any_day)
            
            # Ensure consistency: if agent uses a pattern, they work that pattern on all work days
            for shift in self.data.shifts:
                pattern_used = agent_shift_patterns[shift.id]
                
                for day in self.data.days:
                    shift_assignment = self.shifts[(agent, day, shift.id)]
                    
                    # Create a variable to track if agent works on this day (any shift)
                    agent_works_this_day = self.model.NewBoolVar(f'agent_{agent}_works_{day}')
                    
                    day_shifts = [
                        self.shifts[(agent, day, s.id)] for s in self.data.shifts
                    ]
                    
                    if day_shifts:
                        self.model.Add(agent_works_this_day == sum(day_shifts))
                    else:
                        self.model.Add(agent_works_this_day == 0)
                    
                    # If agent uses this pattern AND works this day,
                    # then they must work this specific shift on this day
                    # pattern_used AND agent_works_this_day => shift_assignment
                    # This is equivalent to: pattern_used + agent_works_this_day - 1 <= shift_assignment
                    self.model.Add(pattern_used + agent_works_this_day - 1 <= shift_assignment)

    def solve(self):
        """
        Solves the CP-SAT model based on the configured optimization strategy.
        """
        strategy = self.config.optimization.optimization_strategy
        
        if strategy == 'PrioritizeCoverageThenSmooth':
            return self.solve_with_coverage_priority()
        elif strategy == 'MinimizePenalties':
            # Check if enhanced restrictions are enabled and require constraint relaxation
            weekend_relaxation = (self.config.restrictions.weekend_work.enabled and
                                hasattr(self.config.restrictions.weekend_work, 'constraint_relaxation') and
                                self.config.restrictions.weekend_work.constraint_relaxation and
                                self.config.restrictions.weekend_work.constraint_relaxation.enabled)
            
            consecutive_relaxation = (self.config.restrictions.consecutive_days.enabled and
                                    hasattr(self.config.restrictions.consecutive_days, 'constraint_relaxation') and
                                    self.config.restrictions.consecutive_days.constraint_relaxation and
                                    self.config.restrictions.consecutive_days.constraint_relaxation.enabled)
            
            if weekend_relaxation or consecutive_relaxation:
                return self.solve_with_constraint_relaxation()
            else:
                # Standard solve method
                self._define_variables()
                self._add_hard_constraints() # This already sets the standard penalty-based objective
                self.solver.parameters.max_time_in_seconds = self.config.optimization.solver_timeout_seconds
                status = self.solver.Solve(self.model)

                if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                    print(f"Solution status: {self.solver.StatusName(status)}")
                    solution = self._extract_solution()
                    metrics = self._calculate_metrics()
                    metrics['optimization_strategy'] = 'MinimizePenalties'
                    return {"solution": solution, "metrics": metrics}
                else:
                    print(f"No solution found. Status: {self.solver.StatusName(status)}")
                    return None
        else:
            raise ValueError(f"Unknown optimization strategy: {strategy}")

    def solve_with_constraint_relaxation(self):
        """
        Solves the model with progressive constraint relaxation for enhanced restrictions.
        Attempts to find a solution by progressively relaxing constraints if no feasible solution exists.
        """
        print("--- Solving with Enhanced Constraint Relaxation ---")
        
        # Determine which relaxation config to use (prioritize weekend, then consecutive days)
        relaxation_config = None
        relaxation_type = "unknown"
        
        if (self.config.restrictions.weekend_work.enabled and
            hasattr(self.config.restrictions.weekend_work, 'constraint_relaxation') and
            self.config.restrictions.weekend_work.constraint_relaxation and
            self.config.restrictions.weekend_work.constraint_relaxation.enabled):
            relaxation_config = self.config.restrictions.weekend_work.constraint_relaxation
            relaxation_type = "weekend"
            print("  Using weekend restriction relaxation configuration")
        elif (self.config.restrictions.consecutive_days.enabled and
              hasattr(self.config.restrictions.consecutive_days, 'constraint_relaxation') and
              self.config.restrictions.consecutive_days.constraint_relaxation and
              self.config.restrictions.consecutive_days.constraint_relaxation.enabled):
            relaxation_config = self.config.restrictions.consecutive_days.constraint_relaxation
            relaxation_type = "consecutive_days"
            print("  Using consecutive days restriction relaxation configuration")
        
        if not relaxation_config:
            print("  Error: No valid relaxation configuration found")
            return None
        
        max_attempts = relaxation_config.max_relaxation_attempts
        print(f"  Relaxation type: {relaxation_type}, max attempts: {max_attempts}")
        
        for attempt in range(max_attempts):
            print(f"\nAttempt {attempt + 1}/{max_attempts}")
            
            # Reset model for each attempt
            self.model = cp_model.CpModel()
            self.solver = cp_model.CpSolver()
            self.shifts = {}
            self.all_understaffing_vars = []
            self.all_overstaffing_vars = []
            max_possible_staff = len(self.data.agents)
            self.max_overstaffing_var = self.model.NewIntVar(0, max_possible_staff, 'max_overstaffing')
            self.min_overstaffing_var = self.model.NewIntVar(0, max_possible_staff, 'min_overstaffing')
            
            # Define variables and constraints
            self._define_variables()
            self._add_hard_constraints()
            
            # Update objective function with enhanced penalties
            self._update_objective_with_enhanced_penalties(attempt)
            
            # Set solver timeout
            self.solver.parameters.max_time_in_seconds = self.config.optimization.solver_timeout_seconds
            status = self.solver.Solve(self.model)
            
            if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                print(f"Solution found on attempt {attempt + 1}. Status: {self.solver.StatusName(status)}")
                solution = self._extract_solution()
                metrics = self._calculate_metrics()
                metrics['optimization_strategy'] = f'Enhanced{relaxation_type.title()}WithRelaxation'
                metrics['relaxation_attempt'] = attempt + 1
                metrics['relaxation_type'] = relaxation_type
                
                # Calculate constraint violations based on relaxation type
                if relaxation_type == "weekend":
                    metrics['constraint_violations'] = self._calculate_enhanced_weekend_violations()
                elif relaxation_type == "consecutive_days":
                    metrics['constraint_violations'] = self._calculate_enhanced_consecutive_days_violations()
                
                return {"solution": solution, "metrics": metrics}
            else:
                print(f"No solution found on attempt {attempt + 1}. Status: {self.solver.StatusName(status)}")
                if attempt < max_attempts - 1:
                    print("Proceeding to next relaxation level...")
        
        print(f"No solution found after {max_attempts} relaxation attempts.")
        return None
    
    def _update_objective_with_enhanced_penalties(self, relaxation_attempt):
        """
        Updates the objective function to include enhanced weekend restriction penalties
        with progressive relaxation based on the current attempt.
        """
        relaxation_config = self.config.restrictions.weekend_work.constraint_relaxation
        
        # Base objective terms (understaffing and overstaffing)
        understaffing_cost = 100
        overstaffing_cost = int(self.config.optimization.overstaffing_penalty * 100)
        
        objective_terms = [
            sum(var * understaffing_cost for var in self.all_understaffing_vars),
            sum(var * overstaffing_cost for var in self.all_overstaffing_vars)
        ]
        
        # Add weekend violation penalties if they exist
        if hasattr(self, 'weekend_violation_penalty_terms') and self.weekend_violation_penalty_terms:
            # Apply relaxation factor based on attempt
            relaxation_factor = 1.0 - (relaxation_attempt * relaxation_config.relaxation_step_size)
            relaxation_factor = max(relaxation_factor, relaxation_config.min_penalty_weight)
            
            print(f"  Applying weekend violation penalties with relaxation factor: {relaxation_factor:.2f}")
            
            for penalty_term in self.weekend_violation_penalty_terms:
                objective_terms.append(penalty_term * relaxation_factor)
        
        # Add consecutive days violation penalties if they exist
        if hasattr(self, 'consecutive_violation_penalty_terms') and self.consecutive_violation_penalty_terms:
            # Apply relaxation factor based on attempt (use same factor as weekend)
            relaxation_factor = 1.0 - (relaxation_attempt * relaxation_config.relaxation_step_size)
            relaxation_factor = max(relaxation_factor, relaxation_config.min_penalty_weight)
            
            print(f"  Applying consecutive days violation penalties with relaxation factor: {relaxation_factor:.2f}")
            
            for penalty_term in self.consecutive_violation_penalty_terms:
                objective_terms.append(penalty_term * relaxation_factor)
        
        # Add weekend distribution balancing penalty if it exists
        if hasattr(self, 'weekend_distribution_penalty'):
            distribution_weight = 5.0 * (1.0 - relaxation_attempt * 0.1)  # Gradually reduce importance
            distribution_weight = max(distribution_weight, 1.0)
            objective_terms.append(self.weekend_distribution_penalty * distribution_weight)
        
        # Add consecutive days distribution balancing penalty if it exists
        if hasattr(self, 'consecutive_distribution_penalty'):
            distribution_weight = 3.0 * (1.0 - relaxation_attempt * 0.1)  # Gradually reduce importance
            distribution_weight = max(distribution_weight, 1.0)
            objective_terms.append(self.consecutive_distribution_penalty * distribution_weight)
        
        # Set the combined objective
        self.model.Minimize(sum(objective_terms))
        print(f"  Objective function updated with {len(objective_terms)} terms")
    
    def _calculate_enhanced_weekend_violations(self):
        """
        Calculates and returns detailed information about weekend restriction violations.
        """
        violations = {}
        
        if not hasattr(self, 'agent_weekend_violations'):
            return violations
        
        total_violations = 0
        for agent, violation_var in self.agent_weekend_violations.items():
            violation_count = self.solver.Value(violation_var)
            if violation_count > 0:
                violations[agent] = violation_count
                total_violations += violation_count
        
        return {
            'agent_violations': violations,
            'total_violations': total_violations,
            'violation_rate': len(violations) / len(self.data.agents) if self.data.agents else 0
        }
    
    def _calculate_enhanced_consecutive_days_violations(self):
        """
        Calculates and returns detailed information about consecutive days restriction violations.
        """
        violations = {}
        
        if not hasattr(self, 'agent_consecutive_violations'):
            return violations
        
        total_work_violations = 0
        total_off_violations = 0
        
        for agent, violation_vars in self.agent_consecutive_violations.items():
            work_violation_count = self.solver.Value(violation_vars['work_violation'])
            off_violation_count = self.solver.Value(violation_vars['off_violation'])
            
            if work_violation_count > 0 or off_violation_count > 0:
                violations[agent] = {
                    'work_violations': work_violation_count,
                    'off_violations': off_violation_count,
                    'total_violations': work_violation_count + off_violation_count
                }
                total_work_violations += work_violation_count
                total_off_violations += off_violation_count
        
        return {
            'agent_violations': violations,
            'total_work_violations': total_work_violations,
            'total_off_violations': total_off_violations,
            'total_violations': total_work_violations + total_off_violations,
            'violation_rate': len(violations) / len(self.data.agents) if self.data.agents else 0
        }

    def solve_with_coverage_priority(self):
        """
        Solves the model in two stages to prioritize full coverage first, then schedule smoothness.
        
        Stage 1: Find the minimum possible understaffing.
        Stage 2: Lock in that minimum understaffing and minimize the overstaffing variance (smoothness).
        """
        self._define_variables()
        self._add_hard_constraints() # This already defines the staffing variables

        print("--- Stage 1: Finding Best Possible Coverage ---")
        
        # In Stage 1, we ONLY care about minimizing understaffing.
        self.model.Minimize(sum(self.all_understaffing_vars))
        
        # Set a shorter timeout for this first stage
        self.solver.parameters.max_time_in_seconds = self.config.optimization.solver_timeout_seconds / 2
        status_stage1 = self.solver.Solve(self.model)

        if status_stage1 not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            print("No solution found even when only focusing on coverage. The demand is likely impossible to meet with the given constraints.")
            return None

        min_possible_understaffing = self.solver.ObjectiveValue()
        print(f"Best possible understaffing level found: {min_possible_understaffing} total intervals short.")

        # --- Stage 2: Lock in Best Coverage and Optimize for Smoothness & Cost ---
        print("\n--- Stage 2: Optimizing for Smoothness and Cost ---")

        # Add a NEW HARD CONSTRAINT: The total understaffing must be exactly what we found in Stage 1.
        self.model.Add(sum(self.all_understaffing_vars) == int(min_possible_understaffing))

        # Now, define the Stage 2 objective function based on config
        overstaffing_cost = int(self.config.optimization.overstaffing_penalty * 100)
        smoothing_cost = int(self.config.optimization.smoothing_penalty_weight * 100)

        # The new objective combines cost (total overstaffing) and smoothness (range of overstaffing)
        stage2_objective_terms = [
            # Penalize total overstaffing to reduce cost
            sum(v * overstaffing_cost for v in self.all_overstaffing_vars),
            # Penalize the difference between the highest and lowest staffed intervals
            (self.max_overstaffing_var - self.min_overstaffing_var) * smoothing_cost
        ]
        
        self.model.Minimize(sum(stage2_objective_terms))

        # Solve again with the new objective and constraints
        self.solver.parameters.max_time_in_seconds = self.config.optimization.solver_timeout_seconds / 2
        status_stage2 = self.solver.Solve(self.model)

        if status_stage2 in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            print(f"Stage 2 solution found. Status: {self.solver.StatusName(status_stage2)}")
            solution = self._extract_solution()
            metrics = self._calculate_metrics()
            # Add a note about the strategy to the metrics
            metrics['optimization_strategy'] = 'PrioritizeCoverageThenSmooth'
            return {"solution": solution, "metrics": metrics}
        else:
            print(f"No solution found in Stage 2. Status: {self.solver.StatusName(status_stage2)}")
            return None

    def _extract_solution(self):
        """
        Extracts the solution from the solver and formats it into the OptimizedSchedule data model.
        """
        assigned_schedule = []
        for agent in self.data.agents:
            for day in self.data.days:
                for shift_id, shift_obj in self._shift_id_to_object.items():
                    if self.solver.BooleanValue(self.shifts[(agent, day, shift_id)]):
                        # Convert minutes to HH:MM format, handling overnight times
                        start_hour = shift_obj.start_time_minutes // 60
                        start_minute = shift_obj.start_time_minutes % 60
                        end_hour = shift_obj.end_time_minutes // 60
                        end_minute = shift_obj.end_time_minutes % 60
                        
                        # Normalize times that exceed 24 hours (overnight shifts)
                        if start_hour >= 24:
                            start_hour = start_hour % 24
                        if end_hour >= 24:
                            end_hour = end_hour % 24

                        start_time_str = f"{start_hour:02d}:{start_minute:02d}"
                        end_time_str = f"{end_hour:02d}:{end_minute:02d}"

                        assigned_schedule.append({
                            "DayOfWeek": day,
                            "StartTime": start_time_str,
                            "EndTime": end_time_str,
                            "Assignment": agent
                        })
        return assigned_schedule

    def _calculate_metrics(self):
        """
        Calculates performance metrics from the solved model.
        """
        total_understaffing = sum(self.solver.Value(v) for v in self.all_understaffing_vars)
        total_overstaffing = sum(self.solver.Value(v) for v in self.all_overstaffing_vars)
        
        metrics = {
            'total_understaffing': total_understaffing,
            'total_overstaffing': total_overstaffing,
            'objective_value': self.solver.ObjectiveValue(),
            'restriction_compliance': self._calculate_restriction_compliance()
        }
        return metrics

    def _calculate_restriction_compliance(self):
        """
        Calculates compliance metrics for scheduling restrictions.
        """
        compliance = {}
        
        # Calculate work days per week compliance
        if self.config.restrictions.work_days_per_week.enabled:
            compliance['work_days_per_week'] = self._calculate_work_days_compliance()
        
        # Calculate consecutive days compliance
        if self.config.restrictions.consecutive_days.enabled:
            compliance['consecutive_days'] = self._calculate_consecutive_days_compliance()
        
        # Calculate weekend work compliance
        if self.config.restrictions.weekend_work.enabled:
            compliance['weekend_work'] = self._calculate_weekend_work_compliance()
        
        # Calculate consistent shift pattern compliance
        if self.config.restrictions.consistent_shift_pattern.enabled:
            compliance['consistent_shift_pattern'] = self._calculate_consistent_shift_pattern_compliance()
        
        return compliance

    def _calculate_work_days_compliance(self):
        """
        Calculates compliance with work days per week restriction.
        """
        restriction = self.config.restrictions.work_days_per_week
        agent_compliance = {}
        total_compliant = 0
        
        for agent in self.data.agents:
            days_worked = 0
            for day in self.data.days:
                for shift in self.data.shifts:
                    if self.solver.BooleanValue(self.shifts[(agent, day, shift.id)]):
                        days_worked += 1
                        break  # Only count the day once, regardless of number of shifts
            
            is_compliant = restriction.min_days <= days_worked <= restriction.max_days
            agent_compliance[agent] = {
                'days_worked': days_worked,
                'compliant': is_compliant,
                'target_min': restriction.min_days,
                'target_max': restriction.max_days
            }
            
            if is_compliant:
                total_compliant += 1
        
        return {
            'agents': agent_compliance,
            'compliance_rate': total_compliant / len(self.data.agents) if self.data.agents else 0,
            'total_compliant': total_compliant,
            'total_agents': len(self.data.agents)
        }

    def _calculate_consecutive_days_compliance(self):
        """
        Calculates compliance with consecutive days restriction.
        """
        # Placeholder for consecutive days compliance calculation
        return {'compliance_rate': 1.0, 'violations': 0}

    def _calculate_weekend_work_compliance(self):
        """
        Calculates compliance with simplified weekend work restriction.
        """
        restriction = self.config.restrictions.weekend_work
        weekend_days = restriction.weekend_days
        available_weekend_days = [day for day in self.data.days if day in weekend_days]
        
        if not available_weekend_days:
            return {'compliance_rate': 1.0, 'violations': 0, 'agent_details': {}}
        
        agent_compliance = {}
        total_compliant = 0
        total_violations = 0
        
        for agent in self.data.agents:
            # Count weekend days worked
            weekend_days_worked = 0
            for day in available_weekend_days:
                for shift in self.data.shifts:
                    if self.solver.BooleanValue(self.shifts[(agent, day, shift.id)]):
                        weekend_days_worked += 1
                        break  # Only count the day once
            
            # Determine compliance based on weekend pattern
            is_compliant = True
            violation_count = 0
            
            if restriction.weekend_pattern == "full_weekend":
                # Must work both days if working weekends, or no days
                if weekend_days_worked > 0 and weekend_days_worked < len(available_weekend_days):
                    is_compliant = False
                    violation_count = 1
            elif restriction.weekend_pattern == "partial_weekend":
                # Can work at most 1 weekend day
                if weekend_days_worked > 1:
                    is_compliant = False
                    violation_count = weekend_days_worked - 1
            elif restriction.weekend_pattern == "split_consecutive":
                # Should not work any weekend days in 5-day schedule
                if weekend_days_worked > 0:
                    is_compliant = False
                    violation_count = weekend_days_worked
            
            agent_compliance[agent] = {
                'weekend_days_worked': weekend_days_worked,
                'weekend_pattern': restriction.weekend_pattern,
                'compliant': is_compliant,
                'violation_count': violation_count,
                'has_emergency_override': restriction.allow_emergency_override
            }
            
            if is_compliant:
                total_compliant += 1
            else:
                total_violations += violation_count
        
        return {
            'agents': agent_compliance,
            'compliance_rate': total_compliant / len(self.data.agents) if self.data.agents else 0,
            'total_compliant': total_compliant,
            'total_agents': len(self.data.agents),
            'total_violations': total_violations,
            'weekend_pattern': restriction.weekend_pattern
        }

    def _calculate_consistent_shift_pattern_compliance(self):
        """
        Calculates compliance with consistent shift pattern restriction.
        """
        agent_compliance = {}
        total_compliant = 0
        total_violations = 0
        
        for agent in self.data.agents:
            # Get all shifts worked by this agent
            agent_shifts = {}
            for day in self.data.days:
                for shift in self.data.shifts:
                    if self.solver.BooleanValue(self.shifts[(agent, day, shift.id)]):
                        agent_shifts[day] = {
                            'shift_id': shift.id,
                            'start_time': shift.start_time_minutes,
                            'end_time': shift.end_time_minutes
                        }
            
            # Check if agent has consistent shift pattern
            is_compliant = True
            violations = []
            
            if len(agent_shifts) > 1:  # Only check if agent works multiple days
                # Get the first shift pattern as reference
                first_day = list(agent_shifts.keys())[0]
                reference_pattern = agent_shifts[first_day]
                
                # Check all other days against the reference
                for day, shift_info in agent_shifts.items():
                    if day != first_day:
                        if (shift_info['start_time'] != reference_pattern['start_time'] or
                            shift_info['end_time'] != reference_pattern['end_time']):
                            is_compliant = False
                            violations.append({
                                'day': day,
                                'expected_start': reference_pattern['start_time'],
                                'actual_start': shift_info['start_time'],
                                'expected_end': reference_pattern['end_time'],
                                'actual_end': shift_info['end_time']
                            })
            
            agent_compliance[agent] = {
                'compliant': is_compliant,
                'days_worked': len(agent_shifts),
                'violations': violations,
                'shift_pattern': agent_shifts
            }
            
            if is_compliant:
                total_compliant += 1
            else:
                total_violations += len(violations)
        
        return {
            'agents': agent_compliance,
            'compliance_rate': total_compliant / len(self.data.agents) if self.data.agents else 0,
            'total_compliant': total_compliant,
            'total_agents': len(self.data.agents),
            'total_violations': total_violations
        }

if __name__ == '__main__':
    # Example usage (for testing purposes)
    print("Initializing SchedulingSolver with sample data and config...")
    
    # Sample data for demonstration
    sample_agents = ['AgentA', 'AgentB', 'AgentC']
    sample_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    sample_shifts = [
        Shift('Morning', 8 * 60, 16 * 60),  # 8 AM to 4 PM (8 hours)
        Shift('Afternoon', 14 * 60, 22 * 60), # 2 PM to 10 PM (8 hours)
    ]
    sample_agent_day_off_patterns = {
        'AgentA': ['Saturday', 'Sunday'],
        'AgentB': ['Sunday'],
        'AgentC': ['Saturday']
    }
    sample_time_intervals = list(range(0, 24 * 60, 15))
    sample_demand_per_interval = {
        day: {interval: 1 for interval in sample_time_intervals} for day in sample_days
    }

    sample_solver_data = SolverData(
        agents=sample_agents,
        days=sample_days,
        shifts=sample_shifts,
        agent_day_off_patterns=sample_agent_day_off_patterns,
        time_intervals=sample_time_intervals,
        demand_per_interval=sample_demand_per_interval
    )

    # Sample config for demonstration
    sample_config_obj = SchedulingConfig(
        constants=ConstantsConfig(
            shift_length=480,
            max_shifts_per_day=1,
            min_staff_per_shift=1,
            operational_start_time_minutes=6 * 60,
            operational_end_time_minutes=22 * 60,
            min_staff_per_interval=1,
        ),
        pattern_distribution=PatternDistributionConfig(
            use_dynamic_weights=False,
            default_pattern_weights={"morning": 0.3, "afternoon": 0.4, "night": 0.3},
        ),
        demand_analysis=DemandAnalysisConfig(
            forecast_horizon_days=7,
            demand_smoothing_factor=0.5,
        ),
        shift_scoring=ShiftScoringConfig(
            preference_score_weight=0.5,
            cost_score_weight=0.5,
        ),
        optimization=OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=300,
            objective_function="minimize_understaffing",
        ),
        additional_parameters={"notes": "Example usage config"}
    )

    solver = SchedulingSolver(sample_solver_data, sample_config_obj)
    print("Solving model...")
    solution = solver.solve()

    if solution:
        print("\n--- Optimized Schedule ---")
        for assignment in solution:
            print(assignment)
    else:
        print("\nNo schedule could be generated.")