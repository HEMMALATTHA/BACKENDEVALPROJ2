# restaurant_pos_corrected.py
import sqlite3
from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

# ---------------- Database ----------------
conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

# Tables: menu and orders
cursor.execute("""
CREATE TABLE IF NOT EXISTS menu(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item TEXT UNIQUE,
    price REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_no TEXT,
    items TEXT,
    total REAL,
    status TEXT,
    timestamp TEXT
)
""")
conn.commit()

# Add sample menu items if empty
menu_items = [("Burger", 120), ("Pizza", 300), ("Pasta", 250), ("Coke", 50), ("Coffee", 80)]
for item, price in menu_items:
    try:
        cursor.execute("INSERT INTO menu(item, price) VALUES(?,?)", (item, price))
    except:
        pass
conn.commit()

# ---------------- Functions ----------------
order_items = []

def add_item_to_order():
    item = combo_menu.get()
    qty = entry_qty.get()
    if not item or not qty.isdigit() or int(qty) <= 0:
        messagebox.showerror("Error", "Select item and valid quantity")
        return
    qty = int(qty)
    cursor.execute("SELECT price FROM menu WHERE item=?", (item,))
    price = cursor.fetchone()[0]
    subtotal = qty * price
    order_items.append((item, qty, price, subtotal))
    update_order_list()

def update_order_list():
    tree_order.delete(*tree_order.get_children())
    total = 0
    for i, (item, qty, price, subtotal) in enumerate(order_items, 1):
        tree_order.insert("", END, values=(i, item, qty, f"{price:.2f}", f"{subtotal:.2f}"))
        total += subtotal
    label_total.config(text=f"Total: ₹{total:.2f}")

def clear_order():
    global order_items
    order_items = []
    update_order_list()
    entry_table.delete(0, END)

def save_order():
    table_no = entry_table.get()
    if not table_no:
        messagebox.showerror("Error", "Enter table number")
        return
    if not order_items:
        messagebox.showerror("Error", "Add items to order")
        return
    items_str = ", ".join([f"{qty}x {item}" for item, qty, _, _ in order_items])
    total = sum(subtotal for _, _, _, subtotal in order_items)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO orders(table_no, items, total, status, timestamp) VALUES(?,?,?,?,?)",
                   (table_no, items_str, total, "Pending", timestamp))
    conn.commit()
    messagebox.showinfo("Success", f"Order saved for Table {table_no}")
    generate_bill_pdf(table_no, items_str, total, timestamp)
    clear_order()
    load_kitchen_orders()

def generate_bill_pdf(table_no, items_str, total, timestamp):
    filename = f"Bill_{table_no}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    c = canvas.Canvas(filename, pagesize=A4)
    c.setFillColor(colors.lightblue)
    c.rect(0, 750, 595, 50, fill=1)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(200, 760, "RESTAURANT BILL")
    c.setFont("Helvetica", 12)
    c.drawString(50, 720, f"Table No: {table_no}")
    c.drawString(50, 700, f"Date: {timestamp}")
    c.drawString(50, 680, f"Items: {items_str}")
    c.drawString(50, 660, f"Total: ₹{total:.2f}")
    c.save()
    messagebox.showinfo("PDF Generated", f"Bill saved as {filename}")

def load_kitchen_orders():
    tree_kitchen.delete(*tree_kitchen.get_children())
    cursor.execute("SELECT id, table_no, items, status FROM orders ORDER BY id DESC")
    for row in cursor.fetchall():
        tree_kitchen.insert("", END, values=row)

def mark_as_done():
    selected = tree_kitchen.selection()
    if not selected:
        messagebox.showerror("Error", "Select an order")
        return
    order_id = tree_kitchen.item(selected[0])['values'][0]
    cursor.execute("UPDATE orders SET status=? WHERE id=?", ("Done", order_id))
    conn.commit()
    load_kitchen_orders()
    messagebox.showinfo("Success", "Order marked as Done")

# ---------------- GUI ----------------
root = Tk()
root.title("Restaurant POS System")
root.geometry("1100x650")
root.configure(bg="#f0f8ff")

# --- Order Entry Frame (Blue Box) ---
frame_order = Frame(root, bg="#cce6ff", bd=2, relief=RIDGE)
frame_order.place(x=20, y=20, width=600, height=600)

Label(frame_order, text="Table No:", bg="#cce6ff").place(x=10, y=10)
entry_table = Entry(frame_order, width=10)
entry_table.place(x=80, y=10)

Label(frame_order, text="Menu Item:", bg="#cce6ff").place(x=10, y=50)
combo_menu = ttk.Combobox(frame_order, values=[item for item, _ in menu_items], state="readonly")
combo_menu.place(x=100, y=50)

Label(frame_order, text="Quantity:", bg="#cce6ff").place(x=10, y=90)
entry_qty = Entry(frame_order, width=5)
entry_qty.place(x=100, y=90)

Button(frame_order, text="Add Item", bg="#4CAF50", fg="white", command=add_item_to_order).place(x=100, y=130)
Button(frame_order, text="Clear Order", bg="#f44336", fg="white", command=clear_order).place(x=200, y=130)
Button(frame_order, text="Save & Print Bill", bg="#2196F3", fg="white", command=save_order).place(x=320, y=130)

# --- Order List inside Blue Box ---
columns = ("S.No", "Item", "Qty", "Price", "Subtotal")
tree_order = ttk.Treeview(frame_order, columns=columns, show="headings")
for col in columns:
    tree_order.heading(col, text=col)
    tree_order.column(col, width=100)
tree_order.place(x=10, y=180, width=580, height=380)

label_total = Label(frame_order, text="Total: ₹0.00", bg="#cce6ff", font=("Arial", 12, "bold"))
label_total.place(x=10, y=580)

# --- Kitchen Screen ---
frame_kitchen = Frame(root, bg="#fff0f5", bd=2, relief=RIDGE)
frame_kitchen.place(x=650, y=20, width=420, height=600)
Label(frame_kitchen, text="Kitchen Orders", bg="#fff0f5", font=("Arial", 14, "bold")).pack(pady=5)
columns_kitchen = ("ID", "Table", "Items", "Status")
tree_kitchen = ttk.Treeview(frame_kitchen, columns=columns_kitchen, show="headings")
for col in columns_kitchen:
    tree_kitchen.heading(col, text=col)
    tree_kitchen.column(col, width=100)
tree_kitchen.pack(fill=BOTH, expand=True, padx=5, pady=5)

Button(frame_kitchen, text="Mark as Done", bg="#4CAF50", fg="white", command=mark_as_done).pack(pady=10)

load_kitchen_orders()
root.mainloop()
