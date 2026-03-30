#!/usr/bin/env python3
# This script reads a JSON configuration file and then directly calls MainHelper

import json
import sys
import os
import math
import traceback

def calculate_derived_values(config):
    """Calculate MAX_GSL_LENGTH_M 和 MAX_ISL_LENGTH_M"""
    
    constellation = config["constellation"]
    
    # Calculate MAX_GSL_LENGTH_M
    satellite_cone_radius_m = constellation["satellite_cone_radius_m"]
    altitude_m = constellation["altitude_m"]
    max_gsl_length_m = math.sqrt(math.pow(satellite_cone_radius_m, 2) + math.pow(altitude_m, 2))

    # Calculate MAX_ISL_LENGTH_M
    earth_radius_m = constellation["earth_radius_m"]
    min_isl_altitude_m = constellation["min_isl_altitude_m"]
    max_isl_length_m = 2 * math.sqrt(math.pow(earth_radius_m + altitude_m, 2) - math.pow(earth_radius_m + min_isl_altitude_m, 2))
    
    return max_gsl_length_m, max_isl_length_m

def run_with_config(config_file):
    # Read JSON 
    try:
        if isinstance(config_file, dict):
            config = config_file
        else:
            with open(config_file, 'r') as f:
                config = json.load(f)
    except FileNotFoundError:
        print(f"Cannot found configuration{config_file}")
        return 1
    except json.JSONDecodeError:
        print(f"Configuration file format error: {config_file}")
        return 1
    
    # Check whether it is new format
    if "simulation" not in config or "constellation" not in config:
        print("Configuration file format is incorrect, requires 'simulation' and 'constellation' sections")
        return 1

    # Check simulation parameters
    simulation = config["simulation"]
    required_sim_params = [
        "duration_s", 
        "time_step_ms", 
        "isl_selection", 
        "gs_selection", 
        "dynamic_state_algorithm", 
        "num_threads"
    ]
    
    for param in required_sim_params:
        if param not in simulation:
            print(f"Configuration file is missing required simulation parameter: {param}")
            return 1
    
    try:
        # Import MainHelper
        from .main_helper import MainHelper
        
        # Fetch constellation parameters and calculate derived values
        constellation = config["constellation"]
        max_gsl_length_m, max_isl_length_m = calculate_derived_values(config)

        # Create MainHelper instance
        main_helper = MainHelper(
            constellation["base_name"],
            constellation["nice_name"],
            constellation["eccentricity"],
            constellation["arg_of_perigee_degree"],
            constellation["phase_diff"],
            constellation["mean_motion_rev_per_day"],
            constellation["altitude_m"],
            max_gsl_length_m,
            max_isl_length_m,
            constellation["num_orbs"],
            constellation["num_sats_per_orb"],
            constellation["inclination_degree"],
        )
        
        # Displays the parameters to be executed
        print(f"Using constellation: {constellation['nice_name']}")
        print(f"Number of Satellites: {constellation['num_orbs']} Orbit x {constellation['num_sats_per_orb']} Satellite = {constellation['num_orbs'] * constellation['num_sats_per_orb']} Satellite")
        print(f"Execute simulation parameters: Time={simulation['duration_s']}sec, Step={simulation['time_step_ms']}ms")
        print(f"ISL: {simulation['isl_selection']}")
        print(f"Ground station: {simulation['gs_selection']}")
        print(f"Alogorithm: {simulation['dynamic_state_algorithm']}")
        print(f"Threads: {simulation['num_threads']}")

        # Execute calculation
        main_helper.calculate(
            "gen_data",
            simulation["duration_s"],
            simulation["time_step_ms"],
            simulation["isl_selection"],
            simulation["gs_selection"],
            simulation["dynamic_state_algorithm"],
            simulation["num_threads"],
        )
        
        print("Simulation is finished!")
        return 0
    
    except Exception as e:
        print(f"Execution encounter error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

# if __name__ == "__main__":
#     if len(sys.argv) > 1:
#         config_file = sys.argv[1]
#     else:
#         config_file = "satellite_config.json"
    
#     sys.exit(run_with_config(config_file))

