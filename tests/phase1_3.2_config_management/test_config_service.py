import pytest
import json
from pathlib import Path
from unittest.mock import patch, mock_open
import os
import shutil

from rebuild_src.config_service import ConfigurationService
from rebuild_src.config_models import (
    SchedulingConfig,
    ConstantsConfig,
    PatternDistributionConfig,
    DemandAnalysisConfig,
    ShiftScoringConfig,
    OptimizationConfig,
)
from pydantic import ValidationError

# Define a valid default config for testing
@pytest.fixture
def valid_config_data():
    return {
        "constants": {
            "shift_length": 480,
            "max_shifts_per_day": 1,
            "min_staff_per_shift": 1,
            "operational_start_time_minutes": 0,
            "operational_end_time_minutes": 1439,
            "min_staff_per_interval": 0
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
            "iterations": 100,
            "solver_timeout_seconds": 300,
            "objective_function": "minimize_understaffing"
        },
        "fte": {
            "total_fte": 10
        },
        "team": {
            "team_size": 5
        },
        "additional_parameters": {"notes": "Test config"}
    }

@pytest.fixture
def valid_scheduling_config(valid_config_data):
    return SchedulingConfig(**valid_config_data)

@pytest.fixture
def config_service_with_temp_dir(tmp_path):
    """
    Fixture to create a ConfigurationService instance with a temporary directory
    for config profiles and current config file.
    """
    original_config_dir = ConfigurationService.CONFIG_DIR
    original_current_config_file = ConfigurationService.CURRENT_CONFIG_FILE

    # Set temporary paths
    ConfigurationService.CONFIG_DIR = tmp_path / "config_profiles"
    ConfigurationService.CURRENT_CONFIG_FILE = tmp_path / "scheduling_config.json"

    service = ConfigurationService()
    yield service

    # Restore original paths after test
    ConfigurationService.CONFIG_DIR = original_config_dir
    ConfigurationService.CURRENT_CONFIG_FILE = original_current_config_file

class TestConfigurationService:

    def test_ensure_config_dir(self, config_service_with_temp_dir):
        """Test that the config directory is created if it doesn't exist."""
        service = config_service_with_temp_dir
        assert service.CONFIG_DIR.is_dir()

    def test_load_valid_config(self, config_service_with_temp_dir, valid_config_data):
        """Test loading a valid configuration file."""
        service = config_service_with_temp_dir
        profile_name = "test_profile"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps(valid_config_data))

        config = service.load_config(profile_name)
        assert isinstance(config, SchedulingConfig)
        assert config.constants.shift_length == 480

    def test_load_invalid_config_file_not_found(self, config_service_with_temp_dir):
        """Test loading a non-existent configuration file."""
        service = config_service_with_temp_dir
        with pytest.raises(FileNotFoundError):
            service.load_config("non_existent_profile")

    def test_load_invalid_config_schema(self, config_service_with_temp_dir):
        """Test loading a configuration file with an invalid schema."""
        service = config_service_with_temp_dir
        profile_name = "invalid_profile"
        profile_path = service._get_profile_path(profile_name)
        invalid_data = {"constants": {"shift_length": "not_an_int"}} # Invalid type
        profile_path.write_text(json.dumps(invalid_data))

        with pytest.raises(ValidationError) as exc_info:
            service.load_config(profile_name)
        # Assert that the error message contains relevant information
        assert "Input should be a valid integer" in str(exc_info.value)

    def test_save_config_new_profile(self, config_service_with_temp_dir, valid_scheduling_config):
        """Test saving a new configuration profile."""
        service = config_service_with_temp_dir
        profile_name = "new_profile"
        service.save_config(profile_name, valid_scheduling_config)

        profile_path = service._get_profile_path(profile_name)
        assert profile_path.exists()
        loaded_data = json.loads(profile_path.read_text())
        assert loaded_data["constants"]["shift_length"] == 480

    def test_save_config_overwrite_false_exists(self, config_service_with_temp_dir, valid_scheduling_config):
        """Test saving an existing profile without overwrite."""
        service = config_service_with_temp_dir
        profile_name = "existing_profile"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps({"some": "old_data"}))

        with pytest.raises(FileExistsError):
            service.save_config(profile_name, valid_scheduling_config, overwrite=False)

    def test_save_config_overwrite_true_exists(self, config_service_with_temp_dir, valid_scheduling_config):
        """Test saving an existing profile with overwrite."""
        service = config_service_with_temp_dir
        profile_name = "existing_profile"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps({"some": "old_data"}))

        service.save_config(profile_name, valid_scheduling_config, overwrite=True)
        loaded_data = json.loads(profile_path.read_text())
        assert loaded_data["constants"]["shift_length"] == 480

    def test_get_current_config_success(self, config_service_with_temp_dir, valid_config_data):
        """Test retrieving the current active configuration."""
        service = config_service_with_temp_dir
        service.CURRENT_CONFIG_FILE.write_text(json.dumps(valid_config_data))

        config = service.get_current_config()
        assert isinstance(config, SchedulingConfig)
        assert config.constants.shift_length == 480

    def test_get_current_config_file_not_found(self, config_service_with_temp_dir):
        """Test retrieving current config when file does not exist."""
        service = config_service_with_temp_dir
        # Ensure the file does not exist
        if service.CURRENT_CONFIG_FILE.exists():
            service.CURRENT_CONFIG_FILE.unlink()

        with pytest.raises(FileNotFoundError):
            service.get_current_config()

    def test_get_current_config_validation_error(self, config_service_with_temp_dir):
        """Test retrieving current config with invalid schema."""
        service = config_service_with_temp_dir
        invalid_data = {"constants": {"shift_length": "invalid"}}
        service.CURRENT_CONFIG_FILE.write_text(json.dumps(invalid_data))

        with pytest.raises(ValidationError) as exc_info:
            service.get_current_config()
        # Assert that the error message contains relevant information
        assert "Input should be a valid integer" in str(exc_info.value)

    @patch('rebuild_src.config_service.datetime')
    def test_set_current_config_new_file(self, mock_datetime, config_service_with_temp_dir, valid_config_data):
        """Test setting a profile as current when no current config exists."""
        service = config_service_with_temp_dir
        profile_name = "profile_to_set"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps(valid_config_data))

        # Ensure no current config file exists initially
        if service.CURRENT_CONFIG_FILE.exists():
            service.CURRENT_CONFIG_FILE.unlink()

        service.set_current_config(profile_name)
        assert service.CURRENT_CONFIG_FILE.exists()
        loaded_data = json.loads(service.CURRENT_CONFIG_FILE.read_text())
        assert loaded_data["constants"]["shift_length"] == 480
        # No backup should be created if no current config existed
        assert not any(f.name.startswith(f"{service.CURRENT_CONFIG_FILE.stem}_backup_") for f in service.CURRENT_CONFIG_FILE.parent.iterdir())

    @patch('rebuild_src.config_service.datetime')
    def test_set_current_config_with_backup(self, mock_datetime, config_service_with_temp_dir, valid_config_data):
        """Test setting a profile as current with backup of existing current config."""
        service = config_service_with_temp_dir
        mock_datetime.now.return_value.strftime.return_value = "20230101120000"

        # Create an existing current config file
        service.CURRENT_CONFIG_FILE.write_text(json.dumps({"old_key": "old_value"}))

        profile_name = "profile_to_set"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps(valid_config_data))

        service.set_current_config(profile_name)

        # Check if new current config is correct
        assert service.CURRENT_CONFIG_FILE.exists()
        loaded_data = json.loads(service.CURRENT_CONFIG_FILE.read_text())
        assert loaded_data["constants"]["shift_length"] == 480

        # Check if backup was created
        backup_file = service.CURRENT_CONFIG_FILE.with_name(f"{service.CURRENT_CONFIG_FILE.stem}_backup_20230101120000.json")
        assert backup_file.exists()
        backup_data = json.loads(backup_file.read_text())
        assert backup_data == {"old_key": "old_value"}

    def test_set_current_config_profile_not_found(self, config_service_with_temp_dir):
        """Test setting a non-existent profile as current."""
        service = config_service_with_temp_dir
        with pytest.raises(FileNotFoundError):
            service.set_current_config("non_existent_profile")

    def test_list_profiles_empty(self, config_service_with_temp_dir):
        """Test listing profiles when the directory is empty."""
        service = config_service_with_temp_dir
        profiles = service.list_profiles()
        assert profiles == []

    def test_list_profiles_with_profiles(self, config_service_with_temp_dir, valid_config_data):
        """Test listing profiles when there are profiles in the directory."""
        service = config_service_with_temp_dir
        (service.CONFIG_DIR / "profile1.json").write_text(json.dumps(valid_config_data))
        (service.CONFIG_DIR / "profile2.json").write_text(json.dumps(valid_config_data))
        # Add a non-json file to ensure it's not listed
        (service.CONFIG_DIR / "temp.txt").write_text("some text")

        profiles = service.list_profiles()
        assert sorted(profiles) == ["profile1", "profile2"]

    def test_delete_profile_success(self, config_service_with_temp_dir, valid_config_data):
        """Test deleting an existing profile."""
        service = config_service_with_temp_dir
        profile_name = "profile_to_delete"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps(valid_config_data))

        service.delete_profile(profile_name)
        assert not profile_path.exists()

    def test_delete_profile_not_found(self, config_service_with_temp_dir):
        """Test deleting a non-existent profile."""
        service = config_service_with_temp_dir
        with pytest.raises(FileNotFoundError):
            service.delete_profile("non_existent_profile")

    def test_create_default_profile_new(self, config_service_with_temp_dir):
        """Test creating a new default profile."""
        service = config_service_with_temp_dir
        profile_name = "default_new"
        
        default_config = service.create_default_profile(profile_name)
        
        profile_path = service._get_profile_path(profile_name)
        assert profile_path.exists()
        loaded_config = SchedulingConfig.model_validate_json(profile_path.read_text())
        assert isinstance(default_config, SchedulingConfig)
        assert loaded_config.constants.shift_length == 480 # Check a default value

    def test_create_default_profile_overwrite_false_exists(self, config_service_with_temp_dir, valid_config_data):
        """Test creating a default profile when it already exists without overwrite."""
        service = config_service_with_temp_dir
        profile_name = "existing_default"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps(valid_config_data)) # Create a dummy existing file

        with pytest.raises(FileExistsError):
            service.create_default_profile(profile_name, overwrite=False)

    def test_create_default_profile_overwrite_true_exists(self, config_service_with_temp_dir, valid_config_data):
        """Test creating a default profile when it already exists with overwrite."""
        service = config_service_with_temp_dir
        profile_name = "existing_default"
        profile_path = service._get_profile_path(profile_name)
        profile_path.write_text(json.dumps({"old_key": "old_value"})) # Create a dummy existing file

        default_config = service.create_default_profile(profile_name, overwrite=True)
        
        loaded_config = SchedulingConfig.model_validate_json(profile_path.read_text())
        assert isinstance(default_config, SchedulingConfig)
        assert loaded_config.constants.shift_length == 480 # Check a default value, ensuring it was overwritten