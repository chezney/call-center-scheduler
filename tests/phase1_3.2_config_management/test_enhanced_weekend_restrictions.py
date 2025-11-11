#!/usr/bin/env python3
"""
Unit tests for Enhanced Weekend Restriction configuration models.

This module tests the new enhanced weekend restriction features including:
- AgentWeekendOverride model validation
- Enhanced WeekendRestriction model with new fields
- Enhanced ConsecutiveDaysRestriction model
- ConstraintRelaxationConfig model
- Integration with existing configuration system

Tests ensure backward compatibility and proper validation of all new features.
"""

import pytest
import sys
import os
from datetime import datetime

# Add rebuild_src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'rebuild_src'))

from config_models import (
    AgentWeekendOverride,
    WeekendRestriction,
    ConsecutiveDaysRestriction,
    ConstraintRelaxationConfig,
    OptimizationConfig,
    SchedulingRestrictions,
    SchedulingConfig,
    ConstantsConfig,
    PatternDistributionConfig,
    DemandAnalysisConfig,
    ShiftScoringConfig,
    FTEConfig,
    TeamConfig
)
from pydantic import ValidationError


class TestAgentWeekendOverride:
    """Test cases for AgentWeekendOverride model."""
    
    def test_basic_override_creation(self):
        """Test creating a basic agent weekend override."""
        override = AgentWeekendOverride(
            agent_id="AGENT001",
            override_weekend_limit=True,
            notes="Medical accommodation"
        )
        
        assert override.agent_id == "AGENT001"
        assert override.override_weekend_limit is True
        assert override.override_consecutive_days is False
        assert override.max_weekend_days_override is None
        assert override.notes == "Medical accommodation"
        assert override.effective_date is None
        assert override.expiry_date is None
    
    def test_override_with_custom_limit(self):
        """Test override with custom weekend day limit."""
        override = AgentWeekendOverride(
            agent_id="AGENT002",
            override_weekend_limit=True,
            max_weekend_days_override=2
        )
        
        assert override.max_weekend_days_override == 2
    
    def test_override_with_dates(self):
        """Test override with effective and expiry dates."""
        override = AgentWeekendOverride(
            agent_id="AGENT003",
            override_weekend_limit=True,
            effective_date="2025-01-15",
            expiry_date="2025-03-15",
            notes="Temporary coverage need"
        )
        
        assert override.effective_date == "2025-01-15"
        assert override.expiry_date == "2025-03-15"
    
    def test_consecutive_days_override(self):
        """Test consecutive days override functionality."""
        override = AgentWeekendOverride(
            agent_id="AGENT004",
            override_consecutive_days=True,
            notes="Special project requirements"
        )
        
        assert override.override_consecutive_days is True
    
    def test_invalid_date_format(self):
        """Test validation error for invalid date format."""
        with pytest.raises(ValidationError) as exc_info:
            AgentWeekendOverride(
                agent_id="AGENT005",
                effective_date="invalid-date"
            )
        
        assert "Date must be in YYYY-MM-DD format" in str(exc_info.value)
    
    def test_expiry_before_effective_date(self):
        """Test validation error when expiry date is before effective date."""
        with pytest.raises(ValidationError) as exc_info:
            AgentWeekendOverride(
                agent_id="AGENT006",
                effective_date="2025-03-01",
                expiry_date="2025-02-01"
            )
        
        assert "Expiry date must be after effective date" in str(exc_info.value)
    
    def test_invalid_max_weekend_days_override(self):
        """Test validation for invalid max weekend days override."""
        with pytest.raises(ValidationError):
            AgentWeekendOverride(
                agent_id="AGENT007",
                max_weekend_days_override=3  # Should be <= 2
            )
        
        with pytest.raises(ValidationError):
            AgentWeekendOverride(
                agent_id="AGENT008",
                max_weekend_days_override=-1  # Should be >= 0
            )


class TestEnhancedWeekendRestriction:
    """Test cases for enhanced WeekendRestriction model."""
    
    def test_backward_compatibility(self):
        """Test that existing WeekendRestriction configurations still work."""
        # Test basic configuration that would exist in legacy systems
        restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            weekend_days=["Saturday", "Sunday"]
        )
        
        assert restriction.enabled is True
        assert restriction.max_weekend_days == 1
        assert restriction.weekend_days == ["Saturday", "Sunday"]
        
        # Verify new fields have proper defaults
        assert restriction.allow_coverage_override is False
        assert restriction.distribute_by_demand is False
        assert restriction.require_consecutive_days_off is False
        assert restriction.enable_distribution_balancing is False
        assert restriction.log_violations is True
        assert restriction.violation_penalty_weight == 10.0
        assert len(restriction.agent_overrides) == 0
    
    def test_enhanced_features_enabled(self):
        """Test creating restriction with enhanced features enabled."""
        restriction = WeekendRestriction(
            enabled=True,
            max_weekend_days=1,
            allow_coverage_override=True,
            distribute_by_demand=True,
            require_consecutive_days_off=True,
            enable_distribution_balancing=True,
            violation_penalty_weight=15.0
        )
        
        assert restriction.allow_coverage_override is True
        assert restriction.distribute_by_demand is True
        assert restriction.require_consecutive_days_off is True
        assert restriction.enable_distribution_balancing is True
        assert restriction.violation_penalty_weight == 15.0
    
    def test_with_agent_overrides(self):
        """Test weekend restriction with agent overrides."""
        agent_override = AgentWeekendOverride(
            agent_id="AGENT001",
            override_weekend_limit=True,
            max_weekend_days_override=2
        )
        
        restriction = WeekendRestriction(
            enabled=True,
            agent_overrides={"AGENT001": agent_override}
        )
        
        assert len(restriction.agent_overrides) == 1
        assert "AGENT001" in restriction.agent_overrides
        assert restriction.agent_overrides["AGENT001"].override_weekend_limit is True
    
    def test_multiple_agent_overrides(self):
        """Test weekend restriction with multiple agent overrides."""
        overrides = {
            "AGENT001": AgentWeekendOverride(
                agent_id="AGENT001",
                override_weekend_limit=True,
                max_weekend_days_override=2
            ),
            "AGENT002": AgentWeekendOverride(
                agent_id="AGENT002",
                override_consecutive_days=True
            )
        }
        
        restriction = WeekendRestriction(
            enabled=True,
            agent_overrides=overrides
        )
        
        assert len(restriction.agent_overrides) == 2
        assert restriction.agent_overrides["AGENT001"].override_weekend_limit is True
        assert restriction.agent_overrides["AGENT002"].override_consecutive_days is True
    
    def test_violation_penalty_validation(self):
        """Test validation of violation penalty weight."""
        # Valid penalty weight
        restriction = WeekendRestriction(violation_penalty_weight=5.0)
        assert restriction.violation_penalty_weight == 5.0
        
        # Invalid negative penalty weight
        with pytest.raises(ValidationError):
            WeekendRestriction(violation_penalty_weight=-1.0)


class TestEnhancedConsecutiveDaysRestriction:
    """Test cases for enhanced ConsecutiveDaysRestriction model."""
    
    def test_backward_compatibility(self):
        """Test that existing ConsecutiveDaysRestriction configurations still work."""
        restriction = ConsecutiveDaysRestriction(
            enabled=True,
            max_consecutive_work_days=5,
            min_consecutive_days_off=2
        )
        
        assert restriction.enabled is True
        assert restriction.max_consecutive_work_days == 5
        assert restriction.min_consecutive_days_off == 2
        
        # Verify new field has proper default
        assert restriction.allow_coverage_override is False
    
    def test_enhanced_features(self):
        """Test enhanced consecutive days restriction with coverage override."""
        restriction = ConsecutiveDaysRestriction(
            enabled=True,
            max_consecutive_work_days=6,
            min_consecutive_days_off=1,
            allow_coverage_override=True
        )
        
        assert restriction.allow_coverage_override is True
    
    def test_validation_constraints(self):
        """Test validation constraints for consecutive days restriction."""
        # Valid configuration
        restriction = ConsecutiveDaysRestriction(
            max_consecutive_work_days=7,
            min_consecutive_days_off=1
        )
        assert restriction.max_consecutive_work_days == 7
        assert restriction.min_consecutive_days_off == 1
        
        # Test boundary values
        with pytest.raises(ValidationError):
            ConsecutiveDaysRestriction(max_consecutive_work_days=0)  # Should be >= 1
        
        with pytest.raises(ValidationError):
            ConsecutiveDaysRestriction(max_consecutive_work_days=8)  # Should be <= 7
        
        with pytest.raises(ValidationError):
            ConsecutiveDaysRestriction(min_consecutive_days_off=0)  # Should be >= 1
        
        with pytest.raises(ValidationError):
            ConsecutiveDaysRestriction(min_consecutive_days_off=8)  # Should be <= 7


class TestConstraintRelaxationConfig:
    """Test cases for ConstraintRelaxationConfig model."""
    
    def test_default_configuration(self):
        """Test default constraint relaxation configuration."""
        config = ConstraintRelaxationConfig()
        
        assert config.enabled is True
        assert config.relaxation_priority == ["consecutive_days", "weekend_work", "shift_patterns", "work_days_per_week"]
        assert config.max_relaxation_attempts == 3
        assert config.relaxation_penalty_multiplier == 100.0
        assert config.log_relaxations is True
    
    def test_custom_configuration(self):
        """Test custom constraint relaxation configuration."""
        config = ConstraintRelaxationConfig(
            enabled=False,
            relaxation_priority=["weekend_work", "consecutive_days"],
            max_relaxation_attempts=5,
            relaxation_penalty_multiplier=200.0,
            log_relaxations=False
        )
        
        assert config.enabled is False
        assert config.relaxation_priority == ["weekend_work", "consecutive_days"]
        assert config.max_relaxation_attempts == 5
        assert config.relaxation_penalty_multiplier == 200.0
        assert config.log_relaxations is False
    
    def test_invalid_constraint_type(self):
        """Test validation error for invalid constraint type in priority list."""
        with pytest.raises(ValidationError) as exc_info:
            ConstraintRelaxationConfig(
                relaxation_priority=["invalid_constraint"]
            )
        
        assert "Invalid constraint type 'invalid_constraint'" in str(exc_info.value)
    
    def test_valid_constraint_types(self):
        """Test all valid constraint types in relaxation priority."""
        valid_constraints = ["consecutive_days", "weekend_work", "shift_patterns", "work_days_per_week", "consistent_shift_pattern"]
        
        config = ConstraintRelaxationConfig(
            relaxation_priority=valid_constraints
        )
        
        assert config.relaxation_priority == valid_constraints
    
    def test_validation_constraints(self):
        """Test validation constraints for configuration parameters."""
        # Valid configuration
        config = ConstraintRelaxationConfig(
            max_relaxation_attempts=1,
            relaxation_penalty_multiplier=1.0
        )
        assert config.max_relaxation_attempts == 1
        assert config.relaxation_penalty_multiplier == 1.0
        
        # Test boundary values
        with pytest.raises(ValidationError):
            ConstraintRelaxationConfig(max_relaxation_attempts=0)  # Should be >= 1
        
        with pytest.raises(ValidationError):
            ConstraintRelaxationConfig(max_relaxation_attempts=11)  # Should be <= 10
        
        with pytest.raises(ValidationError):
            ConstraintRelaxationConfig(relaxation_penalty_multiplier=0.5)  # Should be >= 1.0


class TestOptimizationConfigIntegration:
    """Test cases for OptimizationConfig integration with constraint relaxation."""
    
    def test_optimization_config_with_constraint_relaxation(self):
        """Test OptimizationConfig with constraint relaxation configuration."""
        relaxation_config = ConstraintRelaxationConfig(
            enabled=True,
            max_relaxation_attempts=5
        )
        
        opt_config = OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=300,
            objective_function="minimize_cost",
            constraint_relaxation=relaxation_config
        )
        
        assert opt_config.constraint_relaxation is not None
        assert opt_config.constraint_relaxation.enabled is True
        assert opt_config.constraint_relaxation.max_relaxation_attempts == 5
    
    def test_optimization_config_without_constraint_relaxation(self):
        """Test OptimizationConfig without constraint relaxation (backward compatibility)."""
        opt_config = OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=300,
            objective_function="minimize_cost"
        )
        
        assert opt_config.constraint_relaxation is None


class TestSchedulingRestrictionsIntegration:
    """Test cases for SchedulingRestrictions integration with enhanced models."""
    
    def test_enhanced_restrictions_integration(self):
        """Test SchedulingRestrictions with enhanced weekend and consecutive day restrictions."""
        # Create enhanced weekend restriction
        weekend_restriction = WeekendRestriction(
            enabled=True,
            allow_coverage_override=True,
            distribute_by_demand=True
        )
        
        # Create enhanced consecutive days restriction
        consecutive_restriction = ConsecutiveDaysRestriction(
            enabled=True,
            allow_coverage_override=True
        )
        
        restrictions = SchedulingRestrictions(
            weekend_work=weekend_restriction,
            consecutive_days=consecutive_restriction
        )
        
        # Verify enhanced features are preserved
        assert restrictions.weekend_work.allow_coverage_override is True
        assert restrictions.weekend_work.distribute_by_demand is True
        assert restrictions.consecutive_days.allow_coverage_override is True
        
        # Test get_enabled_restrictions method
        enabled_restrictions = restrictions.get_enabled_restrictions()
        assert len(enabled_restrictions) == 3  # work_days_per_week (default enabled), weekend_work and consecutive_days enabled
        
        # Verify types
        weekend_found = False
        consecutive_found = False
        for restriction in enabled_restrictions:
            if restriction.type == "weekend_work":
                weekend_found = True
                assert hasattr(restriction, 'allow_coverage_override')
            elif restriction.type == "consecutive_days":
                consecutive_found = True
                assert hasattr(restriction, 'allow_coverage_override')
        
        assert weekend_found and consecutive_found
    
    def test_backward_compatibility_with_existing_restrictions(self):
        """Test that existing restriction configurations still work."""
        restrictions = SchedulingRestrictions()
        
        # Verify defaults are maintained
        assert restrictions.weekend_work.enabled is False
        assert restrictions.consecutive_days.enabled is False
        assert restrictions.work_days_per_week.enabled is True  # This one defaults to enabled
        
        # Verify enhanced fields have proper defaults
        assert restrictions.weekend_work.allow_coverage_override is False
        assert restrictions.consecutive_days.allow_coverage_override is False


class TestFullConfigurationIntegration:
    """Test cases for full configuration integration with enhanced weekend restrictions."""
    
    def test_complete_scheduling_config_with_enhanced_features(self):
        """Test complete SchedulingConfig with enhanced weekend restrictions."""
        # Create enhanced weekend restriction with agent overrides
        agent_override = AgentWeekendOverride(
            agent_id="AGENT001",
            override_weekend_limit=True,
            max_weekend_days_override=2,
            notes="Senior agent - can handle extra weekend coverage"
        )
        
        weekend_restriction = WeekendRestriction(
            enabled=True,
            allow_coverage_override=True,
            distribute_by_demand=True,
            require_consecutive_days_off=True,
            agent_overrides={"AGENT001": agent_override}
        )
        
        consecutive_restriction = ConsecutiveDaysRestriction(
            enabled=True,
            allow_coverage_override=True
        )
        
        restrictions = SchedulingRestrictions(
            weekend_work=weekend_restriction,
            consecutive_days=consecutive_restriction
        )
        
        # Create constraint relaxation config
        relaxation_config = ConstraintRelaxationConfig(
            enabled=True,
            relaxation_priority=["consecutive_days", "weekend_work"]
        )
        
        optimization_config = OptimizationConfig(
            iterations=100,
            solver_timeout_seconds=300,
            objective_function="minimize_cost",
            constraint_relaxation=relaxation_config
        )
        
        # Create complete configuration
        config = SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=360,
                operational_end_time_minutes=1320,
                min_staff_per_interval=1
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=True,
                default_pattern_weights={"morning": 1.0, "evening": 1.0}
            ),
            demand_analysis=DemandAnalysisConfig(
                forecast_horizon_days=7,
                demand_smoothing_factor=0.3
            ),
            shift_scoring=ShiftScoringConfig(
                preference_score_weight=1.0,
                cost_score_weight=1.0
            ),
            optimization=optimization_config,
            fte=FTEConfig(total_fte=10),
            team=TeamConfig(team_size=5),
            restrictions=restrictions
        )
        
        # Verify the complete configuration works
        assert config.restrictions.weekend_work.enabled is True
        assert config.restrictions.weekend_work.allow_coverage_override is True
        assert len(config.restrictions.weekend_work.agent_overrides) == 1
        assert config.restrictions.consecutive_days.allow_coverage_override is True
        assert config.optimization.constraint_relaxation.enabled is True
        
        # Verify agent override is accessible
        agent_override_from_config = config.restrictions.weekend_work.agent_overrides["AGENT001"]
        assert agent_override_from_config.override_weekend_limit is True
        assert agent_override_from_config.max_weekend_days_override == 2


if __name__ == "__main__":
    # Run tests if executed directly
    pytest.main([__file__, "-v"])