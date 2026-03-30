import os
import json
from kafka import KafkaProducer
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
logging.getLogger("kafka").setLevel(logging.WARNING)
logging.getLogger("kafka.conn").setLevel(logging.ERROR)
logging.getLogger("kafka.sasl").setLevel(logging.ERROR)

def send_payload_to_teiv_kafka(payload_file_path: str):
    """
    Load a JSON payload from a file and send it as a message to a Kafka topic with specific headers.

    Input:
        payload_file_path (str): The file path to the JSON payload file to be loaded and sent.

    Output:
        None. Logs success or error messages during execution.

    Description:
        - Reads the JSON content from the specified file.
        - Creates a Kafka producer with SASL_PLAINTEXT security.
        - Sends the JSON payload to the Kafka topic 'topology-inventory-ingestion' with required CloudEvent headers.
        - Flushes the producer to ensure delivery.
        - Logs informative messages about the sending process.
    """

    # Load the JSON payload from file
    with open(payload_file_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
        logger.info(f"Payload loaded from: {payload_file_path}")

    # Kafka CloudEvent Headers
    headers = [
        ("ce_specversion", b"1.0"),
        ("ce_id", b"26a2bb70-cd05-4e73-bbc9-860a17a22a"),
        ("ce_source", b"dmi-plugin:nm-1"),
        ("ce_type", b"ran-logical-topology.create"),
        ("content-type", b"application/json"),
        ("ce_time", b"2024-09-16T09:05:00Z"),
        ("ce_dataschema", b"https://ties:8080/schemas/v1/r1-topology")
    ]

    # Kafka Producer Configuration
    producer = KafkaProducer(
        bootstrap_servers=['onap-strimzi-kafka-bootstrap.onap:9092'],
        security_protocol='SASL_PLAINTEXT',
        sasl_mechanism='SCRAM-SHA-512',
        sasl_plain_username='strimzi-kafka-admin',
        sasl_plain_password='WNwEgiWt5gw4QLYVaozQIoi4OdRp4A07'
    )

    # Send message to Kafka topic
    producer.send(
        'topology-inventory-ingestion',
        value=json.dumps(payload).encode('utf-8'),
        headers=headers
    )

    producer.flush()
    logger.info("Kafka message successfully sent!")
