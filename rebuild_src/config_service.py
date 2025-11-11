import json
import os
import shutil
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from pydantic import ValidationError

from rebuild_src.config_models import (
    SchedulingConfig,
    ConstantsConfig,
    PatternDistributionConfig,
    DemandAnalysisConfig,
    ShiftScoringConfig,
    OptimizationConfig,
    FTEConfig,
    TeamConfig,
)

class ConfigurationService:
    """
    Manages application configurations and scheduling profiles.
    Provides an API for loading, saving, switching, and validating configurations.
    """

    CONFIG_DIR = Path(__file__).parent.parent / "config_profiles"
    CURRENT_CONFIG_FILE = Path(__file__).parent.parent / "scheduling_config.json"

    def __init__(self):
        self._ensure_config_dir()

    @property
    def config_model(self):
        """Returns the SchedulingConfig model class."""
        return SchedulingConfig

    def _ensure_config_dir(self):
        """Ensures the configuration profiles directory exists."""
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    def _get_profile_path(self, profile_name: str) -> Path:
        """Returns the full path for a given profile name."""
        return self.CONFIG_DIR / f"{profile_name}.json"

    def load_config(self, profile_name: str) -> SchedulingConfig:
        """
        Loads a specific configuration profile by name from the config profiles directory.

        Args:
            profile_name: The name of the configuration profile to load.

        Returns:
            A SchedulingConfig object representing the loaded configuration.

        Raises:
            FileNotFoundError: If the specified profile does not exist.
            ValidationError: If the loaded configuration does not match the schema.
        """
        profile_path = self._get_profile_path(profile_name)
        if not profile_path.exists():
            raise FileNotFoundError(f"Configuration profile '{profile_name}' not found at {profile_path}")
        
        try:
            return SchedulingConfig.model_validate_json(profile_path.read_text())
        except ValidationError as e:
            # Re-raise the original ValidationError as it contains detailed errors
            raise e

    def save_config(self, profile_name: str, config: SchedulingConfig, overwrite: bool = False):
        """
        Saves a SchedulingConfig object to a profile in the config profiles directory.

        Args:
            profile_name: The name of the profile to save.
            config: The SchedulingConfig object to save.
            overwrite: If True, overwrite the profile if it exists. If False and profile exists, raises FileExistsError.

        Raises:
            FileExistsError: If overwrite is False and the profile already exists.
        """
        profile_path = self._get_profile_path(profile_name)
        if profile_path.exists() and not overwrite:
            raise FileExistsError(f"Configuration profile '{profile_name}' already exists. Use overwrite=True to force save.")

        with open(profile_path, "w") as f:
            f.write(config.model_dump_json(indent=4))

    def get_current_config(self) -> SchedulingConfig:
        """
        Retrieves the currently active configuration from scheduling_config.json.

        Returns:
            A SchedulingConfig object representing the current configuration.

        Raises:
            FileNotFoundError: If scheduling_config.json does not exist.
            ValidationError: If the current configuration does not match the schema.
        """
        if not self.CURRENT_CONFIG_FILE.exists():
            raise FileNotFoundError(f"Current configuration file '{self.CURRENT_CONFIG_FILE}' not found.")
        
        try:
            return SchedulingConfig.model_validate_json(self.CURRENT_CONFIG_FILE.read_text())
        except ValidationError as e:
            # Re-raise the original ValidationError as it contains detailed errors
            raise e

    def set_current_config(self, profile_name: str):
        """
        Sets an existing profile as the active configuration by copying it to scheduling_config.json.
        Creates a timestamped backup of the old scheduling_config.json before overwriting.

        Args:
            profile_name: The name of the profile to set as current.

        Raises:
            FileNotFoundError: If the specified profile does not exist.
        """
        profile_path = self._get_profile_path(profile_name)
        if not profile_path.exists():
            raise FileNotFoundError(f"Configuration profile '{profile_name}' not found at {profile_path}")

        if self.CURRENT_CONFIG_FILE.exists():
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            backup_path = self.CURRENT_CONFIG_FILE.with_name(f"{self.CURRENT_CONFIG_FILE.stem}_backup_{timestamp}.json")
            self.CURRENT_CONFIG_FILE.rename(backup_path)
            print(f"Backed up current config to {backup_path}")

        # Copy the selected profile to the current config file
        current_config_content = profile_path.read_text()
        self.CURRENT_CONFIG_FILE.write_text(current_config_content)
        print(f"Set '{profile_name}' as the current configuration.")

    def list_profiles(self) -> List[str]:
        """
        Lists available configuration profile names in the config profiles directory.

        Returns:
            A list of strings, where each string is the name of a configuration profile.
        """
        self._ensure_config_dir()
        profiles = []
        for f in self.CONFIG_DIR.iterdir():
            if f.is_file() and f.suffix == ".json":
                profiles.append(f.stem)
        return profiles

    def delete_profile(self, profile_name: str):
        """
        Deletes a configuration profile from the config profiles directory.

        Args:
            profile_name: The name of the profile to delete.

        Raises:
            FileNotFoundError: If the specified profile does not exist.
        """
        profile_path = self._get_profile_path(profile_name)
        if not profile_path.exists():
            raise FileNotFoundError(f"Configuration profile '{profile_name}' not found at {profile_path}")
        
        profile_path.unlink()
        print(f"Deleted configuration profile '{profile_name}'.")

    def create_default_profile(self, profile_name: str, overwrite: bool = False) -> SchedulingConfig:
        """
        Creates a new configuration profile with default values based on the schema.

        Args:
            profile_name: The name of the new profile to create.
            overwrite: If True, overwrite the profile if it exists.

        Returns:
            The newly created default SchedulingConfig object.

        Raises:
            FileExistsError: If overwrite is False and the profile already exists.
        """
        default_config = self._generate_default_scheduling_config()
        self.save_config(profile_name, default_config, overwrite=overwrite)
        print(f"Created default configuration profile '{profile_name}'.")
        return default_config

    def _generate_default_scheduling_config(self) -> SchedulingConfig:
        """
        Generates a default SchedulingConfig object with sensible default values.
        """
        return SchedulingConfig(
            constants=ConstantsConfig(
                shift_length=480,  # minutes (8 hours)
                max_shifts_per_day=1,
                min_staff_per_shift=1,
                operational_start_time_minutes=0,  # 12 AM
                operational_end_time_minutes=1439,  # 11:59 PM
                min_staff_per_interval=0,
            ),
            pattern_distribution=PatternDistributionConfig(
                use_dynamic_weights=False,
                default_pattern_weights={
                    "morning": 0.3,
                    "afternoon": 0.4,
                    "night": 0.3,
                },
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
            additional_parameters={"notes": "Default generated profile"},
            fte=FTEConfig(total_fte=50),
            team=TeamConfig(team_size=10, enable_team_constraints=False)
        )

    def load_config_from_file(self, file_path: str) -> SchedulingConfig:
        """
        Loads a configuration from a specified JSON file path.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Configuration file not found at: {file_path}")
        
        try:
            with open(file_path, 'r') as f:
                config_data = json.load(f)
            return SchedulingConfig.model_validate(config_data)
        except json.JSONDecodeError as e:
            raise ValueError(f"Error decoding JSON from {file_path}: {e}")
        except ValidationError as e:
            raise ValueError(f"Validation error in config file {file_path}: {e}")
        except Exception as e:
            raise Exception(f"An unexpected error occurred loading config from {file_path}: {e}")

    def set_current_config_object(self, config_object: SchedulingConfig):
        """
        Sets a given SchedulingConfig object as the current active configuration
        and saves it to the main config file, creating a backup.
        """
        self._current_config = config_object
        
        # Ensure config directory exists

        # Create a backup of the current scheduling_config.json if it exists
        if os.path.exists(self.CURRENT_CONFIG_FILE):
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            backup_path = f"{str(self.CURRENT_CONFIG_FILE).replace('.json', '')}_backup_{timestamp}.json"
            shutil.copy(self.CURRENT_CONFIG_FILE, backup_path)
            print(f"Backed up current config to {os.path.basename(backup_path)}")

        # Save the new current config
        with open(self.CURRENT_CONFIG_FILE, 'w') as f:
            f.write(config_object.model_dump_json(indent=2))
        print("Current configuration updated.")
