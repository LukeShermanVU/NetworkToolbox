import paramiko
import time
import os
from datetime import datetime
from threading import Thread, Lock

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESOURCE_DIR = os.path.abspath(os.path.join(BASE_DIR, "../../resources"))
DEVICE_FILE = os.path.join(RESOURCE_DIR, "network_devices.txt")
BACKUP_DIR = os.path.join(RESOURCE_DIR, "backups")

print_lock = Lock()

def wait_for_prompt(shell, prompt="#", timeout=15):
    buffer = ""
    start_time = time.time()
    while True:
        if shell.recv_ready():
            buffer += shell.recv(1024).decode('utf-8')
            if buffer.strip().endswith(prompt):
                break
        elif time.time() - start_time > timeout:
            break
        else:
            time.sleep(0.2)
    return buffer

def backup_device(name, ip, USERNAME, PASSWORD):
    with print_lock:
        print(f"🔄 Connecting to {name} ({ip})")

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(ip, username=USERNAME, password=PASSWORD, timeout=10)

        shell = ssh.invoke_shell()
        time.sleep(1)
        shell.send("terminal length 0\n")
        wait_for_prompt(shell)

        shell.send("show running-config\n")
        output = wait_for_prompt(shell, timeout=30)
        ssh.close()

        # Clean output
        lines = output.splitlines()
        cleaned = []
        skip_header = True
        for line in lines:
            if skip_header:
                if line.strip().startswith("version"):
                    skip_header = False
                    cleaned.append(line)
            elif line.strip().endswith("#"):
                continue
            else:
                cleaned.append(line)

        # Save backup
        os.makedirs(BACKUP_DIR, exist_ok=True)
        date_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(BACKUP_DIR, f"{name}_running_config_{date_suffix}.txt")
        with open(filename, "w") as file:
            file.write("\n".join(cleaned))

        # Save reference config
        reference_dir = os.path.join(BACKUP_DIR, "referenceRunningConfigs")
        os.makedirs(reference_dir, exist_ok=True)
        reference_file = os.path.join(reference_dir, f"{name}_running_config.txt")
        with open(reference_file, "w") as ref_file:
            ref_file.write("\n".join(cleaned))

        with print_lock:
            print(f"✅ {name}: Backup saved to {filename}")
            print(f"🔁 {name}: Reference updated at {reference_file}")

    except Exception as e:
        with print_lock:
            print(f"❌ {name} ({ip}) failed: {e}")

def downloadConfig(USERNAME, PASSWORD):
    with open(DEVICE_FILE, "r") as f:
        devices = eval(f.read())  # Caution: use ast.literal_eval for safety in production

    threads = []
    for name, ip in devices:
        t = Thread(target=backup_device, args=(name, ip, USERNAME, PASSWORD))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()  # Wait for all threads to finish

if __name__ == "__main__":
    username = os.environ.get("USERNAME")
    password = os.environ.get("PASSWORD")

    if not username or not password:
        import getpass
        username = input("Enter SSH username: ")
        password = getpass.getpass("Enter SSH password: ")

    downloadConfig(username, password)
