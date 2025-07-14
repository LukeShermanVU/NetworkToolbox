import os
import threading
import paramiko
from datetime import datetime
from flask import Flask, send_from_directory, redirect, url_for, render_template, request, session, flash
import ast
import uuid
import subprocess
import logging
from functions.monitoring.downloadConfig import downloadConfig
import socket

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
        network_devices=push_info['network_devices'],
        code=push_info['code'],
        ignore_option=push_info['ignore_option'],
        write_mem=push_info['write_mem'],
        unique_id=push_info['unique_id'],
        completion_status={fw: "⌛" for fw in push_info['network_devices']}
    )

import re
@app.route("/push_log")
def push_log():
    log_path = 'functions/management/push_log.txt'
    if not os.path.exists(log_path):
        return render_template('push_log.html', error="Log file not found.")

    try:
        with open(log_path, 'r') as f:
            lines = f.readlines()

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

        # Wrap in another list to satisfy the template logic
        return render_template('push_log.html', grouped_entries=[grouped_entries])

    except Exception as e:
        return render_template('push_log.html', error=f"Error reading log: {str(e)}")

def load_network_devices(filename):
    with open(filename, 'r') as file:
        file_content = file.read()
        network_devices = ast.literal_eval(file_content)
    return network_devices

def get_local_ip():
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    return local_ip

@app.route("/backup_network_devices", methods=["POST"])
def backup_network_devices():
    if 'username' in session:
        run_backup(session['username'], session['password'])
        return "Backup started", 200
    return redirect(url_for('login'))

@app.route("/provisioning")
def provisioning():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('provisioning.html')

@app.route("/search")
def search():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('search.html')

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

def run_backup(username, password):
    if not username or not password:
        logging.warning("run_backup called with missing credentials. Skipping backup.")
        return

    logging.info(f"run_backup triggered for user: {username}")

    thread_backup_network_devices = threading.Thread(
        target=downloadConfig,
        args=(username, password)
    )
    thread_backup_network_devices.start()

@app.route("/landing")
def landing():
    logging.info("Entered /landing route")

    if 'username' not in session:
        logging.warning("No session['username'] found — redirecting to /login")
        return redirect(url_for('login'))

    logging.info(f"/landing accessed by user: {session['username']}")

    # REMOVE the backup_started check:
    logging.info(f"Triggering backup for user: {session['username']}")
    thread = threading.Thread(
        target=run_backup,
        args=(session['username'], session['password'])
    )
    thread.start()

    return render_template('landing.html', username=session.get('username'))

@app.before_request
def before_request():
    if not request.is_secure:
        url = request.url.replace("http://", "https://", 1)
        return redirect(url, code=301)

if __name__ == "__main__":
    app.run()
 