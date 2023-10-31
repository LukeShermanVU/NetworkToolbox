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

import tkinter as tk

checked_options = [] # Store selected devices

def is_checkbox_selected(item, var):
    checked_options.append(item)
    # Update output window with selected netDevices
    output_text_4.config(state=tk.NORMAL)  # Enable editing
    output_text_4.delete(1.0, tk.END)
    output_text_4.insert(tk.END, "Code will push to:\n" + str(checked_options))
    output_text_4.config(state=tk.DISABLED)  # Disable editing
    return var.get()

def create_category_menu(categories):
    menu = tk.Menu(root)

    for category, items in categories.items():
        submenu = tk.Menu(menu, tearoff=0)
        menu.add_cascade(label=category, menu=submenu)

        for item in items:
            var = tk.BooleanVar()
            submenu.add_checkbutton(label=item, variable=var, command=lambda i=item, v=var: print(f"{i} is selected: {is_checkbox_selected(i, v)}"))

    root.config(menu=menu)

categories = {
    "Category 1": ["Item 1.1", "Item 1.2", "Item 1.3"],
    "Category 2": ["Item 2.1", "Item 2.2", "Item 2.3"],
    "Category 3": ["Item 3.1", "Item 3.2", "Item 3.3"],
}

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

# Create selectable menu
create_category_menu(categories)

# Start the main event loop
root.mainloop()
