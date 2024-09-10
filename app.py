import os
import threading
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime

from functions.netbeez_remote_agent_decom import netbeez_decom

from flask import Flask, send_from_directory, redirect, url_for, render_template

app = Flask(__name__)

# Global variable to store the last run time of netbeez_decom
last_run_time = None

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                               'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route("/")
def home():
    return redirect(url_for('landing'))

@app.route("/landing")
def landing():
    global last_run_time
    return render_template('landing.html', last_run_time=last_run_time)

def scheduled_tasks():
    thread_auto_decom = threading.Thread(target=scheduled_tasks_thread)
    thread_auto_decom.start()

def scheduled_tasks_thread():
    global last_run_time
    netbeez_decom()
    last_run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Setup APScheduler
scheduler = BackgroundScheduler()
scheduler.add_job(scheduled_tasks, 'cron', minute='*/10')
scheduler.start()

if __name__ == "__main__":
    app.run()
