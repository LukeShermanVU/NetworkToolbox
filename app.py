import os
from threading import Thread
import paramiko
from datetime import datetime
from flask import Flask, send_from_directory, redirect, url_for, render_template, request, session, flash
import ast
import uuid
import subprocess
import logging
from functions.monitoring.downloadConfig import downloadConfig
from functions.monitoring.update_network_devices import get_devices
from functions.monitoring.searchConfig import search_net_obj
import socket
from collections import defaultdict
import tempfile
import shutil
import ipaddress


# Set up logging
logging.basicConfig(
    filename='flask_app.log',
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
)

app = Flask(__name__)
app.secret_key = 'your-very-secret-key-here'
last_run_time = None

logged_in_users = {}

def load_network_devices(filename):
    with open(filename, 'r') as file:
        file_content = file.read()
        return ast.literal_eval(file_content)

network_devices = load_network_devices('resources/network_devices.txt')

def is_ping_successful(ip):
    try:
        output = subprocess.run(["ping", "-n", "1", "-w", "1000", ip],
                                capture_output=True, text=True)
        return output.returncode == 0
    except Exception as e:
        logging.error(f"Ping failed to {ip}: {e}")
        return False

def ssh_authenticate(username, password):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    mgmt01_devices = [(hostname, ip) for hostname, ip in network_devices if "mgmt01" in hostname.lower()]
    failed_attempts = 0

    for hostname, ip in mgmt01_devices:
        if not is_ping_successful(ip):
            logging.warning(f"Skipping {hostname} ({ip}) - ping failed.")
            continue

        try:
            ssh.connect(ip, username=username, password=password, timeout=3)
            ssh.close()
            return True
        except paramiko.AuthenticationException:
            failed_attempts += 1
            logging.warning(f"Authentication failed on {hostname} ({ip}). Failures: {failed_attempts}/5")
            if failed_attempts >= 5:
                break
        except Exception as e:
            logging.error(f"SSH connection to {hostname} ({ip}) failed: {e}")
            continue

    return False

NETWORK_DEVICES_PATH = os.path.join('resources', 'network_devices.txt')
BACKUP_DIR = os.path.join('resources', 'backups')

def validate_network_devices_literal(text):
    """
    Parse the text with ast.literal_eval and perform basic validation:
      - top-level is a list
      - each item is a 2-tuple of strings (hostname, ip)
      - IP looks like IPv4 (using ipaddress for strictness)
    Returns the parsed list on success; raises ValueError on issues.
    """
    try:
        parsed = ast.literal_eval(text)
    except Exception as e:
        raise ValueError(f"Syntax error: {e}")

    if not isinstance(parsed, list):
        raise ValueError("Top-level object must be a list.")

    for idx, item in enumerate(parsed):
        if not (isinstance(item, tuple) and len(item) == 2):
            raise ValueError(f"Item #{idx+1} is not a 2-tuple: {item!r}")
        host, ip = item
        if not (isinstance(host, str) and isinstance(ip, str)):
            raise ValueError(f"Item #{idx+1} elements must be strings: {item!r}")
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            raise ValueError(f"Item #{idx+1} has invalid IP address: {ip!r}")

    return parsed

def atomic_write(path, data, mode=0o644):
    """Write data to a temp file then atomically replace target."""
    directory = os.path.dirname(path) or "."
    with tempfile.NamedTemporaryFile('w', dir=directory, delete=False) as tf:
        temp_name = tf.name
        tf.write(data)
    os.chmod(temp_name, mode)
    os.replace(temp_name, path)

def backup_file(src_path, backup_dir):
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = os.path.basename(src_path)
    dst = os.path.join(backup_dir, f"{os.path.splitext(base)[0]}_{ts}.txt")
    shutil.copy2(src_path, dst)
    return dst

def reload_network_devices_global():
    global network_devices
    try:
        network_devices = load_network_devices(NETWORK_DEVICES_PATH)
        logging.info("network_devices reloaded successfully.")
    except Exception as e:
        logging.error(f"Failed to reload network_devices: {e}", exc_info=True)

@app.route("/devices/edit", methods=["GET", "POST"])
def modify_device_list():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == "POST":
        new_text = request.form.get("content", "")

        try:
            # Validate syntax and structure
            validate_network_devices_literal(new_text)

            # Backup current file (if it exists)
            if os.path.exists(NETWORK_DEVICES_PATH):
                backup_path = backup_file(NETWORK_DEVICES_PATH, BACKUP_DIR)
                logging.info(f"Backed up network_devices to {backup_path}")

            # Atomic write
            os.makedirs(os.path.dirname(NETWORK_DEVICES_PATH), exist_ok=True)
            atomic_write(NETWORK_DEVICES_PATH, new_text)

            # Reload global for immediate effect
            reload_network_devices_global()

            flash("Device list saved successfully.", "success")
            return redirect(url_for("modify_device_list"))
        except ValueError as ve:
            logging.warning(f"Validation failed for devices edit: {ve}")
            flash(str(ve), "error")
        except Exception as e:
            logging.error(f"Failed to save devices file: {e}", exc_info=True)
            flash(f"Failed to save file: {str(e)}", "error")

        # On errors, fall-through to re-render with posted content
        content_to_show = new_text
    else:
        # GET: read current file, remove blank lines before showing
        try:
            with open(NETWORK_DEVICES_PATH, 'r') as f:
                lines = f.readlines()
            # Remove empty/whitespace-only lines
            lines = [line for line in lines if line.strip()]
            content_to_show = "".join(lines)
        except FileNotFoundError:
            content_to_show = "[]"
        except Exception as e:
            logging.error(f"Failed to read devices file: {e}", exc_info=True)
            content_to_show = "[]"
            flash(f"Error reading file: {str(e)}", "error")

    return render_template("modify_device_list.html",
                           content=content_to_show,
                           file_path=NETWORK_DEVICES_PATH)

@app.route("/push_code", methods=["GET", "POST"])
def push_code():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == "POST":
        selected_devices = request.form.getlist('devices')
        code_to_push = request.form.get('code')
        ignore_option = request.form.get('ignore_option') == 'true'
        write_mem = request.form.get('write_mem') == 'true'

        # Save the code to the expected config file
        config_file_path = os.path.join('resources', 'tftp', 'configToUpload', 'config.txt')
        os.makedirs(os.path.dirname(config_file_path), exist_ok=True)
        with open(config_file_path, 'w') as f:
            f.write(code_to_push)

        unique_id = str(uuid.uuid4())
        session['push_info'] = {
            'network_devices': selected_devices,
            'code': code_to_push,
            'ignore_option': ignore_option,
            'write_mem': write_mem,
            'unique_id': unique_id
        }

        from functions.management.pushCode import push_code_prompts

        def dummy_update_progress(device_id, progress):
            logging.debug(f"Device {device_id} progress: {progress}%")

        try:
            push_code_prompts(
                selected_devices,
                session['username'],
                session['password'],
                ignore_option,
                write_mem,
                dummy_update_progress
            )
        except Exception as e:
            logging.error(f"Error during push_code_prompts: {e}", exc_info=True)
            flash(f"Error starting code push: {str(e)}")
            return redirect(url_for('push_code'))

        return redirect(url_for('push_information'))

    grouped_devices = {}
    for hostname, ip in network_devices:
        prefix = hostname.split('-')[0]
        grouped_devices.setdefault(prefix, []).append((hostname, ip))

    return render_template('push_code.html', grouped_devices=grouped_devices)

@app.route("/push_information")
def push_information():
    if 'username' not in session or 'push_info' not in session:
        return redirect(url_for('login'))

    push_info = session['push_info']
    return render_template(
        'push_information.html',
        networks=push_info['network_devices'],
        code=push_info['code'],
        ignore_option=push_info['ignore_option'],
        write_mem=push_info['write_mem'],
        unique_id=push_info['unique_id'],
        completion_status={net: "⌛" for net in push_info['network_devices']}
    )


import re
@app.route("/push_log")
def push_log():
    log_path = 'resources/logs/push_log.txt'
    if not os.path.exists(log_path):
        return render_template('push_log.html', error="Log file not found.")

    try:
        with open(log_path, 'r') as f:
            # strip() removes whitespace/newlines, filter removes blanks
            lines = [line.strip() for line in f if line.strip()]

        grouped_entries = []
        today = datetime.now().date()

        for line in lines:
            # Expected format: 2025-05-13 10:24:53,123 - INFO - message
            match = re.match(r"(\d{4}-\d{2}-\d{2})[^\-]+-\s+(\w+)\s+-\s+(.*)", line)
            if match:
                log_date = datetime.strptime(match.group(1), "%Y-%m-%d").date()
                level = match.group(2)
                message = match.group(3)
                if log_date == today:
                    timestamp_str = line.split(' - ')[0]
                    timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
                    grouped_entries.append((timestamp, message.strip()))

        # Reverse entries (newest first, no blank lines now)
        grouped_entries = list(reversed(grouped_entries))

        return render_template('push_log.html', grouped_entries=[grouped_entries])

    except Exception as e:
        return render_template('push_log.html', error=f"Error reading log: {str(e)}")

@app.route('/full_log')
def full_log():
    log_file_path = 'resources/logs/informational.txt'
    
    try:
        with open(log_file_path, 'r') as log_file:
            lines = log_file.readlines()
            lines = lines[::-1]  # Reverse order: latest first
            log_content = ''.join(lines).lstrip()
    except FileNotFoundError:
        log_content = "No logs found."
    except Exception as e:
        log_content = f"Error reading log file: {str(e)}"
    
    return render_template('full_log.html', log_content=log_content)

@app.route('/verbose_log')
def verbose_log():
    verbose_log_path = 'resources/logs/verbose_log.txt'
    config_path = 'resources/TFTP/configToUpload/config.txt'
    
    # Read verbose log
    try:
        with open(verbose_log_path, 'r') as f:
            log_lines = f.readlines()
        # Reverse the order of log lines
        log_content = ''.join(reversed(log_lines))
    except FileNotFoundError:
        log_content = "Verbose log not found."
    except Exception as e:
        log_content = f"Error reading verbose log: {str(e)}"
    
    # Read config.txt and append to log_content
    try:
        with open(config_path, 'r') as config_file:
            config_content = config_file.read()
        log_content += (
            f"\n\n--- CONFIG FILE CONTENTS ---\n{config_content}\n--- END CONFIG FILE ---\n"
        )
    except FileNotFoundError:
        log_content += "\n\n--- CONFIG FILE CONTENTS ---\nFile not found.\n--- END CONFIG FILE ---"
    except Exception as e:
        log_content += (
            f"\n\n--- CONFIG FILE CONTENTS ---\nError reading config file: {str(e)}\n--- END CONFIG FILE ---"
        )

    return render_template('verbose_log.html', log_content=log_content)

def load_network_devices(filename):
    with open(filename, 'r') as file:
        file_content = file.read()
        network_devices = ast.literal_eval(file_content)
    return network_devices

def get_local_ip():
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    return local_ip

@app.route("/search", methods=["POST", "GET"])
def search():
    if 'username' in session:
        search_query = ""  # Initialize search_query to an empty string
        result = None
        if request.method == "POST":
            search_query = request.form['search_query']
            result = perform_search(search_query)  # This function returns the formatted result as HTML

        # Include the last updated time
        last_updated_time = get_last_modified_time('resources/backups')

        return render_template('search.html', result=result, search_query=search_query, last_updated_time=last_updated_time)
    return redirect(url_for('login'))

def get_last_modified_time(folder_path):
    """Returns the time difference between the current time and the last modified time of the most recently updated file in a given folder."""
    try:
        files = os.listdir(folder_path)
        if not files:
            return "No files found"
        
        full_paths = [os.path.join(folder_path, file) for file in files]
        latest_file = max(full_paths, key=os.path.getmtime)
        last_modified_time = os.path.getmtime(latest_file)
        last_modified_datetime = datetime.fromtimestamp(last_modified_time)
        
        current_time = datetime.now()
        time_difference = current_time - last_modified_datetime
        
        days = time_difference.days
        seconds = time_difference.seconds
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        
        return f"{days} days, {hours} hours, and {minutes} minutes ago"
    except Exception as e:
        return f"An error occurred: {str(e)}"

@app.route("/backups")
def list_backups():
    if 'username' in session:
        try:
            files = os.listdir('resources/backups')  # Adjust path if necessary
            # Categorize files by extracting the prefix before the date
            categorized_files = defaultdict(list)
            for file in files:
                match = re.match(r"([^_]+)_", file)
                if match:
                    prefix = match.group(1)
                    categorized_files[prefix].append(file)

            # Sort files within each category
            for key in categorized_files.keys():
                categorized_files[key].sort(reverse=True)

        except OSError:
            flash('Failed to access the backups directory')
            return redirect(url_for('landing'))

        return render_template('backups_listing.html', categories=categorized_files)
    else:
        return redirect(url_for('login'))

@app.route("/backups/download/<filename>")
def download_backup(filename):
    if 'username' in session:
        directory = 'resources/backups'  # Adjust path if necessary
        try:
            return send_from_directory(directory, filename, as_attachment=True)
        except FileNotFoundError:
            flash('File not found')
            return redirect(url_for('list_backups'))
    else:
        return redirect(url_for('login'))
    
@app.route("/backups/view/<filename>")
def backup_view(filename):
    if 'username' in session:
        directory = 'resources/backups'  # Adjust path if necessary
        try:
            return send_from_directory(directory, filename, as_attachment=False, mimetype='text/plain')
        except FileNotFoundError:
            flash('File not found')
            return redirect(url_for('list_backups'))
        except Exception as e:
            flash(f'An error occurred: {str(e)}')
            return redirect(url_for('list_backups'))
    else:
        return redirect(url_for('login'))

def perform_search(query):
    result = search_net_obj(query)
    # Convert new lines to HTML line breaks
    result = result.replace("\n", "<br>")
    return result

@app.route("/provisioning")
def provisioning():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('provisioning.html')

@app.route("/ups_provisioning", methods=["GET", "POST"])
def ups_provisioning():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('ups_provisioning.html')

@app.route("/monitoring")
def monitoring():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('monitoring.html')

@app.route("/login", methods=["GET", "POST"])
def login():
    if 'username' in session and 'password' in session:
        return redirect(url_for('landing'))

    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        try:
            if ssh_authenticate(username, password):
                session['username'] = username
                session['password'] = password
                logged_in_users[username] = True

                # Defensive copy
                user = username
                pwd = password

                # Start backup in background
                def start_backup():
                    try:
                        logging.info(f"Initiating config backup for user '{user}' after login.")
                        get_devices()
                        downloadConfig(user, pwd)
                    except Exception as e:
                        logging.error(f"Backup failed after login for {user}: {e}", exc_info=True)

                Thread(target=start_backup).start()

                return redirect(url_for('landing'))
            else:
                flash('Login failed after multiple attempts. Please check your credentials.')
        except Exception as e:
            logging.error(f"Login attempt failed: {e}", exc_info=True)
            flash(f'Login attempt failed: {str(e)}')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route("/logout")
def logout():
    username = session.pop('username', None)
    session.pop('password', None)
    if username and username in logged_in_users:
        del logged_in_users[username]
    return redirect(url_for('login'))

@app.route("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                               'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/health', methods=['GET'])
def health_check():
    return "Healthy", 200

@app.route("/")
def home():
    if 'username' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('landing'))

@app.route("/landing")
def landing():
    logging.info("Entered /landing route")

    if 'username' not in session:
        logging.warning("No session['username'] found — redirecting to /login")
        return redirect(url_for('login'))

    logging.info(f"/landing accessed by user: {session['username']}")

    return render_template('landing.html', username=session.get('username'))

@app.before_request
def before_request():
    if not request.is_secure:
        url = request.url.replace("http://", "https://", 1)
        return redirect(url, code=301)

if __name__ == "__main__":
    app.run()
 