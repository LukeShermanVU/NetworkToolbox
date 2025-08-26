import time
import threading
import tftpy
import paramiko
import logging
import socket
import os
from datetime import datetime
from functions.monitoring.log.informationalLog import log

# Clean up any pre-existing handlers so our basicConfig takes effect consistently
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

logging.basicConfig(
    filename='resources/logs/push_log.txt',
    level=logging.DEBUG,  # keep DEBUG for maximum detail
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Quiet down super noisy libraries unless we explicitly raise them
logging.getLogger("paramiko").setLevel(logging.INFO)
logging.getLogger("tftpy").setLevel(logging.INFO)

def push_code_prompts(networks_to_push, username, password, ignore_option, write_mem, update_progress):
    progress_data = {}
    logging.info(f"Pushing the code - Ignore Option: {ignore_option} | Write Mem Option: {write_mem}")
    print(f"Pushing the code - Ignore Option: {ignore_option} | Write Mem Option: {write_mem}")

    # ------------- helpers shared across threads -------------
    def ensure_logs_dir():
        try:
            os.makedirs('resources/logs', exist_ok=True)
        except Exception as e:
            logging.error(f"Failed creating logs directory: {e}")

    ensure_logs_dir()
    verbose_log_path = 'resources/logs/verbose_log.txt'

    def write_verbose(network_id, message):
        """Append a timestamped line to verbose log and also echo to push_log."""
        ensure_logs_dir()
        line = f"[{datetime.now()}] [{network_id}] {message}\n"
        try:
            with open(verbose_log_path, 'a', buffering=1) as verbose_log:
                verbose_log.write(line)
        except Exception as e:
            logging.error(f"Failed writing to verbose log for {network_id}: {e}")
        # Mirror into structured log + external 'log' hook
        logging.debug(f"[{network_id}] {message}")
        try:
            log(f"[{network_id}] {message}")
        except Exception:
            # Keep going even if external logger fails
            pass

    def log_update_progress(network_id, value):
        """Log every progress update before sending it out."""
        write_verbose(network_id, f"update_progress called with value='{value}'")
        try:
            update_progress(network_id, value)
        except Exception as e:
            write_verbose(network_id, f"update_progress failed: {e}")

    # ------------- per-device worker -------------
    def push_code(username, password, network_id):
        # Clean up the verbose log if it's older than 1 minute (existing behavior)
        try:
            if os.path.exists(verbose_log_path):
                last_modified = os.path.getmtime(verbose_log_path)
                if (time.time() - last_modified) > 60:
                    os.remove(verbose_log_path)
                    logging.info("Old verbose log removed (older than 60s).")
        except Exception as e:
            logging.warning(f"Verbose log cleanup skipped: {e}")

        # Start a new section in verbose log
        try:
            with open(verbose_log_path, 'a') as f:
                f.write(f"\n\n========== Starting new log for {network_id} at {datetime.now()} ==========\n")
        except Exception as e:
            logging.error(f"Failed to open verbose log header for {network_id}: {e}")

        def mark_as_failure():
            current_timestamp = datetime.now()
            message = f"{current_timestamp} - Config upload failed for {network_id} (Timeout)"
            logging.warning(message)
            log(message)
            print(message)
            write_verbose(network_id, "Timeout occurred (timer fired)")
            push_failures.append(network_id)

        def get_ip_address():
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                ip_address = s.getsockname()[0]
                s.close()
            except Exception as e:
                ip_address = "Unable to get IP address"
                logging.error(f"Error getting IP address for {network_id}: {e}")
                log(f"Error: {e} (network ID: {network_id})")
                print(f"Error getting IP address for {network_id}: {e}")
                write_verbose(network_id, f"IP resolution error: {e}")
            logging.info(f"Obtained TFTP address of this server {ip_address}: {network_id}")
            log(f"Obtained TFTP address of this server {ip_address}: {network_id}")
            print(f"Obtained TFTP address of this server {ip_address}: {network_id}")
            write_verbose(network_id, f"TFTP address: {ip_address}")
            return ip_address

        my_ip_address = get_ip_address()
        global push_failures
        push_failures = []

        hostname = network_id
        port = 22

        timer = None
        ssh_client = None
        ssh_shell = None

        try:
            log_update_progress(network_id, "00")
            start_time = time.time()
            progress_data[network_id] = {'progress': 0, 'start_time': start_time}

            # Start the timeout timer (existing behavior: 55s)
            timer = threading.Timer(55, mark_as_failure)
            timer.start()
            write_verbose(network_id, "Timeout timer started for 55 seconds")

            # SSH setup
            write_verbose(network_id, f"Preparing SSH connection to {hostname}:{port} as {username}")
            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh_client.connect(hostname, port=port, username=username, password=password)
            ssh_shell = ssh_client.invoke_shell()
            logging.info(f"Creating SSH client for {hostname}")
            log(f"Creating SSH client for {hostname}")
            print(f"Creating SSH client for {hostname}")
            write_verbose(network_id, "SSH client created; interactive shell opened")

            # enable
            print(f"Sending enable command to {network_id}...")
            log_update_progress(network_id, "01")
            write_verbose(network_id, "Sending: 'enable\\n'")
            ssh_shell.send('enable\n')
            time.sleep(0.5)
            wait_for_prompt(ssh_shell, network_id)
            logging.debug(f"Sent enable command for {hostname}")
            write_verbose(network_id, "Enable command sent; prompt detected")

            # Check other sessions unless ignoring
            if not ignore_option:
                print(f"Checking SSH sessions on {network_id}...")
                log_update_progress(network_id, "03")
                write_verbose(network_id, "Sending: 'show ssh sessions\\n'")
                ssh_shell.send('show ssh sessions\n')
                time.sleep(1)
                raw = ssh_shell.recv(4096).decode('utf-8')
                write_verbose(network_id, f"'show ssh sessions' raw output:\n{raw}")
                sessions_info = raw.split('\n')
                all_users = ""
                for line in sessions_info:
                    if "IN" in line.upper() and "SESSION" in line.upper() and "_" in line.upper() and "SVC" not in line.upper():
                        words = line.split()
                        filtered_words = [word for word in words if '_' in word]
                        found_user = ' '.join(filtered_words)
                        if username.upper() not in found_user.upper():
                            all_users += found_user + "\n"

                if all_users:
                    logging.warning(f"Found other active users on {network_id}: {all_users.strip()}")
                    print(f"Found other active users on {network_id}: {all_users.strip()}")
                    write_verbose(network_id, f"Conflicting users found:\n{all_users}")
                    progress_data[network_id]['progress'] = -1
                    log_update_progress(network_id, "-1")
                    return
                else:
                    write_verbose(network_id, "No conflicting SSH users detected")

            # ---- copy step ONLY (no write mem here) ----
            print(f"Sending copy command to {network_id}...")
            copy_cmd = f'copy tftp://{my_ip_address}/configToUpload/config.txt running-config'
            send_str = f'{copy_cmd}\n\n\n\n'
            write_verbose(network_id, f"Sending: {repr(send_str)}")
            ssh_shell.send(send_str)

            # Wait for the copy to finish and prompt to return (look for '#')
            time.sleep(0.5)
            write_verbose(network_id, "Waiting for copy to complete (prompt '#')")
            wait_for_prompt(ssh_shell, network_id, wait_time=1, check_for="#")
            logging.info(f"Copy to running-config complete for {hostname}")
            log(f"Copy to running-config complete for {hostname}")
            write_verbose(network_id, "Copy complete; prompt detected after copy")

            # ---- now send write memory as a separate command (if requested) ----
            if write_mem:
                write_verbose(network_id, "Sending: 'write memory\\n' (separate step after copy)")
                ssh_shell.send('write memory\n')
                write_verbose(network_id, "Waiting for 'write memory' to complete (prompt '#')")
                wait_for_prompt(ssh_shell, network_id, wait_time=1, check_for="#")
                write_verbose(network_id, "'write memory' complete; prompt detected")
            else:
                write_verbose(network_id, "write_mem option disabled; skipping save")

            # Done: mark 100%
            current_timestamp = datetime.now()
            done_msg = f"Config upload complete for {network_id} - {current_timestamp}"
            print(done_msg)
            log_update_progress(network_id, "100")
            write_verbose(network_id, "Progress hit 100% (post-copy and optional save)")

            # Append to push log file
            try:
                log_directory = 'resources/logs'
                os.makedirs(log_directory, exist_ok=True)
                push_log_file = os.path.join(log_directory, 'push_log.txt')
                with open(push_log_file, 'a') as log_file:
                    log_file.write(f"{current_timestamp} - Config upload complete for {network_id}\n")
            except Exception as e:
                write_verbose(network_id, f"Failed to append completion to push_log.txt: {e}")

            log(f"Config upload complete for {network_id}")
            write_verbose(network_id, "Config upload complete (logged)")

            time.sleep(1.1)

            # Close SSH
            write_verbose(network_id, "Closing SSH connection")
            ssh_client.close()
            if timer:
                timer.cancel()
                write_verbose(network_id, "Timeout timer canceled (normal completion)")

        except Exception as e:
            logging.error(f"Error occurred while pushing code to {hostname}: {e}", exc_info=True)
            log(f"Error occurred while pushing code to {hostname}: {e}")
            print(f"Error occurred while pushing code to {hostname}: {e}")
            write_verbose(network_id, f"Error: {e}")
            # Record an error-shaped progress value (existing pattern)
            try:
                progress_data[network_id]['progress'] = f"ERROR - {e}"
            except Exception:
                pass
            log_update_progress(network_id, f"ERROR - {e}")
            push_failures.append(network_id)
            if timer:
                try:
                    timer.cancel()
                    write_verbose(network_id, "Timeout timer canceled (exception path)")
                except Exception:
                    pass

    # ------------- prompt/recv loop (unchanged behavior, extra logs) -------------
    def wait_for_prompt(ssh_shell, network_id, wait_time=2, check_for=""):
        write_verbose(network_id, f"wait_for_prompt enter: wait_time={wait_time}, check_for='{check_for}'")
        # Wait until initial recv is ready
        while not ssh_shell.recv_ready():
            time.sleep(wait_time)
        output = ssh_shell.recv(512).decode('utf-8')
        write_verbose(network_id, f"Initial OUTPUT chunk:\n{output}")

        timeout_tracker = 0
        while check_for and check_for not in output:
            time.sleep(.1)
            try:
                chunk = ssh_shell.recv(512).decode('utf-8')
            except Exception as e:
                chunk = ""
                write_verbose(network_id, f"recv failed temporarily: {e}")
            if chunk:
                output += chunk
                write_verbose(network_id, f"OUTPUT chunk:\n{chunk}")

            # keep a rolling 'current_line' for UI troubleshooting
            progress_data[network_id]['current_line'] = output

            # Read the code size just like before (for ETA math)
            try:
                with open("resources/tftp/configToUpload/config.txt", 'r') as file:
                    code = file.read().split('\n')
                code_len = len(code)
            except Exception as e:
                code_len = 0
                write_verbose(network_id, f"Failed reading config for ETA calc: {e}")

            timeout_tracker += 1
            if timeout_tracker >= 15:
                ssh_shell.send('\n')
                timeout_tracker = 0
                write_verbose(network_id, "No expected text yet; sent newline to prompt device")

            # Original rough ETA/progress estimation (unchanged), but logged
            try:
                progress_integer = int(progress_data[network_id]['progress'])
            except Exception:
                progress_integer = 0

            if progress_integer < 99:
                try:
                    estimated_time_in_seconds = (code_len / 60) if code_len else 60  # avoid div-by-zero (same intent)
                    time_passed = time.time() - progress_data[network_id]['start_time']
                    percentage_complete = time_passed / estimated_time_in_seconds
                    percentage_complete = str(percentage_complete)
                    percentage_complete = percentage_complete.split('.')[1][:2]
                except Exception as e:
                    percentage_complete = "00"
                    write_verbose(network_id, f"Progress calc failed; defaulting to 00: {e}")

                progress_data[network_id]['progress'] = percentage_complete
                log_update_progress(network_id, percentage_complete)
                write_verbose(network_id, f"ETA progress updated to {percentage_complete}% "
                                          f"(code_len={code_len})")

        write_verbose(network_id, f"wait_for_prompt exit; condition matched: '{check_for}' in output = {bool(check_for and check_for in output)}")
        return

    # ------------- fan-out orchestrator (unchanged behavior, extra logs) -------------
    def threaded_push(username, password, networks_to_push):
        logging.info(f"Networks to push: {networks_to_push}")
        log(f"Networks to push: {networks_to_push}")
        print(f"Networks to push: {networks_to_push}")
        write_verbose("ALL", f"Networks to push: {networks_to_push}")

        def start_tftp_server():
            server = tftpy.TftpServer("resources/TFTP")
            port = 69
            while True:
                try:
                    logging.info(f"Trying to start TFTP server on port {port}")
                    log(f"Trying to start TFTP server on port {port}")
                    print(f"Trying to start TFTP server on port {port}...")
                    write_verbose("TFTP", f"Attempting to listen on 0.0.0.0:{port}")
                    server_thread = threading.Thread(target=server.listen, args=('0.0.0.0', port))
                    server_thread.daemon = True
                    server_thread.start()
                    write_verbose("TFTP", f"TFTP server thread started on port {port}")
                    return server_thread
                except OSError as e:
                    logging.error(f"Port {port} is in use: {e}")
                    log(f"Port {port} is in use: {e}")
                    print(f"Port {port} is in use: {e}")
                    write_verbose("TFTP", f"Port {port} in use; trying next")
                    port += 1
                    if port > 65535:
                        msg = "No available ports for TFTP server."
                        logging.critical(msg)
                        log(msg)
                        print(msg)
                        write_verbose("TFTP", msg)
                        return None

        server_thread = start_tftp_server()
        if not server_thread:
            write_verbose("TFTP", "Aborting push; TFTP server did not start")
            return

        for network_id in networks_to_push:
            logging.info(f"Starting push to network ID: {network_id}")
            log(f"Starting push to network ID: {network_id}")
            print(f"Starting push to network ID: {network_id}")
            write_verbose(network_id, "Spawning push thread")
            thread = threading.Thread(target=push_code, args=(username, password, network_id))
            thread.start()
            time.sleep(0.1)

    # Kick off the threaded orchestrator (unchanged)
    thread = threading.Thread(target=threaded_push, args=(username, password, networks_to_push))
    thread.start()
