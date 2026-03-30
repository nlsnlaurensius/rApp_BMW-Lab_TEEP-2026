import json
import os
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
import logging

logger = logging.getLogger(__name__)

def load_init_conf(filename="init.conf"):
    """
    Load key-value pairs from an init.conf file.

    Input:
        filename (str): Path to the init.conf file.

    Output:
        dict: Dictionary containing config key-value pairs.
    """
    config = {}
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip()
    return config


# Load InfluxDB connection info from init.conf
base_dir = os.path.dirname(os.path.abspath(__file__))
conf_path = os.path.normpath(os.path.join(base_dir, "..", "..", "config", "init.conf"))
conf = load_init_conf(conf_path)

influxdb_host = conf.get("influxdb_host", "192.168.8.121")
influxdb_port = conf.get("influxdb_port", "30001")
url = f"http://{influxdb_host}:{influxdb_port}"

# InfluxDB configuration
bucket = "joe_thesis_test_spec"
org = "ESUseCase"
token = "6DH4UsdiCDVUbfaxkNNIsYVw7FX1bTCw"


def safe_float(value):
    """
    Safely convert a value to float.
    Returns 0.0 if conversion fails.

    Input:
        value: Any value to convert to float.

    Output:
        float: Converted float or 0.0 on failure.
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def write_all_spec_to_influxdb():
    """
    Reads JSON configuration files from 'simulator_config_generator/temp_json' and writes
    the parsed data into InfluxDB as time-series points for:
        - Cell_Config
        - UE_Config
        - Pass_Criteria
        - output_gnb_config.json

    Input:
        None (reads files from fixed locations relative to script)

    Output:
        None (writes data into InfluxDB, logs progress and errors)
    """
    client = InfluxDBClient(url=url, token=token, org=org)
    write_api = client.write_api(write_options=SYNCHRONOUS)

    json_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "simulator_config_generator", "temp_json"))

    # ==== Cell_Config ====
    try:
        with open(os.path.join(json_dir, "input_cell_config.json")) as f:
            data = json.load(f)
            for cell_type in data.get("Cell_Config", []):
                cfg = cell_type["cellsConfig"][0]
                point = Point("cell_config") \
                    .field("cell_type_name", cell_type["Cell Type Name"]) \
                    .field("number_of_cells", cell_type["Number of Cells"]) \
                    .field("band_5g", cell_type["band5G"]) \
                    .field("configured_tx_power", cfg["Configured Tx Power"]) \
                    .field("height", cfg["Height"]) \
                    .field("azimuth", cfg["Azimuth"]) \
                    .field("tilt", cfg["Tilt"]) \
                    .field("traffic_model_ratio", cfg["Advanced traffic model"])
                write_api.write(bucket=bucket, record=point)
        logger.info("Cell_Config data written to InfluxDB.")
    except Exception as e:
        logger.info(f"[SKIP] Cell_Config error: {e}")

    try:
        # Open and load the JSON file containing UE configuration data
        with open(os.path.join(json_dir, "input_ue_config.json")) as f:
            data = json.load(f)

            # Iterate over each UE configuration entry in the JSON data
            for ue in data.get("UE_Config", []):
                # Extract the mobility model type from the UE config
                mobility_type = ue.get("mobilityModel", {}).get("type", "")

                # Create a new InfluxDB Point for measurement "ue_config"
                # Set various fields extracted from the UE configuration
                point = Point("ue_config") \
                    .field("location", ue.get("location", "")) \
                    .field("slice", ue.get("slice", "")) \
                    .field("number_of_ue", ue.get("numberOfUE", 0)) \
                    .field("target_throughput", ue.get("targetThroughput", 0)) \
                    .field("qos_5qi", ue.get("5QI", 0)) \
                    .field("mobility_model_type", mobility_type)  # Store only the mobility model type as a string

                # Write the prepared Point record to the configured InfluxDB bucket
                write_api.write(bucket=bucket, record=point)

        # Log successful completion of UE_Config writing
        logger.info("UE_Config data written to InfluxDB (only mobility model type stored).")
    except Exception as e:
        # Log any exception that occurs during the process, but don't crash the program
        logger.info(f"[SKIP] UE_Config error: {e}")
    # ==== Pass_Criteria ====
    try:
        with open(os.path.join(json_dir, "input_pass_criteria.json")) as f:
            data = json.load(f)
            for item in data.get("Pass_Criteria", []):
                target = item.get("expectationTargets", {})
                point = Point("pass_criteria") \
                    .field("target_name", target.get("targetName", "")) \
                    .field("target_scope", target.get("targetScope", "")) \
                    .field("condition", target.get("targetCondition", "")) \
                    .field("value", safe_float(target.get("targetValueRange", [0])[0])) \
                    .field("unit", target.get("targetUnit", ""))
                write_api.write(bucket=bucket, record=point)
        logger.info("Pass_Criteria data written to InfluxDB.")
    except Exception as e:
        logger.info(f"[SKIP] Pass_Criteria error: {e}")

    # ==== output_gnb_config.json ====
    try:
        with open(os.path.join(json_dir, "output_gnb_config.json")) as f:
            data = json.load(f)

        # ManagedElement entities
        for element in data["entities"][0].get("o-ran-smo-teiv-oam:ManagedElement", []):
            element_id = element.get("id", "")
            status = element.get("attributes", {}).get("status", "")

            point = Point("managed_element") \
                .field("element_id", element_id) \
                .field("status", status)
            write_api.write(bucket=bucket, record=point)

        # ODUFunction entities
        for odu in data["entities"][0].get("o-ran-smo-teiv-ran:ODUFunction", []):
            point = Point("odu_function") \
                .field("odu_id", odu.get("id", "")) \
                .field("gnb_du_id", odu.get("attributes", {}).get("gNBDUId", "")) \
                .field("gnb_id", odu.get("attributes", {}).get("gNBId", "")) \
                .field("gnb_du_name", odu.get("attributes", {}).get("gNBDUName", "")) \
                .field("status", odu.get("attributes", {}).get("status", "")) \
                .field("site_identification", odu.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteIdentification", "")) \
                .field("site_latitude", odu.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteLatitude", 0.0)) \
                .field("site_longitude", odu.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteLongitude", 0.0)) \
                .field("site_altitude", odu.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteAltitude", 0.0))
            write_api.write(bucket=bucket, record=point)

        # NRCellDU entities
        for cell in data["entities"][0].get("o-ran-smo-teiv-ran:NRCellDU", []):
            point = Point("nr_cell_du") \
                .field("cell_id", cell.get("id", "")) \
                .field("priority_label", cell.get("attributes", {}).get("priorityLabel", "")) \
                .field("cell_local_id", cell.get("attributes", {}).get("cellLocalId", "")) \
                .field("administrative_state", cell.get("attributes", {}).get("administrativeState", "")) \
                .field("n_rpci", cell.get("attributes", {}).get("nRPCI", 0)) \
                .field("n_rtac", cell.get("attributes", {}).get("nRTAC", 0)) \
                .field("arfcn_dl", cell.get("attributes", {}).get("arfcnDL", 0)) \
                .field("arfcn_ul", cell.get("attributes", {}).get("arfcnUL", 0)) \
                .field("ssb_frequency", cell.get("attributes", {}).get("ssbFrequency", 0)) \
                .field("ssb_periodicity", cell.get("attributes", {}).get("ssbPeriodicity", 0)) \
                .field("ssb_sub_carrier_spacing", cell.get("attributes", {}).get("ssbSubCarrierSpacing", 0)) \
                .field("site_identification", cell.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteIdentification", "")) \
                .field("site_latitude", cell.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteLatitude", 0.0)) \
                .field("site_longitude", cell.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteLongitude", 0.0)) \
                .field("site_altitude", cell.get("attributes", {}).get("peeParametersList", [{}])[0].get("siteAltitude", 0.0))
            write_api.write(bucket=bucket, record=point)

        # NRSectorCarrier entities
        for sector in data["entities"][0].get("o-ran-smo-teiv-ran:NRSectorCarrier", []):
            point = Point("nr_sector_carrier") \
                .field("sector_id", sector.get("id", "")) \
                .field("max_tx_power", sector.get("attributes", {}).get("configuredMaxTxPower", 0)) \
                .field("status", sector.get("attributes", {}).get("status", ""))
            write_api.write(bucket=bucket, record=point)

        logger.info("output_gnb_config.json entities written to InfluxDB.")
    except Exception as e:
        logger.info(f"[SKIP] output_gnb_config.json error: {e}")


