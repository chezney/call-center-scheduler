import os
import sys
import json
import shutil
from datetime import datetime

CONFIG_DIR = 'config_profiles'
MAIN_CONFIG = 'scheduling_config.json'

def show_help():
    print("Usage: python switch_config.py [command] [args]")
    print("\nCommands:")
    print("  list                - List all available configuration profiles")
    print("  current             - Show current active configuration")
    print("  use [profile]       - Switch to a specific profile")
    print("  save [name]         - Save current config as a new profile")
    print("  delete [profile]    - Delete a profile")
    print("  create [name]       - Create a new profile with default values")
    print("\nExamples:")
    print("  python switch_config.py use weekend_focus")
    print("  python switch_config.py save my_new_settings")

def ensure_config_dir():
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)
        print(f"Created profiles directory: {CONFIG_DIR}")

def list_profiles():
    ensure_config_dir()
    profiles = [f for f in os.listdir(CONFIG_DIR) if f.endswith('.json')]
    
    if not profiles:
        print("No configuration profiles found.")
        print(f"Save profiles in the '{CONFIG_DIR}' directory.")
        return
    
    print("Available configuration profiles:")
    for profile in sorted(profiles):
        name = profile[:-5]  # Remove .json extension
        print(f"  - {name}")

def show_current():
    if not os.path.exists(MAIN_CONFIG):
        print(f"No active configuration file found ({MAIN_CONFIG}).")
        return
    
    try:
        with open(MAIN_CONFIG, 'r') as f:
            config = json.load(f)
            
        print("Current active configuration:")
        print(f"  Shift Length: {config['constants']['shift_length']} hours")
        print(f"  Optimization Iterations: {config['optimization']['iterations']}")
        print(f"  Dynamic Pattern Weights: {config['pattern_distribution']['use_dynamic_weights']}")
        
        # Try to find which profile matches current config
        if os.path.exists(CONFIG_DIR):
            for profile in os.listdir(CONFIG_DIR):
                if profile.endswith('.json'):
                    profile_path = os.path.join(CONFIG_DIR, profile)
                    with open(profile_path, 'r') as f:
                        profile_config = json.load(f)
                    
                    if profile_config == config:
                        print(f"\nMatches profile: {profile[:-5]}")
                        return
                        
            print("\nCurrent configuration doesn't match any saved profile.")
    
    except Exception as e:
        print(f"Error reading configuration: {e}")

def use_profile(profile_name):
    ensure_config_dir()
    
    profile_path = os.path.join(CONFIG_DIR, f"{profile_name}.json")
    if not os.path.exists(profile_path):
        print(f"Profile '{profile_name}' not found.")
        list_profiles()
        return False
    
    # Backup current config if it exists
    if os.path.exists(MAIN_CONFIG):
        backup_name = f"{MAIN_CONFIG}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(MAIN_CONFIG, backup_name)
        print(f"Backed up current config to {backup_name}")
    
    # Copy profile to main config location
    shutil.copy2(profile_path, MAIN_CONFIG)
    print(f"Switched to '{profile_name}' configuration profile.")
    return True

def save_profile(profile_name):
    ensure_config_dir()
    
    if not os.path.exists(MAIN_CONFIG):
        print(f"No active configuration file found ({MAIN_CONFIG}).")
        return False
    
    profile_path = os.path.join(CONFIG_DIR, f"{profile_name}.json")
    
    # Check if profile already exists
    if os.path.exists(profile_path):
        response = input(f"Profile '{profile_name}' already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Save operation cancelled.")
            return False
    
    # Copy current config to profiles directory
    shutil.copy2(MAIN_CONFIG, profile_path)
    print(f"Saved current configuration as '{profile_name}' profile.")
    return True

def delete_profile(profile_name):
    profile_path = os.path.join(CONFIG_DIR, f"{profile_name}.json")
    if not os.path.exists(profile_path):
        print(f"Profile '{profile_name}' not found.")
        list_profiles()
        return False
    
    response = input(f"Are you sure you want to delete profile '{profile_name}'? (y/n): ")
    if response.lower() != 'y':
        print("Delete operation cancelled.")
        return False
    
    os.remove(profile_path)
    print(f"Deleted profile '{profile_name}'.")
    return True

def create_profile(profile_name):
    ensure_config_dir()
    
    profile_path = os.path.join(CONFIG_DIR, f"{profile_name}.json")
    
    # Check if profile already exists
    if os.path.exists(profile_path):
        response = input(f"Profile '{profile_name}' already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Create operation cancelled.")
            return False
    
    # Create default configuration
    default_config = {
        "constants": {
            "shift_length": 8.5,
            "intervals_per_day": 48
        },
        "pattern_distribution": {
            "use_dynamic_weights": True,
            "static_weights": [0.20, 0.12, 0.12, 0.15, 0.15, 0.14, 0.12]
        },
        "demand_analysis": {
            "high_demand_threshold_percentile": 75,
            "low_demand_threshold_percentile": 25
        },
        "shift_scoring": {
            "peak_coverage_max_boost": 1.5,
            "overnight_adjustment": 0.8,
            "business_hours_boost": 1.1
        },
        "optimization": {
            "iterations": 60,
            "phase1_ratio": 0.5,
            "high_demand_period_weight": 0.5,
            "low_demand_period_weight": 2.0,
            "overnight_period_weight": 2.5,
            "medium_demand_min_weight": 1.0,
            "medium_demand_max_weight": 1.5,
            "max_moves_per_iteration": 3
        }
    }
    
    # Write to file
    with open(profile_path, 'w') as f:
        json.dump(default_config, f, indent=2)
    
    print(f"Created new profile '{profile_name}' with default settings.")
    print(f"Edit {profile_path} to customize settings.")
    return True

def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == 'help':
        show_help()
    elif command == 'list':
        list_profiles()
    elif command == 'current':
        show_current()
    elif command == 'use' and len(sys.argv) > 2:
        use_profile(sys.argv[2])
    elif command == 'save' and len(sys.argv) > 2:
        save_profile(sys.argv[2])
    elif command == 'delete' and len(sys.argv) > 2:
        delete_profile(sys.argv[2])
    elif command == 'create' and len(sys.argv) > 2:
        create_profile(sys.argv[2])
    else:
        print("Unknown command or missing arguments.")
        show_help()

if __name__ == "__main__":
    main()