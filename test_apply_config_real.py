import requests
import json

def test_apply_config_endpoint():
    """Test the /api/config/apply endpoint with a real configuration structure"""
    
    # Use a realistic configuration based on consecutive_test.json
    test_config = {
        "config": {
            "constants": {
                "shift_length": 540,
                "max_shifts_per_day": 1,
                "min_staff_per_shift": 1,
                "operational_start_time_minutes": 360,
                "operational_end_time_minutes": 1320,
                "min_staff_per_interval": 0,
                "start_of_week": "Monday"
            },
            "pattern_distribution": {
                "use_dynamic_weights": False,
                "default_pattern_weights": {
                    "morning": 0.3,
                    "afternoon": 0.4,
                    "night": 0.3
                }
            },
            "demand_analysis": {
                "forecast_horizon_days": 7,
                "demand_smoothing_factor": 0.5
            },
            "shift_scoring": {
                "preference_score_weight": 0.5,
                "cost_score_weight": 0.5
            },
            "optimization": {
                "iterations": 80,
                "solver_timeout_seconds": 300,
                "objective_function": "minimize_understaffing",
                "overstaffing_penalty": 0.1,
                "optimization_strategy": "PrioritizeCoverageThenSmooth",
                "smoothing_penalty_weight": 0.5,
                "constraint_relaxation": None
            },
            "fte": {
                "total_fte": 50
            },
            "team": {
                "team_size": 10,
                "enable_team_constraints": False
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
                    "enabled": True,
                    "max_consecutive_work_days": 5,
                    "min_consecutive_days_off": 2,
                    "violation_penalty_weight": 2.0,
                    "min_coverage_threshold": 0.8,
                    "critical_coverage_threshold": 0.6,
                    "allow_coverage_override": True,
                    "distribute_by_demand": True,
                    "enable_distribution_balancing": True,
                    "log_violations": True,
                    "constraint_relaxation": {
                        "enabled": True,
                        "max_relaxation_attempts": 3,
                        "relaxation_step_size": 0.2,
                        "min_penalty_weight": 0.1
                    },
                    "agent_overrides": []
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
                    "max_weekend_days": 1,
                    "weekend_days": ["Saturday", "Sunday"],
                    "allow_coverage_override": False,
                    "distribute_by_demand": False,
                    "require_consecutive_days_off": False,
                    "enable_distribution_balancing": False,
                    "agent_overrides": {},
                    "log_violations": True,
                    "violation_penalty_weight": 10.0,
                    "constraint_relaxation": {
                        "enabled": False,
                        "relaxation_priority": [
                            "consecutive_days",
                            "weekend_work", 
                            "shift_patterns",
                            "work_days_per_week"
                        ],
                        "max_relaxation_attempts": 3,
                        "relaxation_step_size": 0.3,
                        "min_penalty_weight": 0.1,
                        "relaxation_penalty_multiplier": 100.0,
                        "log_relaxations": True
                    }
                },
                "consistent_shift_pattern": {
                    "type": "consistent_shift_pattern",
                    "enabled": False,
                    "enforce_same_start_time": True,
                    "enforce_same_end_time": True,
                    "allow_partial_week_patterns": False
                }
            },
            "additional_parameters": {
                "notes": "Test configuration for Apply Configuration endpoint"
            }
        }
    }
    
    url = "http://127.0.0.1:5000/api/config/apply"
    
    print("Testing /api/config/apply endpoint with realistic configuration...")
    print(f"Sending configuration data with {len(test_config['config'])} top-level sections")
    
    try:
        response = requests.post(url, json=test_config, timeout=10)
        
        print(f"Response status code: {response.status_code}")
        print(f"Response headers: {dict(response.headers)}")
        
        try:
            response_data = response.json()
            print(f"Response content: {json.dumps(response_data, indent=2)}")
            
            if response.status_code == 200 and response_data.get('success'):
                print("✅ Success: Configuration applied successfully!")
                return True
            else:
                print(f"❌ Error: {response_data.get('error', 'Unknown error')}")
                return False
                
        except json.JSONDecodeError:
            print(f"❌ Error: Invalid JSON response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: Request failed: {e}")
        return False

if __name__ == "__main__":
    success = test_apply_config_endpoint()
    if success:
        print("\n🎉 Apply Configuration endpoint is working correctly!")
    else:
        print("\n💥 Apply Configuration endpoint test failed!")