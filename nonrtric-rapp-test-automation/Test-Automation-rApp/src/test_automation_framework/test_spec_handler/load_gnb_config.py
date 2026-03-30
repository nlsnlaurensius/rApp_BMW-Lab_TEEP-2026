import os
import json

def generate_payload_from_gnb_config(input_path: str, output_path: str):
    """
    Input:
    - input_path: Path to the input JSON file containing gNB configuration.
    - output_path: Path where the generated payload JSON will be saved.

    Process:
    - Loads the gNB config JSON from input_path.
    - Initializes the payload structure with 'entities' and 'relationships'.
    - Iterates through each gNB configuration group and its entries.
    - Assumes lists for ODUFunction, NRCellDU, NRSectorCarrier are equal length.
    - Adds 'status': 'Assigned' to each entity's attributes without altering other data.
    - Constructs relationship entries linking ManagedElement to ODUFunction, and ODUFunction to NRCellDU and NRSectorCarrier.
    - Incrementally assigns string IDs starting from "1" to each relationship and entity.

    Output:
    - Writes the constructed payload JSON to output_path with indentation and UTF-8 encoding.
    - Prints confirmation message on success.
    """

    # Load gNB configuration from input JSON file
    with open(input_path, "r", encoding="utf-8") as f:
        gNB_Config = json.load(f)

    # Initialize the 'entities' list with one dictionary containing all top-level components
    entities = [{
        "o-ran-smo-teiv-oam:ManagedElement": [
            {
                "id": "VIAVI-Rictest",
                "attributes": {
                    "status": "Assigned"
                }
            }
        ],
        "o-ran-smo-teiv-ran:ODUFunction": [],
        "o-ran-smo-teiv-ran:NRCellDU": [],
        "o-ran-smo-teiv-ran:NRSectorCarrier": []
    }]

    # Initialize the 'relationships' dictionary
    relationships = {
        "o-ran-smo-teiv-rel-oam-ran:MANAGEDELEMENT_MANAGES_ODUFUNCTION": [],
        "o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRSECTORCARRIER": [],
        "o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRCELLDU": []
    }

    index = 1

    # Process each gNB configuration group
    for group in gNB_Config["gNB_Config"]:
        for entry in group:
            odu_list = entry["gNB-DU-Function"]
            cell_list = entry["NR-Cell-DU"]
            sector_list = entry["NR-Sector-Carrier"]

            # Assume all three lists are of equal length
            for i in range(len(odu_list)):
                odu = odu_list[i]
                cell = cell_list[i]
                sector = sector_list[i]

                # Add 'status' key without modifying other attributes
                for attr in [odu, cell, sector]:
                    attr["attributes"]["status"] = "Assigned"

                # Append entities to the corresponding lists
                entities[0]["o-ran-smo-teiv-ran:ODUFunction"].append(odu)
                entities[0]["o-ran-smo-teiv-ran:NRCellDU"].append(cell)
                entities[0]["o-ran-smo-teiv-ran:NRSectorCarrier"].append(sector)

                # Build relationship entries with string IDs
                relationships["o-ran-smo-teiv-rel-oam-ran:MANAGEDELEMENT_MANAGES_ODUFUNCTION"].append({
                    "id": str(index),
                    "aSide": "VIAVI-Rictest",
                    "bSide": str(index),
                    "sourceIds": ["VIAVI-Rictest", str(index)]
                })
                relationships["o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRCELLDU"].append({
                    "id": str(index),
                    "aSide": str(index),
                    "bSide": str(index),
                    "sourceIds": [str(index), str(index)]
                })
                relationships["o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRSECTORCARRIER"].append({
                    "id": str(index),
                    "aSide": str(index),
                    "bSide": str(index),
                    "sourceIds": [str(index), str(index)]
                })

                index += 1

    # Compose final payload structure
    payload = {
        "entities": entities,
        "relationships": [relationships]
    }

    # Write the output payload to the specified output path
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"✅ Payload successfully written to:\n➡ {output_path}")


def generate_payload_from_gnb_config_wifi(input_path: str, output_path: str):
    """
    Input:
    - input_path: Path to the input JSON file containing gNB configuration.
    - output_path: Path where the generated payload JSON will be saved.

    Process:
    - Loads the gNB config JSON from input_path.
    - Initializes the payload structure with 'entities' and 'relationships'.
    - Iterates through each gNB configuration group and its entries.
    - Assumes lists for ODUFunction, NRCellDU, NRSectorCarrier are equal length.
    - Adds 'status': 'Assigned' to each entity's attributes without altering other data.
    - Constructs relationship entries linking ManagedElement to ODUFunction, and ODUFunction to NRCellDU and NRSectorCarrier.
    - Incrementally assigns string IDs starting from "1" to each relationship and entity.

    Output:
    - Writes the constructed payload JSON to output_path with indentation and UTF-8 encoding.
    - Prints confirmation message on success.
    """

    # Load gNB configuration from input JSON file
    with open(input_path, "r", encoding="utf-8") as f:
        gNB_Config = json.load(f)

    # Initialize the 'entities' list with one dictionary containing all top-level components
    entities = [{
        "o-ran-smo-teiv-oam:ManagedElement": [
            {
                "id": "ManagedElement=ns3-wifi-dt,ntust-wifi-dt-ap",
                "attributes": {
                    "priorityLabel": 1,
                    "status": "Assigned"
                }
            }
        ],
        "o-ran-smo-teiv-ran:ODUFunction": [],
        "o-ran-smo-teiv-ran:NRCellDU": []
    }]

    # Initialize the 'relationships' dictionary
    relationships = {
        "o-ran-smo-teiv-rel-oam-ran:MANAGEDELEMENT_MANAGES_ODUFUNCTION": [],
        "o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRCELLDU": []
    }

    # Process each gNB configuration group
    for group in gNB_Config["gNB_Config"]:
        for entry in group:
            odu_list = entry["gNB-DU-Function"]
            cell_list = entry["NR-Cell-DU"]

            for i in range(len(odu_list)):
                odu = odu_list[i]
                odu_id = odu["id"]

                # Add 'status' key without modifying other attributes
                odu["attributes"]["status"] = "Assigned"

                # Append entities to the corresponding lists
                entities[0]["o-ran-smo-teiv-ran:ODUFunction"].append(odu)

                # Build relationship entries with string IDs
                relationships["o-ran-smo-teiv-rel-oam-ran:MANAGEDELEMENT_MANAGES_ODUFUNCTION"].append({
                    "id": odu_id,
                    "aSide": "ManagedElement=ns3-wifi-dt,ntust-wifi-dt-ap",
                    "bSide": odu_id,
                    "sourceIds": ["ManagedElement=ns3-wifi-dt,ntust-wifi-dt-ap", odu_id]
                })

            for j in range(len(cell_list)):
                cell = cell_list[j]
                cell_id = cell["id"]
                cell_du = cell["id"].rsplit(",", 1)[0]

                cell["attributes"]["status"] = "Assigned"

                entities[0]["o-ran-smo-teiv-ran:NRCellDU"].append(cell)

                relationships["o-ran-smo-teiv-ran:ODUFUNCTION_PROVIDES_NRCELLDU"].append({
                    "id": cell_id,
                    "aSide": cell_du,
                    "bSide": cell_id,
                    "sourceIds": [cell_du, cell_id]
                })


    # Compose final payload structure
    payload = {
        "entities": entities,
        "relationships": [relationships]
    }

    # Write the output payload to the specified output path
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Payload successfully written to:\n➡ {output_path}")