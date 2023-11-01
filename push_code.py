import ast
import datetime
import threading
import time as t
import datetime as dt
import tkinter as tk
from tkinter import messagebox

import paramiko

is_push_running = False

def push_code_prompts(code_to_push, checked_options, output_text_4, username, password):
    global is_push_running

    # Cancel push if another is already running
    if is_push_running:
        messagebox.showerror("Busy", "A push is already running")
        return

    # Notify user of changes
    # print("Pushing:\n" + str(code_to_push) + "\nTo these devices: " + str(devices_to_push))
    output_text_4.config(state=tk.NORMAL)  # Enable editing
    output_text_4.delete(1.0, tk.END)
    output_text_4.insert(tk.END, "Pushing: \n" + str(code_to_push) + "\nTo these devices: " + str(checked_options))
    output_text_4.config(state=tk.DISABLED)  # Disable editing

    # Popup confirmation window
    limited_lines = code_to_push.split('\n')
    limited_lines = limited_lines[:10]
    limited_lines = '\n'.join(limited_lines)
    result = messagebox.askyesno("Confirmation", "Are you sure you want to proceed?" + "\n\n " + str(limited_lines))
    if result:
        pass
        # Code to execute if confirmed
        # print("Yes - Confirm")
    if not result:
        # print("No - Confirm")
        return
    result = messagebox.askyesno("Config", "Execute in config mode?")
    if result:
        # Code to execute if confirmed
        # print("Yes - Config")
        config = True
    if not result:
        # print("No - Config")
        config = False

    output_text_4.config(state=tk.NORMAL)  # Enable editing
    output_text_4.delete(1.0, tk.END)
    output_text_4.config(state=tk.DISABLED)  # Disable editing
    # print("Pushing code...")
    # print("Username:" + str(username) + " " + "Password: ****************")
    # print("Execute in config mode: " + str(config))
    # print(str(code_to_push))


    def push_code(username, password, output_text_4, device_id, code_to_push):
        global is_push_running

        is_push_running = True
        # print("Started thread for " + str(device_id))
        # SSH connection information
        hostname = device_id
        port = 22
        start_time = t.time()
        try:
            # Create an SSH client
            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())  # Use with caution

            # Connect to the device
            ssh_client.connect(hostname, port=port, username=username, password=password)

            # Create an SSH shell to interact
            ssh_shell = ssh_client.invoke_shell()

            # Send the enable command
            ssh_shell.send('enable\n')

            # Wait for the password prompt and send the enable password - ONLY NEEDED ON FIREWALLS
            last_output = ssh_shell.recv(16).decode('utf-8')
            if "Password:" in last_output:
                while not ssh_shell.recv_ready():
                    t.sleep(2)
                ssh_shell.send(password + '\n')

            # Wait for the enable prompt
            while not ssh_shell.recv_ready():
                t.sleep(2)
            ssh_shell.recv(1024)  # Clear the prompt
            # Send the command to execute
            if config:
                ssh_shell.send("config t\n")
                # print("Config entered")
            if not config:
                # print("Config mode skipped")
                pass

            last_output = ""
            output = ""
            # PUSH CODE HERE
            t.sleep(1)
            code_to_push = code_to_push.split("\n")
            # print(code_to_push)
            for line in code_to_push:
                if line == '':
                    print("Skipping empty line")
                    continue

                print("Current Line: " + line)

                # Wait for shell to be ready
                while not ssh_shell.recv_ready():
                    t.sleep(1)
                    # print("Waiting for shell to be ready")
                    ssh_shell.send("\n")

                # Get latest info
                last_output = ssh_shell.recv(16).decode('utf-8')
                print(last_output)

                while ")#" not in last_output:
                    t.sleep(.1)
                    last_output = ssh_shell.recv(1024).decode('utf-8')
                    # print(last_output) # <--- stuck here???
                last_output = last_output.rstrip()
                index = len(last_output) - 1

                while index >= 0 and last_output[index] != '#':
                    # print("Is Device Ready?")
                    index -= 1
                    # print(index + " index")
                    if last_output[index] == '#':
                        pass
                        # print("Device is Ready, sending command")

                ssh_shell.send(line + "\n")

                output += ssh_shell.recv(4096).decode('utf-8')
                print(output)
                ## print(output)
                output_text_4.after(0, output_text_4.config(state=tk.NORMAL))
                output_text_4.after(0, output_text_4.delete("2.0", "2.end"))
                output_text_4.after(0, output_text_4.insert("2.0", line))
                output_text_4.after(0, output_text_4.config(state=tk.DISABLED))

            # print("Command(s) sent")

            # Save the complete output to a file
            time = datetime.datetime.now()
            time = str(time)
            time = time.split()
            time[1] = time[1].replace(":", "-")
            time = time[0] + "--" + time[1]
            with open("code_push_logs/" + hostname + "-" + str(time) + '.txt', 'w') as output_file:
                output_file.write(output)

            # Close the SSH connection
            ssh_client.close()

            # Announce completion - update progress
            # print("code_push_logs/" + hostname + "-" + str(time) + '.txt')
            current_time = t.time()
            time_elapsed = current_time - start_time
            time_elapsed = "{:.2f}".format(time_elapsed)
            ongoing_connections = (threading.active_count() - 1) // 2
            ## print(ongoing_connections)
            output_text_4.after(0, output_text_4.config(state=tk.NORMAL))
            if ongoing_connections > 1:
                output_text_4.after(0, output_text_4.insert("1.0", device_id + " Completed | " + str(
                    ongoing_connections) + " remaining | Time: " + str(time_elapsed) + "\n"))
                output_text_4.delete(2.0, tk.END)
            if ongoing_connections == 1:
                output_text_4.after(0, output_text_4.insert("1.0", device_id + " Completed | Done | Time: " + str(time_elapsed) + "\n"))
                output_text_4.delete(2.0, tk.END)
                is_push_running = False
            output_text_4.after(0, output_text_4.config(state=tk.DISABLED))
        except Exception:
            # print("Something went wrong with " + device_id + "'s thread")
            output_text_4.after(0, output_text_4.config(state=tk.NORMAL))
            output_text_4.after(0, output_text_4.insert("2.0", " | " + hostname + " push FAILED | "))
            output_text_4.after(0, output_text_4.config(state=tk.DISABLED))
            # Save log file for failed runs
            time = datetime.datetime.now()
            time = str(time)
            time = time.split()
            time[1] = time[1].replace(":", "-")
            time = time[0] + "--" + time[1]
            with open("code_push_logs/" + "AAA-FAILED-" + hostname + "-" + str(time) + '.txt', 'w') as output_file:
                output_file.write(output)

        except Exception:
            # print("Something went wrong with " + device_id + "'s thread")
            output_text_4.after(0, output_text_4.config(state=tk.NORMAL))
            output_text_4.delete(2.0, "2.end")
            output_text_4.after(0, output_text_4.insert("2.0", "Are you on network? Check VPN. Double check your credentials"))
            output_text_4.after(0, output_text_4.config(state=tk.DISABLED))

    def threaded_push(username, password, output_text_3, devices_to_push, code_to_push):
        output_text_4.config(state=tk.NORMAL)
        output_text_4.delete(1.0, "1.end")
        output_text_4.insert(1.0, "Setting up SSH sessions... \n")
        output_text_4.config(state=tk.DISABLED)
        # print("Code Push Started")

        for index, device_id in enumerate(devices_to_push):
            print(device_id)
            print(len(devices_to_push))
            print(devices_to_push)
            ongoing_connections = (threading.active_count() - 1)
            if device_id == len(devices_to_push) - 1:
                # print("Iteration complete")
                output_text_4.config(state=tk.NORMAL)
                output_text_4.delete(1.0, "1.end")
                output_text_4.insert(1.0, "SSH sessions created | " + str(ongoing_connections) + " remaining" + "\n")
                output_text_4.config(state=tk.DISABLED)
            else:
                thread = threading.Thread(target=push_code, args=(username, password, output_text_3, device_id, code_to_push))
                thread.start()
                t.sleep(.2)

    threaded_push(username, password, output_text_4, checked_options, code_to_push)