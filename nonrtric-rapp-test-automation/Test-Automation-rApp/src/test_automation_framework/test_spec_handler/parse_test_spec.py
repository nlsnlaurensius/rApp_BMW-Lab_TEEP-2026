import json
import os
import logging

logger = logging.getLogger(__name__)
def parse_test_spec(test_spec):

    # Determine output directory for processed JSON files
    current_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.normpath(os.path.join(current_dir, "..", "simulator_config_generator", "temp_json"))
    os.makedirs(output_dir, exist_ok=True)

    cell_index = 1
    result_cell_config = {"Cell_Config": []}
    result_ue_config = {"UE_Config": []}
    result_gnb_config = {"gNB_Config": []}
    result_test_config = {"Test_Config": []}
    result_pass_criteria_config = {"Pass_Criteria": []}

    # Parse Test Config
    interfaces = test_spec.get("testMetadata", {}).get("interfaceUnderTest", [])
    logger.info("[INFO] Interfaces to test:")
    if interfaces:
        for interface in interfaces:
            logger.info(f"    • {interface}")
    else:
        logger.info("    • None found")
    result_test_config["Test_Config"].append({"interfaceUnderTest": interfaces})

    # Parse configurationParameters
    for config in test_spec.get("testMetadata", {}).get("configurationParameters", []):
        if "deploymentScale" in config:
            ds = config.get("deploymentScale", "macro")
            cell_type_name = "Macro Cell" if ds == "macro" else "Micro Cell"
            num_cells = config.get("numberOfCells", 0)
            band = config.get("band5G", [None])[0]
            power = config.get("totalTransmitPowerIntoAntenna")
            azimuth = config.get("azimuth")
            tilt = config.get("tilt")
            height = config.get("height")
            ratio = config.get("tddDlUlRatio", "")
            coordinates = []

            for geo in config.get("geoLocGrp", []):
                coordinates.append({
                    "name": f"s{cell_index}",
                    "x": geo.get("longitude"),
                    "y": geo.get("latitude")
                })
                cell_index += 1

            result_cell_config["Cell_Config"].append({
                "Cell Type Name": cell_type_name,
                "Number of Cells": num_cells,
                "band5G": band,
                "cellsConfig": [{
                    "Configured Tx Power": power,
                    "Height": height,
                    "Azimuth": azimuth,
                    "Tilt": tilt,
                    "Advanced traffic model": ratio
                }],
                "cellsCoordinate": coordinates
            })

        elif "gNB Config" in config:
            result_gnb_config["gNB_Config"].append(config["gNB Config"])
        else:
            logger.info(f"[WARN] Skipping unrecognized config structure: {list(config.keys())}")

    ue_ctx = test_spec.get("testMetadata", {}).get("additionalContext", {}).get("ueContexts", [])
    if ue_ctx:
        logger.info("[INFO] UE Contexts:")
        for idx, ue in enumerate(ue_ctx, start=1):
            number_of_ue = ue.get("numberOfUE", 0)
            location = ue.get("location", "")
            slice_name = ue.get("slice", "")
            target_throughput = ue.get("targetThroughput", 0)
            qos_id = ue.get("qosId", 1)

            mobility = ue.get("mobilityModel", {})
            mobility_type = mobility.get("type", "")

            if mobility_type == "random":
                mobility_model = {
                    "type": mobility_type,
                    "speed": int(float(mobility.get("speed", 0)))
                }
            elif mobility_type == "waypoints":
                mobility_model = {
                    "type": mobility_type,
                    "waypoints": mobility.get("waypoints", [])
                }
            else:
                mobility_model = {
                    "type": mobility_type
                }

            ue_entry = {
                "numberOfUE": number_of_ue,
                "location": location,
                "slice": slice_name,
                "targetThroughput": target_throughput,
                "5QI": qos_id,
                "mobilityModel": mobility_model
            }

            logger.info(f"  UE #{idx}: {ue_entry}")
            result_ue_config["UE_Config"].append(ue_entry)
    else:
        logger.info("[INFO] No UE Contexts found.")
    # Parse Pass Criteria
    test_specs = test_spec.get("testSpecifications", [])
    logger.info("[INFO] Tester Pass Criteria:")
    if test_specs:
        for spec_idx, spec in enumerate(test_specs, start=1):
            targets = spec.get("expectationTargets", [])
            logger.info(f"  Pass Criteria Set #{spec_idx}:")
            if targets:
                for target in targets:
                    logger.info(f"    • {target}")
                    result_pass_criteria_config["Pass_Criteria"].append({
                        "expectationTargets": target
                    })
            else:
                logger.info("    • None found")
    else:
        logger.info("  • No Pass Criteria found.")

    # Write outputs to JSON files
    with open(os.path.join(output_dir, "input_test_config.json"), "w") as f:
        json.dump(result_test_config, f, indent=2)

    with open(os.path.join(output_dir, "input_cell_config.json"), "w") as f:
        json.dump(result_cell_config, f, indent=2)

    with open(os.path.join(output_dir, "input_ue_config.json"), "w") as f:
        json.dump(result_ue_config, f, indent=2)

    if result_gnb_config["gNB_Config"]:
        with open(os.path.join(output_dir, "input_gnb_config.json"), "w") as f:
            json.dump(result_gnb_config, f, indent=2)

    with open(os.path.join(output_dir, "input_pass_criteria.json"), "w") as f:
        json.dump(result_pass_criteria_config, f, indent=2)

    logger.info("[INFO] parse_test_spec completed successfully and output JSON files.")
    test_type = test_spec.get("test_type", "unknown").lower()
    logger.info(f"[INFO] Detected test_type: '{test_type}'")
    return test_type
def get_total_simulation_time(test_spec):
    """
    Extracts totalSimulationTime from test_spec dict.
    Returns None if not found.
    """
    return test_spec.get("testMetadata", {}).get("additionalContext", {}).get("totalSimulationTime")


def get_total_simulation_time(test_spec):
    """
    Extracts totalSimulationTime from test_spec dict.
    Returns None if not found.
    """
    return test_spec.get("testMetadata", {}).get("additionalContext", {}).get("totalSimulationTime")

def get_number_of_simulations(test_spec):
    """
    Extracts numberOfSimulations from test_spec dict.
    Returns None if not found.
    """
    return test_spec.get("testMetadata", {}).get("additionalContext", {}).get("numberOfSimulations")
