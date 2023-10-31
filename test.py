import tkinter as tk

def is_checkbox_selected(item, var):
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

root = tk.Tk()

categories = {
    "Category 1": ["Item 1.1", "Item 1.2", "Item 1.3"],
    "Category 2": ["Item 2.1", "Item 2.2", "Item 2.3"],
    "Category 3": ["Item 3.1", "Item 3.2", "Item 3.3"],
}

create_category_menu(categories)
root.mainloop()
