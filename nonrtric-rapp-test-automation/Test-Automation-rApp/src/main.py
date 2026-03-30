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
import os  # Operating system related functions (path, file existence, etc.)
import time  # For adding delays (sleep)
import json  # For handling JSON data serialization and deserialization
import threading  # To handle concurrent execution with threads
import requests  # To make HTTP requests if needed (imported but not directly used here)
import pandas as pd  # Data manipulation library (imported but not directly used here)
from flask import Flask, request, jsonify  # Flask web framework for creating API endpoints
import logging  # Standard logging module for status, info, warnings, and errors

# -----------------------------------------------------------------------------------
# Logging configuration: outputs messages to both console and a file named 'test_automation.log'.
# The log format includes timestamp, severity level, logger name, line number, and message.
# -----------------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s",
    handlers=[
        logging.StreamHandler(),        # Output logs to console
        logging.FileHandler("test_automation.log")  # Output logs to a file
    ]
)
logger = logging.getLogger(__name__)  # Get logger instance for this module/script

# -----------------------------------------------------------------------------------
# Import various internal modules for:
# - Simulator config generation
# - Simulator control
# - Interface testing
# - App testing manager
# - Test specification handling
# -----------------------------------------------------------------------------------

# Simulator Configuration Generator
from test_automation_framework.simulator_config_generator.initial_setup import initialize_config
# initialize_config()  # Initialize configuration and environment setup
from test_automation_framework.simulator_config_generator.generate_cell_config import (
    load_cell_config,           # Load cell configuration data from files or DB
    generate_cell_profiles,     # Create detailed cell profiles from raw configs
    calculate_total_number_of_cells  # Compute total cells count for simulator
)
from test_automation_framework.simulator_config_generator.generate_ue_config import (
    load_ue_config,             # Load User Equipment (UE) config data
    generate_ue_profiles        # Generate UE profiles with position info
)
from test_automation_framework.simulator_config_generator.generate_rictest_config import (
    update_rictest_config       # Update the RIC test configuration files with generated data
)
from test_automation_framework.simulator_config_generator.convert_cell_coordinates import (
    process_cell_xy_coordinates  # Convert and process cell XY coordinate data for deployment
)

# Simulator Controller for RIC Test
from test_automation_framework.simulator_controller.rictest_controller import (
    start_rictest_simulation,  # Start simulation on RIC test platform
    stop_rictest_simulation    # Stop running simulation
)

# Interoperability Validators (Interface Tests)
from test_automation_framework.interoperability_validator.o1_interface_test import (
    test_o1_interface,              # Test the O1 interface connectivity and correctness
    monitor_pm_files_continuously   # Continuously monitor performance management (PM) files
)
from test_automation_framework.interoperability_validator.a1_interface_test import (
    test_a1_interface               # Test the A1 interface functionality
)
from test_automation_framework.interoperability_validator.e2_interface_test import (
    test_e2_interface               # Test the E2 interface functionality
)
from test_automation_framework.interoperability_validator.fetch_target_interfaces import (
    get_interfaces_under_test      # Retrieve list of active interfaces to be tested
)

# App Testing Manager for validating app performance and results
from test_automation_framework.app_testing_manager.evaluate_app_performance import (
    parse_pass_criteria,            # Parse pass/fail criteria from test specs
    read_db_config,                 # Read InfluxDB connection config
    compare_two_runs,               # Compare results from two simulation runs
    connect_to_influxdb,            # Connect to InfluxDB database for querying/writing
    fetch_and_calculate_avg,        # Fetch data from DB and calculate averages
    write_test_results_to_influxdb # Write test results and reports to InfluxDB
)
from test_automation_framework.app_testing_manager.trigger_app_under_test import (
    deploy_xapp                    # Deploy the xApp under test during simulation
)

# Test Specification Handler modules for managing test specs and payloads
from test_automation_framework.test_spec_handler.query_test_spec import (
    query_test_spec                # Fetch test specification data from external system
)
from test_automation_framework.test_spec_handler.parse_test_spec import (
    parse_test_spec,               # Parse test spec content for relevant info
    get_total_simulation_time,     # Extract total simulation time from test spec
    get_number_of_simulations      # Extract total number of simulation  from test spec
)
from test_automation_framework.test_spec_handler.write_spec_to_db import (
    write_all_spec_to_influxdb    # Write all test spec details into InfluxDB for record
)
from test_automation_framework.test_spec_handler.load_gnb_config import (
    generate_payload_from_gnb_config  # Generate payload data files from gNB configs
)
from test_automation_framework.test_spec_handler.teiv_service_sender import (
    send_payload_to_teiv_kafka    # Send generated payload to TEIV Kafka service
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
    Load a boolean configuration flag from a file.
    Supports typical boolean strings (true/false, yes/no, 1/0).
    Returns the default value if file or key is missing or invalid.
    """
    if not os.path.exists(file_path):
        logger.warning(f"Config file {file_path} not found. Using default for {key}: {default}")
        return default
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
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
    return default

# Load feature flags from configuration file with sensible defaults
ENABLE_KAFKA_SEND = load_config_bool(config_path, "ENABLE_KAFKA_SEND", True)
ENABLE_TEST_SPEC_GENERATION = load_config_bool(config_path, "ENABLE_TEST_SPEC_GENERATION", True)
ENABLE_INTERFACE_CHECK = load_config_bool(config_path, "ENABLE_INTERFACE_CHECK", True)
ENABLE_FIRST_SIM = load_config_bool(config_path, "ENABLE_FIRST_SIM", True)
ENABLE_SECOND_SIM = load_config_bool(config_path, "ENABLE_SECOND_SIM", True)

def start_pm_monitor_if_needed():
    """
    Start the performance management (PM) monitoring thread if not already running.
    Runs as a daemon thread so it exits automatically on main thread exit.
    """
    global pm_monitor_thread
    if pm_monitor_thread is None or not pm_monitor_thread.is_alive():
        pm_monitor_thread = threading.Thread(target=monitor_pm_files_continuously, daemon=True)
        pm_monitor_thread.start()
        logger.info("[PM Monitor] PM monitoring thread started.")

def main():
    """
    Main orchestration function:
    - Load and parse test specification
    - Generate simulator configuration files (cell, UE profiles, etc.)
    - Optionally send configuration payloads to Kafka service
    - Run first simulation without apps, run interface tests if enabled
    - Collect and analyze simulation data from InfluxDB
    - Run second simulation with apps, deploy apps, collect results
    - Compare and store test results in InfluxDB
    """
    
    start_pm_monitor_if_needed()
    initialize_config()
    # Test specification and configuration generation
    if ENABLE_TEST_SPEC_GENERATION:
        logger.info("Waiting for new test specification...")
        logger.info("Querying test specification...")
        time.sleep(10)  # Wait before querying

        test_spec = query_test_spec()
        logger.info("Test specification received:")
        logger.info(json.dumps(test_spec, indent=4))
        
        parse_test_spec(test_spec)
        number_of_simulations = 2
        total_simulation_time = get_total_simulation_time(test_spec)
        #total_simulation_time = get_total_simulation_time(test_spec)
        if not isinstance(total_simulation_time, (int, float)) or total_simulation_time <= 0:
            logger.warning("Invalid totalSimulationTime in test spec; defaulting to 300 seconds.")
            total_simulation_time = 300
        logger.info(f"Total simulation time set to {total_simulation_time} seconds.")

        # Load base cell and UE configuration
        cell_data = load_cell_config()
        logger.info("Loaded cell configuration:")
        logger.info(json.dumps(cell_data, indent=4))

        ue_data = load_ue_config()
        logger.info("Loaded UE configuration:")
        logger.info(json.dumps(ue_data, indent=4))

        # Generate payload from gNB configuration files
        input_gnb_path = os.path.join(
            base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "input_gnb_config.json"
        )
        output_payload_path = os.path.join(
            base_dir, "test_automation_framework", "simulator_config_generator", "temp_json", "output_gnb_config.json"
        )

        generate_payload_from_gnb_config(input_gnb_path, output_payload_path)

        # Send payload to Kafka if enabled
        if ENABLE_KAFKA_SEND:
            logger.info("Kafka sending ENABLED. Sending payload to TEIV Kafka service...")
            send_payload_to_teiv_kafka(output_payload_path)
        else:
            logger.info("Kafka sending DISABLED. Skipping payload sending.")

    pass_criteria = parse_pass_criteria()


    cell_profiles, positions = generate_cell_profiles(cell_data)
    ue_profiles = generate_ue_profiles(ue_data)

    with open(os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "output_cell_config.json"), "w") as f:
        json.dump(cell_profiles, f, indent=4)

    with open(os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "cell_positions.json"), "w") as f:
        json.dump({"cells": positions}, f, indent=4)

    with open(os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "output_ue_config.json"), "w") as f:
        json.dump(ue_profiles, f, indent=4)

    total_number_of_cells = calculate_total_number_of_cells(cell_data)

    output_file = os.path.join(
        "test_automation_framework", "simulator_config_generator", "temp_json", "converted_xy_coordinates.json"
    )

    logger.info("Processing cell deployment settings...")
    reference_distance, output_string = process_cell_xy_coordinates(
        os.path.join("test_automation_framework", "simulator_config_generator", "temp_json", "cell_positions.json"),
        output_file,
    )

    logger.info(f"Reference Distance: {reference_distance}")
    logger.info(f"Output String: {output_string}")


    write_all_spec_to_influxdb()
    time.sleep(10)

    update_rictest_config(
        cell_profiles,
        ue_profiles,
        total_number_of_cells,
        "RIC_Test_Config",
        reference_distance,
        output_string,
        pass_criteria,
        
    )
    for i in range(number_of_simulations):
        logger.info(f"========== Starting simulation round {i+1} of {number_of_simulations} ==========")

        # ----------------------------
        # First Simulation Phase
        # ----------------------------
        if ENABLE_FIRST_SIM:
            logger.info("========== [PHASE 1] Starting First Simulation (Without Apps) ==========")
            resp = start_rictest_simulation(config_filename="Updated_RIC_Test_Config", config_dir="config/viavi_config")
            if resp in [200, 202]:
                logger.info(f"[PHASE 1] First simulation started successfully with HTTP status: {resp}")
            else:
                logger.warning(f"[PHASE 1] Failed to start first simulation. HTTP status: {resp}")

            # Allow time for interfaces to stabilize/connect
            time.sleep(10)

            # Perform interface tests if enabled
            if ENABLE_INTERFACE_CHECK:
                interfaces = get_interfaces_under_test()
                interface_tests = {
                    "near-rt-ric.a1": test_a1_interface,
                    "near-rt-ric.e2": test_e2_interface,
                    "smo.o1": test_o1_interface,
                }
                results = {iface: func() for iface, func in interface_tests.items() if iface in interfaces}
                if not results:
                    logger.info("[INFO] No applicable interfaces found to test.")
                else:
                    logger.info("\n✅ [FINAL SUMMARY] Interface Test Results:")
                    for iface, passed in results.items():
                        logger.info(f"  {iface} → {'PASSED' if passed else 'FAILED'}")
            else:
                logger.info("Interface testing disabled, skipping interface checks.")

            logger.info("[PHASE 1] Waiting for the first simulation ...")
            time.sleep(total_simulation_time / 2)

            logger.info("[PHASE 1] Stopping first simulation...")
            stop_res = stop_rictest_simulation()
            logger.info(f"[PHASE 1] First simulation stopped with result: {stop_res}")
            time.sleep(10)
        else:
            logger.info("First simulation disabled, skipping.")

        # ----------------------------
        # Database connection and second simulation phase
        # ----------------------------
        db_config = None
        if ENABLE_FIRST_SIM or ENABLE_SECOND_SIM:
            db_config = read_db_config()
            logger.info(f"Loaded db_config: {db_config}")
            time.sleep(50)

        if db_config:
            logger.info("Database configuration loaded successfully.")
            client = connect_to_influxdb(db_config)
            if client:
                first_run_data = None

                if ENABLE_FIRST_SIM:
                    logger.info("[PHASE 1] Fetching data from first simulation...")
                    fields = [target["targetName"] for target in pass_criteria]
                    duration = max(int(total_simulation_time / 2 + 20), 30)
                    time_range = f"-{duration}s"
                    time.sleep(5)
                    first_run_data = fetch_and_calculate_avg(client, db_config, fields, time_range)
                    time.sleep(10)

                if ENABLE_SECOND_SIM:
                    logger.info("========== [PHASE 2] Starting Second Simulation (With Apps) ==========")
                    logger.info("[PHASE 2] Starting second simulation...")
                    resp = start_rictest_simulation(config_filename="Updated_RIC_Test_Config", config_dir="config/viavi_config")
                    if resp in [200, 202]:
                        logger.info(f"[PHASE 2] Second simulation started successfully. Status: {resp}")
                    else:
                        logger.warning("[PHASE 2] Failed to start second simulation.")

                    logger.info("[PHASE 2] Deploying apps...")
                    deploy_xapp()

                    logger.info("[PHASE 2] Waiting for second simulation to complete...")
                    time.sleep((total_simulation_time / 2) + 20)

                    logger.info("[PHASE 2] Stopping second simulation...")
                    stop_res = stop_rictest_simulation()
                    logger.info(f"[PHASE 2] Second simulation stopped. Result: {stop_res}")

                    logger.info("[PHASE 2] Fetching data from second simulation...")
                    duration = max(int(total_simulation_time / 2 + 30), 30)
                    time_range = f"-{duration}s"
                    time.sleep(5)
                    second_run_data = fetch_and_calculate_avg(client, db_config, fields, time_range)

                    # Compare the two simulation runs and interface test results (if interface testing enabled)
                    test_report_json = compare_two_runs(
                        first_run_data,
                        second_run_data,
                        pass_criteria,
                        results if ENABLE_INTERFACE_CHECK else {}
                    )

                    # Write the test report to the database
                    write_test_results_to_influxdb(test_report_json, db_config)

                    logger.info("📄 All test steps completed successfully.")
                    logger.info("✅ Test report generated and stored in InfluxDB.")
                    logger.info("Waiting for next test specification upload via TME API...\n")

                else:
                    logger.info("Second simulation disabled, skipping.")
            else:
                logger.warning("Failed to connect to InfluxDB client.")
        else:
            logger.warning("Failed to load database configuration or disabled.")

        logger.info("Process completed. Waiting for next test specification upload via TME API...\n")

uploaded_test_spec = None  # Global variable to store uploaded test spec
triggered = False
lock = threading.Lock()

def thread_main():
    global triggered
    try:
        main()
    except Exception as e:
        logger.error(f"[ERROR] Exception in main(): {e}")
    finally:
        with lock:
            triggered = False

@app.route("/upload_test_spec", methods=["POST"])
def upload_test_spec():
    """
    API endpoint for uploading test specification JSON.
    Stores the uploaded spec and triggers test automation run.
    """
    global uploaded_test_spec, triggered

    data = request.get_json()
    if not data:
        logger.warning("[UPLOAD] No JSON data received.")
        return jsonify({"error": "No JSON data received"}), 400

    with lock:
        if triggered:
            logger.info("[STATUS] Simulation already running, ignoring upload.")
            return jsonify({"status": "already running"}), 429

        uploaded_test_spec = data
        logger.info("[UPLOAD] Test specification uploaded successfully.")
        logger.info("[STATUS] Starting simulation thread...")

        triggered = True
        threading.Thread(target=thread_main, daemon=True).start()

        return jsonify({"status": "test spec uploaded, simulation started"}), 200

if __name__ == "__main__":
    logger.info("Starting Flask server on 0.0.0.0:8080")
    app.run(host="0.0.0.0", port=8080)
