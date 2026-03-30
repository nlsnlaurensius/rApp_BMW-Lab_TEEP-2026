"""
main1:
An alternative main function designed for flexible, local testing. 
It does NOT require test specifications to be uploaded through the TME API. 
Users can freely upload any JSON-format config files without being restricted to the RIC Test format.
This approach provides greater flexibility for development and debugging, bypassing TME and RIC Test format limitations.
Additionally, main1 uses if-else logic to handle different incoming test specifications differently based on their type.

main:
The primary main function that manages the test automation workflow integrated with TME.
It requires test specifications to be uploaded via the TME API and enforces RIC Test format compliance.
This function is intended for standardized, controlled test execution in production-like environments.
"""
import os              # OS-level operations (paths, file checks, etc.)
import time            # Sleep and timing utilities
import json            # JSON serialization/deserialization
import threading       # For running concurrent threads
import requests        # HTTP requests (imported but not directly used here)
import pandas as pd    # Data manipulation (imported but not directly used here)
from flask import Flask, request, jsonify  # Flask framework for REST API
import logging         # Logging support

# -------------------- Logging Configuration --------------------
# Logs to console and file 'test_automation.log' with detailed formatting
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# -------------------- Simulator Configuration Generator --------------------
from test_automation_framework.simulator_config_generator.initial_setup import initialize_config
# initialize_config()  # Initialize configuration and environment setup
from test_automation_framework.simulator_config_generator.generate_cell_config import (
    load_cell_config,                 # Load cell configuration data
    generate_cell_profiles,           # Generate detailed cell profiles
    calculate_total_number_of_cells   # Calculate total cell count
)
from test_automation_framework.simulator_config_generator.generate_ue_config import (
    load_ue_config,                   # Load User Equipment (UE) configuration data
    generate_ue_profiles              # Generate UE profiles with positions
)
from test_automation_framework.simulator_config_generator.generate_rictest_config import (
    update_rictest_config             # Update RIC Test platform configuration files
)
from test_automation_framework.simulator_config_generator.convert_cell_coordinates import (
    process_cell_xy_coordinates       # Process cell XY coordinates for deployment
)

# -------------------- Simulator Controller --------------------
from test_automation_framework.simulator_controller.rictest_controller import (
    start_rictest_simulation,        # Start simulation on RIC Test platform
    stop_rictest_simulation          # Stop running simulation
)

# -------------------- Interface Testing (Interoperability Validation) --------------------
from test_automation_framework.interoperability_validator.o1_interface_test import (
    test_o1_interface,               # Test O1 interface connectivity and correctness
    monitor_pm_files_continuously    # Continuous monitoring of PM files
)
from test_automation_framework.interoperability_validator.a1_interface_test import (
    test_a1_interface                # Test A1 interface functionality
)
from test_automation_framework.interoperability_validator.e2_interface_test import (
    test_e2_interface                # Test E2 interface functionality
)
from test_automation_framework.interoperability_validator.fetch_target_interfaces import (
    get_interfaces_under_test,       # Get currently active interfaces for testing
    get_ricapps_under_test             # Get currently ric app for deploying
)

# -------------------- Application Testing Manager --------------------
from test_automation_framework.app_testing_manager.evaluate_app_performance import (
    parse_pass_criteria,             # Parse pass/fail criteria from test spec
    read_db_config,                  # Read InfluxDB connection config
    compare_two_runs,                # Compare two simulation run results
    connect_to_influxdb,             # Connect to InfluxDB for querying/writing
    fetch_and_calculate_avg,         # Fetch data and compute averages from DB
    write_test_results_to_influxdb  # Write test results back to InfluxDB
)
from test_automation_framework.app_testing_manager.trigger_app_under_test import (
    deploy_xapp                     # Deploy xApp during simulation
)

# -------------------- Test Specification Handler --------------------
from test_automation_framework.test_spec_handler.parse_test_spec import (
    parse_test_spec,                # Parse test specification content
    get_total_simulation_time,      # Extract total simulation time from spec
    get_number_of_simulations       # Extract number of simulation runs from spec
)
from test_automation_framework.test_spec_handler.write_spec_to_db import (
    write_all_spec_to_influxdb     # Write test spec details into InfluxDB
)
from test_automation_framework.test_spec_handler.load_gnb_config import (
    generate_payload_from_gnb_config,  # Generate payload files from gNB configs
    generate_payload_from_gnb_config_wifi
)
from test_automation_framework.test_spec_handler.teiv_service_sender import (
    send_payload_to_teiv_kafka     # Send generated payload to TEIV Kafka service
)

from test_automation_framework.simulator_config_generator.ns3_simulator_config import (
    trigger_ns3_execute
)

from test_automation_framework.simulator_config_generator.hypatia_topology.paper.satellite_networks_state.run_starlink_with_config import (
run_with_config
)
# -----------------------------------------------------------------------------------
# Flask application instance to provide REST API for triggering test automation flow
# -----------------------------------------------------------------------------------
app = Flask(__name__)

# Global thread synchronization primitives
triggered = False  # Flag indicating if a test run is currently active
lock = threading.Lock()  # Thread lock to protect concurrent access to 'triggered'
pm_monitor_thread = None  # Background thread for monitoring PM files continuously

# Base directory path of the script, used for relative paths
base_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(base_dir, "config", "function_select.conf")  # Path to feature flag config file


def load_config_bool(file_path, key, default=True):
    """
    Load a boolean configuration flag from a given config file.
    Supports common boolean strings: true/false, yes/no, 1/0, on/off.
    If the config file or key is missing or invalid, returns the specified default value.
    """
    if not os.path.exists(file_path):
        logger.warning(f"Config file {file_path} not found. Using default for {key}: {default}")
        return default
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            # Ignore comments and lines without '=' sign
            if line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                val = v.strip().lower()
                if val in ("true", "1", "yes", "on"):
                    return True
                elif val in ("false", "0", "no", "off"):
                    return False
                else:
                    logger.warning(f"Config key {key} has invalid value '{v.strip()}'. Using default: {default}")
                    return default
    # If key not found, return default
    return default

# Load feature flags from configuration file, applying sensible default values
ENABLE_KAFKA_SEND = load_config_bool(config_path, "ENABLE_KAFKA_SEND", True)
ENABLE_TEST_SPEC_GENERATION = load_config_bool(config_path, "ENABLE_TEST_SPEC_GENERATION", True)
ENABLE_INTERFACE_CHECK = load_config_bool(config_path, "ENABLE_INTERFACE_CHECK", True)
ENABLE_FIRST_SIM = load_config_bool(config_path, "ENABLE_FIRST_SIM", True)
ENABLE_SECOND_SIM = load_config_bool(config_path, "ENABLE_SECOND_SIM", True)

def start_pm_monitor_if_needed():
    """
    Starts a background thread to continuously monitor performance management (PM) files.
    The thread runs as a daemon so it automatically exits when the main program exits.
    Ensures only one monitoring thread is running at any time.
    """
    global pm_monitor_thread
    if pm_monitor_thread is None or not pm_monitor_thread.is_alive():
        pm_monitor_thread = threading.Thread(target=monitor_pm_files_continuously, daemon=True)
        pm_monitor_thread.start()
        logger.info("[PM Monitor] PM monitoring thread started.")

def main():
    """
    Main orchestration function that manages the entire test automation workflow.
    
    This function acts as the central coordinator that sequentially executes all 
    the necessary steps involved in the automated testing process. It handles:
    - Loading and parsing the test specification provided by the user.
    - Generating the simulator configuration files such as cell and UE profiles.
    - Optionally sending configuration payloads to an external Kafka service.
    - Running the first phase of simulation without deploying any applications.
    - Performing interface connectivity and functionality tests if enabled.
    - Collecting and analyzing simulation data from the InfluxDB database.
    - Running the second phase of simulation with applications deployed.
    - Comparing results between simulations and generating test reports.
    - Writing the final test results and reports back to the database.
    
    In short, this function orchestrates the complete testing lifecycle from input
    specifications to final reporting, ensuring each step happens in the correct order
    and handles error situations appropriately.
    """
    
    global uploaded_test_spec

    logger.info("Waiting for uploaded test specification...")

    if not uploaded_test_spec:
        logger.warning("No test specification uploaded. Aborting.")
        return

    test_spec = uploaded_test_spec
    uploaded_test_spec = None

    logger.info("Test specification received:")
    logger.info(json.dumps(test_spec, indent=4))

    # 🧠 Step 1: Parse and get source_type 
    test_type = parse_test_spec(test_spec)
    if test_type == "viavi":
        logger.info("Test type is 'viavi'. Saving uploaded spec to config folder.")

        config_dir = os.path.join(base_dir, "config","viavi_config")
        os.makedirs(config_dir, exist_ok=True)

        file_name = "test_spec.json" 
        file_path = os.path.join(config_dir, file_name)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(test_spec, f, indent=4, ensure_ascii=False)

        logger.info(f"Viavi test spec saved to {file_path}")   
        if ENABLE_TEST_SPEC_GENERATION:  # Proceed only if test spec generation is enabled
            start_pm_monitor_if_needed()  # Start PM monitoring thread if required
            
            initialize_config()  # Initialize configuration and environment setup
            
            number_of_simulations = get_number_of_simulations(test_spec)  # Extract simulation count

            total_simulation_time = get_total_simulation_time(test_spec)  # Extract total sim time

            if not isinstance(total_simulation_time, (int, float)) or total_simulation_time <= 0:
                # Validate simulation time; fallback to 300s if invalid
                logger.warning("Invalid totalSimulationTime in test spec; defaulting to 300 seconds.")
                total_simulation_time = 300

            logger.info(f"Total simulation time set to {total_simulation_time} seconds.")  # Log sim time

            cell_data = load_cell_config()  # Load base cell configuration data
            logger.info("Loaded cell configuration:")  # Log loading cell config
            logger.info(json.dumps(cell_data, indent=4))  # Print cell config JSON
            ue_data = load_ue_config()  # Load UE (User Equipment) configuration data
            logger.info("Loaded UE configuration:")  # Log loading UE config
            logger.info(json.dumps(ue_data, indent=4))  # Print UE config JSON
          # Build file path for input gNB configuration JSON
            input_gnb_path = os.path.join(
                base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "input_gnb_config.json"
            )
            # Build file path for output payload JSON
            output_payload_path = os.path.join(
                base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "output_gnb_config.json"
            )


            if ENABLE_KAFKA_SEND:  # If Kafka sending enabled
                generate_payload_from_gnb_config(input_gnb_path, output_payload_path)  # Generate payload from gNB config
                logger.info("Kafka sending ENABLED. Sending payload to TEIV Kafka service...")  # Log Kafka send
                send_payload_to_teiv_kafka(output_payload_path)  # Send payload to Kafka service
            else:
                logger.info("Kafka sending DISABLED. Skipping payload sending.")  # Log skip Kafka send


            pass_criteria = parse_pass_criteria(test_spec)  # Parse pass/fail criteria from test spec

            cell_profiles, positions = generate_cell_profiles(cell_data)  # Generate detailed cell profiles & positions

            # Define path for saving cell profile JSON
            cell_profile_path = os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "output_cell_config.json")
            with open(cell_profile_path, "w") as f:  # Open file to write cell profiles
                json.dump(cell_profiles, f, indent=4)  # Save cell profiles as formatted JSON

            # Define path for saving cell positions JSON
            cell_pos_path = os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "cell_positions.json")
            with open(cell_pos_path, "w") as f:  # Open file to write cell positions
                json.dump({"cells": positions}, f, indent=4)  # Save cell positions wrapped in dict

            total_cells = calculate_total_number_of_cells(cell_data)  # Calculate total number of cells

            # Define path for saving converted XY coordinates JSON
            xy_output_path = os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "converted_xy_coordinates.json")
            logger.info("Processing cell deployment coordinates...")  # Log coordinate processing step
            
            # Process cell XY coordinates and get metrics and bounding box
            reference_distance, output_string, x_min, x_max, y_min, y_max = process_cell_xy_coordinates(
                cell_pos_path, xy_output_path
            )
            logger.info(f"Reference Distance: {reference_distance}")  # Log reference distance result
            logger.info(f"Output String: {output_string}")  # Log coordinate output string

            # Generate UE profiles with coordinate bounds and reference distance
            ue_profiles = generate_ue_profiles(ue_data, x_min, x_max, y_min, y_max, reference_distance)

            # Define path for saving UE profiles JSON
            ue_profile_path = os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "output_ue_config.json")
            with open(ue_profile_path, "w") as f:  # Open file to write UE profiles
                json.dump(ue_profiles, f, indent=4)  # Save UE profiles formatted JSON

            write_all_spec_to_influxdb()  # Write full test specification details to InfluxDB

            # Update RIC Test platform configuration files with all generated data
            update_rictest_config(cell_profiles, ue_profiles, total_cells, "RIC_Test_Config", reference_distance, output_string, pass_criteria)
            logger.info("Configuration generated and updated successfully.")  # Log success message
        else:
            logger.info("Test specification generation is disabled. Skipping related steps.")  # Log disabled status

        for i in range(number_of_simulations):  # Loop through each simulation round
            logger.info(f"========== Starting simulation round {i+1} of {number_of_simulations} ==========")  # Log round start

            if ENABLE_FIRST_SIM:  # If first simulation enabled
                logger.info("========== [PHASE 1] Starting First Simulation (Without Apps) ==========")  # Log phase start
                resp = start_rictest_simulation(config_filename="Updated_RIC_Test_Config", config_dir="config/viavi_config")  # Start simulation
                
                logger.info(f"[PHASE 1] HTTP response status: {resp} (type: {type(resp)})")  # Log response status
                
                try:
                    resp_int = int(resp)  # Convert response to integer HTTP status code
                except Exception as e:
                    logger.error(f"Failed to convert response to int: {e}")  # Log conversion error
                    resp_int = None  # Assign None on failure

                if resp_int in [200, 201]:  # Success status codes
                    logger.info(f"[PHASE 1] First simulation started successfully with HTTP status: {resp_int}")  # Log success
                else:
                    logger.warning(f"[PHASE 1] Failed to start first simulation. HTTP status: {resp_int}")  # Log failure

                time.sleep(10)  # Wait 10 seconds for interfaces to stabilize/connect

                if ENABLE_INTERFACE_CHECK:  # If interface checks enabled
                    interfaces = get_interfaces_under_test()  # Get interfaces to test
                    
                    interface_tests = {  # Map interface names to test functions
                        "near-rt-ric.a1": test_a1_interface,
                        "near-rt-ric.e2": test_e2_interface,
                        "smo.o1": test_o1_interface,
                    }
                    # Run applicable interface tests and gather results
                    results = {iface: func() for iface, func in interface_tests.items() if iface in interfaces}
                    
                    if not results:  # No interfaces found
                        logger.info("[INFO] No applicable interfaces found to test.")  # Log info
                    else:
                        logger.info("\n✅ [FINAL SUMMARY] Interface Test Results:")  # Summary log
                        for iface, passed in results.items():
                            logger.info(f"  {iface} → {'PASSED' if passed else 'FAILED'}")  # Log each result
                else:
                    logger.info("Interface testing disabled, skipping interface checks.")  # Log skip

                logger.info("[PHASE 1] Waiting for the first simulation ...")  # Log wait message
                
                time.sleep(total_simulation_time / 2)  # Wait half the simulation time

                logger.info("[PHASE 1] Stopping first simulation...")  # Log stopping message
                
                stop_res = stop_rictest_simulation()  # Stop simulation
                
                logger.info(f"[PHASE 1] First simulation stopped with result: {stop_res}")  # Log stop result
                
                time.sleep(10)  # Wait 10 seconds after stopping
            else:
                logger.info("First simulation disabled, skipping.")  # Log skip first sim

            db_config = None  # Initialize DB config holder
            
            if ENABLE_FIRST_SIM or ENABLE_SECOND_SIM:  # Load DB config if any sim phase enabled
                db_config = read_db_config()  # Read InfluxDB configuration

            if db_config:  # If DB config loaded successfully
                logger.info("Database configuration loaded successfully.")  # Log success
                client = connect_to_influxdb(db_config)  # Connect to InfluxDB
                
                if client:  # If DB client connection successful
                    first_run_data = None  # Initialize first run data
                    
                    if ENABLE_FIRST_SIM:  # Fetch first simulation data if enabled
                        logger.info("[PHASE 1] Fetching data from first simulation...")  # Log fetching
                        
                        # List of data fields to query from DB for pass criteria targets
                        fields = [target["targetName"] for target in pass_criteria]
                        
                        # Define time window to fetch data: max of half sim time + buffer or 30 seconds
                        duration = max(int(total_simulation_time / 2 + 20), 30)
                        time_range = f"-{duration}s"  # InfluxDB time range format
                        
                        time.sleep(5)  # Wait before querying
                        
                        # Fetch and calculate average metrics from DB within time range
                        first_run_data = fetch_and_calculate_avg(client, db_config, fields, time_range)
                        
                        time.sleep(10)  # Wait after fetching data

                    if ENABLE_SECOND_SIM:  # If second simulation enabled
                        logger.info("========== [PHASE 2] Starting Second Simulation (With Apps) ==========")  # Log phase start
                        
                        logger.info("[PHASE 2] Starting second simulation...")  # Log start
                        
                        resp = start_rictest_simulation(config_filename="Updated_RIC_Test_Config", config_dir="config/viavi_config")  # Start sim
                        
                        if resp in [200, 202]:  # Success HTTP statuses
                            logger.info(f"[PHASE 2] Second simulation started successfully. Status: {resp}")  # Log success
                        else:
                            logger.warning("[PHASE 2] Failed to start second simulation.")  # Log failure
                        ricapps = get_ricapps_under_test()
                        logger.info(f"[PHASE 2] Deploying apps: {ricapps if ricapps else 'No apps found'}")

                        if ricapps:
                            xapp_list = [app for app in ricapps if "xapp" in app]
                            print(xapp_list)
                            if xapp_list:
                                deploy_xapp(xapp_list)  # Deploy all xApps at once
                            else:
                                logger.info("No xApps found to deploy.")
                        else:
                            logger.info("No apps found to deploy.")

                        logger.info("[PHASE 2] Waiting for second simulation to complete...")
                        time.sleep((total_simulation_time / 2) + 20)  # Wait half sim time + buffer
                        
                        logger.info("[PHASE 2] Stopping second simulation...")  # Log stopping sim
                        
                        stop_res = stop_rictest_simulation()  # Stop sim
                        
                        logger.info(f"[PHASE 2] Second simulation stopped. Result: {stop_res}")  # Log stop result

                        logger.info("[PHASE 2] Fetching data from second simulation...")  # Log fetching data
                        
                        duration = max(int(total_simulation_time / 2 + 30), 30)  # Define fetch duration
                        
                        time_range = f"-{duration}s"  # InfluxDB time range format
                        
                        time.sleep(5)  # Wait before fetching
                        
                        second_run_data = fetch_and_calculate_avg(client, db_config, fields, time_range)  # Fetch second run data

                        # Compare results of first and second runs and interface test results if any
                        test_report_json = compare_two_runs(
                            first_run_data,
                            second_run_data,
                            pass_criteria,
                            results if ENABLE_INTERFACE_CHECK else {}
                        )

                        write_test_results_to_influxdb(test_report_json, db_config)  # Write test report to DB

                        logger.info("📄 All test steps completed successfully.")  # Log all steps done
                        
                        logger.info("✅ Test report generated and stored in InfluxDB.")  # Log success
                        
                        logger.info("Waiting for next test specification upload via TME API...\n")  # Wait message
                    else:
                        logger.info("Second simulation disabled, skipping.")  # Log skip second sim
                else:
                    logger.warning("Failed to connect to InfluxDB client.")  # Log DB connection fail
            else:
                logger.warning("Failed to load database configuration or disabled.")  # Log DB config fail
    elif test_type == "test_case":
        logger.info("Test type is 'test_case'. Saving uploaded spec to config folder and ending process.")

        config_dir = os.path.join(base_dir, "config")
        os.makedirs(config_dir, exist_ok=True)  

        file_name = "test_case.json"  
        file_path = os.path.join(config_dir, file_name)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(test_spec, f, indent=4, ensure_ascii=False)

        logger.info(f"Test case saved to {file_path}")
    elif test_type == "ns3_wifi":
        if ENABLE_TEST_SPEC_GENERATION:  # Proceed only if test spec generation is enabled
            input_gnb_path = os.path.join(
                base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "input_gnb_config.json"
            )
            # Build file path for output payload JSON
            output_payload_path = os.path.join(
                base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "output_gnb_config.json"
            )
            
            generate_payload_from_gnb_config_wifi(input_gnb_path, output_payload_path)  # Generate payload from gNB config

            if ENABLE_KAFKA_SEND:  # If Kafka sending enabled
                logger.info("Kafka sending ENABLED. Sending payload to TEIV Kafka service...")  # Log Kafka send
                send_payload_to_teiv_kafka(output_payload_path)  # Send payload to Kafka service
                trigger_ns3_execute()
            else:
                logger.info("Kafka sending DISABLED. Skipping payload sending.")  # Log skip Kafka send
    elif test_type == "ntn":
        if ENABLE_TEST_SPEC_GENERATION:
            try:
                run_with_config(test_spec)
            except Exception as e:
                logger.error(f"Error in run_with_config: {str(e)}")
                ntn_spec_path = os.path.join(base_dir, "config", "ntn_test_spec.json")
                os.makedirs(os.path.dirname(ntn_spec_path), exist_ok=True)
                with open(ntn_spec_path, "w", encoding="utf-8") as f:
                    json.dump(test_spec, f, indent=4, ensure_ascii=False)
                run_with_config(ntn_spec_path)


    logger.info("Process completed. Waiting for next test specification upload via TME API...\n")  # Log end


uploaded_test_spec = None  # Global variable to hold uploaded test specification
triggered = False  # Flag to indicate if simulation thread is running
lock = threading.Lock()  # Lock object for thread-safe access to shared variables


def thread_main():
    """
    Entry point for the simulation thread to run main() with exception handling.
    """
    global triggered  # Use global triggered flag
    
    try:
        main()  # Run main workflow
    except Exception as e:
        logger.error(f"[ERROR] Exception in main(): {e}")  # Log exception
    finally:
        with lock:
            triggered = False  # Reset flag to allow next run


@app.route("/upload_test_spec", methods=["POST"])
def upload_test_spec():
    """
    Flask API endpoint to receive test specification JSON and trigger simulation thread.
    """
    global uploaded_test_spec, triggered  # Use global variables

    data = request.get_json()  # Get JSON payload from POST request
    
    if not data:  # If no JSON provided
        logger.warning("[UPLOAD] No JSON data received in the request.")  # Log warning
        return jsonify({"error": "No JSON data received"}), 400  # Return HTTP 400

    with lock:  # Acquire lock for thread-safe access
        if triggered:  # If simulation is already running
            logger.info("[STATUS] Simulation already running, ignoring upload trigger.")  # Log status
            return jsonify({"status": "already running"}), 429  # Return HTTP 429 (Too Many Requests)

        uploaded_test_spec = data  # Store uploaded test spec globally
        
        logger.info("[UPLOAD] Test specification successfully uploaded.")  # Log upload success
        
        logger.info("[STATUS] Starting simulation thread...")  # Log starting thread
        
        triggered = True  # Set flag indicating simulation is running
        
        threading.Thread(target=thread_main, daemon=True).start()  # Start simulation in background thread
        
        return jsonify({"status": "test spec uploaded, simulation started"}), 200  # Return success response


if __name__ == "__main__":
    # Start Flask API server on all interfaces at port 8080
    logger.info("Waiting for TME notification to trigger test specification update...")  # Log startup message
    app.run(host="0.0.0.0", port=8080)  # Run Flask app to listen for API calls

