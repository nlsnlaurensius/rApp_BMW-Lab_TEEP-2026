import json
import sys
import os
import logging

logger = logging.getLogger(__name__)

def update_rictest_config(cell_profiles, filled_ue_config, total_number_of_cells, config_file_path, reference_distance=None, output_string=None, pass_criteria=None):
    """
    Update the RIC Test configuration file with the latest cell profiles, UE configuration,
    simulation parameters, and pass criteria metrics.
    After updating, remove disabled config sections according to function_select.conf.

    Args:
        cell_profiles (list): List of cell profile dicts to update in the config.
        filled_ue_config (list): List of UE group configurations.
        total_number_of_cells (int): Total number of cells to update under Scenario_Generation.
        config_file_path (str): Relative path to the config file to update.
        reference_distance (int, optional): Reference distance used for distribution settings.
        output_string (str, optional): Diagram string used in distribution settings.
        pass_criteria (list, optional): List of pass criteria dicts containing targetName and targetScope.

    Raises:
        SystemExit: Exits if critical config sections are missing or on JSON errors.
    """
    try:
        # Get the directory of the current script
        current_dir = os.path.dirname(os.path.abspath(__file__))

        # Construct the path to the config directory
        config_dir = os.path.join(current_dir, '..', '..', 'config','viavi_config')
        full_config_file_path = os.path.join(config_dir, config_file_path)

        # Load the main config file
        with open(full_config_file_path, 'r') as conf_file:
            conf_data = json.load(conf_file)

        # Update Scenario_Generation number and distribution settings
        if "config" in conf_data and "Scenario_Generation" in conf_data["config"]:
            conf_data["config"]["Scenario_Generation"]["map"]["number"] = total_number_of_cells

            if "distribution" in conf_data["config"]["Scenario_Generation"]["map"]:
                if reference_distance is not None:
                    conf_data["config"]["Scenario_Generation"]["map"]["distribution"]["distance"] = reference_distance
                if output_string is not None:
                    conf_data["config"]["Scenario_Generation"]["map"]["distribution"]["diagram"] = output_string
        else:
            raise ValueError("The 'Scenario_Generation' or 'map' structure is missing in the config.")

        # Update Cells configuration
        if "config" in conf_data and "Cells" in conf_data["config"]:
            conf_data["config"]["Cells"]["Cell_Profiles"] = cell_profiles
        else:
            raise ValueError("The 'Cells' structure is missing in the config.")

        # Update UE_Configuration
        if "config" in conf_data and "UE_Configuration" in conf_data["config"] and "UE_Groups" in conf_data["config"]["UE_Configuration"]:
            conf_data["config"]["UE_Configuration"]["UE_Groups"] = filled_ue_config
        else:
            raise ValueError("The 'UE_Groups' structure is missing in the config under 'config -> UE_Configuration'.")

        # Update performance metric fields based on pass criteria targetScope
        if pass_criteria:
            cell_targets = []
            ue_targets = []

            for target in pass_criteria:
                name = target.get("targetName")
                scope = target.get("targetScope")
                if not name or not scope:
                    continue
                if scope == "SpecificCellGroup":
                    cell_targets.append(name)
                elif scope == "SpecificUEGroup":
                    ue_targets.append(name)

            try:
                if "config" in conf_data and "O1" in conf_data["config"]:
                    ves = conf_data["config"]["O1"].get("ves_collector", {})

                    if cell_targets:
                        ves["perf_metric_Cell_fields"] = cell_targets
                        logger.info(f"Updated perf_metric_Cell_fields: {cell_targets}")

                    if ue_targets:
                        ves["perf_metric_UE_fields"] = ue_targets
                        logger.info(f"Updated perf_metric_UE_fields: {ue_targets}")

                    conf_data["config"]["O1"]["ves_collector"] = ves
                else:
                    raise ValueError("Missing 'config -> O1 -> ves_collector' structure in the config.")
            except Exception as e:
                logger.info(f"Failed to update perf_metric fields: {e}")

        # Load function selection flags to remove disabled config sections
        function_select_path = os.path.abspath(os.path.join(config_dir, 'function_select.conf'))
        function_flags = {}

        try:
            # Since function_select.conf is key=value format, parse manually
            with open(function_select_path, 'r') as fs_file:
                for line in fs_file:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if '=' in line:
                        key, val = line.split('=', 1)
                        function_flags[key.strip()] = val.strip().lower() == 'true'
        except Exception as e:
            logger.warning(f"Could not load function selection config: {e}")

        # Mapping from enable flags to config section names
        flag_to_section = {
            "ENABLE_SYSTEM": "System",
            "ENABLE_SCENARIO_GENERATION": "Scenario_Generation",
            "ENABLE_CELLS": "Cells",
            "ENABLE_UE_CONFIGURATION": "UE_Configuration",
            "ENABLE_SLICES": "Slices",
            "ENABLE_ANOMALIES": "Anomalies",
            "ENABLE_APP_EMULATION": "App Emulation",
            "ENABLE_O1": "O1",
            "ENABLE_E2_TEST": "E2 Test",
            "ENABLE_SECURITY": "Security",
            "ENABLE_DATA_SET_GENERATOR": "Data Set Generator",
            "ENABLE_AVE_CONFIGURATION": "AVE Configuration"
        }

        # Remove config sections marked as disabled (false) in function_select.conf
        if "config" in conf_data:
            for flag, section in flag_to_section.items():
                enabled = function_flags.get(flag, True)  # Default True if flag missing
                if not enabled and section in conf_data["config"]:
                    logger.info(f"Removing disabled config section: '{section}' as per {flag}")
                    conf_data["config"].pop(section, None)

        # Save updated and cleaned config to file
        updated_config_file_path = os.path.join(config_dir, "Updated_" + os.path.basename(config_file_path))
        with open(updated_config_file_path, 'w') as conf_file:
            json.dump(conf_data, conf_file, indent=4)

        # Reload and pretty print updated config for logging
        with open(updated_config_file_path, 'r') as updated_file:
            updated_config = json.load(updated_file)

        logger.info("Updated RIC Test Configuration content:")
        logger.info(json.dumps(updated_config, indent=4))
        logger.info(f"Successfully updated RIC Test configuration file and saved to {updated_config_file_path}")

    except json.JSONDecodeError as e:
        logger.error(f"JSON format error: {e.msg} at line {e.lineno} column {e.colno}")
        sys.exit(1)
    except ValueError as e:
        logger.error(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
