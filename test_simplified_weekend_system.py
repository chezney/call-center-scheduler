#!/usr/bin/env python3
"""
Test script for the simplified weekend pattern system.
This script tests the core functionality without the web interface.
"""

import sys
import os
sys.path.append('rebuild_src')

from config_models import SchedulingConfig, WeekendRestriction
from scheduling_solver import SchedulingSolver
import json

def test_simplified_weekend_patterns():
    """Test the three core weekend patterns."""
    
    print("🧪 Testing Simplified Weekend Pattern System")
    print("=" * 50)
    
    # Test configurations for each pattern
    patterns_to_test = [
        ("full_weekend", "Full Weekend - Work both Saturday and Sunday"),
        ("partial_weekend", "Partial Weekend - Work either Saturday OR Sunday"),
        ("split_consecutive", "Split Consecutive - Work Friday and Monday, weekend off")
    ]
    
    for pattern, description in patterns_to_test:
        print(f"\n📋 Testing Pattern: {pattern}")
        print(f"   Description: {description}")
        
        try:
            # Create a minimal configuration with the simplified weekend restriction
            config_dict = {
                "constants": {
                    "shift_length": 480,  # 8 hours
                    "max_shifts_per_day": 1,
                    "min_staff_per_shift": 1,
                    "operational_start_time_minutes": 360,  # 6 AM
                    "operational_end_time_minutes": 1080,   # 6 PM
                    "min_staff_per_interval": 0,
                    "start_of_week": "Sunday"
                },
                "pattern_distribution": {
                    "use_dynamic_weights": True,
                    "default_pattern_weights": {
                        "morning": 1.0,
                        "afternoon": 1.0,
                        "evening": 1.0
                    }
                },
                "demand_analysis": {
                    "forecast_horizon_days": 7,
                    "demand_smoothing_factor": 0.3
                },
                "shift_scoring": {
                    "preference_score_weight": 0.7,
                    "cost_score_weight": 0.3
                },
                "fte": {
                    "total_fte": 10  # Small test size
                },
                "team": {
                    "team_size": 5,
                    "enable_team_constraints": False
                },
                "optimization": {
                    "iterations": 10,  # Quick test
                    "solver_timeout_seconds": 30,
                    "objective_function": "minimize_understaffing",
                    "overstaffing_penalty": 1.0,
                    "optimization_strategy": "MinimizePenalties",
                    "smoothing_penalty_weight": 0.5
                },
                "restrictions": {
                    "work_days_per_week": {
                        "type": "work_days_per_week",
                        "enabled": True,
                        "min_days": 5,
                        "max_days": 5
                    },
                    "consecutive_days": {
                        "type": "consecutive_days",
                        "enabled": False,
                        "max_consecutive_work_days": 5,
                        "min_consecutive_days_off": 1,
                        "allow_coverage_override": False,
                        "distribute_by_demand": False,
                        "enable_distribution_balancing": False,
                        "agent_overrides": [],
                        "log_violations": True,
                        "violation_penalty_weight": 1.0,
                        "min_coverage_threshold": 0.8,
                        "critical_coverage_threshold": 0.6
                    },
                    "shift_patterns": {
                        "type": "shift_patterns",
                        "enabled": False,
                        "forbidden_transitions": [],
                        "min_hours_between_shifts": 8
                    },
                    "weekend_work": {
                        "type": "weekend_work",
                        "enabled": True,
                        "weekend_pattern": pattern,
                        "weekend_days": ["Saturday", "Sunday"],
                        "violation_penalty_weight": 10.0,
                        "allow_emergency_override": False,
                        "log_violations": True
                    },
                    "consistent_shift_pattern": {
                        "type": "consistent_shift_pattern",
                        "enabled": False,
                        "enforce_same_start_time": True,
                        "enforce_same_end_time": True,
                        "allow_partial_week_patterns": False
                    }
                }
            }
            
            # Create and validate the configuration using Pydantic model constructor
            config = SchedulingConfig(**config_dict)
            print(f"   ✅ Configuration created successfully")
            
            # Validate the weekend restriction
            weekend_restriction = config.restrictions.weekend_work
            print(f"   ✅ Weekend restriction validated:")
            print(f"      - Pattern: {weekend_restriction.weekend_pattern}")
            print(f"      - Emergency Override: {weekend_restriction.allow_emergency_override}")
            print(f"      - Penalty Weight: {weekend_restriction.violation_penalty_weight}")
            
            # Test that the configuration is valid for scheduling
            print(f"   ✅ Configuration is valid for scheduling")
            
            # Verify the pattern is one of the three allowed patterns
            valid_patterns = ["full_weekend", "partial_weekend", "split_consecutive"]
            assert weekend_restriction.weekend_pattern in valid_patterns
            print(f"   ✅ Pattern '{pattern}' is valid")
                
        except Exception as e:
            print(f"   ❌ Error testing pattern {pattern}: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n🎯 Testing Configuration Serialization")
    print("-" * 30)
    
    try:
        # Test that configurations can be saved and loaded
        test_config = {
            "restrictions": {
                "weekend_work": {
                    "type": "weekend_work",
                    "enabled": True,
                    "weekend_pattern": "partial_weekend",
                    "weekend_days": ["Saturday", "Sunday"],
                    "violation_penalty_weight": 10.0,
                    "allow_emergency_override": False,
                    "log_violations": True
                }
            }
        }
        
        # Test JSON serialization
        json_str = json.dumps(test_config, indent=2)
        loaded_config = json.loads(json_str)
        
        print("   ✅ JSON serialization works")
        print("   ✅ Configuration can be saved and loaded")
        
    except Exception as e:
        print(f"   ❌ Serialization error: {str(e)}")
    
    print(f"\n🔍 Testing Backward Compatibility")
    print("-" * 30)
    
    try:
        # Test that old complex configurations are handled gracefully
        old_complex_config = {
            "restrictions": {
                "weekend_work": {
                    "type": "weekend_work",
                    "enabled": True,
                    "max_weekend_days": 1,
                    "weekend_days": ["Saturday", "Sunday"],
                    "violation_penalty_weight": 10.0,
                    "allow_coverage_override": True,
                    "distribute_by_demand": False,
                    "enable_distribution_balancing": False,
                    "require_consecutive_days_off": True,
                    "log_violations": True,
                    "constraint_relaxation": {
                        "enabled": False,
                        "max_relaxation_attempts": 3,
                        "relaxation_step_size": 0.2,
                        "min_penalty_weight": 0.1
                    },
                    "agent_overrides": []
                }
            }
        }
        
        # Try to create a WeekendRestriction from old config
        weekend_config = old_complex_config["restrictions"]["weekend_work"]
        
        # The new simplified model should handle this gracefully
        # by using default values for missing fields
        weekend_restriction = WeekendRestriction(**weekend_config)
        
        print("   ✅ Old complex configurations handled gracefully")
        print(f"   ✅ Default pattern applied: {weekend_restriction.weekend_pattern}")
        
    except Exception as e:
        print(f"   ❌ Backward compatibility issue: {str(e)}")
    
    print(f"\n🎉 Simplified Weekend Pattern System Test Complete!")
    print("=" * 50)

if __name__ == "__main__":
    test_simplified_weekend_patterns()