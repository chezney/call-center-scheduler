import requests
import json

# Test configuration data - wrap in 'config' field as expected by endpoint
test_data = {
    "config": {
        "basic_settings": {
            "schedule_start_date": "2024-01-01",
            "schedule_end_date": "2024-01-07",
            "shift_duration_hours": 8,
            "break_duration_minutes": 30
        },
        "optimization": {
            "solver_parameters": {
                "iterations": 80,
                "timeout_seconds": 300
            },
            "objective_function": "minimize_understaffing",
            "optimization_strategy": "prioritize_coverage_then_smooth",
            "penalty_weights": {
                "overstaffing_penalty": 0.1,
                "smoothing_penalty": 0.5
            },
            "demand_analysis": {
                "forecast_horizon_days": 7,
                "demand_smoothing_factor": 0.3
            }
        },
        "restrictions": {
            "work_days": {
                "enabled": True,
                "max_work_days_per_week": 5,
                "min_days_off_per_week": 2,
                "violation_penalty_weight": 10.0
            },
            "weekend": {
                "enabled": True,
                "allow_weekend_work": False,
                "max_weekend_shifts_per_agent": 0,
                "violation_penalty_weight": 15.0,
                "allow_coverage_override": False,
                "distribute_by_demand": False,
                "enable_distribution_balancing": False,
                "require_consecutive_days_off": True,
                "log_violations": True,
                "agent_overrides": [],
                "constraint_relaxation": {
                    "enabled": False,
                    "relaxation_priority": 1,
                    "step_size": 0.1,
                    "penalty_weight": 5.0,
                    "max_attempts": 3
                }
            },
            "consecutive_days": {
                "enabled": True,
                "max_consecutive_work_days": 5,
                "min_consecutive_days_off": 2,
                "violation_penalty_weight": 12.0,
                "min_coverage_threshold": 0.8,
                "critical_coverage_threshold": 0.6,
                "allow_coverage_override": True,
                "distribute_by_demand": True,
                "enable_distribution_balancing": True,
                "log_violations": True,
                "agent_overrides": [],
                "constraint_relaxation": {
                    "enabled": True,
                    "relaxation_priority": 2,
                    "step_size": 0.1,
                    "penalty_weight": 6.0,
                    "max_attempts": 5
                }
            }
        }
    }
}

try:
    print("Testing /api/config/apply endpoint...")
    print(f"Sending configuration data: {json.dumps(test_data, indent=2)}")
    
    response = requests.post(
        'http://localhost:5000/api/config/apply',
        json=test_data,
        headers={'Content-Type': 'application/json'}
    )
    
    print(f"Response status code: {response.status_code}")
    print(f"Response headers: {dict(response.headers)}")
    print(f"Response content: {response.text}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Success: {result}")
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")
        
except requests.exceptions.ConnectionError:
    print("❌ Connection error: Flask server may not be running")
except Exception as e:
    print(f"❌ Unexpected error: {e}")