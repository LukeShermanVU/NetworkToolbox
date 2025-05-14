import subprocess
import concurrent.futures
import os
import time
from datetime import datetime, timedelta
import ast

def warningLog():
    firewall_list = "resources/all_firewalls_list.txt"
    warnings_log = "resources/logs/warnings.txt"
    warnings_unreachable_firewalls_title = "Unreachable Firewall(s):\n"
    warnings_group_update_title = f"Outdated Group(s) [{str(datetime.now().replace(microsecond=0))}]:\n"

    def load_firewalls(filename):
        with open(filename, 'r') as file:
            file_content = file.read()
            firewalls = ast.literal_eval(file_content)
            print(f"Loaded firewall configurations: {len(firewalls)} entries found.")
        return firewalls

    firewalls = load_firewalls(firewall_list)

    def ping_device(ip, hostname):
        try:
            response = subprocess.run(['ping', ip], capture_output=True, text=True)
            if response.returncode != 0:
                print(f"Unreachable: {hostname} ({ip}) - Output: {response.stdout}, Errors: {response.stderr}")
                return hostname
        except Exception as e:
            print(f"Failed to ping {hostname} at {ip}: {e}")
            return hostname
        return None

    def check_firewalls():
        unreachable_firewalls = ""
        print("Starting firewall reachability check...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_hostname = {executor.submit(ping_device, ip, hostname): hostname for hostname, ip in firewalls}
            for future in concurrent.futures.as_completed(future_to_hostname):
                result = future.result()
                if result is not None:
                    unreachable_firewalls += result + "\n"
        print("Firewall reachability check completed.")
        return unreachable_firewalls

    unreachable_firewalls = check_firewalls()

    def check_modifications_in_folders(folders):
        unmodified_folders = []
        print("Checking for folder modifications...")
        days_ago_10 = datetime.now() - timedelta(days=10)
        timestamp_10_days_ago = time.mktime(days_ago_10.timetuple())

        for folder in folders:
            modified = False
            print(f"Checking folder: {folder}")
            for root, dirs, files in os.walk(folder):
                for file in files:
                    file_path = os.path.join(root, file)
                    file_mtime = os.path.getmtime(file_path)
                    print(f"File: {file_path}, Last Modified: {datetime.fromtimestamp(file_mtime)}")
                    if file_mtime >= timestamp_10_days_ago:
                        modified = True
                        break
                if modified:
                    break

            if not modified:
                # Extract the folder name immediately after 'groupUpdates'
                split_path = folder.split(os.path.sep)
                if "groupUpdates" in split_path:
                    unmodified_folders.append(split_path[split_path.index("groupUpdates") + 1])

        print("Folder modification check completed. Unmodified folders:", unmodified_folders)
        return unmodified_folders

    directories_to_check = [
        "resources/groupUpdates/akamai",
        "resources/groupUpdates/azure/config",
        "resources/groupUpdates/grafana/ASA",
        "resources/groupUpdates/spamhaus/ASA",
        "resources/groupUpdates/firewall_details",
        "resources/groupUpdates/tenable/ASA"
    ]
    unmodified_dirs = check_modifications_in_folders(directories_to_check)

    try:
        with open(warnings_log, 'w') as log_file:
            if unreachable_firewalls:
                print("Writing unreachable firewalls to log...")
                log_file.write(warnings_unreachable_firewalls_title)
                log_file.write(unreachable_firewalls + "\n")
            if unmodified_dirs:
                print("Writing unmodified directories to log...")
                log_file.write(warnings_group_update_title)
                log_file.write("\n".join(unmodified_dirs) + "\n")
    except Exception as e:
        print(f"Failed to write to log file: {e}")

    return unmodified_dirs  # Always return unmodified_dirs, regardless of earlier outcomes

# Debugging log output for unmodified folders and file timestamps added.
