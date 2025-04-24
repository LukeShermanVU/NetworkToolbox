import os
import threading
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from flask import Flask, send_from_directory, redirect, url_for, render_template, request, session, flash
import paramiko

from functions.netbeez.netbeez_remote_agent_decom import netbeez_decom

app = Flask(__name__)

# Global variable to store the last run time of netbeez_decom
last_run_time = None
app.secret_key = 'your-very-secret-key-here'

# Dictionary to keep track of logged-in users
logged_in_users = {}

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
                flash('Invalid credentials')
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

@app.route("/scheduled_tasks")
def scheduled_tasks():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Load last_run_time from file if it exists
    global last_run_time
    try:
        if os.path.exists('functions/netbeez/last_run_time.txt'):
            with open('functions/netbeez/last_run_time.txt', 'r') as f:
                last_run_time = f.read()
    except Exception as e:
        print(f"Failed to read last_run_time from file: {e}")
    
    return render_template('scheduled_tasks.html', last_run_time=last_run_time if last_run_time else None)


def scheduled_tasks():
    thread_auto_decom = threading.Thread(target=scheduled_tasks_thread)
    thread_auto_decom.start()

def scheduled_tasks_thread():
    global last_run_time
    last_run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Save last_run_time to a text file
    try:
        with open('functions/netbeez/last_run_time.txt', 'w') as f:
            f.write(last_run_time)
    except Exception as e:
        print(f"Failed to save last_run_time to file: {e}")

    try:
        netbeez_decom()
    except Exception as e:
        print(f"Task failed with exception: {e}")


def ssh_authenticate(username, password):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hostname = "j-fwsw1"  # Replace with actual server hostname or IP
    try:
        ssh.connect(hostname, username=username, password=password)
        ssh.close()
        return True
    except paramiko.AuthenticationException:
        return False

# Setup APScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(scheduled_tasks, 'cron', minute='*/10')
scheduler.start()

@app.before_request
def before_request():
    if not request.is_secure:
        url = request.url.replace("http://", "https://", 1)
        return redirect(url, code=301)

if __name__ == "__main__":
    app.run()
