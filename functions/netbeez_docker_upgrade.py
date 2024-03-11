## Upgrade NetBeez Docker Image on 9300 switches - Docker Desktop *must* be running

# 1) Download NetBeez Docker image locally (Docker Desktop must be running)
import subprocess
import time
import tkinter as tk
from tkinter import messagebox
import json

import paramiko

def netbeez_upgrade(username, password):
    def pull_docker_image(image_name):
        try:
            result = subprocess.run(['docker', 'pull', image_name], capture_output=True, text=True, check=True)
            if result.returncode == 0:
                print("Docker image pulled successfully")
                result = subprocess.run(['docker', 'save', 'netbeez/nb-agent'], capture_output=True, check=True)
                if result.returncode == 0:
                    if result.stdout:
                        with open('netbeez.tar', 'wb') as f:  # Open the file in binary mode
                            f.write(result.stdout)
                        print("Docker image tar created")
                    else:
                        print("No output from docker save command")
                else:
                    print("Failed to create Docker tar")
            else:
                print("Failed to pull Docker image")
        except subprocess.CalledProcessError as e:
            print("Error:", e.stderr)

    image_name = 'netbeez/nb-agent'
    pull_docker_image(image_name)


    # 2) # SSH to janc-l3sw1.net.vu.local & saca-l3sw1.net.vu.local - run copy command

    def upload_netbeez_tar(username, password, switch_id, tftp_process):
        port = 22
        try:
            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh_client.connect(switch_id, port=port, username=username, password=password)
            ssh_shell = ssh_client.invoke_shell()
            print(f"SSH client created")
            ssh_shell.send('enable\n')
            print(f"CMD - Enable")
            while not ssh_shell.recv_ready():
                time.sleep(2)
            ssh_shell.send(password + '\n')
            print(f"CMD - password sent")
            while not ssh_shell.recv_ready():
                time.sleep(2)
            ssh_shell.send(f'copy tftp://ddw01nttoolbx01/netbeez.tar usbflash1:' + '\n')
            print(f"CMD - copy tftp://ddw01nttoolbx01/netbeez.tar usbflash1:")
            time.sleep(1)
            ssh_shell.send('\n')  # Source filename?
            time.sleep(1)
            ssh_shell.send('\n')  # Address or name of remote host [10.236.140.8]?
            time.sleep(1)
            ssh_shell.send('\n')  # Destination filename

            # other needed config here after upload is complete

            ssh_client.close()

            time.sleep(180)
            tftp_process.terminate()
        except Exception:
            tftp_process.terminate()


    switch_list = ["janc-l3sw1.net.vu.local", "saca-l3sw1.net.vu.local"]
    tftp_process = subprocess.Popen(["C:\\Program Files\\Tftpd64\\tftpd64.exe"])
    time.sleep(5)
    for switch_id in switch_list:
        print(f"Uploading NetBeez tar to {switch_id}")
        upload_netbeez_tar(username, password, switch_id, tftp_process)

    # 3) Run any additional CLI commands for setup/network access
