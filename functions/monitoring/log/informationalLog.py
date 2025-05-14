import datetime

log_path = 'resources/logs/informational.txt'

def log(log_string):
    with open(log_path, 'a') as file:
        current_datetime = datetime.datetime.now()
        formatted_datetime = current_datetime.strftime('%Y-%m-%d %H:%M:%S')
        file.write(f"{formatted_datetime} | {log_string}\n")