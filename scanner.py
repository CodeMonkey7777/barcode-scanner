import tkinter as tk
from tkinter import ttk
import sqlite3
import cv2
from pyzbar.pyzbar import decode
from PIL import Image, ImageTk
import time

def setup_database():
    conn = sqlite3.connect("supermarket.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            barcode TEXT PRIMARY KEY,
            name TEXT,
            price REAL,
            discount REAL
        )
    ''')
    sample_items = [
        ("1000000000001", "Maggi Noodles 70g", 14.00, 0.00),
        ("1000000000002", "Sunfeast Dark Fantasy", 40.00, 5.00),
        ("1000000000003", "Lays Classic Salted", 20.00, 2.00)
    ]
    cursor.executemany("INSERT OR IGNORE INTO products VALUES (?, ?, ?, ?)", sample_items)
    conn.commit()
    return conn

class SupermarketPOS:
    def __init__(self, root):
        self.root = root
        self.root.title("Supermarket POS Scanner")
        self.root.geometry("1050x500")
        
        self.conn = setup_database()
        self.last_scanned = {}
        self.total_amount = 0.0

        # Left Panel: Camera Feed
        self.cam_label = tk.Label(root, text="Starting Camera...", bg="black", fg="white")
        self.cam_label.pack(side=tk.LEFT, padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Right Panel: Receipt Table & Total
        right_frame = tk.Frame(root)
        right_frame.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Added "qty" column to the table
        columns = ("barcode", "name", "qty", "price", "discount", "subtotal")
        self.tree = ttk.Treeview(right_frame, columns=columns, show="headings", height=15)
        
        # Define Table Headers
        self.tree.heading("barcode", text="Barcode")
        self.tree.heading("name", text="Product Name")
        self.tree.heading("qty", text="Qty")
        self.tree.heading("price", text="MRP (₹)")
        self.tree.heading("discount", text="Disc/Item (₹)")
        self.tree.heading("subtotal", text="Subtotal (₹)")

        # Adjust Column Widths
        self.tree.column("barcode", width=110)
        self.tree.column("name", width=160)
        self.tree.column("qty", width=50, anchor=tk.CENTER)
        self.tree.column("price", width=75, anchor=tk.E)
        self.tree.column("discount", width=85, anchor=tk.E)
        self.tree.column("subtotal", width=85, anchor=tk.E)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Grand Total Display
        self.total_label = tk.Label(right_frame, text="Total: ₹0.00", font=("Arial", 18, "bold"), fg="green")
        self.total_label.pack(pady=10, anchor=tk.E)

        # Clear Bill Button
        clear_btn = tk.Button(right_frame, text="New Customer / Clear Table", command=self.clear_bill, bg="#ff4d4d", fg="white", font=("Arial", 11, "bold"))
        clear_btn.pack(fill=tk.X)

        # Start Webcam
        self.cap = cv2.VideoCapture(0)
        self.update_camera()

    def lookup_and_add(self, barcode_data):
        current_time = time.time()
        # 2.5-second cooldown before scanning the same item again to increment Qty
        if barcode_data in self.last_scanned and (current_time - self.last_scanned[barcode_data]) < 2.5:
            return
        
        self.last_scanned[barcode_data] = current_time

        cursor = self.conn.cursor()
        cursor.execute("SELECT name, price, discount FROM products WHERE barcode = ?", (barcode_data,))
        product = cursor.fetchone()

        if product:
            name, price, discount = product
            unit_net_price = price - discount
        else:
            name, price, discount, unit_net_price = "Unknown Item", 0.00, 0.00, 0.00

        # CHECK IF ITEM ALREADY EXISTS IN TABLE
        if self.tree.exists(barcode_data):
            # Get current row values
            current_values = self.tree.item(barcode_data, "values")
            current_qty = int(current_values[2])
            
            # Increment quantity and recalculate row subtotal
            new_qty = current_qty + 1
            new_subtotal = unit_net_price * new_qty
            
            # Update the existing row in place
            self.tree.item(barcode_data, values=(
                barcode_data,
                name,
                new_qty,
                f"{price:.2f}",
                f"{discount:.2f}",
                f"{new_subtotal:.2f}"
            ))
        else:
            # Insert new row using barcode_data as the unique row ID (iid)
            self.tree.insert("", tk.END, iid=barcode_data, values=(
                barcode_data, 
                name, 
                1,  # Initial quantity is 1
                f"{price:.2f}", 
                f"{discount:.2f}", 
                f"{unit_net_price:.2f}"
            ))
        
        # Add single item's net price to the Grand Total
        self.total_amount += unit_net_price
        self.total_label.config(text=f"Total: ₹{self.total_amount:.2f}")

    def update_camera(self):
        ret, frame = self.cap.read()
        if ret:
            for barcode in decode(frame):
                barcode_data = barcode.data.decode('utf-8')
                self.lookup_and_add(barcode_data)
                
                (x, y, w, h) = barcode.rect
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(cv2image).resize((400, 350))
            imgtk = ImageTk.PhotoImage(image=img)
            self.cam_label.imgtk = imgtk
            self.cam_label.configure(image=imgtk)

        self.root.after(15, self.update_camera)

    def clear_bill(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.total_amount = 0.0
        self.total_label.config(text="Total: ₹0.00")
        self.last_scanned.clear()

    def on_closing(self):
        self.cap.release()
        self.conn.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SupermarketPOS(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
