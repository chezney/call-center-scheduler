#!/usr/bin/env python3
"""
Configuration Profile Migration Script

This script migrates existing configuration profiles to be compatible with the new Pydantic schema.
It adds missing required fields with sensible defaults while preserving existing values.
"""

import json
import os
from pathlib import Path
from datetime import datetime

def migrate_config_file(file_path):
    """Migrate a single configuration file to the new schema."""
    print(f"Migrating {file_path}...")
    
    # Read existing config
    with open(file_path, 'r') as f:
        config = json.load(f)
    
    # Create backup
    backup_path = f"{file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    with open(backup_path, 'w') as f:
        json.dump(config, f, indent=4)
    print(f"  Created backup: {backup_path}")
    
    # Add missing fields with defaults
    migrated = False
    
    # Check and add missing optimization fields
    if 'optimization' in config:
        if 'optimization_strategy' not in config['optimization']:
            config['optimization']['optimization_strategy'] = 'MinimizePenalties'
            migrated = True
        if 'smoothing_penalty_weight' not in config['optimization']:
            config['optimization']['smoothing_penalty_weight'] = 0.5
            migrated = True
    
    # Add restrictions section if missing
    if 'restrictions' not in config:
        config['restrictions'] = {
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
                "min_consecutive_days_off": 1
            },
            "shift_patterns": {
                "type": "shift_patterns",
                "enabled": False,
                "forbidden_transitions": [],
                "min_hours_between_shifts": 8
            },
            "weekend_work": {
                "type": "weekend_work",
                "enabled": False,
                "max_weekend_days": 1,
                "weekend_days": ["Saturday", "Sunday"]
            },
            "consistent_shift_pattern": {
                "type": "consistent_shift_pattern",
                "enabled": False,
                "enforce_same_start_time": True,
                "enforce_same_end_time": True,
                "allow_partial_week_patterns": False
            }
        }
        migrated = True
    
    # Write migrated config
    if migrated:
        with open(file_path, 'w') as f:
            json.dump(config, f, indent=4)
        print(f"  ✓ Migrated successfully")
    else:
        print(f"  ✓ No migration needed")
    
    return migrated

def main():
    """Main migration function."""
    print("Configuration Profile Migration Tool")
    print("=" * 50)
    
    # Find all config files
    config_dirs = [
        Path("config_profiles"),
        Path(".")  # For scheduling_config.json in root
    ]
    
    config_files = []
    for config_dir in config_dirs:
        if config_dir.exists():
            for file_path in config_dir.glob("*.json"):
                # Skip backup files
                if ".backup_" not in str(file_path):
                    config_files.append(file_path)
    
    if not config_files:
        print("No configuration files found to migrate.")
        return
    
    print(f"Found {len(config_files)} configuration files:")
    for file_path in config_files:
        print(f"  - {file_path}")
    
    print("\nStarting migration...")
    
    migrated_count = 0
    for file_path in config_files:
        try:
            if migrate_config_file(file_path):
                migrated_count += 1
        except Exception as e:
            print(f"  ✗ Error migrating {file_path}: {e}")
    
    print(f"\nMigration complete!")
    print(f"Files processed: {len(config_files)}")
    print(f"Files migrated: {migrated_count}")
    print(f"Files unchanged: {len(config_files) - migrated_count}")

if __name__ == "__main__":
    main()