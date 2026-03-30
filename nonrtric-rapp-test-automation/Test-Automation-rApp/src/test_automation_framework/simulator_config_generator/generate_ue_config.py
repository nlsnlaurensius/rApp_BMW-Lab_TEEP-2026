import json
import sys
import os
import copy
import logging

logger = logging.getLogger(__name__)

# Template 1: Default random mobility
RIC_TEST_UE_BASE_TEMPLATE = {
    "global-id": "random-{ue}",
    "Description": "random ue",
    "device_model": "SISO-1-0-1-Maximum",
    "serviceConfig": [
        {
            "qosId": 1,
            "slice": "eMBB",
            "targetTput": 0.028,
            "gbrTput": 0,
            "initial_call_state": "Active",
            "Average time between calls": 0,
            "Average call duration": 1,
            "timer_randomness": "Fixed"
        }
    ],
    "seed": "0x7e5",
    "ueHeight": 1.5,
    "distribution": [
        {
            "ues": 5,
            "locations": "s1"
        }
    ],
    "mobility": {
        "type": "short range",
        "speed": 1.5,
        "roundtrip": "return"
    }
}

# Template 2: Waypoint mobility
WAYPOINT_TEMPLATE = {
    "global-id": "waypoint-{ue}",
    "Description": "waypoint ue",
    "device_model": "SISO device",
    "serviceConfig": [
        {
            "qosId": 8,
            "slice": "eMBB",
            "targetTput": 0.028,
            "gbrTput": 0,
            "initial_call_state": "Idle",
            "Average time between calls": 30,
            "Average call duration": 1000,
            "timer_randomness": "Fixed"
        }
    ],
    "seed": "0x7e5",
    "ueHeight": 1.5,
    "distribution": [
        {
            "ues": 70,
            "locations": "a3"
        }
    ],
    "mobility": {
        "type": "waypoints",
        "behavior": "Fly over buildings",
        "target": [
            {
                "waypoint_index": "Waypoint1",
                "X": 0,
                "Y": -50,
                "Z": 0,
                "timing": "time (seconds)",
                "amount": 90
            },
            {
                "waypoint_index": "Waypoint2",
                "X": 0,
                "Y": 0,
                "Z": 0,
                "timing": "time (seconds)",
                "amount": 30
            },
            {
                "waypoint_index": "Waypoint3",
                "X": 0,
                "Y": 0,
                "Z": 0,
                "timing": "time (seconds)",
                "amount": 10000
            }
        ],
        "roundtrip": "return"
    }
}


def load_ue_config():
    """
    Load UE configuration from a specified JSON file.
    If file reading fails, exit the program with an error log.
    
    Returns:
        dict: Parsed UE configuration data.
    """
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_dir = os.path.join(current_dir, 'temp_json')
        file_path = os.path.join(config_dir, 'input_ue_config.json')

        with open(file_path, 'r') as file:
            return json.load(file)
    except Exception as e:
        logger.info(f"❌ Error loading UE configuration file: {e}")
        sys.exit(1)

def convert_to_normalized_coordinates(x, y, x_min, x_max, y_min, y_max, ref_distance):
    """
    Convert real-world coordinates (x, y) to a normalized range [-100, 100] for simulator.
    Handles cases where min and max are fully positive or fully negative.

    Args:
        x (float): Original x coordinate.
        y (float): Original y coordinate.
        x_min (float): Minimum x boundary in real coordinates.
        x_max (float): Maximum x boundary in real coordinates.
        y_min (float): Minimum y boundary in real coordinates.
        y_max (float): Maximum y boundary in real coordinates.
        ref_distance (float): Reference distance used for scaling.

    Returns:
        tuple: (norm_x, norm_y) normalized coordinates as integers.
    """
    # Handle x-axis normalization
    if x_min >= 0 and x_max >= 0:
        x_range = x_max + ref_distance
        norm_x = (x / x_range) * 100
    elif x_min < 0 and x_max < 0:
        x_range = abs(x_min - ref_distance)
        norm_x = (x / x_range) * 100
    else:
        pos_x_range = x_max + ref_distance
        neg_x_range = abs(x_min - ref_distance)
        norm_x = (x / pos_x_range) * 100 if x >= 0 else (x / neg_x_range) * 100

    # Handle y-axis normalization
    if y_min >= 0 and y_max >= 0:
        y_range = y_max + ref_distance
        norm_y = (y / y_range) * 100
    elif y_min < 0 and y_max < 0:
        y_range = abs(y_min - ref_distance)
        norm_y = (y / y_range) * 100
    else:
        pos_y_range = y_max + ref_distance
        neg_y_range = abs(y_min - ref_distance)
        norm_y = (y / pos_y_range) * 100 if y >= 0 else (y / neg_y_range) * 100

    return round(norm_x), round(norm_y)


def generate_ue_profiles(ue_data, x_min, x_max, y_min, y_max, ref_distance):
    """
    Generate a complete UE profile list based on loaded configurations.

    Args:
        ue_data (dict): The loaded UE configuration data.
        x_min (float): Minimum X coordinate among all cells.
        x_max (float): Maximum X coordinate among all cells.
        y_min (float): Minimum Y coordinate among all cells.
        y_max (float): Maximum Y coordinate among all cells.
        ref_distance (float): Reference distance between two key cells (e.g. s1 and s2) used for scaling.

    Returns:
        list: A list of dictionaries, each representing a fully built UE profile.
    """
    ue_configurations = ue_data.get("UE_Config", [])
    ue_profiles = []

    # Iterate through all UE configurations provided by the user
    for idx, ue in enumerate(ue_configurations):
        # Get the mobility model configuration dictionary; default to empty if not provided
        mobility_model_data = ue.get("mobilityModel", {})
        
        # Extract the mobility type string and convert it to lowercase for consistency; default to "random"
        mobility_type = mobility_model_data.get("type", "random").lower()

        # Choose the appropriate UE profile template based on the mobility type
        if mobility_type == "waypoints":
            profile = copy.deepcopy(WAYPOINT_TEMPLATE)  # Use waypoint mobility template
        else:
            profile = copy.deepcopy(RIC_TEST_UE_BASE_TEMPLATE)  # Use default random mobility template

        # Assign a unique global ID and description for identification
        profile["global-id"] = f"{mobility_type}_ue-{idx+1}"
        profile["Description"] = f"{mobility_type} UE"

        # Update the distribution settings (location and number of UEs)
        profile["distribution"][0]["locations"] = ue.get("location", profile["distribution"][0]["locations"])
        profile["distribution"][0]["ues"] = ue.get("numberOfUE", profile["distribution"][0]["ues"])

        # Update the service configuration parameters (slice type, QoS ID, throughput, etc.)
        service = profile["serviceConfig"][0]
        service["slice"] = ue.get("slice", service.get("slice", "default"))
        service["qosId"] = ue.get("5QI", service.get("qosId", 4))
        service["targetTput"] = ue.get("targetThroughput", service.get("targetTput", 0.2))
        service["initial_call_state"] = ue.get("startState", service.get("initial_call_state", "Active")).capitalize()
        service["Average call duration"] = ue.get("activeDuration", service.get("Average call duration", 1))
        service["Average time between calls"] = ue.get("idleDuration", service.get("Average time between calls", 0))

        # Handle mobility settings based on the type
        if mobility_type == "random":
            # Random movement: short-range with specified speed
            profile["mobility"]["type"] = "short range"
            profile["mobility"]["speed"] = mobility_model_data.get("speed", 1.5)

        elif mobility_type == "waypoints":
            # Waypoint-based movement: build the list of normalized waypoint targets
            user_waypoints = mobility_model_data.get("waypoints", [])
            target_list = []
            for i, wp in enumerate(user_waypoints):
                # Normalize the x and y coordinates into the simulator's coordinate system
                norm_x, norm_y = convert_to_normalized_coordinates(
                    wp.get("x", 0), wp.get("y", 0),
                    x_min, x_max, y_min, y_max, ref_distance
                )
                # Determine whether the timing mode is time-based or speed-based
                timing_type = "time (seconds)" if wp.get("mode", "").lower() == "time" else "speed (m/s)"
                amount = wp.get("value", 0)

                # Construct the formatted waypoint object
                target_wp = {
                    "waypoint_index": f"Waypoint{i+1}",
                    "X": norm_x,
                    "Y": norm_y,
                    "Z": wp.get("z", 0),
                    "timing": timing_type,
                    "amount": amount
                }
                target_list.append(target_wp)

            # Apply waypoint-based mobility configuration
            profile["mobility"]["type"] = "waypoints"
            profile["mobility"]["target"] = target_list
            profile["mobility"]["roundtrip"] = "return"

        else:
            # Handle other types of mobility (future extension or fallback)
            profile["mobility"]["type"] = mobility_type
            profile["mobility"]["speed"] = mobility_model_data.get("speed", 1.5)

        # Append the fully generated UE profile to the final list
        ue_profiles.append(profile)

    return ue_profiles
