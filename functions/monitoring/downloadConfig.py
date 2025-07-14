import paramiko
import time

DEVICE_FILE = "resources/network_devices.txt"

def downloadConfig(USERNAME, PASSWORD):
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

    # Load devices
    with open(DEVICE_FILE, "r") as f:
        devices = eval(f.read())  # Careful — this trusts the file content

    for name, ip in devices:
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

            # Parse the output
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

            filename = f"resources/backups/{name}_running_config.txt"
            with open(filename, "w") as file:
                file.write("\n".join(cleaned))

            print(f"✅ Saved config to {filename}")

        except Exception as e:
            print(f"❌ Failed to connect to {name} ({ip}): {e}")
