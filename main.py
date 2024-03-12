import tkinter as tk
from tkinter import ttk
from tkinter import messagebox, font
import math
import time
import paramiko
import schedule
import threading

from functions.push_code import push_code_prompts
from functions.netbeez_remote_agent_decom import netbeez_decom
from functions.netbeez_docker_upgrade import netbeez_upgrade

checked_options = []

def test_bang_account(hostname, username, password):
    try:
        ssh_client = paramiko.SSHClient()
        ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh_client.connect(hostname, username=username, password=password)
        ssh_client.close()
        return True
    except paramiko.AuthenticationException:
        print("Authentication failed. Check your credentials.")

    return False

def is_checkbox_selected(item, var):
    if var.get() == True:
        checked_options.append(item)
        push_progress_output.config(state=tk.NORMAL)
        push_progress_output.delete(1.0, tk.END)
        push_progress_output.insert(tk.END, "Code will push to:\n" + str(checked_options))
        push_progress_output.config(state=tk.DISABLED)
    if var.get() == False:
        checked_options.remove(item)
        push_progress_output.config(state=tk.NORMAL)
        push_progress_output.delete(1.0, tk.END)
        push_progress_output.insert(tk.END, "Code will push to:\n" + str(checked_options))
        push_progress_output.config(state=tk.DISABLED)
    return var.get()

def push_code_button():
    username = username_entry.get()
    password = password_entry.get()
    code_to_push = str(code_to_push_entry.get("1.0", tk.END))
    if not checked_options:
        messagebox.showerror("Device Selection", "Please select a device using the top bar or by manually entering device names/IPs above")
        return
    if not username or not password:
        messagebox.showerror("Credentials", "Please enter your bang credentials (first_last) in the username and password fields above")
        return
    if len(code_to_push) == 1:
        messagebox.showerror("Code Push", "Enter the code you want to push")
        return

    push_code_prompts(code_to_push, checked_options, push_progress_output, username, password)

def netbeez_upgrade_button():
    username = username_entry.get()
    password = password_entry.get()
    valid_credentials = test_bang_account("ch3-r01-devfw01", username, password)
    if not valid_credentials:
        username = ""
        password = ""
    if not username or not password:
        messagebox.showerror("Credentials", "Please enter your bang credentials (First_Last) in the username and password fields above")
        return
    print("Starting NetBeez upgrade")
    netbeez_upgrade(username, password)

def schedule_thread():
    while True:
        schedule.run_pending()
        time.sleep(60)
def scheduled_tasks():
    scheduler_thread = threading.Thread(target=schedule_thread)
    scheduler_thread.daemon = True
    scheduler_thread.start()

    schedule.every().day.at("23:59").do(netbeez_decom)
scheduled_tasks()


def toggle_dark_mode():
    global dark_mode
    dark_mode = not dark_mode
    apply_theme()
    with open("preferences" + '.txt', 'w') as preferences_file:
        preferences_file.write(str(dark_mode))


def apply_theme():
    if dark_mode:
        root.config(bg="#333333")  # Set background color for the entire window
        style.configure("TLabel", background="#333333", foreground="white")
        style.configure("TButton", background="#333333", foreground="white", highlightbackground="#2c2c2c")
        style.configure("TEntry", background="#333333", foreground="white", highlightbackground="#2c2c2c")
        style.configure("TText", background="#333333", foreground="white", highlightbackground="#2c2c2c")
        push_progress_output.config(bg="#333333", fg="white")
        for entry in [username_entry, password_entry, code_to_push_entry, manual_device_selection_entry]:
            entry.configure(bg="#1C1C1C", fg="gray", insertbackground="white")

    else:
        root.config(bg="#E1E1E1")
        style.configure("TLabel", background="#E1E1E1", foreground="black")
        style.configure("TButton", background="#E1E1E1", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TEntry", background="white", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TText", background="white", foreground="black", highlightbackground="#dcdcdc")
        push_progress_output.config(bg="#E1E1E1", fg="black")
        for entry in [username_entry, password_entry, code_to_push_entry, manual_device_selection_entry]:
            entry.configure(bg="white", fg="gray", insertbackground="black")

def set_shadow_text(entry_widget, shadow_text):
    entry_widget.delete(0, tk.END)
    entry_widget.insert(0, shadow_text)
    entry_widget.config(fg='gray')

def on_entry_focus_in(event):
    if event.widget.get() == event.widget.shadow_text:
        event.widget.delete(0, tk.END)
        if dark_mode:
            event.widget.config(fg='white')
        if not dark_mode:
            event.widget.config(fg='black')

def on_entry_focus_out(event):
    if not event.widget.get():
        set_shadow_text(event.widget, event.widget.shadow_text)

root = tk.Tk()

root.state("zoomed")

style = ttk.Style()
style.theme_use("clam")

root.title("Network Toolbox")

screen_width = math.ceil(root.winfo_screenwidth() // 1.8)
screen_height = math.ceil(root.winfo_screenheight() // 1.2)

root.geometry(f"{screen_width}x{screen_height}")


push_code_config_label = ttk.Label(root, text="Network Toolbox", font=font.Font(weight="bold"))
push_code_config_label.grid(row=0, column=0, padx=0, pady=5, sticky="swe")
username_label = ttk.Label(root, text="Username:")
username_label.grid(row=1, column=0, padx=0, pady=5, sticky="nw")
username_entry = tk.Entry(root)
username_entry.shadow_text = "First_Last"
set_shadow_text(username_entry, username_entry.shadow_text)
username_entry.bind("<FocusIn>", on_entry_focus_in)
username_entry.bind("<FocusOut>", on_entry_focus_out)
username_entry.grid(row=1, column=1, padx=0, pady=5, sticky="ew")
password_label = ttk.Label(root, text="Password:")
password_label.grid(row=2, column=0, padx=0, pady=5, sticky="nw")
password_entry = tk.Entry(root, show="*")
password_entry.grid(row=2, column=1, padx=0, pady=5, sticky="ew")
manual_device_selection_label = ttk.Label(root, text="Manual device selection:\n")
manual_device_selection_label.grid(row=3, column=0, padx=0, pady=5, sticky="nw")
manual_device_selection_entry = tk.Entry(root)
manual_device_selection_entry.shadow_text = "a-xssw1, auca-xssw1, auga-xssw1, autx-xssw1, etc"
set_shadow_text(manual_device_selection_entry, manual_device_selection_entry.shadow_text)
manual_device_selection_entry.bind("<FocusIn>", on_entry_focus_in)
manual_device_selection_entry.bind("<FocusOut>", on_entry_focus_out)
manual_device_selection_entry.grid(row=3, column=1, padx=0, pady=5, sticky="ew")
code_to_push_label = ttk.Label(root, text="Code to\nPush:")
code_to_push_label.grid(row=6, column=0, padx=0, pady=5, sticky="nw")
code_to_push_entry = tk.Text(root, height=10, width=30, wrap=tk.WORD)
code_to_push_entry.grid(row=6, column=1, padx=0, pady=5, sticky="ew")
push_button = ttk.Button(root, text="Push Code", command=push_code_button)
push_button.grid(row=12, column=1, padx=0, pady=5, sticky="ew")
push_progress_output = tk.Text(root, height=10, width=30, wrap=tk.WORD)
push_progress_output.insert(tk.END,"Code push progress will appear here")
push_progress_output.config(state=tk.DISABLED)
push_progress_output.grid(row=9, column=1, padx=0, pady=5, sticky="ew")
toggle_button = ttk.Button(root, text="Toggle Dark Mode", command=toggle_dark_mode)
toggle_button.grid(row=9, column=1, padx=10, pady=20, sticky="se")


misc_tools_label = ttk.Label(root, text="Misc Tools:", font=font.Font(weight="bold"))
misc_tools_label.grid(row=1, column=3, padx=0, pady=5, sticky="nw")
netbeez_upgrade_button = ttk.Button(root, text="NetBeez Upgrade", command=netbeez_upgrade_button)
netbeez_upgrade_button.grid(row=2, column=3, padx=0, pady=5, sticky="e")



try:
    with open("preferences" + ".txt", 'r') as file:
        for line in file:
            if "False" in line:
                dark_mode = False
            if "True" in line:
                dark_mode = True
except FileNotFoundError:
    dark_mode = False

apply_theme()

root.resizable(True, True)

root.grid_columnconfigure(1, weight=1)

root.mainloop()
