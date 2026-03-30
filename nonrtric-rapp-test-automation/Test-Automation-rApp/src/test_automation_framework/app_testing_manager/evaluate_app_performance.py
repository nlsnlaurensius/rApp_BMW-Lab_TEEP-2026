import os
import json
import time
import logging
import pandas as pd
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
from requests.exceptions import RequestException, ConnectionError
from influxdb_client.client.exceptions import InfluxDBError

logger = logging.getLogger(__name__)

def load_init_conf(filename):
    """
    Load initialization configuration from a simple key=value file.

    Input:
    - filename: path to the init.conf file

    Output:
    - config: dictionary containing key-value pairs loaded from the file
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

def read_db_config():
    """
    Reads InfluxDB connection and measurement parameters from init.conf.

    Input:
    - None (reads from fixed config file path)

    Output:
    - db_config: dict with keys:
      host, port, user, password, measurement, token, org, bucket, address
    - Logs error if any config key is missing.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    conf_path = os.path.normpath(os.path.join(base_dir, "..", "..", "config", "init.conf"))
    conf = load_init_conf(conf_path)

    db_config = {
        "host": conf.get("influxdb_host"),
        "port": int(conf.get("influxdb_port")) if conf.get("influxdb_port") else None,
        "user": conf.get("influxdb_user"),
        "password": conf.get("influxdb_password"),
        "measurement": conf.get("influxdb_measurement"),
        "token": conf.get("influxdb_token"),
        "org": conf.get("influxdb_org"),
        "bucket": conf.get("influxdb_bucket"),
        "address": conf.get("influxdb_address"),
    }

    missing = [k for k,v in db_config.items() if v is None]
    if missing:
        logger.error(f"Missing DB config keys in init.conf: {missing}")

    return db_config

def connect_to_influxdb(config):
    """
    Connect to InfluxDB server using provided config.

    Input:
    - config: dictionary with InfluxDB connection parameters

    Output:
    - InfluxDBClient instance if successful
    - None if connection failed (logs error)
    """
    try:
        client = InfluxDBClient(url=config["address"], org=config["org"], token=config["token"])
        version = client.version()
        logger.info(f"Connected to InfluxDB version: {version}")
        return client
    except (RequestException, InfluxDBError, ConnectionError) as e:
        logger.error(f"Failed to connect to InfluxDB: {e}")
        return None

def query_data(client, query, org):
    """
    Query InfluxDB with retries on failure.

    Input:
    - client: InfluxDBClient instance
    - query: Flux query string
    - org: organization name

    Output:
    - pandas.DataFrame with query result
    - Retries on exceptions indefinitely with 60 sec delay
    """
    while True:
        try:
            query_api = client.query_api()
            df = query_api.query_data_frame(org=org, query=query)
            logger.info(f"Query succeeded, retrieved {len(df)} rows")
            return df
        except (RequestException, InfluxDBError, ConnectionError) as e:
            logger.error(f"Query failed: {e}. Retrying in 60 seconds...")
            time.sleep(60)

def read_data(client, org, bucket, start="-2m", stop=None, fields=None):
    """
    Read data from InfluxDB bucket within specified time range and fields.

    Input:
    - client: InfluxDBClient instance
    - org: organization name
    - bucket: bucket name to query
    - start: start time relative string (default: last 2 minutes)
    - stop: optional stop time
    - fields: optional list of field names to filter

    Output:
    - pandas.DataFrame of the queried data, pivoted by timestamp and field
    """
    query = f'from(bucket:"{bucket}") |> range(start: {start}'
    if stop:
        query += f', stop: {stop}'
    query += ')'
    query += ' |> filter(fn: (r) => r["_measurement"] == "CellReports")'

    if fields:
        conditions = ' or '.join([f'r["_field"] == "{field}"' for field in fields])
        query += f' |> filter(fn: (r) => {conditions})'

    query += ' |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")'
    return query_data(client, query, org)

def get_avg_value_from_data(df, field_name):
    """
    Calculate average value of a field from the DataFrame.

    Input:
    - df: pandas.DataFrame containing the data
    - field_name: string name of the field/column

    Output:
    - float average of the field values
    - None if data is empty or invalid, with warnings logged
    """
    if df is None or df.empty:
        logger.warning(f"No data to calculate average for field '{field_name}'")
        return None
    if field_name not in df.columns or '_time' not in df.columns:
        logger.warning(f"Field '{field_name}' or '_time' not found in data")
        return None

    try:
        df['_time'] = pd.to_datetime(df['_time']).dt.floor("S")
        logger.info(f"\n[Original Data for '{field_name}']:\n{df[['_time', field_name]]}")
        avg = df[field_name].mean()
        logger.info(f"\n[Raw Average of All '{field_name}' Values]: {avg}")
        return avg 
    except Exception as e:
        logger.error(f"Error calculating average for {field_name}: {e}")
        return None

def fetch_and_calculate_avg(client, db_config, fields, start_time):
    """
    Fetch data from InfluxDB and calculate averages for multiple fields.

    Input:
    - client: InfluxDBClient instance
    - db_config: dict with InfluxDB config including org and bucket
    - fields: list of field names to calculate average
    - start_time: string indicating query start time

    Output:
    - dict mapping field names to their calculated average values
    """
    df = read_data(client, db_config["org"], db_config["bucket"], start=start_time, fields=fields)
    avg_results = {}
    for field in fields:
        avg = get_avg_value_from_data(df, field)
        if avg is not None:
            avg_results[field] = avg
    logger.info(f"Calculated averages: {avg_results}")
    return avg_results

def parse_pass_criteria(test_spec):
    """
    Parse pass criteria from a given test_spec dictionary.
    
    This function iterates over all 'testSpecifications' entries,
    extracts all 'expectationTargets' from each entry,
    and compiles a list of target criteria dictionaries.

    Args:
        test_spec (dict): The test specification dictionary containing
                          multiple testSpecifications.

    Returns:
        list of dict: A list where each dict contains keys:
                      'targetName', 'targetCondition', 'targetValueRange',
                      'targetUnit', and 'targetScope' extracted from
                      the expectationTargets.
    """
    try:
        results = []
        # Retrieve the list of all testSpecifications
        test_specs = test_spec.get("testSpecifications", [])

        # Loop through each testSpecification item
        for spec in test_specs:
            # Extract expectationTargets list from current testSpecification
            expectation_targets = spec.get("expectationTargets", [])
            
            # Loop through each expectation target in the list
            for target in expectation_targets:
                # Append a dictionary of relevant fields for each target
                results.append({
                    "targetName": target.get("targetName"),
                    "targetCondition": target.get("targetCondition"),
                    "targetValueRange": target.get("targetValueRange"),
                    "targetUnit": target.get("targetUnit"),
                    "targetScope": target.get("targetScope"),
                })

        # Log the total number of expectation targets parsed
        logger.info(f"[PASS CRITERIA] Parsed {len(results)} expectation targets")
        return results

    except Exception as e:
        # Log error and return empty list if parsing fails
        logger.error(f"[ERROR] Failed to parse pass criteria: {e}")
        return []

def compare_two_runs(first_run_data, second_run_data, expectation_targets, interface_test_results, report_name="test_report.json"):
    """
    Compare two simulation runs' performance metrics and interface test results,
    produce a report dictionary, and save to JSON file.

    Input:
    - first_run_data: dict with field averages from first simulation
    - second_run_data: dict with field averages from second simulation
    - expectation_targets: list of pass criteria dicts (from parse_pass_criteria)
    - interface_test_results: dict mapping interface names to boolean pass/fail
    - report_name: filename to save the comparison report (default: test_report.json)

    Output:
    - report dict containing performance metrics and interface test results
    - Saves JSON report file to same directory as this script
    - Logs detailed comparison summary and interface test results
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    report_path = os.path.join(base_dir, report_name)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)

    interface_name_map = {
        "near-rt-ric.a1": "A1",
        "near-rt-ric.e2": "E2",
        "smo.o1": "O1"
    }

    interface_results = []
    for full_name, passed in interface_test_results.items():
        short_name = interface_name_map.get(full_name, full_name)
        interface_results.append({
            "name": short_name,
            "result": "PASS" if passed else "FAIL"
        })

    performance_metrics = []
    for target in expectation_targets:
        field = target.get("targetName")
        condition = target.get("targetCondition")
        value_range = target.get("targetValueRange", [])
        unit = target.get("targetUnit", "")

        avg1 = first_run_data.get(field)
        avg2 = second_run_data.get(field)

        if avg1 is None or avg2 is None:
            logger.warning(f"Skipping metric {field} due to missing averages.")
            continue

        result = "FAIL"
        threshold = None
        if condition == "IS_LESS_THAN_OR_EQUAL_TO" and value_range:
            threshold = avg1 * (float(value_range[0]) / 100)
            if avg2 <= threshold:
                result = "PASS"
        elif condition == "IS_GREATER_THAN_OR_EQUAL_TO" and value_range:
            threshold = avg1 * (float(value_range[0]) / 100)
            if avg2 >= threshold:
                result = "PASS"

        performance_metrics.append({
            "name": field,
            "first simulation value": round(avg1, 5),
            "second simulation value": round(avg2, 5),
            "target value": round(threshold, 5) if threshold is not None else None,
            "result": result
        })

    # Summary logs of comparison
    logger.info("\n[SUMMARY] Comparison of First and Second Simulation:")
    for metric in performance_metrics:
        name = metric["name"]
        val1 = metric["first simulation value"]
        val2 = metric["second simulation value"]
        target = metric.get("target value", "N/A")
        result = metric["result"]
        logger.info(f"Metric: {name}")
        logger.info(f"  First Simulation Value  : {val1}")
        logger.info(f"  Second Simulation Value : {val2}")
        logger.info(f"  Target Value            : {target}")
        logger.info(f"  Result                  : {result}")
        logger.info("-" * 50)

    logger.info("\n[INTERFACE TEST RESULTS]")
    for iface in interface_results:
        name = iface["name"]
        result = iface["result"]
        logger.info(f"Interface {name}: {result}")

    logger.info("\nTest report saved and ready for InfluxDB upload.")

    test_report = {
        "testResults": [
            {
                "performance_metrics": performance_metrics,
                "interface_under_test": interface_results
            }
        ]
    }

    with open(report_path, "w", encoding='utf-8') as f:
        json.dump(test_report, f, indent=4)
    logger.info(f"Test report saved to {report_path}")

    return test_report

def write_test_results_to_influxdb(test_report_json, db_config):
    """Write the test results from JSON dict to InfluxDB."""
    client = InfluxDBClient(url=db_config["address"], token=db_config["token"], org=db_config["org"])
    write_api = client.write_api(write_options=SYNCHRONOUS)

    try:
        test_results = test_report_json.get("testResults", [])
        for test_result in test_results:
            # Write performance metrics
            for metric in test_result.get("performance_metrics", []):
                point = Point("performance_metrics") \
                    .field("metric_name", metric.get("name", "unknown")) \
                    .field("first_simulation_value", float(metric.get("first simulation value", 0))) \
                    .field("second_simulation_value", float(metric.get("second simulation value", 0))) \
                    .field("target_value", float(metric.get("target value", 0) or 0)) \
                    .field("result", metric.get("result", "FAIL"))
                write_api.write(bucket=db_config["bucket"], record=point)

            # Write interface test results
            for interface in test_result.get("interface_under_test", []):
                point = Point("interface_test") \
                    .field("interface_name", interface.get("name", "unknown")) \
                    .field("result", interface.get("result", "FAIL"))
                write_api.write(bucket=db_config["bucket"], record=point)

        logger.info("Test results successfully written to InfluxDB.")
    except Exception as e:
        logger.error(f"Failed to write results to InfluxDB: {e}")