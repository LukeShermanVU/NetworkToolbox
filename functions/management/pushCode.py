import time
import threading
import tftpy
import paramiko
import logging
import socket
import os
from datetime import datetime
from functions.monitoring.log.informationalLog import log
import logging
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

logging.basicConfig(
    filename='resources/logs/push_log.txt',
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def push_code_prompts(networks_to_push, username, password, ignore_option, write_mem, update_progress):
    progress_data = {}
    logging.info(f"Pushing the code - Ignore Option: {ignore_option} | Write Mem Option: {write_mem}")
    print(f"Pushing the code - Ignore Option: {ignore_option} | Write Mem Option: {write_mem}")

    def push_code(username, password, network_id):
        verbose_log_path = 'resources/logs/verbose_log.txt'

        # Clean up the verbose log if it's older than 1 minute
        if os.path.exists(verbose_log_path):
            last_modified = os.path.getmtime(verbose_log_path)
            if (time.time() - last_modified) > 60:
                os.remove(verbose_log_path)

        with open(verbose_log_path, 'a') as f:
            f.write(f"\n\n========== Starting new log for {network_id} at {datetime.now()} ==========\n")

        def write_verbose(network_id, message):
            with open(verbose_log_path, 'a') as verbose_log:
                verbose_log.write(f"[{datetime.now()}] [{network_id}] {message}\n")

        def mark_as_failure():
            current_timestamp = datetime.now()
            message = f"{current_timestamp} - Config upload failed for {network_id} (Timeout)"
            logging.warning(message)
            log(message)
            print(message)
            write_verbose(network_id, "Timeout occurred")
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

        try:
            update_progress(network_id, "00")
            start_time = time.time()
            progress_data[network_id] = {'progress': 0, 'start_time': start_time}

            timer = threading.Timer(55, mark_as_failure)
            timer.start()

            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh_client.connect(hostname, port=port, username=username, password=password)
            ssh_shell = ssh_client.invoke_shell()

            logging.info(f"Creating SSH client for {hostname}")
            log(f"Creating SSH client for {hostname}")
            print(f"Creating SSH client for {hostname}")
            write_verbose(network_id, "SSH client created")

            print(f"Sending enable command to {network_id}...")
            update_progress(network_id, "01")
            ssh_shell.send('enable\n')
            time.sleep(0.5)
            wait_for_prompt(ssh_shell, network_id)
            logging.debug(f"Sent enable command for {hostname}")
            write_verbose(network_id, "Enable command sent")

            print(f"Sending enable password to {network_id}...")
            update_progress(network_id, "02")
            ssh_shell.send(password + '\n')
            time.sleep(0.5)
            wait_for_prompt(ssh_shell, network_id)
            logging.debug(f"Sent enable password for {hostname}")
            write_verbose(network_id, "Enable password sent")

            if not ignore_option:
                print(f"Checking SSH sessions on {network_id}...")
                update_progress(network_id, "03")
                all_users = ""
                ssh_shell.send('show ssh sessions\n')
                time.sleep(1)
                sessions_info = ssh_shell.recv(4096).decode('utf-8').split('\n')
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
                    update_progress(network_id, "-1")
                    return

            print(f"Sending copy command to {network_id}...")
            if write_mem:
                ssh_shell.send(f'copy tftp://{my_ip_address}/configToUpload/config.txt running-config\n\n\n\nwrite mem\n')
            else:
                ssh_shell.send(f'copy tftp://{my_ip_address}/configToUpload/config.txt running-config\n\n\n\n')
            time.sleep(0.5)
            wait_for_prompt(ssh_shell, network_id, 1)
            logging.info(f"Sent copy command for {hostname}")
            log(f"Sending copy command for {hostname}")
            write_verbose(network_id, "Sent copy command")

            wait_for_prompt(ssh_shell, network_id, check_for="Building configuration")
            current_timestamp = datetime.now()
            print(f"Config upload complete for {network_id} - {current_timestamp}")
            update_progress(network_id, "100")

            log_directory = 'resources/logs'
            os.makedirs(log_directory, exist_ok=True)
            push_log_file = os.path.join(log_directory, 'push_log.txt')
            with open(push_log_file, 'a') as log_file:
                log_file.write(f"{current_timestamp} - Config upload complete for {network_id}\n")
            log(f"Config upload complete for {network_id}")
            write_verbose(network_id, "Config upload complete")

            time.sleep(1.1)

            print(f"Closing SSH connection to {network_id}...")
            ssh_client.close()
            timer.cancel()

        except Exception as e:
            logging.error(f"Error occurred while pushing code to {hostname}: {e}", exc_info=True)
            log(f"Error occurred while pushing code to {hostname}: {e}")
            print(f"Error occurred while pushing code to {hostname}: {e}")
            write_verbose(network_id, f"Error: {e}")
            progress_data[network_id]['progress'] = f"ERROR - {e}"
            update_progress(network_id, f"ERROR - {e}")
            push_failures.append(network_id)
            timer.cancel()

    def wait_for_prompt(ssh_shell, network_id, wait_time=2, check_for=""):
        output = ""
        while not ssh_shell.recv_ready():
            time.sleep(wait_time)
        output = ssh_shell.recv(512).decode('utf-8')
        with open('resources/logs/verbose_log.txt', 'a') as verbose_log:
            verbose_log.write(f"[{datetime.now()}] [{network_id}] OUTPUT:\n{output}\n")
        timeout_tracker = 0
        while check_for and check_for not in output:
            time.sleep(.1)
            chunk = ssh_shell.recv(512).decode('utf-8')
            output += chunk
            with open('resources/logs/verbose_log.txt', 'a') as verbose_log:
                verbose_log.write(f"[{datetime.now()}] [{network_id}] OUTPUT:\n{chunk}\n")
            progress_data[network_id]['current_line'] = output
            with open("resources/tftp/configToUpload/config.txt", 'r') as file:
                code = file.read().split('\n')
            timeout_tracker += 1
            if timeout_tracker >= 15:
                ssh_shell.send('\n')
                timeout_tracker = 0
            try:
                progress_integer = int(progress_data[network_id]['progress'])
            except:
                progress_integer = 0
            if progress_integer < 99:
                estimated_time_in_seconds = len(code) / 60
                time_passed = time.time() - progress_data[network_id]['start_time']
                percentage_complete = time_passed / estimated_time_in_seconds
                percentage_complete = str(percentage_complete)
                percentage_complete = percentage_complete.split('.')[1][:2]
                progress_data[network_id]['progress'] = percentage_complete
                update_progress(network_id, percentage_complete)
        return

    def threaded_push(username, password, networks_to_push):
        logging.info(f"Networks to push: {networks_to_push}")
        log(f"Networks to push: {networks_to_push}")
        print(f"Networks to push: {networks_to_push}")

        def start_tftp_server():
            server = tftpy.TftpServer("resources/TFTP")
            port = 69
            while True:
                try:
                    logging.info(f"Trying to start TFTP server on port {port}")
                    log(f"Trying to start TFTP server on port {port}")
                    print(f"Trying to start TFTP server on port {port}...")
                    server_thread = threading.Thread(target=server.listen, args=('0.0.0.0', port))
                    server_thread.daemon = True
                    server_thread.start()
                    return server_thread
                except OSError as e:
                    logging.error(f"Port {port} is in use: {e}")
                    log(f"Port {port} is in use: {e}")
                    print(f"Port {port} is in use: {e}")
                    port += 1
                    if port > 65535:
                        logging.critical("No available ports for TFTP server.")
                        log("No available ports for TFTP server.")
                        print("No available ports for TFTP server.")
                        return None

        server_thread = start_tftp_server()
        if not server_thread:
            return

        for network_id in networks_to_push:
            logging.info(f"Starting push to network ID: {network_id}")
            log(f"Starting push to network ID: {network_id}")
            print(f"Starting push to network ID: {network_id}")
            thread = threading.Thread(target=push_code, args=(username, password, network_id))
            thread.start()
            time.sleep(0.1)

    thread = threading.Thread(target=threaded_push, args=(username, password, networks_to_push))
    thread.start()
