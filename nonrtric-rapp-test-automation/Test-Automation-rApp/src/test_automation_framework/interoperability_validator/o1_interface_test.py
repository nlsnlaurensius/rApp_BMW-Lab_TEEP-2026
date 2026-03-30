import os
import re
import time
import logging
from datetime import datetime
from ncclient import manager

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

def load_init_conf(filename):
    """
    Input:
    - filename: Path to the init.conf file (simple key=value text).

    Process:
    - Reads the file line by line.
    - Ignores empty lines and lines starting with '#'.
    - Removes inline comments starting with '#' after values.
    - Parses key=value pairs, strips quotes and whitespace.

    Output:
    - Returns a dictionary of configuration keys and values (all strings).
    - Logs error if the file is not found.
    """
    config = {}
    try:
        with open(filename, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    val = val.split("#", 1)[0].strip()
                    config[key.strip()] = val.strip().strip('"')
    except FileNotFoundError:
        logger.error(f"[ERROR] init.conf not found at: {filename}")
    return config

# Load config from init.conf relative to script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INIT_CONF_PATH = os.path.normpath(os.path.join(BASE_DIR, "..", "..", "config", "init.conf"))
conf = load_init_conf(INIT_CONF_PATH)

RIC_TEST_IP = conf.get("RIC_TEST_IP", "192.168.8.28")
RIC_TEST_SERVICE_NODEPORT = int(conf.get("RIC_TEST_SERVICE_NODEPORT", "30831"))
pm_dir = conf.get("pm_reports_dir", "/app/config/pm_reports")

logger.info(f"[DEBUG] PM reports directory set to: {pm_dir}")

def test_o1_netconf_connection():
    """
    Test O1 NETCONF connection and verify get-config response format.

    Process:
    1. Connect to the RIC O1 NETCONF interface using provided credentials.
    2. If connection is successful, send a get-config request to the "running" datastore.
    3. Check if the response ends with:
         </data>
         </nc:rpc-reply>
       which indicates a successful and complete NETCONF reply.
    4. Return True if all checks pass, otherwise return False.
    """

    logger.info(f"[TEST] Attempting NETCONF connection to {RIC_TEST_IP}:{RIC_TEST_SERVICE_NODEPORT}...")

    try:
        # Step 1: Establish NETCONF connection
        with manager.connect(
            host=RIC_TEST_IP,
            port=RIC_TEST_SERVICE_NODEPORT,
            username="root",
            password="viavi",
            hostkey_verify=False  # Disable host key check for testing convenience
        ) as m:
            logger.info("✅ [PASS] NETCONF connection established successfully.")

            # Step 2: Send get-config request to "running" datastore
            logger.info("[TEST] Sending get-config request to 'running' datastore...")
            reply = m.get_config(source="running").xml.strip()  # Get XML string and strip whitespace

            # Step 3: Check response ending for success criteria
            if reply.endswith("</data>\n</nc:rpc-reply>") or reply.endswith("</data></nc:rpc-reply>"):
                logger.info("✅ [PASS] get-config response format is correct.")
                return True
            else:
                logger.error("❌ [FAIL] get-config response format is incorrect.")
                logger.debug(f"[DEBUG] Full get-config reply:\n{reply}")
                return False

    except Exception as e:
        # Step 4: Handle any connection or NETCONF errors
        logger.error(f"❌ [FAIL] NETCONF connection or get-config request failed: {e}")
        return False
def print_pm_file_info(fname, pm_dir):
    """
    Input:
    - fname: Filename of the PM XML file.
    - pm_dir: Directory path of PM reports.

    Process:
    - Gets the file's last modification time.

    Output:
    - Logs the filename and last modified timestamp.
    - Logs warning if timestamp retrieval fails.
    """
    full_path = os.path.join(pm_dir, fname)
    try:
        mtime = os.path.getmtime(full_path)
        timestamp = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        logger.info(f"[INFO] New PM file detected: {fname} (last modified: {timestamp})")
    except Exception as e:
        logger.warning(f"[WARN] Could not get timestamp for file {fname}: {e}")

def check_pm_file_generated(pm_dir=pm_dir, check_interval=5, timeout=70):
    """
    Input:
    - pm_dir: Directory to watch for PM XML files.
    - check_interval: Seconds between checks (default 5).
    - timeout: Maximum seconds to wait for a new PM XML file (default 70).

    Process:
    - Monitors the PM reports directory.
    - Looks for new files matching pattern:
      '^B\d{8}\.\d{4}\+\d{4}-\d{4}\+\d{4}_Cell_\d+\.xml$'
    - Returns immediately when a matching new file is found.
    - Returns False if timeout expires without detection.

    Output:
    - Logs test start, detected new files, or timeout failure.
    - Returns True if a valid new PM XML file is detected, else False.
    """
    logger.info(f"[TEST] Monitoring for new PM XML files in: {pm_dir}")
    pattern = r'^B\d{8}\.\d{4}\+\d{4}-\d{4}\+\d{4}_Cell_\d+\.xml$'

    try:
        existing_files = set(os.listdir(pm_dir)) if os.path.exists(pm_dir) else set()
        start_time = time.time()

        while True:
            if time.time() - start_time > timeout:
                logger.error("[FAIL] No new PM XML file detected within timeout.")
                return False

            if os.path.exists(pm_dir):
                current_files = set(os.listdir(pm_dir))
                new_files = current_files - existing_files

                for fname in new_files:
                    if re.match(pattern, fname):
                        logger.info(f"[PASS] New PM XML file detected: {fname}")
                        print_pm_file_info(fname, pm_dir)
                        return True

            time.sleep(check_interval)

    except Exception as e:
        logger.error(f"[ERROR] Error while monitoring PM files: {e}")
        return False

def test_o1_interface():
    """
    Input:
    - Uses loaded config values and functions above.

    Process:
    - Runs two sub-tests:
      1) NETCONF connection test
      2) PM file generation monitoring test
    - Logs detailed results and summary.

    Output:
    - Returns True if both tests pass, else False.
    """
    logger.info("\n" + "=" * 60)
    logger.info("[START] O1 Interface Tests")
    logger.info("=" * 60)

    netconf_ok = test_o1_netconf_connection()
    pm_ok = check_pm_file_generated()

    logger.info("\n" + "-" * 60)
    logger.info("[SUMMARY] O1 Interface Test Results:")
    logger.info(f"O1 NETCONF connection test: {'✅ PASS' if netconf_ok else '❌ FAIL'}")
    logger.info(f"O1 PM file generation test: {'✅ PASS' if pm_ok else '❌ FAIL'}")
    logger.info("=" * 60 + "\n")

    return netconf_ok and pm_ok

def monitor_pm_files_continuously(pm_dir=pm_dir, interval=10):
    """
    Input:
    - pm_dir: Directory of PM reports to monitor.
    - interval: Seconds between directory scans.

    Process:
    - Continuously watches pm_dir for new PM XML files matching the same regex.
    - Logs each new file detected with last modified timestamp.
    - Runs indefinitely until the process is terminated.

    Output:
    - Logs info about detected new files.
    - Logs errors if exceptions occur during monitoring.
    """
    logger.info("[PM Monitor] Background PM file watcher started.")

    seen_files = set()
    if os.path.exists(pm_dir):
        seen_files = set(os.listdir(pm_dir))

    while True:
        try:
            if os.path.exists(pm_dir):
                current_files = set(os.listdir(pm_dir))
                new_files = current_files - seen_files
                for fname in sorted(new_files):
                    if re.match(r'^B\d{8}\.\d{4}\+\d{4}-\d{4}\+\d{4}_Cell_\d+\.xml$', fname):
                        full_path = os.path.join(pm_dir, fname)
                        mtime = time.ctime(os.path.getmtime(full_path))
                        logger.info(f"[PM Monitor] New PM file detected: {fname} (Last modified: {mtime})")
                seen_files.update(current_files)
        except Exception as e:
            logger.error(f"[PM Monitor] Error while watching PM files: {e}")
        time.sleep(interval)

