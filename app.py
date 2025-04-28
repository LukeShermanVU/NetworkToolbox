import os
import threading
import paramiko
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from flask import Flask, send_from_directory, redirect, url_for, render_template, request, session, flash
import ast

app = Flask(__name__)
app.secret_key = 'your-very-secret-key-here'
last_run_time = None

# Dictionary to keep track of logged-in users
logged_in_users = {}

# Load network devices from file
def load_network_devices(filename):
    with open(filename, 'r') as file:
        file_content = file.read()
        return ast.literal_eval(file_content)

network_devices = load_network_devices('resources/network_devices.txt')  # Example path

import subprocess

def is_ping_successful(ip):
    try:
        output = subprocess.run(["ping", "-n", "1", "-w", "1000", ip],
                                 capture_output=True, text=True)
        return output.returncode == 0
    except Exception as e:
        print(f"Ping failed to {ip}: {e}")
        return False

def ssh_authenticate(username, password):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    # Filter network_devices to only those with "mgmt01" in the hostname
    mgmt01_devices = [(hostname, ip) for hostname, ip in network_devices if "mgmt01" in hostname.lower()]

    failed_attempts = 0

    for hostname, ip in mgmt01_devices:
        if not is_ping_successful(ip):
            print(f"Skipping {hostname} ({ip}) - ping failed.")
            continue  # Don't attempt SSH if device is unreachable

        try:
            ssh.connect(ip, username=username, password=password, timeout=3)
            ssh.close()
            return True  # Successful authentication
        except paramiko.AuthenticationException:
            failed_attempts += 1
            print(f"Authentication failed on {hostname} ({ip}). Failures: {failed_attempts}/5")
            if failed_attempts >= 5:
                break  # Stop after 5 authentication failures
        except Exception as e:
            print(f"SSH connection to {hostname} ({ip}) failed: {e}")
            continue  # Other errors (like timeout) don't count as auth failures

    return False  # No successful authentication

@app.route("/push_code", methods=["GET", "POST"])
def push_code():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == "POST":
        selected_devices = request.form.getlist('devices')
        code_to_push = request.form.get('code')
        ignore_option = request.form.get('ignore_option') == 'true'
        write_mem = request.form.get('write_mem') == 'true'
        
        from functions.management.pushCode import push_code_prompts

        def dummy_update_progress(device_id, progress):
            print(f"Device {device_id} progress: {progress}%")

        push_code_prompts(
            selected_devices,
            session['username'],
            session['password'],
            ignore_option,
            write_mem,
            dummy_update_progress
        )

        flash('Push started! Check logs for status.')
        return redirect(url_for('push_code'))

    # Group devices by prefix (anything before the first "-")
    # Group devices by prefix
    grouped_devices = {}
    for hostname, ip in network_devices:
        prefix = hostname.split('-')[0]
        grouped_devices.setdefault(prefix, []).append((hostname, ip))

    return render_template('push_code.html', grouped_devices=grouped_devices)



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
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('landing.html', username=session.get('username'))

def run_scheduled_tasks():
    thread_auto_decom = threading.Thread(target=scheduled_tasks_thread)
    thread_auto_decom.start()

def scheduled_tasks_thread():
    global last_run_time
    last_run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Setup APScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(run_scheduled_tasks, 'cron', minute='*/10')
scheduler.start()

@app.before_request
def before_request():
    if not request.is_secure:
        url = request.url.replace("http://", "https://", 1)
        return redirect(url, code=301)

if __name__ == "__main__":
    app.run()
