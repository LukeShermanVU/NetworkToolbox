import ast
import time

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox, font
import math
import os
import datetime
import re

import threading

from push_code import push_code_prompts

# Remove save data of selected_items on program start
with open("selected_devices", "w") as file:
    file.write(str([]))
#
def update_selected_items(checkbox_vars, menu_window):
    selected_items = [fw for fw, check_status in checkbox_vars.items() if check_status.get()]
    #print(selected_items)
    save_checkbox_state(selected_items)
    menu_window.destroy()

    # Update output window with selected netDevices
    output_selected_items = [netDevice[0] for netDevice in selected_items]
    output_text_4.config(state=tk.NORMAL)  # Enable editing
    output_text_4.delete(1.0, tk.END)
    output_text_4.insert(tk.END, "Code will push to:\n" + str(output_selected_items))
    output_text_4.config(state=tk.DISABLED)  # Disable editing

def save_checkbox_state(selected_items):
    with open("device_list.txt", "w") as file:
        file.write(str(selected_items))

def load_checkbox_state():
    try:
        with open("device_list.txt", "r") as file:
            items_str = file.read()
            selected_items = ast.literal_eval(items_str)
            return selected_items
    except FileNotFoundError:
        return []


def netDevices_checkbox_menu():
    menu_window = tk.Toplevel()  # Create a new Toplevel window
    menu_window.title("netDevices")
    if dark_mode:
        menu_window.config(bg="#333333")
    if not dark_mode:
        menu_window.config(bg="#E1E1E1")

    checkbox_vars = {}  # Dictionary to store checkbox variables

    with open("device_list.txt", "r") as file:
        items_str = file.read()
        netDevice_id = ast.literal_eval(items_str)

    if dark_mode:
        selected_label = tk.Label(menu_window, text="Select Devices for Code Push:", background="#333333", foreground="white", highlightbackground="#2c2c2c")
    if not dark_mode:
        selected_label = tk.Label(menu_window, text="Select Devices for Code Push:", background="#E1E1E1", foreground="black", highlightbackground="#dcdcdc")
    selected_label.pack(anchor="w")

    # Create "Toggle All" button
    toggle_all_button = ttk.Button(menu_window, text="Toggle All", command=lambda: toggle_all(checkbox_vars))
    toggle_all_button.pack(anchor="w")

    saved_items = load_checkbox_state()
    for listed_netDevice in netDevice_id:
        var = tk.BooleanVar(value=listed_netDevice in saved_items)
        checkbox_vars[listed_netDevice] = var
        check_button = tk.Checkbutton(menu_window, text=listed_netDevice[0], variable=var)
        if dark_mode:
            check_button.configure(background="#333333", foreground="white", highlightbackground="#2c2c2c", selectcolor="black")
        if not dark_mode:
            check_button.configure(background="#E1E1E1", foreground="black", highlightbackground="#dcdcdc", selectcolor="white")
        check_button.pack(anchor="w")

    ok_button = ttk.Button(menu_window, text="OK", command=lambda: update_selected_items(checkbox_vars, menu_window))
    ok_button.pack()


def toggle_all(checkbox_vars):
    select_all_state = all(var.get() for var in checkbox_vars.values())  # Check if all checkboxes are already selected
    for var in checkbox_vars.values():
        var.set(not select_all_state)  # Toggle the state


def open_checkbox_menu():
    netDevices_checkbox_menu()


def push_code_button():
    username = entry5.get()
    password = entry6.get()
    code_to_push = str(entry7.get("1.0", tk.END))
    if not username or not password:
        messagebox.showerror("Credentials", "Please enter your bang credentials (first_last) in the username and password fields above")
        return
    try:
        with open("device_list.txt", "r") as file:
            items_str = file.read()
            netDevices_to_push = ast.literal_eval(items_str)
    except FileNotFoundError:
        pass
        #print("device_list.txt not found")

    if len(code_to_push) == 1:
        messagebox.showerror("Code Push", "Enter the code you want to push")
        return

    push_code_prompts(code_to_push, netDevices_to_push, output_text_4, username, password)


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
        output_text_4.config(bg="#333333", fg="white")
        for entry in [entry5, entry6, entry7, entry8]:
            entry.configure(bg="#1C1C1C", fg="gray", insertbackground="white")

    else:
        root.config(bg="#E1E1E1")  # Set background color for the entire window
        style.configure("TLabel", background="#E1E1E1", foreground="black")
        style.configure("TButton", background="#E1E1E1", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TEntry", background="white", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TText", background="white", foreground="black", highlightbackground="#dcdcdc")
        output_text_4.config(bg="#E1E1E1", fg="black")
        for entry in [entry5, entry6, entry7, entry8]:
            entry.configure(bg="white", fg="gray", insertbackground="black")

def set_shadow_text(entry_widget, shadow_text):
    entry_widget.delete(0, tk.END)  # Clear any existing text
    entry_widget.insert(0, shadow_text)
    entry_widget.config(fg='gray')  # Change text color to gray

def on_entry_focus_in(event):
    if event.widget.get() == event.widget.shadow_text:
        event.widget.delete(0, tk.END)
        if dark_mode:
            event.widget.config(fg='white')  # Change text color to black
        if not dark_mode:
            event.widget.config(fg='black')  # Change text color to black

def on_entry_focus_out(event):
    if not event.widget.get():
        set_shadow_text(event.widget, event.widget.shadow_text)

# Create form
root = tk.Tk()

select_netDevices_button = ttk.Button(root, text="Select Devices", command=lambda: open_checkbox_menu)
select_netDevices_button.grid(row=9, column=1, padx=0, pady=5, sticky="ew")

# Make the window full screen
root.state("zoomed")

style = ttk.Style()
style.theme_use("clam")

root.title("Paper Pusher")

# Get the screen width and height
screen_width = math.ceil(root.winfo_screenwidth() // 1.8)
screen_height = math.ceil(root.winfo_screenheight() // 1.2)

# Set the initial size of the window to fill the screen
root.geometry(f"{screen_width}x{screen_height}")


# PUSH CODE
push_code_config_label = ttk.Label(root, text="Paper Pusher", font=font.Font(weight="bold"))
code_to_push_label = ttk.Label(root, text="Code to\nPush:")
#
entry7 = tk.Text(root, height=10, width=30, wrap=tk.WORD)
#
select_netDevices_button = ttk.Button(root, text="Select Network Devices", command=open_checkbox_menu)
push_button = ttk.Button(root, text="Push Code", command=push_code_button)
#
output_text_4 = tk.Text(root, height=10, width=30, wrap=tk.WORD)
output_text_4.insert(tk.END,"Code push progress will appear here")
output_text_4.config(state=tk.DISABLED)  # Disable editing
#
push_code_config_label.grid(row=0, column=0, padx=0, pady=5, sticky="swe")
#
code_to_push_label.grid(row=6, column=0, padx=0, pady=5, sticky="nw")
entry7.grid(row=6, column=1, padx=0, pady=5, sticky="ew")
select_netDevices_button.grid(row=11, column=1, padx=0, pady=5, sticky="ew")
push_button.grid(row=12, column=1, padx=0, pady=5, sticky="ew")
output_text_4.grid(row=9, column=1, padx=0, pady=5, sticky="ew")

# REFRESH netDevice CONFIGURATION
#
username_label = ttk.Label(root, text="Username:")
password_label = ttk.Label(root, text="Password:")
manual_device_selection = ttk.Label(root, text="Manual device selection:\n(Optional)")
#
entry5 = tk.Entry(root)
entry5.shadow_text = "First_Last"
set_shadow_text(entry5, entry5.shadow_text)
entry5.bind("<FocusIn>", on_entry_focus_in)
entry5.bind("<FocusOut>", on_entry_focus_out)
entry6 = tk.Entry(root, show="*")
entry8 = tk.Entry(root)
entry8.shadow_text = "a-xssw1, auca-xssw1, auga-xssw1, autx-xssw1, etc"
set_shadow_text(entry8, entry8.shadow_text)
entry8.bind("<FocusIn>", on_entry_focus_in)
entry8.bind("<FocusOut>", on_entry_focus_out)
#
username_label.grid(row=1, column=0, padx=0, pady=5, sticky="nw")
password_label.grid(row=2, column=0, padx=0, pady=5, sticky="nw")
manual_device_selection.grid(row=10, column=0, padx=0, pady=5, sticky="nw")
entry5.grid(row=1, column=1, padx=0, pady=5, sticky="ew")
entry6.grid(row=2, column=1, padx=0, pady=5, sticky="ew")
entry8.grid(row=10, column=1, padx=0, pady=5, sticky="ew")

# Remember visual preference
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

toggle_button = ttk.Button(root, text="Toggle Dark Mode", command=toggle_dark_mode)
toggle_button.grid(row=9, column=1, padx=10, pady=20, sticky="se")

# Allow resizing of the window
root.resizable(True, True)

# Set column weight to make entry fields scale horizontally
root.grid_columnconfigure(1, weight=1)

# Start the main event loop
root.mainloop()