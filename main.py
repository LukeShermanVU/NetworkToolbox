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
        output_text_4.config(state=tk.NORMAL)
        output_text_4.delete(1.0, tk.END)
        output_text_4.insert(tk.END, "Code will push to:\n" + str(checked_options))
        output_text_4.config(state=tk.DISABLED)
    if var.get() == False:
        checked_options.remove(item)
        output_text_4.config(state=tk.NORMAL)
        output_text_4.delete(1.0, tk.END)
        output_text_4.insert(tk.END, "Code will push to:\n" + str(checked_options))
        output_text_4.config(state=tk.DISABLED)
    return var.get()

def create_category_menu(categories):
    menu = tk.Menu(root)

    for category, items in categories.items():
        submenu = tk.Menu(menu, tearoff=0)
        menu.add_cascade(label=category, menu=submenu)

        for item in items:
            var = tk.BooleanVar()
            submenu.add_checkbutton(label=item, variable=var, command=lambda i=item, v=var: is_checkbox_selected(i, v))

    root.config(menu=menu)

categories = {
    "alpha": ["a-iapsw1", "a-ups1", "a-ups2", "a-xssw1", "a-xssw2", "a-1-iapsw1", "a-1-l3sw1", "a-1-pci-fw1", "a-1-ups1", "a-1-xssw1", "a-1-xssw2", "a-1-xssw3"],
    "auca": ["auca-ups1", "auca-xssw1"],
    "auga": ["auga-dia1", "auga-rtr1", "auga-ups1", "auga-xssw1"],
    "autx": ["autx-dia1", "autx-rtr1", "autx-ups1", "autx-xssw1"],
    "bene": ["bene-rtr1", "bene-ups1", "bene-xssw1"],
    "ch3": ["ch3-r01-allot01", "ch3-r01-ats01", "ch3-r01-b2bfw01", "ch3-r01-bcf01", "ch3-r01-fwsw01", "ch3-r01-irtr01", "ch3-r01-irtr02", "ch3-r01-irtr03", "ch3-r01-irtr04", "ch3-r01-l01","ch3-r01-l02", "ch3-r01-mgmt01", "ch3-r01-mgmt02", "ch3-r01-nbfw01-2", "ch3-r01-nbvpnfw01", "ch3-r01-outboundfw01", "ch3-r01-pdu01", "ch3-r01-pdu02", "ch3-r01-spine01", "ch3-r01-vpnfw01-1", "ch3-r01-vpnfw02", "ch3-r01-wrtr01", "ch3-r01-wrtr02", "ch3-r01-wrtr03", "ch3-r01-wrtr04", "ch3-r02-ats01","ch3-r02-bcf01", "ch3-r02-bmfsw01", "ch3-r02-l01", "ch3-r02-l02", "ch3-r02-mgmt01", "ch3-r02-mgmt02", "ch3-r02-pdu01", "ch3-r02-pdu02", "ch3-r02-spine01", "ch3-r03-l01", "ch3-r03-l02", "ch3-r03-mgmt01", "ch3-r03-pdu01", "ch3-r03-pdu02", "ch3-r04-l01", "ch3-r04-l02", "ch3-r04-mgmt01", "ch3-r04-pdu01", "ch3-r04-pdu02", "ch3-r05-l01", "ch3-r05-l02", "ch3-r05-mgmt01", "ch3-r05-pdu01", "ch3-r05-pdu02", "ch3-r06-l01", "ch3-r06-l02", "ch3-r06-mgmt01", "ch3-r06-pdu01", "ch3-r06-pdu02", "ch3-r07-l01", "ch3-r07-l02", "ch3-r07-mgmt01", "ch3-r07-pdu01", "ch3-r07-pdu02", "ch3-r08-l01", "ch3-r08-l02", "ch3-r08-mgmt01", "ch3-r08-pdu01", "ch3-r08-pdu02", "ch3-r09-l01", "ch3-r09-l02", "ch3-r09-mgmt01", "ch3-r10-l01", "ch3-r10-l02", "ch3-r10-mgmt01"],
    'cltn': ['cltn-cltn-rtr1', 'cltn-cltn-ups1', 'cltn-cltn-xssw1', 'cltn-cltn-xssw2'],
    'coco': ['coco-coco-dia1', 'coco-coco-rtr1', 'coco-coco-ups1', 'coco-coco-xssw1'],
    'da11': ['da11-da11-r01-ats01', 'da11-da11-r01-b2bfw01', 'da11-da11-r01-devfw01-1', 'da11-da11-r01-devfw01-2',
             'da11-da11-r01-fwsw01', 'da11-da11-r01-irtr01', 'da11-da11-r01-irtr02', 'da11-da11-r01-irtr03',
             'da11-da11-r01-irtr04', 'da11-da11-r01-l01', 'da11-da11-r01-l02', 'da11-da11-r01-mgmt01',
             'da11-da11-r01-mgmt02', 'da11-da11-r01-nbvpnfw01', 'da11-da11-r01-outboundfw01', 'da11-da11-r01-pdu01',
             'da11-da11-r01-pdu02', 'da11-da11-r01-prodfw01-1', 'da11-da11-r01-prodfw01-2', 'da11-da11-r01-spine01',
             'da11-da11-r01-vpnfw01', 'da11-da11-r01-vpnfw02', 'da11-da11-r01-wrtr01', 'da11-da11-r01-wrtr02',
             'da11-da11-r01-wrtr03', 'da11-da11-r01-wrtr04', 'da11-da11-r02-ats01', 'da11-da11-r02-bmfsw01',
             'da11-da11-r02-l01', 'da11-da11-r02-l02', 'da11-da11-r02-mgmt01', 'da11-da11-r02-mgmt02',
             'da11-da11-r02-pdu01', 'da11-da11-r02-pdu02', 'da11-da11-r02-spine01', 'da11-da11-r03-l01',
             'da11-da11-r03-l02', 'da11-da11-r03-mgmt01', 'da11-da11-r03-pdu01', 'da11-da11-r03-pdu02',
             'da11-da11-r04-l01', 'da11-da11-r04-l02', 'da11-da11-r04-mgmt01', 'da11-da11-r04-pdu01',
             'da11-da11-r04-pdu02', 'da11-da11-r05-l01', 'da11-da11-r05-l02', 'da11-da11-r05-mgmt01',
             'da11-da11-r05-pdu01', 'da11-da11-r05-pdu02', 'da11-da11-r06-l01', 'da11-da11-r06-l02',
             'da11-da11-r06-mgmt01', 'da11-da11-r06-pdu01', 'da11-da11-r06-pdu02', 'da11-da11-r07-l01',
             'da11-da11-r07-l02', 'da11-da11-r07-mgmt01', 'da11-da11-r07-pdu01', 'da11-da11-r07-pdu02',
             'da11-da11-r08-l01', 'da11-da11-r08-l02', 'da11-da11-r08-mgmt01', 'da11-da11-r08-pdu01',
             'da11-da11-r08-pdu02', 'da11-da11-r09-l01', 'da11-da11-r09-l02', 'da11-da11-r09-mgmt01',
             'da11-da11-r10-l01', 'da11-da11-r10-l02', 'da11-da11-r10-mgmt01'],
    'echo': ['e-e-ups1', 'e-e-ups2', 'e-e-ups3', 'e-e-xssw1', 'e-e-xssw2', 'e-e-xssw3', 'e-e-xssw4', 'e-e-xssw5',
             'e-e-1-l3sw1', 'e-e-1-ups1', 'e-e-1-ups2', 'e-e-1-xssw-bench1', 'e-e-1-xssw1', 'e-e-1-xssw2',
             'e-e-1-xssw4', 'e-e-3-ups1', 'e-e-3-xssw1'],
    'elky': ['elky-elky-dia1', 'elky-elky-rtr1', 'elky-elky-ups1', 'elky-elky-xssw1'],
    'enal': ['enal-enal-rtr1', 'enal-enal-ups1', 'enal-enal-xssw1'],
    'foxtrot': ['f-f-metrosw1', 'f-f-ups1', 'f-f-ups2', 'f-f-xssw1', 'f-f-xssw2', 'f-f-xssw3', 'f-f-1-l3sw1',
                'f-f-1-ups1', 'f-f-1-xssw1', 'f-f-1-xssw2', 'f-f-1-xssw3'],
    'fanc': ['fanc-fanc-rtr1', 'fanc-fanc-ups1', 'fanc-fanc-xssw1', 'fanc-fanc-xssw2'],
    'fg': ['fg-fg-fw1', 'fg-fg-iapsw1', 'fg-fg-l3sw1', 'fg-fg-ups1', 'fg-fg-1-iapsw1', 'fg-fg-1-ups1'],
    'golf': ['g-g-ups1', 'g-g-ups2', 'g-g-xssw1', 'g-g-xssw2', 'g-g-xssw3', 'g-g-1-iapsw1', 'g-g-1-l3sw1', 'g-g-1-ups1',
             'g-g-1-ups2', 'g-g-1-xssw1', 'g-g-1-xssw2', 'g-g-1-xssw3'],
    'grsc': ['grsc-grsc-dia1', 'grsc-grsc-dia1', 'grsc-grsc-rtr1', 'grsc-grsc-ups1', 'grsc-grsc-xssw1'],
    'higa': ['higa-higa-rtr1', 'higa-higa-ups1', 'higa-higa-xssw1'],
    'hohi': ['hohi-hohi-rtr1', 'hohi-hohi-ups1', 'hohi-hohi-xssw1', 'hohi-hohi-xssw2'],
    'jake': ['j-j-fw1-1', 'j-j-fw1-2', 'j-j-fwsw1', 'j-j-fwsw2', 'j-j-vpnfw1', 'j-j-10-iapsw1', 'j-j-10-l3sw1',
             'j-j-10-pdu1', 'j-j-10-pdu2', 'j-j-10-ups1', 'j-j-10-xssw1', 'j-j-10-xssw2', 'j-j-10-xssw3',
             'j-j-11-iapsw1', 'j-j-11-l3sw1', 'j-j-11-pdu1', 'j-j-11-pdu2', 'j-j-11-xssw1', 'j-j-11-xssw2',
             'j-j-11-xssw3', 'j-j-12-iapsw1', 'j-j-12-l3sw1', 'j-j-12-pdu1', 'j-j-12-pdu2', 'j-j-12-xssw1',
             'j-j-12-xssw2', 'j-j-12-xssw3', 'j-j-13-iapsw1', 'j-j-13-l3sw1', 'j-j-13-pdu1', 'j-j-13-pdu2',
             'j-j-13-xssw1', 'j-j-13-xssw2', 'j-j-13-xssw3', 'j-j-14-iapsw1', 'j-j-14-l3sw1', 'j-j-14-pdu1',
             'j-j-14-pdu2', 'j-j-14-xssw1', 'j-j-15-iapsw1', 'j-j-15-l3sw1', 'j-j-15-pdu1', 'j-j-15-pdu2',
             'j-j-15-xssw1', 'j-j-15-xssw2', 'j-j-15-xssw3', 'j-j-20-iapsw1', 'j-j-20-pdu1', 'j-j-20-pdu2',
             'j-j-20-pdu3', 'j-j-20-pdu4', 'j-j-20-ups1', 'j-j-20-xssw1', 'j-j-20-xssw2', 'j-j-20-xssw3',
             'j-j-21-iapsw1', 'j-j-21-pdu1', 'j-j-21-pdu2', 'j-j-21-xssw1', 'j-j-21-xssw2', 'j-j-21-xssw3',
             'j-j-22-pdu1', 'j-j-22-pdu2', 'j-j-22-xssw1', 'j-j-22-xssw2', 'j-j-22-xssw3', 'j-j-22-xssw4',
             'j-j-23-iapsw1', 'j-j-23-pdu1', 'j-j-23-pdu2', 'j-j-23-xssw1', 'j-j-23-xssw2', 'j-j-23-xssw3',
             'j-j-24-iapsw1', 'j-j-24-pdu1', 'j-j-24-pdu2', 'j-j-24-xssw1', 'j-j-24-xssw2', 'j-j-24-xssw3',
             'j-j-25-iapsw1', 'j-j-25-pdu1', 'j-j-25-pdu2', 'j-j-25-xssw1', 'j-j-25-xssw2', 'j-j-25-xssw3',
             'j-j-26-pdu1', 'j-j-26-pdu2', 'j-j-26-xssw1', 'j-j-26-xssw2', 'j-j-26-xssw3'],
    'kilo': ['k-k-iapsw1', 'k-k-l3sw1', 'k-k-rtr1', 'k-k-ups1', 'k-k-xssw1', 'k-k-xssw2', 'k-k-xssw3', 'k-k-1-l3sw1',
             'k-k-1-ups1', 'k-k-1-xssw1', 'k-k-1-xssw2', 'k-k-1-xssw3'],
    'kitx': ['kitx-kitx-dia1', 'kitx-kitx-rtr1', 'kitx-kitx-ups1', 'kitx-kitx-xssw1'],
    'lima': ['l-l-dia1', 'l-l-iapsw1', 'l-l-l3sw1', 'l-l-ups1', 'l-l-ups2', 'l-l-ups3', 'l-l-xssw1', 'l-l-xssw2',
             'l-l-xssw3', 'l-l-1-ups1', 'l-l-1-xssw1'],
    'laok': ['laok-laok-dia1', 'laok-laok-rtr1', 'laok-laok-ups1', 'laok-laok-xssw1'],
    'moid': ['moid-moid-dia1', 'moid-moid-rtr1', 'moid-moid-ups1', 'moid-moid-xssw1'],
    'n': ['n-n-dia1', 'n-n-iapsw1', 'n-n-l3sw1', 'n-n-rtr1', 'n-n-ups1', 'n-n-ups2'],
    'oscar': ['o-o-fw1', 'o-o-l3sw1', 'o-o-rtr1', 'o-o-ups1', 'o-o-ups2', 'o-o-xssw1', 'o-o-xssw2', 'o-o-xssw3'],
    'ord2': ['ord2-ord2-fw1', 'ord2-ord2-fw2', 'ord2-ord2-fw3', 'ord2-ord2-rtr1', 'ord2-ord2-xssw1'],
    'papa': ['p-p-fw1-1', 'p-p-fw1-2', 'p-p-fwsw1', 'p-p-fwsw2', 'p-p-pdu1', 'p-p-pdu2', 'p-p-ups1', 'p-p-vpnfw1',
             'p-p-1-l3sw1', 'p-p-1-pdu1', 'p-p-1-pdu2', 'p-p-1-xssw1', 'p-p-1-xssw2', 'p-p-1-xssw3', 'p-p-2-l3sw1',
             'p-p-2-pdu1', 'p-p-2-pdu2', 'p-p-2-xssw1', 'p-p-2-xssw2', 'p-p-2-xssw3', 'p-p-3-l3sw1', 'p-p-3-pdu1',
             'p-p-3-pdu2', 'p-p-3-xssw1', 'p-p-3-xssw2', 'p-p-3-xssw3', 'p-p-4-l3sw1', 'p-p-4-pdu1', 'p-p-4-pdu2',
             'p-p-4-xssw1', 'p-p-4-xssw2', 'p-p-4-xssw3', 'p-p-5-pdu1', 'p-p-5-pdu2', 'p-p-5-xssw1', 'p-p-5-xssw2'],
    'puwa': ['puwa-puwa-dia1', 'puwa-puwa-rtr1', 'puwa-puwa-ups1', 'puwa-puwa-xssw1', 'puwa-puwa-xssw2'],
    'romeo': ['r-r-ups1', 'r-r-xssw1'],
    'sierra': ['s-s-iapsw1', 's-s-l3sw1', 's-s-ups1', 's-s-ups2', 's-s-ups3', 's-s-xssw-bench', 's-s-xssw-bench2',
               's-s-xssw-bench4', 's-s-xssw-euc', 's-s-xssw1', 's-s-xssw2', 's-s-xssw3', 's-s-1-iapsw1', 's-s-1-l3sw1',
               's-s-1-ups1', 's-s-1-xssw1', 's-s-1-xssw2', 's-s-1-xssw3'],
    'saca': ['saca-saca-rtr1', 'saca-saca-ups1', 'saca-saca-xssw1', 'saca-saca-xssw2'],
    'saga': ['saga-saga-dia1', 'saga-saga-rtr1', 'saga-saga-ups1', 'saga-saga-xssw1'],
    'satx': ['satx-satx-dia1', 'satx-satx-rtr1', 'satx-satx-ups1', 'satx-satx-xssw1', 'satx-satx-xssw2'],
    'scil': ['scil-scil-dia1', 'scil-scil-rtr1', 'scil-scil-ups1', 'scil-scil-xssw1'],
    'sp': ['sp-sp-l3sw1', 'sp-sp-ups1', 'sp-sp-xssw1', 'sp-sp-xssw2', 'sp-sp-xssw3', 'sp-sp-1-xssw1'],
    'tango': ['t-t-l3sw1', 't-t-ups1', 't-t-ups2', 't-t-xssw1', 't-t-xssw2', 't-t-xssw3', 't-t-1-ups1', 't-t-1-xssw1',
              't-t-3-iapsw1', 't-t-3-l3sw1', 't-t-3-ups1', 't-t-3-ups2', 't-t-3-xssw1', 't-t-3-xssw2', 't-t-3-xssw3',
              't-t-3-xssw4', 't-t-3-xssw5', 't-t-4-iapsw1', 't-t-4-l3sw1', 't-t-4-ups1', 't-t-4-ups2', 't-t-4-xssw1',
              't-t-4-xssw2', 't-t-4-xssw3', 't-t-4-xssw4', 't-t-4-xssw5'],
    'tafl': ['tafl-tafl-dia1', 'tafl-tafl-rtr1', 'tafl-tafl-ups1', 'tafl-tafl-xssw1'],
    'victor': ['v-v-iapsw1', 'v-v-l3sw1', 'v-v-ups1', 'v-v-ups2', 'v-v-ups3', 'v-v-xssw1', 'v-v-xssw2', 'v-v-xssw3'],
    'viva': ['viva-viva-rtr1', 'viva-viva-ups1', 'viva-viva-xssw1', 'viva-viva-xssw2', 'viva-viva-xssw3'],
    'whiskey': ['w-w-iapsw1', 'w-w-ups1', 'w-w-ups2', 'w-w-xssw1', 'w-w-xssw2', 'w-w-xssw3'],
    'wc': ['wc-wc-iapsw1', 'wc-wc-l3sw1', 'wc-wc-ups1'],
    'xray': ['x-x-iapsw1', 'x-x-l3sw1', 'x-x-rtr1', 'x-x-uc-lab-cube01', 'x-x-uc-lab-cube02', 'x-x-uc-lab-vxml01',
             'x-x-ups1', 'x-x-ups2', 'x-x-ups3', 'x-x-xssw-img', 'x-x-xssw1', 'x-x-xssw2', 'x-x-xssw3', 'x-x-1-ups1'],
    'yankee': ['y-y-ups1', 'y-y-ups2', 'y-y-xssw1', 'y-y-xssw2', 'y-y-xssw3', 'y-y-1-ups1', 'y-y-1-xssw1',
               'y-y-1-xssw2'],}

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

    push_code_prompts(code_to_push, checked_options, output_text_4, username, password)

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
        output_text_4.config(bg="#333333", fg="white")
        for entry in [username_entry, password_entry, code_to_push_entry, manual_device_selection_entry]:
            entry.configure(bg="#1C1C1C", fg="gray", insertbackground="white")

    else:
        root.config(bg="#E1E1E1")
        style.configure("TLabel", background="#E1E1E1", foreground="black")
        style.configure("TButton", background="#E1E1E1", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TEntry", background="white", foreground="black", highlightbackground="#dcdcdc")
        style.configure("TText", background="white", foreground="black", highlightbackground="#dcdcdc")
        output_text_4.config(bg="#E1E1E1", fg="black")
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
code_to_push_label = ttk.Label(root, text="Code to\nPush:")
code_to_push_entry = tk.Text(root, height=10, width=30, wrap=tk.WORD)
push_button = ttk.Button(root, text="Push Code", command=push_code_button)
netbeez_upgrade_button = ttk.Button(root, text="NetBeez Upgrade", command=netbeez_upgrade_button)
netbeez_upgrade_button.grid(row=13, column=1, padx=0, pady=5, sticky="e")
output_text_4 = tk.Text(root, height=10, width=30, wrap=tk.WORD)
output_text_4.insert(tk.END,"Code push progress will appear here")
output_text_4.config(state=tk.DISABLED)
push_code_config_label.grid(row=0, column=0, padx=0, pady=5, sticky="swe")
code_to_push_label.grid(row=6, column=0, padx=0, pady=5, sticky="nw")
code_to_push_entry.grid(row=6, column=1, padx=0, pady=5, sticky="ew")
push_button.grid(row=12, column=1, padx=0, pady=5, sticky="ew")
output_text_4.grid(row=9, column=1, padx=0, pady=5, sticky="ew")
username_label = ttk.Label(root, text="Username:")
password_label = ttk.Label(root, text="Password:")
manual_device_selection_label = ttk.Label(root, text="Manual device selection:\n(Optional)")
username_entry = tk.Entry(root)
username_entry.shadow_text = "First_Last"
set_shadow_text(username_entry, username_entry.shadow_text)
username_entry.bind("<FocusIn>", on_entry_focus_in)
username_entry.bind("<FocusOut>", on_entry_focus_out)
password_entry = tk.Entry(root, show="*")
manual_device_selection_entry = tk.Entry(root)
manual_device_selection_entry.shadow_text = "a-xssw1, auca-xssw1, auga-xssw1, autx-xssw1, etc"
set_shadow_text(manual_device_selection_entry, manual_device_selection_entry.shadow_text)
manual_device_selection_entry.bind("<FocusIn>", on_entry_focus_in)
manual_device_selection_entry.bind("<FocusOut>", on_entry_focus_out)
username_label.grid(row=1, column=0, padx=0, pady=5, sticky="nw")
password_label.grid(row=2, column=0, padx=0, pady=5, sticky="nw")
manual_device_selection_label.grid(row=10, column=0, padx=0, pady=5, sticky="nw")
username_entry.grid(row=1, column=1, padx=0, pady=5, sticky="ew")
password_entry.grid(row=2, column=1, padx=0, pady=5, sticky="ew")
manual_device_selection_entry.grid(row=10, column=1, padx=0, pady=5, sticky="ew")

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

root.resizable(True, True)

root.grid_columnconfigure(1, weight=1)

create_category_menu(categories)

root.mainloop()
