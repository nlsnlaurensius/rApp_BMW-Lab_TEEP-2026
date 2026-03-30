import json
import math
from functools import reduce
import os

def load_json(file_path):
    """
    Load JSON data from a file path.
    
    Args:
        file_path (str): Path to the JSON file.
        
    Returns:
        dict or None: Parsed JSON data if successful, None otherwise.
    """
    try:
        with open(file_path, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error reading JSON file: {e}")
        return None

def save_json(data, file_name):
    """
    Save JSON data to a specified file within temp_json directory.
    
    Args:
        data (dict): Data to be saved as JSON.
        file_name (str): Filename for the output JSON.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(current_dir, "temp_json")
    os.makedirs(output_dir, exist_ok=True) # Ensure output directory exists
    file_path = os.path.join(output_dir, file_name)
    try:
        with open(file_path, "w") as file:
            json.dump(data, file, indent=4)
    except Exception as e:
        print(f"Error saving JSON file: {e}")

def convert_latlon_to_xy(input_file, output_file):
    """
    Convert latitude and longitude coordinates in input_file to X, Y Cartesian coordinates,
    then save converted data to output_file.
    
    Uses a fixed reference point (lat0, lon0) and assumes flat Earth distance calculations.
    
    Args:
        input_file (str): Path to JSON input file containing lat/lon.
        output_file (str): Filename for output JSON containing x/y.
    """
    # Reference point latitude and longitude
    lat0 = 25.0330  # Latitude of reference point
    lon0 = 121.5654 # Longitude of reference point

    # Approximate distance per degree (in meters)
    distance_per_degree = 111.32 * 1000  # meters per degree

    def calculate_offset(lat, lon, lat0, lon0, distance_per_degree):
        """
        Calculate X and Y offsets in meters from reference point.
        
        Args:
            lat, lon: Target coordinates
            lat0, lon0: Reference coordinates
            distance_per_degree: Conversion factor for degrees to meters
            
        Returns:
            tuple(float, float): X and Y offsets in meters
        """
        X = (lon - lon0) * distance_per_degree  # Horizontal offset (longitude difference)
        Y = (lat - lat0) * distance_per_degree  # Vertical offset (latitude difference)
        return X, Y

    # Load input JSON data
    data = load_json(input_file)

    # Prepare list for converted cell coordinates
    converted_cells = []
    if data:
        for cell in data["cells"]:
            lat = cell["lat"]
            lon = cell["lon"]
            X, Y = calculate_offset(lat, lon, lat0, lon0, distance_per_degree)
            converted_cells.append({
                "name": cell["name"],
                "x": round(X),  # Rounded integer X coordinate
                "y": round(Y)   # Rounded integer Y coordinate
            })

        # Construct output JSON structure
        output_data = {
            "cells": converted_cells
        }

        # Save converted coordinates JSON
        save_json(output_data, output_file)
    else:
        print("Failed to read the input JSON file.")

def load_and_ensure_xy_coordinates(input_file, output_file):
    """
    Load coordinate data from input_file; if lat/lon detected, convert to x/y and save to output_file.
    Then reload and save data again to output_file regardless.
    
    Args:
        input_file (str): Path to input JSON file.
        output_file (str): Filename for output JSON.
    
    Returns:
        dict: JSON data containing cells with x/y coordinates.
    """
    data = load_json(input_file)
    
    # Check if coordinates are lat/lon and convert if needed
    if "lat" in data["cells"][0] and "lon" in data["cells"][0]:
        convert_latlon_to_xy(input_file, output_file)
        data = load_json(output_file)  # Reload after conversion

    # Save the data to output_file regardless of conversion
    save_json(data, output_file)
    
    return data

def check_s1_coordinates(data):
    """
    Verify that cell named 's1' exists and is positioned at (0,0).
    
    Args:
        data (dict): JSON data with cell coordinates.
    
    Exits the program with error message if condition not met.
    """
    if not data or "cells" not in data:
        print("Error: Invalid data format.")
        exit(1)
    
    for cell in data["cells"]:
        if cell.get("name") == "s1":
            x, y = cell.get("x", None), cell.get("y", None)
            if x != 0 or y != 0:
                print("Error: s1 must be at coordinates (0,0).")
                exit(1)
            return True
    
    print("Error: s1 not found in data.")
    exit(1)

def check_duplicate_coordinates(data):
    """
    Check for duplicate cell coordinates or duplicate cell names.
    
    Args:
        data (dict): JSON data with cell coordinates.
    
    Exits program with error message if duplicates found.
    """
    seen = set()
    cell_names = set()  # Track cell names to detect duplicates
    
    for cell in data["cells"]:
        coord = (cell["x"], cell["y"])
        name = cell.get("name")
        
        if coord in seen:
            print(f"Error: Duplicate coordinates found at {coord}.")
            exit(1)
        seen.add(coord)
        
        # Check for duplicate names
        if name in cell_names:
            print(f"Error: Duplicate cell name found: {name}.")
            exit(1)
        cell_names.add(name)

def is_all_in_fourth_quadrant(data):
    """
    Determine if all cell coordinates lie in the fourth quadrant (x>=0 and y<=0).
    
    Args:
        data (dict): JSON data with cell coordinates.
        
    Returns:
        bool: True if all cells in fourth quadrant, False otherwise.
    """
    if not data or "cells" not in data:
        return False
    return all(cell["x"] >= 0 and cell["y"] <= 0 for cell in data["cells"])

def process_coordinates(data):
    """
    Adjust coordinates to ensure all cells are in the fourth quadrant.
    Shifts x values positively if negative minimum x exists,
    and shifts y values negatively if positive maximum y exists.
    
    Args:
        data (dict): JSON data with cell coordinates.
    
    Returns:
        dict: Adjusted data with updated coordinates.
    """
    if not data or "cells" not in data:
        return None
    
    check_s1_coordinates(data)
    check_duplicate_coordinates(data)
    
    x_values = [cell["x"] for cell in data["cells"]]
    y_values = [cell["y"] for cell in data["cells"]]
    min_x = min(x_values, default=0)
    max_y = max(y_values, default=0)
    
    # If already all in fourth quadrant, return as is
    if is_all_in_fourth_quadrant(data):
        return data
    
    # Shift x values to positive if min_x < 0
    if min_x < 0:
        x_offset = abs(min_x)
        for cell in data["cells"]:
            cell["x"] += x_offset
    
    # Shift y values to negative if max_y > 0
    if max_y > 0:
        for cell in data["cells"]:
            cell["y"] -= max_y
    
    return data

def get_all_values_for_gcd(data):
    """
    Extract all absolute x and y coordinate values for GCD calculation.
    
    Args:
        data (dict): JSON data with cell coordinates.
    
    Returns:
        list: List of absolute x and y values.
    """
    if not data or "cells" not in data:
        return []
    return [abs(cell["x"]) for cell in data["cells"]] + [abs(cell["y"]) for cell in data["cells"]]

def gcd_multiple(numbers):
    """
    Calculate the greatest common divisor (GCD) of multiple integers.
    
    Args:
        numbers (list): List of integers.
        
    Returns:
        int: The GCD of all numbers, or 1 if empty.
    """
    if not numbers:
        return 1  # Default GCD to 1 for empty input
    return reduce(math.gcd, numbers)

def calculate_reference_distance(data):
    """
    Calculate Euclidean distance between cells named 's1' and 's2'.
    
    Args:
        data (dict): JSON data with cell coordinates.
    
    Returns:
        int: Rounded distance between s1 and s2.
    
    Exits program if s1 or s2 not found or if distance < 100.
    """
    s1 = next((cell for cell in data["cells"] if cell["name"] == "s1"), None)
    s2 = next((cell for cell in data["cells"] if cell["name"] == "s2"), None)
    
    if not s1 or not s2:
        print("Error: s1 or s2 not found in data.")
        exit(1)
    
    distance = math.sqrt((s2["x"] - s1["x"]) ** 2 + (s2["y"] - s1["y"]) ** 2)
    rounded_distance = round(distance)  # Rounded Euclidean distance
    
    if rounded_distance < 100:
        print("Error: Reference distance must be >= 100 (RIC Test limitation).")
        exit(1)
    
    return rounded_distance

def scale_coordinates_by_gcd(data, gcd):
    """
    Scale cell coordinates by dividing by the gcd and applying multipliers.
    
    Args:
        data (dict): JSON data with cell coordinates.
        gcd (int): Greatest common divisor for scaling.
        
    Returns:
        dict: Data with scaled coordinates.
    """
    for cell in data["cells"]:
        cell["x"] = (cell["x"] // gcd) * 4  # Scale X coordinate
        cell["y"] = (cell["y"] // gcd) * 2  # Scale Y coordinate
    return data

def generate_xy_string(adjusted_coordinates):
    """
    Generate a formatted multiline string representing cell placement by coordinates.
    
    Args:
        adjusted_coordinates (dict): JSON data with scaled coordinates.
        
    Returns:
        str: Multiline string where rows correspond to Y-axis and cell names placed at X positions.
    """
    cells = adjusted_coordinates.get("cells", [])
    
    # Determine min and max Y values to establish row range
    min_y = min(cell["y"] for cell in cells)
    max_y = max(cell["y"] for cell in cells)
    
    # y_offset adjusts negative Y to zero-based indexing
    y_offset = -min_y if min_y < 0 else 0
    max_y_adjusted = max_y + y_offset
    
    # Initialize empty strings for each row (Y coordinate)
    lines = {y: "" for y in range(max_y_adjusted + 1)}
    
    # Sort cells by descending Y (top to bottom), then ascending X (left to right)
    for cell in sorted(cells, key=lambda c: (-c["y"], c["x"])):
        y_value = cell["y"] + y_offset  # Adjust Y to zero-based row index
        x_value = cell["x"]
        name = cell["name"]
        
        line = lines[y_value]
        # Pad line with spaces if not long enough
        if len(line) < x_value:
            line = line.ljust(x_value)
        
        # Insert the cell name at position x_value
        line = line[:x_value] + name + line[x_value + len(name):]
        lines[y_value] = line
    
    # Combine lines into a single string with newline separation, Y from top to bottom
    output_string = "\n".join(lines[y] for y in range(max_y_adjusted, -1, -1))
    
    return output_string

def process_cell_xy_coordinates(input_file, output_file):
    """
    Process cell coordinates through several steps:
    - Load and convert lat/lon to x/y if needed
    - Adjust coordinates so all cells lie in the fourth quadrant
    - Calculate reference distance between s1 and s2
    - Scale coordinates by their greatest common divisor (GCD)
    - Generate a formatted string representation of the coordinates
    
    Args:
        input_file (str): Path to input JSON file containing cell coordinates.
        output_file (str): Filename base for output files.
        
    Returns:
        tuple:
            int: reference_distance - rounded Euclidean distance between s1 and s2
            str: output_string - formatted coordinate string after scaling
            int: original_x_min - minimum X before adjustment
            int: original_x_max - maximum X before adjustment
            int: original_y_min - minimum Y before adjustment
            int: original_y_max - maximum Y before adjustment
    """
    # Filenames for intermediate steps
    converted_file = "converted_xy_coordinates.json"
    processed_file = "process_xy_coordinates_to_fourth_quadrant.json"
    scaled_file = "scaled_coordinates.json"

    # Step 1: Load data and convert lat/lon to x/y if needed
    data = load_and_ensure_xy_coordinates(input_file, converted_file)
    if not data:
        return None, None, None, None, None, None

    # Record original min and max X and Y values before any shifts
    x_values_orig = [cell["x"] for cell in data["cells"]]
    y_values_orig = [cell["y"] for cell in data["cells"]]
    original_x_min, original_x_max = min(x_values_orig), max(x_values_orig)
    original_y_min, original_y_max = min(y_values_orig), max(y_values_orig)

    # Step 2: Adjust coordinates to ensure all cells lie in the fourth quadrant
    processed_data = process_coordinates(data)
    if processed_data:
        save_json(processed_data, processed_file)

    # Step 3: Calculate the reference distance between s1 and s2
    reference_distance = calculate_reference_distance(processed_data)

    # Step 4: Compute GCD of all coordinate absolute values and scale coordinates accordingly
    all_values = get_all_values_for_gcd(processed_data)
    gcd_value = gcd_multiple(all_values)
    scaled_data = scale_coordinates_by_gcd(processed_data, gcd_value)
    save_json(scaled_data, scaled_file)

    # Step 5: Generate formatted string representing the cell coordinates
    output_string = generate_xy_string(scaled_data)

    # Return all relevant results
    return reference_distance, output_string, original_x_min, original_x_max, original_y_min, original_y_max
