import asyncio
import queue
import threading
import tkinter as tk
from tkinter import ttk

from modbus_server import create_modbus_server, stop_all_servers


class MultiSelectCombobox:
    def __init__(self, parent, values):
        self.parent = parent
        self.values = values
        self.selections = []

        self.label_var = tk.StringVar()
        self.label = ttk.Label(self.parent, textvariable=self.label_var, background="white")
        self.label.bind("<Button-1>", self.toggle_listbox)

        self.listbox = tk.Listbox(self.parent, selectmode=tk.MULTIPLE)
        for value in values:
            self.listbox.insert(tk.END, value)
        self.listbox.bind("<<ListboxSelect>>", self.on_select)

        # Initially hide the listbox
        self.listbox.grid_remove()

    def place_widgets(self, row, column):
        self.label.grid(row=row, column=column)
        self.listbox.grid(row=row + 1, column=column)

    def toggle_listbox(self, event):
        if self.listbox.winfo_ismapped():
            self.listbox.grid_remove()
        else:
            self.listbox.grid()

    def on_select(self, event):
        self.selections = [str(self.listbox.get(i)) for i in self.listbox.curselection()]
        self.label_var.set('Unit ID:' + ", ".join(self.selections))


'''
Table utilities
'''


def on_double_click(event):
    tree = event.widget
    item = tree.selection()[0]
    col = tree.identify_column(event.x)
    col = col.split('#')[-1]  # Extract column number

    # Get the current value
    value = tree.item(item, 'values')[int(col) - 1]

    # Create and position the Entry widget
    entry = ttk.Entry(tree, text=value)
    entry.insert(0, value)
    entry.place(x=event.x, y=event.y, anchor='w')
    entry.bind('<Return>', lambda e: save_edit(tree, item, col, entry))
    entry.bind('<FocusOut>', lambda e: save_edit(tree, item, col, entry))
    entry.focus_set()


def save_edit(tree, item, col, entry):
    try:
        _val = entry.get()
        int(_val)
        float(_val)

        tree.set(item, column=int(col) - 1, value=entry.get())
        entry.destroy()
    except:
        entry.destroy()


def get_column_values(tree, column):
    return [tree.set(row_id, column) for row_id in tree.get_children()]


'''
IntVar Uitilities
'''


def validate_integer(value):
    # Check if the value is an integer or empty (for deletion)
    if value == "":
        return True
    try:
        int(value)
        return True
    except ValueError:
        return False


def update_rows(*args):
    # Delete all the table rows
    for row in table.get_children():
        table.delete(row)

    # Recreate the row entries
    desired_rows = register_field.get()
    start_address = int(address_field.get())
    address = [start_address + i for i in range(desired_rows + 1)]
    values = [1000] * desired_rows
    data = zip(address, values)

    for row in data:
        table.insert("", "end", values=row)


'''
Button utility 
'''


def start_server():
    table_values = get_column_values(table, 'Valoare')
    table_values = [float(i) for i in table_values]

    start_address = int(address_field.get())
    unit_ids = unit_ids_select.listbox.curselection()

    print(table_values, start_address, unit_ids)

    if available_server:
        stop_all_servers(available_server)

    def thread_func():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(create_modbus_server(start_address, table_values, unit_ids))
        loop.close()

    threading.Thread(target=thread_func).start()


def check_queue(result_queue):
    try:
        result = result_queue.get_nowait()
        available_server = result
        # Here, you can use the result in your tkinter GUI
    except queue.Empty:
        pass
    finally:
        # Check the queue again after 100 milliseconds
        root.after(100, check_queue, result_queue)


'''
RUN
'''


def main():
    global root, available_server
    available_server = None

    # Main window
    root = tk.Tk()
    root.title("Modbus simulator")

    # Label and Dropdown menu
    options = [i for i in range(256)]
    global unit_ids_select
    unit_ids_select = MultiSelectCombobox(root, options)
    unit_ids_select.place_widgets(row=0, column=0)

    # Label and Integer entry field start adress
    entry_label = ttk.Label(root, text="Adresa de start:")
    entry_label.grid(row=1, column=1, sticky=tk.E, padx=5, pady=10)

    global address_field
    address_field = tk.IntVar(value=0)  # Variable to hold the integer value
    int_entry = ttk.Entry(root, textvariable=address_field, validate="key")
    int_entry['validatecommand'] = (int_entry.register(validate_integer), '%P')
    int_entry.grid(row=1, column=2, padx=5, pady=10)

    # Label and Integer entry field start adress
    entry_label = ttk.Label(root, text="Numar de registrii:")
    entry_label.grid(row=2, column=1, sticky=tk.E, padx=5, pady=10)

    global register_field
    register_field = tk.IntVar(value=10)  # Variable to hold the integer value
    register_field.trace_add('write', update_rows)

    int_entry = ttk.Entry(root, textvariable=register_field, validate="key")
    int_entry['validatecommand'] = (int_entry.register(validate_integer), '%P')
    int_entry.grid(row=2, column=2, padx=5, pady=10)

    # Create table with two columns
    global table
    table = ttk.Treeview(root, columns=("Adresa", "Valoare"), show="headings")
    table.heading("Adresa", text="Adresa")
    table.heading("Valoare", text="Valoare")
    table.grid(row=3, column=0, columnspan=2, padx=10, pady=10)

    # Populate the table with default data
    update_rows()

    table.bind('<Double-1>', on_double_click)

    # Add start button
    btn = ttk.Button(root, text="Start", command=start_server)
    btn.grid(row=3, column=3)

    # Add end button
    result_queue = queue.Queue()
    check_queue(result_queue)  # Start checking the queue for results

    root.mainloop()


main()
