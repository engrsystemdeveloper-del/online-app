import sqlite3
import customtkinter as ctk
from tkinter import messagebox, ttk
import random
import logging
from datetime import datetime

# --- OPTIONAL EXPORT LIBRARIES CHECK ---
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

# --- LOG SUPPRESSION SETUP ---
logging.disable(logging.CRITICAL)

# Global Theme Settings
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class SafeCTk(ctk.CTk):
    """Subclass to intercept and suppress Tcl background 'after' script errors during window destruction"""
    def report_callback_exception(self, exc, val, tb):
        if "invalid command name" in str(val):
            return
        import traceback
        traceback.print_exception(exc, val, tb)

# --- DATABASE SETUP (WORKFLOW-INTEGRATED) ---
def init_db():
    conn = sqlite3.connect("appsheet_workflow_system.db")
    cursor = conn.cursor()
    
    # 1. Inventory Database & SKU Management
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            cost_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            reorder_point INTEGER DEFAULT 5
        )
    """)
    
    # 2. Users & Roles
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # 2.1 Role-Based Permissions Mapping Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS role_permissions (
            role TEXT NOT NULL,
            page_name TEXT NOT NULL,
            PRIMARY KEY (role, page_name)
        )
    """)
    
    # 3. Purchase Orders (Workflow Step 1)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_ref TEXT UNIQUE NOT NULL,
            supplier TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT NOT NULL
        )
    """)
    
    # 4. POS Sales & Transactions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity_sold INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 5. Inventory Adjustments (Damages, Returns, Transfers, Audits)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            adj_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            notes TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 6. Audit Activity Log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            change_type TEXT NOT NULL,
            quantity_changed INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 7. App Configuration (Branding & Maintenance)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")

    # Default permissions setup
    all_pages = [
        "Dashboard", "Purchase Orders", "Update Inventory", "POS Sales", 
        "Adjustments", "Transaction Logs", "Reporting", "Reorder Alerts", 
        "Users", "Branding", "Settings"
    ]
    cursor.execute("SELECT COUNT(*) FROM role_permissions")
    if cursor.fetchone()[0] == 0:
        for p in all_pages:
            cursor.execute("INSERT OR IGNORE INTO role_permissions (role, page_name) VALUES ('admin', ?)", (p,))
        user_pages = ["Dashboard", "POS Sales", "Update Inventory", "Transaction Logs"]
        for p in user_pages:
            cursor.execute("INSERT OR IGNORE INTO role_permissions (role, page_name) VALUES ('user', ?)", (p,))
        
    cursor.execute("SELECT COUNT(*) FROM inventory")
    if cursor.fetchone()[0] == 0:
        sample_items = [
            ("SKU-001", "Organic Milk 1L", "Dairy", 40, 75.00, 149.50, 10),
            ("SKU-002", "Whole Wheat Bread", "Bakery", 25, 60.00, 124.50, 8),
            ("SKU-003", "Fresh Eggs (Dozen)", "Dairy", 30, 100.00, 199.50, 5),
            ("SKU-004", "Arabica Coffee Beans", "Beverages", 15, 300.00, 649.50, 4),
            ("SKU-005", "Cheddar Cheese Block", "Dairy", 3, 150.00, 299.50, 5),
        ]
        for item in sample_items:
            cursor.execute("INSERT OR IGNORE INTO inventory (sku, name, category, quantity, cost_price, selling_price, reorder_point) VALUES (?, ?, ?, ?, ?, ?, ?)", item)

    configs = [
        ("app_title", "AppSheet Workflow Inventory Hub"),
        ("company_name", "Apex Cloud Logistics"),
        ("maintenance_mode", "OFF")
    ]
    for key, val in configs:
        cursor.execute("INSERT OR IGNORE INTO app_config (key, value) VALUES (?, ?)", (key, val))

    conn.commit()
    conn.close()

# --- LOGIN WINDOW ---
class LoginWindow(SafeCTk):
    def __init__(self):
        super().__init__()
        self.title("Workflow Sign In")
        self.geometry("380x420")
        self.resizable(False, False)

        init_db()

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM app_config WHERE key='maintenance_mode'")
        self.maint_mode = cursor.fetchone()[0]
        conn.close()

        card = ctk.CTkFrame(self, corner_radius=15, fg_color=("#ffffff", "#0f172a"))
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.88, relheight=0.88)

        ctk.CTkLabel(card, text="🔄", font=("Roboto", 30)).pack(pady=(15, 0))
        ctk.CTkLabel(card, text="Workflow Portal", font=("Roboto", 14, "bold")).pack(pady=(2, 2))
        ctk.CTkLabel(card, text="End-to-End Inventory & POS", font=("Roboto", 12), text_color="gray").pack(anchor="center", pady=(0, 10))

        if self.maint_mode == "ON":
            ctk.CTkLabel(card, text="⚠️ System Under Maintenance", text_color="#ef4444", font=("Roboto", 12, "bold")).pack(pady=2)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=20)

        ctk.CTkLabel(form, text="Username", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 2))
        self.user_entry = ctk.CTkEntry(form, placeholder_text="Enter username", height=32, corner_radius=8, font=("Roboto", 12))
        self.user_entry.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(form, text="Password", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 2))
        self.pass_entry = ctk.CTkEntry(form, placeholder_text="Enter password", show="*", height=32, corner_radius=8, font=("Roboto", 12))
        self.pass_entry.pack(fill="x", pady=(0, 12))

        btn_login = ctk.CTkButton(form, text="Sign In App", height=35, corner_radius=8, font=("Roboto", 12, "bold"), command=self.verify_login)
        btn_login.pack(fill="x")

    def verify_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Please fill in all fields.")
            return

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE username = ? AND password = ?", (username, password))
        result = cursor.fetchone()
        conn.close()

        if result:
            role = result[0]
            if self.maint_mode == "ON" and role != "admin":
                messagebox.showerror("Access Denied", "System is under maintenance.")
                return
            
            self.destroy()
            app = MainDashboard(username, role)
            app.mainloop()
        else:
            messagebox.showerror("Login Failed", "Invalid credentials provided.")

# --- MAIN APPLICATION DASHBOARD ---
class MainDashboard(SafeCTk):
    def __init__(self, username, role):
        super().__init__()
        self.username = username
        self.role = role
        self.load_config()

        self.title(f"{self.app_title} - Workflow View [{role.upper()}]")
        self.geometry("1150x700")
        self.state("zoomed")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- LEFT NAVIGATION DRAWER ---
        self.sidebar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=("#f8fafc", "#090d16"))
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_box.pack(fill="x", padx=15, pady=15)
        
        self.lbl_nav_ux = ctk.CTkLabel(brand_box, text="📱 AppSheet Workflow", font=("Roboto", 14, "bold"))
        self.lbl_nav_ux.pack(anchor="w")
        self.lbl_nav_company = ctk.CTkLabel(brand_box, text=self.company_name, font=("Roboto", 12), text_color="gray")
        self.lbl_nav_company.pack(anchor="w")

        ctk.CTkLabel(self.sidebar, text="MODULES", font=("Roboto", 12, "bold"), text_color="gray").pack(anchor="w", padx=15, pady=(8, 4))

        self.nav_buttons = {}
        all_pages = [
            ("📊", "Dashboard"),
            ("🛒", "Purchase Orders"),
            ("📦", "Update Inventory"),
            ("🏷️", "POS Sales"),
            ("⚙️", "Adjustments"),
            ("📋", "Transaction Logs"),
            ("📈", "Reporting"),
            ("🔔", "Reorder Alerts"),
            ("👥", "Users"),
            ("🎨", "Branding"),
            ("🛠️", "Settings")
        ]
        
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT page_name FROM role_permissions WHERE role = ?", (self.role,))
        allowed_pages = {row[0] for row in cursor.fetchall()}
        conn.close()

        if self.role == "admin":
            allowed_pages = {p[1] for p in all_pages}

        self.allowed_pages_list = allowed_pages

        for icon, page in all_pages:
            if page in allowed_pages or self.role == "admin":
                btn = ctk.CTkButton(
                    self.sidebar, text=f"  {icon}    {page}", anchor="w", fg_color="transparent", 
                    text_color=("#334155", "#cbd5e1"), hover_color=("#e2e8f0", "#1e293b"),
                    height=30, font=("Roboto", 12),
                    command=lambda p=page: self.switch_page(p)
                )
                btn.pack(fill="x", padx=10, pady=2)
                self.nav_buttons[page] = btn

        footer_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer_frame.pack(side="bottom", fill="x", padx=12, pady=15)
        
        ctk.CTkLabel(footer_frame, text=f"👤 {username}", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 4))
        btn_logout = ctk.CTkButton(
            footer_frame, text="Sign Out App", fg_color="#fee2e2", hover_color="#fecaca", text_color="#dc2626",
            height=28, font=("Roboto", 12, "bold"), command=self.logout
        )
        btn_logout.pack(fill="x")

        # --- CONTENT AREA CONTAINER ---
        self.content_area = ctk.CTkFrame(self, corner_radius=0, fg_color=("#e2e8f0", "#020617"))
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)

        self.appsheet_screen = ctk.CTkFrame(self.content_area, corner_radius=12, fg_color=("#ffffff", "#0f172a"))
        self.appsheet_screen.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        self.appsheet_screen.grid_columnconfigure(0, weight=1)
        self.appsheet_screen.grid_rowconfigure(0, weight=1)

        self.pages = {}
        if "Dashboard" in allowed_pages or self.role == "admin":
            self.pages["Dashboard"] = self.build_home_overview_frame()
        if "Purchase Orders" in allowed_pages or self.role == "admin":
            self.pages["Purchase Orders"] = self.build_po_frame()
        if "Update Inventory" in allowed_pages or self.role == "admin":
            self.pages["Update Inventory"] = self.build_inventory_form_frame()
        if "POS Sales" in allowed_pages or self.role == "admin":
            self.pages["POS Sales"] = self.build_pos_frame()
        if "Adjustments" in allowed_pages or self.role == "admin":
            self.pages["Adjustments"] = self.build_adjustments_frame()
        if "Transaction Logs" in allowed_pages or self.role == "admin":
            self.pages["Transaction Logs"] = self.build_transaction_logs_frame()
        if "Reporting" in allowed_pages or self.role == "admin":
            self.pages["Reporting"] = self.build_reporting_frame()
        if "Reorder Alerts" in allowed_pages or self.role == "admin":
            self.pages["Reorder Alerts"] = self.build_reorder_frame()
        if "Users" in allowed_pages or self.role == "admin":
            self.pages["Users"] = self.build_users_frame()
        if "Branding" in allowed_pages or self.role == "admin":
            self.pages["Branding"] = self.build_branding_frame()
        if "Settings" in allowed_pages or self.role == "admin":
            self.pages["Settings"] = self.build_maintenance_frame()

        default_page = "Dashboard" if ("Dashboard" in self.pages) else (list(self.pages.keys())[0] if self.pages else None)
        if default_page:
            self.switch_page(default_page)

    def load_config(self):
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM app_config")
        configs = dict(cursor.fetchall())
        conn.close()
        self.app_title = configs.get("app_title", "AppSheet Workflow Inventory Hub")
        self.company_name = configs.get("company_name", "Apex Cloud Logistics")

    def switch_page(self, page_name):
        if page_name not in self.pages:
            messagebox.showerror("Access Denied", f"You do not have permission to access the '{page_name}' module.")
            return

        for name, frame in self.pages.items():
            frame.grid_forget()
            if name in self.nav_buttons:
                self.nav_buttons[name].configure(fg_color="transparent")
                
        self.pages[page_name].grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        if page_name in self.nav_buttons:
            self.nav_buttons[page_name].configure(fg_color=("#cbd5e1", "#1e293b"))
            
        if page_name == "Dashboard":
            self.refresh_dashboard_metrics()
        elif page_name == "Purchase Orders":
            self.load_po_table()
        elif page_name == "Update Inventory":
            self.load_inventory_list()
        elif page_name == "POS Sales":
            self.refresh_pos_catalog()
        elif page_name == "Adjustments":
            self.load_adjustments_table()
        elif page_name == "Transaction Logs":
            self.load_transaction_logs()
        elif page_name == "Reporting":
            self.load_reports()
        elif page_name == "Reorder Alerts":
            self.load_reorder_table()
        elif page_name == "Users":
            self.load_users_table()

    def logout(self):
        self.destroy()
        LoginWindow().mainloop()

    # --- 1. STRATEGIC EXECUTIVE DASHBOARD & INVENTORY INTERFACE ---
    def build_home_overview_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        
        hdr = ctk.CTkFrame(frame, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(hdr, text="📊 Strategic Executive Dashboard", font=("Roboto", 16, "bold")).pack(side="left")
        ctk.CTkLabel(hdr, text="Real-time Operational Metrics & Strategic SKU Matrix", font=("Roboto", 12), text_color="gray").pack(side="right")

        kpi_grid = ctk.CTkFrame(frame, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, 8))
        kpi_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        card1 = ctk.CTkFrame(kpi_grid, corner_radius=10, height=75, fg_color=("#f1f5f9", "#1e293b"))
        card1.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        card1.grid_propagate(False)
        ctk.CTkLabel(card1, text="Active SKUs", font=("Roboto", 11, "bold"), text_color="gray").pack(anchor="w", padx=10, pady=(6, 0))
        self.lbl_sku_count = ctk.CTkLabel(card1, text="0", font=("Roboto", 15, "bold"))
        self.lbl_sku_count.pack(anchor="w", padx=10, pady=(0, 6))

        card2 = ctk.CTkFrame(kpi_grid, corner_radius=10, height=75, fg_color=("#f1f5f9", "#1e293b"))
        card2.grid(row=0, column=1, padx=4, sticky="ew")
        card2.grid_propagate(False)
        ctk.CTkLabel(card2, text="Pending POs", font=("Roboto", 11, "bold"), text_color="gray").pack(anchor="w", padx=10, pady=(6, 0))
        self.lbl_po_count = ctk.CTkLabel(card2, text="0", font=("Roboto", 15, "bold"))
        self.lbl_po_count.pack(anchor="w", padx=10, pady=(0, 6))

        card3 = ctk.CTkFrame(kpi_grid, corner_radius=10, height=75, fg_color=("#f1f5f9", "#1e293b"))
        card3.grid(row=0, column=2, padx=4, sticky="ew")
        card3.grid_propagate(False)
        ctk.CTkLabel(card3, text="Low Stock Alerts", font=("Roboto", 11, "bold"), text_color="gray").pack(anchor="w", padx=10, pady=(6, 0))
        self.lbl_alert_count = ctk.CTkLabel(card3, text="0", font=("Roboto", 15, "bold"))
        self.lbl_alert_count.pack(anchor="w", padx=10, pady=(0, 6))

        card4 = ctk.CTkFrame(kpi_grid, corner_radius=10, height=75, fg_color=("#f1f5f9", "#1e293b"))
        card4.grid(row=0, column=3, padx=(4, 0), sticky="ew")
        card4.grid_propagate(False)
        ctk.CTkLabel(card4, text="Total Revenue", font=("Roboto", 11, "bold"), text_color="gray").pack(anchor="w", padx=10, pady=(6, 0))
        self.lbl_rev_count = ctk.CTkLabel(card4, text="₱0.00", font=("Roboto", 15, "bold"), text_color="#16a34a")
        self.lbl_rev_count.pack(anchor="w", padx=10, pady=(0, 6))

        strategic_card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"), border_width=1, border_color=("#cbd5e1", "#334155"))
        strategic_card.pack(fill="both", expand=True, pady=(2, 0))

        strat_hdr = ctk.CTkFrame(strategic_card, fg_color="transparent")
        strat_hdr.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(strat_hdr, text="🌐 Strategic Inventory Control Interface", font=("Roboto", 13, "bold")).pack(side="left")
        
        strat_actions = ctk.CTkFrame(strat_hdr, fg_color="transparent")
        strat_actions.pack(side="right")
        
        self.strat_search_entry = ctk.CTkEntry(strat_actions, placeholder_text="Filter SKU or item...", height=28, width=160, font=("Roboto", 11))
        self.strat_search_entry.pack(side="left", padx=4)
        self.strat_search_entry.bind("<KeyRelease>", lambda e: self.refresh_dashboard_metrics())

        ctk.CTkButton(strat_actions, text="Refresh", width=70, height=26, font=("Roboto", 11), command=self.refresh_dashboard_metrics).pack(side="left", padx=4)

        strat_body = ctk.CTkFrame(strategic_card, fg_color="transparent")
        strat_body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        strat_body.grid_columnconfigure(0, weight=3)
        strat_body.grid_columnconfigure(1, weight=2)
        strat_body.grid_rowconfigure(0, weight=1)

        master_frame = ctk.CTkFrame(strat_body, fg_color=("#ffffff", "#0f172a"), corner_radius=8, border_width=1, border_color=("#cbd5e1", "#334155"))
        master_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        ctk.CTkLabel(master_frame, text="Active SKU Master Register", font=("Roboto", 12, "bold")).pack(anchor="w", padx=10, pady=(8, 4))
        
        tree_container = ctk.CTkFrame(master_frame, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.strat_tree = ttk.Treeview(tree_container, columns=("SKU", "Name", "Category", "Qty", "Price", "Status"), show="headings", height=12)
        for col in ["SKU", "Name", "Category", "Qty", "Price", "Status"]:
            self.strat_tree.heading(col, text=col)
        self.strat_tree.column("SKU", width=75, anchor="center")
        self.strat_tree.column("Name", width=110, anchor="w")
        self.strat_tree.column("Category", width=85, anchor="w")
        self.strat_tree.column("Qty", width=45, anchor="center")
        self.strat_tree.column("Price", width=65, anchor="e")
        self.strat_tree.column("Status", width=75, anchor="center")
        self.strat_tree.pack(fill="both", expand=True)
        self.strat_tree.bind("<<TreeviewSelect>>", self.on_strat_item_select)

        self.inspector_frame = ctk.CTkFrame(strat_body, fg_color=("#ffffff", "#0f172a"), corner_radius=8, border_width=1, border_color=("#cbd5e1", "#334155"))
        self.inspector_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        ctk.CTkLabel(self.inspector_frame, text="🔍 SKU Strategic Intelligence & Actions", font=("Roboto", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))

        self.strat_details_textbox = ctk.CTkTextbox(self.inspector_frame, corner_radius=6, font=("Roboto", 11))
        self.strat_details_textbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.strat_details_textbox.insert("0.0", "Select any SKU from the master register table on the left to inspect strategic inventory data, valuation, velocity metrics, and execute direct operational controls.")
        self.strat_details_textbox.configure(state="disabled")

        return frame

    def refresh_dashboard_metrics(self):
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM inventory")
        sku_c = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM purchase_orders WHERE status = 'Pending'")
        po_c = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM inventory WHERE quantity <= reorder_point")
        alert_c = cursor.fetchone()[0]
        cursor.execute("SELECT SUM(total_amount) FROM sales")
        rev_res = cursor.fetchone()[0]
        tot_rev = rev_res if rev_res else 0.0

        conn.close()
        
        self.lbl_sku_count.configure(text=str(sku_c))
        self.lbl_po_count.configure(text=str(po_c))
        self.lbl_alert_count.configure(text=str(alert_c))
        self.lbl_rev_count.configure(text=f"₱{tot_rev:,.2f}")

        if hasattr(self, 'strat_tree'):
            for row in self.strat_tree.get_children():
                self.strat_tree.delete(row)

            search_query = ""
            if hasattr(self, 'strat_search_entry'):
                search_query = self.strat_search_entry.get().strip().lower()

            conn = sqlite3.connect("appsheet_workflow_system.db")
            cursor = conn.cursor()
            cursor.execute("SELECT sku, name, category, quantity, selling_price, cost_price, reorder_point FROM inventory")
            items = cursor.fetchall()
            conn.close()

            for item in items:
                sku, name, cat, qty, price, cost, reorder = item
                status = "Optimal"
                if qty <= 0:
                    status = "Out of Stock"
                elif qty <= reorder:
                    status = "Low Stock"

                if search_query and search_query not in sku.lower() and search_query not in name.lower() and search_query not in cat.lower():
                    continue

                self.strat_tree.insert("", "end", values=(sku, name, cat, qty, f"₱{price:.2f}", status))

    def on_strat_item_select(self, event):
        selected = self.strat_tree.selection()
        if not selected: return
        vals = self.strat_tree.item(selected[0], 'values')
        sku = vals[0]

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, category, quantity, cost_price, selling_price, reorder_point FROM inventory WHERE sku = ?", (sku,))
        inv = cursor.fetchone()

        cursor.execute("SELECT SUM(quantity_sold) FROM sales WHERE item_name = ?", (inv[1],))
        sold_res = cursor.fetchone()[0]
        total_sold = sold_res if sold_res else 0
        conn.close()

        if not inv: return
        sku, name, cat, qty, cost, price, reorder = inv
        margin = ((price - cost) / price * 100) if price > 0 else 0.0
        total_val = qty * cost

        detail_text = f"""========================================
STRATEGIC SKU PROFILE: {sku}
========================================
• Product Name: {name}
• Category:     {cat}
----------------------------------------
• Current Stock: {qty} units
• Reorder Point: {reorder} units
• Cost Price:    ₱{cost:.2f}
• Selling Price: ₱{price:.2f}
• Profit Margin: {margin:.1f}%
• Inventory Val: ₱{total_val:,.2f}
• Total Volume Sold (POS): {total_sold} units
----------------------------------------
STATUS ASSESSMENT:
"""
        if qty <= 0:
            detail_text += "⚠️ CRITICAL: Stock is completely depleted!\nImmediate PO reorder strongly advised."
        elif qty <= reorder:
            detail_text += "⚠️ WARNING: Stock is at or below reorder threshold.\nConsider generating automated replenishment."
        else:
            detail_text += "✅ HEALTHY: Stock levels are optimal for current operational demand."

        if hasattr(self, 'strat_details_textbox'):
            self.strat_details_textbox.configure(state="normal")
            self.strat_details_textbox.delete("0.0", "end")
            self.strat_details_textbox.insert("0.0", detail_text)
            self.strat_details_textbox.configure(state="disabled")

    # --- 2. PURCHASE INVENTORY ---
    def build_po_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="🛒 Purchase Inventory & PO Management", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Create POs, receive shipments, verify quantities & quality", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        form_scroll = ctk.CTkScrollableFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        form_scroll.pack(fill="both", expand=True)

        container = ctk.CTkFrame(form_scroll, fg_color="transparent")
        container.pack(anchor="center", fill="x", padx=40, pady=10)

        card = ctk.CTkFrame(container, fg_color=("#ffffff", "#0f172a"), corner_radius=10, border_width=1, border_color=("#e2e8f0", "#334155"))
        card.pack(fill="x", pady=(0, 15), ipadx=10, ipady=10)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(form, text="Create New Purchase Order (PO)", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 8))

        self.po_ref_entry = ctk.CTkEntry(form, placeholder_text="PO Reference Code (e.g. PO-1001)", height=32, corner_radius=6, font=("Roboto", 12))
        self.po_ref_entry.pack(fill="x", pady=4)

        self.po_supplier = ctk.CTkEntry(form, placeholder_text="Supplier Name", height=32, corner_radius=6, font=("Roboto", 12))
        self.po_supplier.pack(fill="x", pady=4)

        self.po_item = ctk.CTkEntry(form, placeholder_text="Item Name to Order", height=32, corner_radius=6, font=("Roboto", 12))
        self.po_item.pack(fill="x", pady=4)

        self.po_qty = ctk.CTkEntry(form, placeholder_text="Ordered Quantity", height=32, corner_radius=6, font=("Roboto", 12))
        self.po_qty.pack(fill="x", pady=4)

        ctk.CTkButton(form, text="Submit Purchase Order", fg_color="#16a34a", hover_color="#15803d", height=35, corner_radius=6, font=("Roboto", 12, "bold"), command=self.create_po_action).pack(fill="x", pady=(10, 4))

        ctk.CTkLabel(form, text="Pending Supplier Shipments (Verify Quantities & Quality)", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(15, 8))

        table_card = ctk.CTkFrame(form, corner_radius=8, fg_color=("#f1f5f9", "#1e293b"))
        table_card.pack(fill="both", expand=True, pady=4)

        self.po_tree = ttk.Treeview(table_card, columns=("ID", "Ref", "Supplier", "Item", "Qty", "Status"), show="headings", height=6)
        for col in ["ID", "Ref", "Supplier", "Item", "Qty", "Status"]:
            self.po_tree.heading(col, text=col)
        self.po_tree.column("ID", width=30, anchor="center")
        self.po_tree.column("Ref", width=80, anchor="center")
        self.po_tree.column("Supplier", width=110, anchor="w")
        self.po_tree.column("Item", width=120, anchor="w")
        self.po_tree.column("Qty", width=50, anchor="center")
        self.po_tree.column("Status", width=90, anchor="center")
        self.po_tree.pack(fill="both", expand=True, padx=5, pady=5)

        ctk.CTkButton(form, text="Receive & Verify Selected PO Items", fg_color="#2563eb", hover_color="#1d4ed8", height=35, corner_radius=6, font=("Roboto", 12, "bold"), command=self.receive_po_action).pack(fill="x", pady=(10, 4))

        self.load_po_table()
        return frame

    def create_po_action(self):
        ref = self.po_ref_entry.get().strip()
        supp = self.po_supplier.get().strip()
        item = self.po_item.get().strip()
        qty_str = self.po_qty.get().strip()

        if not all([ref, supp, item, qty_str]):
            messagebox.showerror("Error", "All fields are required.")
            return

        try:
            qty = int(qty_str)
        except ValueError:
            messagebox.showerror("Error", "Quantity must be an integer.")
            return

        try:
            conn = sqlite3.connect("appsheet_workflow_system.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO purchase_orders (po_ref, supplier, item_name, quantity, status) VALUES (?, ?, ?, ?, 'Pending')", (ref, supp, item, qty))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "Purchase Order created successfully!")
            self.po_ref_entry.delete(0, "end")
            self.po_supplier.delete(0, "end")
            self.po_item.delete(0, "end")
            self.po_qty.delete(0, "end")
            self.load_po_table()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "PO Reference already exists.")

    def load_po_table(self):
        if not hasattr(self, 'po_tree'): return
        for row in self.po_tree.get_children():
            self.po_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM purchase_orders WHERE status = 'Pending'")
        for row in cursor.fetchall():
            self.po_tree.insert("", "end", values=row)
        conn.close()

    def receive_po_action(self):
        selected = self.po_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a PO shipment to receive.")
            return
        item_vals = self.po_tree.item(selected[0], 'values')
        po_id, ref, supp, item_name, qty = item_vals[0], item_vals[1], item_vals[2], item_vals[3], int(item_vals[4])

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE purchase_orders SET status = 'Received' WHERE id = ?", (po_id,))
        cursor.execute("SELECT quantity FROM inventory WHERE name = ?", (item_name,))
        inv_item = cursor.fetchone()
        if inv_item:
            cursor.execute("UPDATE inventory SET quantity = quantity + ? WHERE name = ?", (qty, item_name))
        else:
            cursor.execute("INSERT INTO inventory (sku, name, category, quantity, cost_price, selling_price, reorder_point) VALUES (?, ?, 'General', ?, 50.0, 100.0, 5)", (f"SKU-{random.randint(100,999)}", item_name, qty))

        cursor.execute("INSERT INTO stock_movements (product_name, change_type, quantity_changed) VALUES (?, 'PO Received', ?)", (item_name, qty))
        conn.commit()
        conn.close()

        messagebox.showinfo("Success", f"Received {qty} units of '{item_name}' into inventory stock.")
        self.load_po_table()

    # --- 3. UPDATE INVENTORY ---
    def build_inventory_form_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="📦 Inventory Stock & SKU Management", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Manage item catalog, update pricing, stock quantities and categories", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left_card = ctk.CTkFrame(body, fg_color=("#ffffff", "#0f172a"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        ctk.CTkLabel(left_card, text="Inventory Catalog Master", font=("Roboto", 13, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
        
        tree_container = ctk.CTkFrame(left_card, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.inv_tree = ttk.Treeview(tree_container, columns=("SKU", "Name", "Category", "Qty", "Cost", "Price", "Reorder"), show="headings", height=14)
        for col in ["SKU", "Name", "Category", "Qty", "Cost", "Price", "Reorder"]:
            self.inv_tree.heading(col, text=col)
        self.inv_tree.column("SKU", width=70, anchor="center")
        self.inv_tree.column("Name", width=110, anchor="w")
        self.inv_tree.column("Category", width=80, anchor="w")
        self.inv_tree.column("Qty", width=45, anchor="center")
        self.inv_tree.column("Cost", width=60, anchor="e")
        self.inv_tree.column("Price", width=60, anchor="e")
        self.inv_tree.column("Reorder", width=50, anchor="center")
        self.inv_tree.pack(fill="both", expand=True)
        self.inv_tree.bind("<<TreeviewSelect>>", self.on_inv_select)

        right_card = ctk.CTkFrame(body, fg_color=("#f8fafc", "#1e293b"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        right_card.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        ctk.CTkLabel(right_card, text="🛠️ Edit / Add SKU Details", font=("Roboto", 13, "bold")).pack(anchor="w", padx=12, pady=(10, 6))

        form = ctk.CTkFrame(right_card, fg_color="transparent")
        form.pack(fill="x", padx=12)

        self.inv_sku_entry = ctk.CTkEntry(form, placeholder_text="SKU Code", height=30, font=("Roboto", 11))
        self.inv_sku_entry.pack(fill="x", pady=3)
        self.inv_name_entry = ctk.CTkEntry(form, placeholder_text="Item Name", height=30, font=("Roboto", 11))
        self.inv_name_entry.pack(fill="x", pady=3)
        self.inv_cat_entry = ctk.CTkEntry(form, placeholder_text="Category", height=30, font=("Roboto", 11))
        self.inv_cat_entry.pack(fill="x", pady=3)
        self.inv_qty_entry = ctk.CTkEntry(form, placeholder_text="Quantity", height=30, font=("Roboto", 11))
        self.inv_qty_entry.pack(fill="x", pady=3)
        self.inv_cost_entry = ctk.CTkEntry(form, placeholder_text="Cost Price", height=30, font=("Roboto", 11))
        self.inv_cost_entry.pack(fill="x", pady=3)
        self.inv_price_entry = ctk.CTkEntry(form, placeholder_text="Selling Price", height=30, font=("Roboto", 11))
        self.inv_price_entry.pack(fill="x", pady=3)
        self.inv_reorder_entry = ctk.CTkEntry(form, placeholder_text="Reorder Point", height=30, font=("Roboto", 11))
        self.inv_reorder_entry.pack(fill="x", pady=3)

        btn_box = ctk.CTkFrame(right_card, fg_color="transparent")
        btn_box.pack(fill="x", padx=12, pady=10)

        ctk.CTkButton(btn_box, text="Save / Update SKU", fg_color="#16a34a", hover_color="#15803d", height=32, font=("Roboto", 11, "bold"), command=self.save_inventory_item).pack(fill="x", pady=3)
        ctk.CTkButton(btn_box, text="Delete Selected SKU", fg_color="#dc2626", hover_color="#b91c1c", height=32, font=("Roboto", 11, "bold"), command=self.delete_inventory_item).pack(fill="x", pady=3)

        self.load_inventory_list()
        return frame

    def load_inventory_list(self):
        if not hasattr(self, 'inv_tree'): return
        for row in self.inv_tree.get_children():
            self.inv_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, category, quantity, cost_price, selling_price, reorder_point FROM inventory")
        for row in cursor.fetchall():
            self.inv_tree.insert("", "end", values=(row[0], row[1], row[2], row[3], f"₱{row[4]:.2f}", f"₱{row[5]:.2f}", row[6]))
        conn.close()

    def on_inv_select(self, event):
        selected = self.inv_tree.selection()
        if not selected: return
        vals = self.inv_tree.item(selected[0], 'values')
        sku = vals[0]

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, category, quantity, cost_price, selling_price, reorder_point FROM inventory WHERE sku = ?", (sku,))
        item = cursor.fetchone()
        conn.close()

        if item:
            self.inv_sku_entry.delete(0, "end"); self.inv_sku_entry.insert(0, item[0])
            self.inv_name_entry.delete(0, "end"); self.inv_name_entry.insert(0, item[1])
            self.inv_cat_entry.delete(0, "end"); self.inv_cat_entry.insert(0, item[2])
            self.inv_qty_entry.delete(0, "end"); self.inv_qty_entry.insert(0, str(item[3]))
            self.inv_cost_entry.delete(0, "end"); self.inv_cost_entry.insert(0, str(item[4]))
            self.inv_price_entry.delete(0, "end"); self.inv_price_entry.insert(0, str(item[5]))
            self.inv_reorder_entry.delete(0, "end"); self.inv_reorder_entry.insert(0, str(item[6]))

    def save_inventory_item(self):
        sku = self.inv_sku_entry.get().strip()
        name = self.inv_name_entry.get().strip()
        cat = self.inv_cat_entry.get().strip()
        qty_s = self.inv_qty_entry.get().strip()
        cost_s = self.inv_cost_entry.get().strip()
        price_s = self.inv_price_entry.get().strip()
        reorder_s = self.inv_reorder_entry.get().strip()

        if not all([sku, name, cat, qty_s, cost_s, price_s, reorder_s]):
            messagebox.showerror("Error", "All fields are required.")
            return

        try:
            qty = int(qty_s)
            cost = float(cost_s)
            price = float(price_s)
            reorder = int(reorder_s)
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric format entered.")
            return

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM inventory WHERE sku = ?", (sku,))
        exists = cursor.fetchone()

        if exists:
            cursor.execute("UPDATE inventory SET name=?, category=?, quantity=?, cost_price=?, selling_price=?, reorder_point=? WHERE sku=?", (name, cat, qty, cost, price, reorder, sku))
            messagebox.showinfo("Success", f"SKU {sku} updated successfully.")
        else:
            cursor.execute("INSERT INTO inventory (sku, name, category, quantity, cost_price, selling_price, reorder_point) VALUES (?, ?, ?, ?, ?, ?, ?)", (sku, name, cat, qty, cost, price, reorder))
            messagebox.showinfo("Success", f"New SKU {sku} added successfully.")

        conn.commit()
        conn.close()
        self.load_inventory_list()

    def delete_inventory_item(self):
        selected = self.inv_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select an item to delete.")
            return
        sku = self.inv_tree.item(selected[0], 'values')[0]
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete SKU {sku}?"):
            conn = sqlite3.connect("appsheet_workflow_system.db")
            cursor = conn.cursor()
            cursor.execute("DELETE FROM inventory WHERE sku = ?", (sku,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "SKU deleted.")
            self.load_inventory_list()

    # --- 4. TYPICAL POS SALES REGISTER INTERFACE ---
    def build_pos_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=3) # Catalog
        frame.grid_columnconfigure(1, weight=2) # Cart & Totals
        frame.grid_rowconfigure(0, weight=1)

        # Left Column: Interactive Product Catalog Grid
        left_pane = ctk.CTkFrame(frame, fg_color=("#f8fafc", "#1e293b"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        left_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left_pane.grid_rowconfigure(1, weight=1)
        left_pane.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left_pane, text="🏷️ POS Touch Catalog & Quick Select", font=("Roboto", 14, "bold")).grid(row=0, column=0, sticky="w", padx=15, pady=(12, 6))

        self.pos_catalog_scroll = ctk.CTkScrollableFrame(left_pane, fg_color="transparent")
        self.pos_catalog_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.pos_catalog_scroll.grid_columnconfigure((0, 1), weight=1)

        # Right Column: Live Shopping Cart & Payment Terminal
        right_pane = ctk.CTkFrame(frame, fg_color=("#ffffff", "#0f172a"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        right_pane.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right_pane.grid_rowconfigure(1, weight=1)
        right_pane.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right_pane, text="🛒 Active Cash Register Cart", font=("Roboto", 14, "bold")).grid(row=0, column=0, sticky="w", padx=15, pady=(12, 6))

        cart_tree_frame = ctk.CTkFrame(right_pane, fg_color="transparent")
        cart_tree_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 6))
        cart_tree_frame.grid_columnconfigure(0, weight=1)
        cart_tree_frame.grid_rowconfigure(0, weight=1)

        self.pos_cart_tree = ttk.Treeview(cart_tree_frame, columns=("Item", "Qty", "Price", "Total"), show="headings", height=8)
        for col in ["Item", "Qty", "Price", "Total"]:
            self.pos_cart_tree.heading(col, text=col)
        self.pos_cart_tree.column("Item", width=120, anchor="w")
        self.pos_cart_tree.column("Qty", width=45, anchor="center")
        self.pos_cart_tree.column("Price", width=65, anchor="e")
        self.pos_cart_tree.column("Total", width=75, anchor="e")
        self.pos_cart_tree.pack(fill="both", expand=True)

        # Cart management buttons
        cart_actions = ctk.CTkFrame(right_pane, fg_color="transparent")
        cart_actions.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 6))
        ctk.CTkButton(cart_actions, text="Remove Selected Item", fg_color="#ef4444", hover_color="#dc2626", height=28, font=("Roboto", 11), command=self.remove_pos_cart_item).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(cart_actions, text="Clear Cart", fg_color="#64748b", hover_color="#475569", height=28, font=("Roboto", 11), command=self.clear_pos_cart).pack(side="right", fill="x", expand=True, padx=(4, 0))

        # Payment Terminal Panel
        pay_panel = ctk.CTkFrame(right_pane, corner_radius=8, fg_color=("#f1f5f9", "#1e293b"))
        pay_panel.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 12))

        lbl_totals = ctk.CTkFrame(pay_panel, fg_color="transparent")
        lbl_totals.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(lbl_totals, text="Total Due:", font=("Roboto", 14, "bold")).pack(side="left")
        self.lbl_pos_total_due = ctk.CTkLabel(lbl_totals, text="₱0.00", font=("Roboto", 16, "bold"), text_color="#16a34a")
        self.lbl_pos_total_due.pack(side="right")

        cash_box = ctk.CTkFrame(pay_panel, fg_color="transparent")
        cash_box.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(cash_box, text="Cash Tendered:", font=("Roboto", 12)).pack(side="left")
        self.pos_cash_entry = ctk.CTkEntry(cash_box, placeholder_text="0.00", height=30, width=120, font=("Roboto", 12))
        self.pos_cash_entry.pack(side="right")
        self.pos_cash_entry.bind("<KeyRelease>", lambda e: self.calculate_pos_change())

        change_box = ctk.CTkFrame(pay_panel, fg_color="transparent")
        change_box.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(change_box, text="Change Due:", font=("Roboto", 12)).pack(side="left")
        self.lbl_pos_change_due = ctk.CTkLabel(change_box, text="₱0.00", font=("Roboto", 13, "bold"))
        self.lbl_pos_change_due.pack(side="right")

        ctk.CTkButton(pay_panel, text="💰 Complete Checkout & Print Receipt", fg_color="#16a34a", hover_color="#15803d", height=38, font=("Roboto", 12, "bold"), command=self.complete_pos_checkout).pack(fill="x", padx=12, pady=(0, 10))

        self.pos_cart_items = [] # Stores dictionary objects for items added to cart
        self.refresh_pos_catalog()
        return frame

    def refresh_pos_catalog(self):
        if not hasattr(self, 'pos_catalog_scroll'): return
        for widget in self.pos_catalog_scroll.winfo_children():
            widget.destroy()

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, selling_price, quantity FROM inventory")
        products = cursor.fetchall()
        conn.close()

        for idx, prod in enumerate(products):
            sku, name, price, qty = prod
            r = idx // 2
            c = idx % 2

            p_card = ctk.CTkFrame(self.pos_catalog_scroll, corner_radius=8, fg_color=("#ffffff", "#0f172a"), border_width=1, border_color=("#cbd5e1", "#334155"))
            p_card.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)
            p_card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(p_card, text=name, font=("Roboto", 12, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
            ctk.CTkLabel(p_card, text=f"Price: ₱{price:.2f} | Stock: {qty}", font=("Roboto", 11), text_color="gray").pack(anchor="w", padx=10, pady=(0, 2))
            
            btn_add = ctk.CTkButton(p_card, text="Add to Cart", height=28, fg_color="#2563eb", hover_color="#1d4ed8", font=("Roboto", 11, "bold"), command=lambda s=sku, n=name, p=price, q=qty: self.add_to_pos_cart(s, n, p, q))
            btn_add.pack(fill="x", padx=8, pady=(4, 8))

    def add_to_pos_cart(self, sku, name, price, stock):
        if stock <= 0:
            messagebox.showerror("Out of Stock", f"'{name}' is currently out of stock.")
            return

        # Check if item already exists in cart
        existing = next((item for item in self.pos_cart_items if item['sku'] == sku), None)
        if existing:
            if existing['qty'] + 1 > stock:
                messagebox.showerror("Stock Limit", f"Cannot add more units. Only {stock} available in stock.")
                return
            existing['qty'] += 1
            existing['total'] = existing['qty'] * price
        else:
            self.pos_cart_items.append({
                'sku': sku,
                'name': name,
                'price': price,
                'qty': 1,
                'total': price
            })

        self.update_pos_cart_display()

    def remove_pos_cart_item(self):
        selected = self.pos_cart_tree.selection()
        if not selected: return
        idx = self.pos_cart_tree.index(selected[0])
        if 0 <= idx < len(self.pos_cart_items):
            del self.pos_cart_items[idx]
            self.update_pos_cart_display()

    def clear_pos_cart(self):
        self.pos_cart_items.clear()
        self.update_pos_cart_display()

    def update_pos_cart_display(self):
        if not hasattr(self, 'pos_cart_tree'): return
        for row in self.pos_cart_tree.get_children():
            self.pos_cart_tree.delete(row)

        grand_total = 0.0
        for item in self.pos_cart_items:
            self.pos_cart_tree.insert("", "end", values=(item['name'], item['qty'], f"₱{item['price']:.2f}", f"₱{item['total']:.2f}"))
            grand_total += item['total']

        self.current_grand_total = grand_total
        if hasattr(self, 'lbl_pos_total_due'):
            self.lbl_pos_total_due.configure(text=f"₱{grand_total:,.2f}")
        self.calculate_pos_change()

    def calculate_pos_change(self):
        if not hasattr(self, 'pos_cash_entry'): return
        cash_str = self.pos_cash_entry.get().strip()
        try:
            cash = float(cash_str) if cash_str else 0.0
            total = getattr(self, 'current_grand_total', 0.0)
            change = cash - total
            if hasattr(self, 'lbl_pos_change_due'):
                self.lbl_pos_change_due.configure(text=f"₱{change:,.2f}" if change >= 0 else "Insufficient")
        except ValueError:
            if hasattr(self, 'lbl_pos_change_due'):
                self.lbl_pos_change_due.configure(text="Invalid")

    def complete_pos_checkout(self):
        if not self.pos_cart_items:
            messagebox.showerror("Error", "Cart is empty.")
            return

        cash_str = self.pos_cash_entry.get().strip()
        try:
            cash = float(cash_str)
            total = getattr(self, 'current_grand_total', 0.0)
            if cash < total:
                messagebox.showerror("Insufficient Cash", "Tendered cash is less than the total amount due.")
                return
        except ValueError:
            messagebox.showerror("Error", "Enter a valid cash tender amount.")
            return

        receipt_no = f"REC-{random.randint(100000, 999999)}"
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()

        for item in self.pos_cart_items:
            cursor.execute("INSERT INTO sales (receipt_no, item_name, quantity_sold, total_amount) VALUES (?, ?, ?, ?)", (receipt_no, item['name'], item['qty'], item['total']))
            cursor.execute("UPDATE inventory SET quantity = quantity - ? WHERE sku = ?", (item['qty'], item['sku']))
            cursor.execute("INSERT INTO stock_movements (product_name, change_type, quantity_changed) VALUES (?, 'POS Sale', ?)", (item['name'], -item['qty']))

        conn.commit()
        conn.close()

        change = cash - total
        receipt_text = f"""========================================
         OFFICIAL SALES RECEIPT
========================================
Receipt No: {receipt_no}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
----------------------------------------
"""
        for item in self.pos_cart_items:
            receipt_text += f"{item['name']} x{item['qty']} @ ₱{item['price']:.2f} = ₱{item['total']:.2f}\n"

        receipt_text += f"""----------------------------------------
TOTAL DUE:    ₱{total:,.2f}
CASH TENDER:  ₱{cash:,.2f}
CHANGE DUE:   ₱{change:,.2f}
========================================
      Thank you for your business!
========================================
"""
        messagebox.showinfo("Checkout Successful", receipt_text)
        self.clear_pos_cart()
        self.pos_cash_entry.delete(0, "end")
        self.refresh_pos_catalog()

    # --- 5. ADJUSTMENTS ---
    def build_adjustments_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="⚙️ Inventory Adjustments & Audits", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Record damages, spoilage, returns, and stock corrections", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        form_card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        form_card.pack(fill="x", pady=(0, 10), padx=20)

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=20, pady=15)

        self.adj_item_entry = ctk.CTkEntry(form, placeholder_text="Exact Item Name", height=32, corner_radius=6, font=("Roboto", 12))
        self.adj_item_entry.pack(fill="x", pady=4)

        self.adj_type_menu = ctk.CTkOptionMenu(form, values=["Damage", "Return", "Audit Correction", "Transfer"], height=32, font=("Roboto", 12))
        self.adj_type_menu.pack(fill="x", pady=4)

        self.adj_qty_entry = ctk.CTkEntry(form, placeholder_text="Quantity Adjusted (+ or -)", height=32, corner_radius=6, font=("Roboto", 12))
        self.adj_qty_entry.pack(fill="x", pady=4)

        self.adj_notes_entry = ctk.CTkEntry(form, placeholder_text="Reason / Notes", height=32, corner_radius=6, font=("Roboto", 12))
        self.adj_notes_entry.pack(fill="x", pady=4)

        ctk.CTkButton(form, text="Submit Stock Adjustment", fg_color="#2563eb", hover_color="#1d4ed8", height=35, corner_radius=6, font=("Roboto", 12, "bold"), command=self.submit_adjustment).pack(fill="x", pady=(10, 4))

        table_card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#ffffff", "#0f172a"))
        table_card.pack(fill="both", expand=True, padx=20, pady=5)

        self.adj_tree = ttk.Treeview(table_card, columns=("ID", "Item", "Type", "Qty", "Notes", "Timestamp"), show="headings", height=6)
        for col in ["ID", "Item", "Type", "Qty", "Notes", "Timestamp"]:
            self.adj_tree.heading(col, text=col)
        self.adj_tree.pack(fill="both", expand=True, padx=8, pady=8)

        self.load_adjustments_table()
        return frame

    def submit_adjustment(self):
        item = self.adj_item_entry.get().strip()
        adj_type = self.adj_type_menu.get()
        qty_s = self.adj_qty_entry.get().strip()
        notes = self.adj_notes_entry.get().strip()

        if not item or not qty_s:
            messagebox.showerror("Error", "Item name and quantity are required.")
            return
        try:
            qty = int(qty_s)
        except ValueError:
            messagebox.showerror("Error", "Quantity must be an integer.")
            return

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO adjustments (item_name, adj_type, quantity, notes) VALUES (?, ?, ?, ?)", (item, adj_type, qty, notes))
        cursor.execute("UPDATE inventory SET quantity = quantity + ? WHERE name = ?", (qty, item))
        cursor.execute("INSERT INTO stock_movements (product_name, change_type, quantity_changed) VALUES (?, ?, ?)", (item, f"Adjustment ({adj_type})", qty))
        conn.commit()
        conn.close()

        messagebox.success("Success", "Inventory adjustment recorded successfully!")
        self.adj_item_entry.delete(0, "end")
        self.adj_qty_entry.delete(0, "end")
        self.adj_notes_entry.delete(0, "end")
        self.load_adjustments_table()

    def load_adjustments_table(self):
        if not hasattr(self, 'adj_tree'): return
        for row in self.adj_tree.get_children():
            self.adj_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM adjustments ORDER BY timestamp DESC")
        for row in cursor.fetchall():
            self.adj_tree.insert("", "end", values=row)
        conn.close()

    # --- 6. TRANSACTION LOGS ---
    def build_transaction_logs_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="📋 Stock Movement & Audit Logs", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Complete tracking ledger of all inventory inflows, outflows, and adjustments", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        table_card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#ffffff", "#0f172a"))
        table_card.pack(fill="both", expand=True, padx=20, pady=5)

        self.logs_tree = ttk.Treeview(table_card, columns=("ID", "Product", "Type", "Changed", "Timestamp"), show="headings", height=12)
        for col in ["ID", "Product", "Type", "Changed", "Timestamp"]:
            self.logs_tree.heading(col, text=col)
        self.logs_tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.load_transaction_logs()
        return frame

    def load_transaction_logs(self):
        if not hasattr(self, 'logs_tree'): return
        for row in self.logs_tree.get_children():
            self.logs_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM stock_movements ORDER BY timestamp DESC")
        for row in cursor.fetchall():
            self.logs_tree.insert("", "end", values=row)
        conn.close()

    # --- 7. REPORTING ---
    def build_reporting_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="📈 Executive Reports & Data Export", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Generate formal PDF reports and Excel workbooks for analytics", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        card.pack(fill="both", expand=True, padx=20, pady=10)

        ctk.CTkLabel(card, text="Select Export Format", font=("Roboto", 14, "bold")).pack(anchor="w", padx=25, pady=(20, 10))

        btn_box = ctk.CTkFrame(card, fg_color="transparent")
        btn_box.pack(fill="x", padx=25, pady=10)

        if HAS_PANDAS:
            ctk.CTkButton(btn_box, text="📥 Export Full Inventory Ledger to Excel", fg_color="#16a34a", hover_color="#15803d", height=40, font=("Roboto", 12, "bold"), command=self.export_excel).pack(fill="x", pady=5)
        else:
            ctk.CTkLabel(btn_box, text="⚠️ Pandas library not installed (Excel export disabled)", text_color="gray").pack(anchor="w", pady=5)

        if HAS_REPORTLAB:
            ctk.CTkButton(btn_box, text="📄 Generate Official Inventory PDF Report", fg_color="#2563eb", hover_color="#1d4ed8", height=40, font=("Roboto", 12, "bold"), command=self.export_pdf).pack(fill="x", pady=5)
        else:
            ctk.CTkLabel(btn_box, text="⚠️ ReportLab library not installed (PDF export disabled)", text_color="gray").pack(anchor="w", pady=5)

        return frame

    def load_reports(self):
        pass

    def export_excel(self):
        if not HAS_PANDAS: return
        conn = sqlite3.connect("appsheet_workflow_system.db")
        df = pd.read_sql("SELECT * FROM inventory", conn)
        conn.close()
        df.to_excel("inventory_export.xlsx", index=False)
        messagebox.showinfo("Success", "Inventory successfully exported to 'inventory_export.xlsx'.")

    def export_pdf(self):
        if not HAS_REPORTLAB: return
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, category, quantity, selling_price FROM inventory")
        items = cursor.fetchall()
        conn.close()

        pdf_path = "inventory_report.pdf"
        c = canvas.Canvas(pdf_path, pagesize=letter)
        c.drawString(50, 750, f"AppSheet Workflow System - Inventory Report ({datetime.now().strftime('%Y-%m-%d')})")
        
        y = 710
        c.drawString(50, y, "SKU")
        c.drawString(130, y, "Name")
        c.drawString(280, y, "Category")
        c.drawString(380, y, "Qty")
        c.drawString(440, y, "Price")
        y -= 20

        for item in items:
            c.drawString(50, y, str(item[0]))
            c.drawString(130, y, str(item[1]))
            c.drawString(280, y, str(item[2]))
            c.drawString(380, y, str(item[3]))
            c.drawString(440, y, f"₱{item[4]:.2f}")
            y -= 15
            if y < 50:
                c.showPage()
                y = 750

        c.save()
        messagebox.showinfo("Success", f"PDF Report generated successfully at '{pdf_path}'.")

    # --- 8. REORDER ALERTS ---
    def build_reorder_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="🔔 Automated Reorder Stock Alerts", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Items flagged below their strategic reorder safety thresholds", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        table_card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#ffffff", "#0f172a"))
        table_card.pack(fill="both", expand=True, padx=20, pady=5)

        self.reorder_tree = ttk.Treeview(table_card, columns=("SKU", "Name", "Qty", "Reorder Point", "Status"), show="headings", height=12)
        for col in ["SKU", "Name", "Qty", "Reorder Point", "Status"]:
            self.reorder_tree.heading(col, text=col)
        self.reorder_tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.load_reorder_table()
        return frame

    def load_reorder_table(self):
        if not hasattr(self, 'reorder_tree'): return
        for row in self.reorder_tree.get_children():
            self.reorder_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT sku, name, quantity, reorder_point FROM inventory WHERE quantity <= reorder_point")
        for row in cursor.fetchall():
            status = "Out of Stock" if row[2] <= 0 else "Low Stock Warning"
            self.reorder_tree.insert("", "end", values=(row[0], row[1], row[2], row[3], status))
        conn.close()

    # --- 9. USERS & DYNAMIC PAGE PERMISSION MANAGEMENT ---
    def build_users_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="👥 User Administration & Page Access Control", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Create new users, assign roles, and configure dynamic module permissions", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        body = ctk.CTkFrame(frame, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        left_card = ctk.CTkFrame(body, fg_color=("#ffffff", "#0f172a"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        ctk.CTkLabel(left_card, text="Registered System Users", font=("Roboto", 13, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
        
        tree_container = ctk.CTkFrame(left_card, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.users_tree = ttk.Treeview(tree_container, columns=("ID", "Username", "Role"), show="headings", height=12)
        for col in ["ID", "Username", "Role"]:
            self.users_tree.heading(col, text=col)
        self.users_tree.pack(fill="both", expand=True)

        right_card = ctk.CTkFrame(body, fg_color=("#f8fafc", "#1e293b"), corner_radius=10, border_width=1, border_color=("#cbd5e1", "#334155"))
        right_card.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        ctk.CTkLabel(right_card, text="➕ Create New User & Permissions", font=("Roboto", 13, "bold")).pack(anchor="w", padx=12, pady=(10, 6))

        form = ctk.CTkFrame(right_card, fg_color="transparent")
        form.pack(fill="x", padx=12)

        self.new_user_entry = ctk.CTkEntry(form, placeholder_text="Username", height=32, font=("Roboto", 11))
        self.new_user_entry.pack(fill="x", pady=4)
        self.new_pass_entry = ctk.CTkEntry(form, placeholder_text="Password", show="*", height=32, font=("Roboto", 11))
        self.new_pass_entry.pack(fill="x", pady=4)
        self.new_role_menu = ctk.CTkOptionMenu(form, values=["admin", "user"], height=32, font=("Roboto", 11))
        self.new_role_menu.pack(fill="x", pady=4)

        ctk.CTkLabel(right_card, text="Select Accessible Pages (Role: User):", font=("Roboto", 11, "bold")).pack(anchor="w", padx=12, pady=(8, 2))

        self.perm_checkboxes = {}
        pages_to_toggle = ["Dashboard", "Purchase Orders", "Update Inventory", "POS Sales", "Adjustments", "Transaction Logs", "Reporting", "Reorder Alerts"]
        
        perm_scroll = ctk.CTkScrollableFrame(right_card, height=140, fg_color="transparent")
        perm_scroll.pack(fill="x", padx=12, pady=(0, 8))

        for p in pages_to_toggle:
            var = ctk.StringVar(value="on" if p in ["Dashboard", "POS Sales", "Update Inventory", "Transaction Logs"] else "off")
            chk = ctk.CTkCheckBox(perm_scroll, text=p, variable=var, onvalue="on", offvalue="off", font=("Roboto", 11))
            chk.pack(anchor="w", pady=2)
            self.perm_checkboxes[p] = var

        ctk.CTkButton(right_card, text="Create User & Save Permissions", fg_color="#16a34a", hover_color="#15803d", height=35, font=("Roboto", 11, "bold"), command=self.create_user_action).pack(fill="x", padx=12, pady=10)

        self.load_users_table()
        return frame

    def load_users_table(self):
        if not hasattr(self, 'users_tree'): return
        for row in self.users_tree.get_children():
            self.users_tree.delete(row)
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role FROM users")
        for row in cursor.fetchall():
            self.users_tree.insert("", "end", values=row)
        conn.close()

    def create_user_action(self):
        username = self.new_user_entry.get().strip()
        password = self.new_pass_entry.get().strip()
        role = self.new_role_menu.get()

        if not username or not password:
            messagebox.showerror("Error", "Username and password are required.")
            return

        try:
            conn = sqlite3.connect("appsheet_workflow_system.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, password, role))
            
            # Save permissions if user role
            if role == "user":
                for page, var in self.perm_checkboxes.items():
                    if var.get() == "on":
                        cursor.execute("INSERT OR IGNORE INTO role_permissions (role, page_name) VALUES ('user', ?)", (page,))

            conn.commit()
            conn.close()
            messagebox.showinfo("Success", f"User '{username}' created successfully!")
            self.new_user_entry.delete(0, "end")
            self.new_pass_entry.delete(0, "end")
            self.load_users_table()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists.")

    # --- 10. BRANDING ---
    def build_branding_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="🎨 System Branding & White Labeling", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Customize enterprise app title and corporate company identification", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        card.pack(fill="x", pady=(0, 10), padx=20)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(form, text="Application Header Title:", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 2))
        self.brand_title_entry = ctk.CTkEntry(form, height=32, font=("Roboto", 12))
        self.brand_title_entry.pack(fill="x", pady=(0, 10))
        self.brand_title_entry.insert(0, self.app_title)

        ctk.CTkLabel(form, text="Corporate Company Name:", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 2))
        self.brand_company_entry = ctk.CTkEntry(form, height=32, font=("Roboto", 12))
        self.brand_company_entry.pack(fill="x", pady=(0, 15))
        self.brand_company_entry.insert(0, self.company_name)

        ctk.CTkButton(form, text="Save Branding Config", fg_color="#2563eb", hover_color="#1d4ed8", height=38, font=("Roboto", 12, "bold"), command=self.save_branding).pack(fill="x")

        return frame

    def save_branding(self):
        title = self.brand_title_entry.get().strip()
        company = self.brand_company_entry.get().strip()

        if not title or not company:
            messagebox.showerror("Error", "All fields are required.")
            return

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE app_config SET value = ? WHERE key = 'app_title'", (title,))
        cursor.execute("UPDATE app_config SET value = ? WHERE key = 'company_name'", (company,))
        conn.commit()
        conn.close()

        messagebox.showinfo("Success", "Branding configuration saved successfully! Restart application to apply full headers.")

    # --- 11. MAINTENANCE SETTINGS ---
    def build_maintenance_frame(self):
        frame = ctk.CTkFrame(self.appsheet_screen, fg_color="transparent")
        ctk.CTkLabel(frame, text="🛠️ System Maintenance Mode & Settings", font=("Roboto", 16, "bold")).pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text="Lock down user access for database migrations and system updates", font=("Roboto", 12), text_color="gray").pack(anchor="w", pady=(0, 8))

        card = ctk.CTkFrame(frame, corner_radius=10, fg_color=("#f8fafc", "#1e293b"))
        card.pack(fill="x", pady=(0, 10), padx=20)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(form, text="Maintenance Mode Status:", font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 4))
        self.maint_menu = ctk.CTkOptionMenu(form, values=["OFF", "ON"], height=35, font=("Roboto", 12))
        self.maint_menu.pack(fill="x", pady=(0, 15))

        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM app_config WHERE key='maintenance_mode'")
        curr_maint = cursor.fetchone()[0]
        conn.close()
        self.maint_menu.set(curr_maint)

        ctk.CTkButton(form, text="Apply System Maintenance Setting", fg_color="#dc2626", hover_color="#b91c1c", height=38, font=("Roboto", 12, "bold"), command=self.save_maintenance).pack(fill="x")

        return frame

    def save_maintenance(self):
        val = self.maint_menu.get()
        conn = sqlite3.connect("appsheet_workflow_system.db")
        cursor = conn.cursor()
        cursor.execute("UPDATE app_config SET value = ? WHERE key = 'maintenance_mode'", (val,))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", f"Maintenance mode set to {val}.")

if __name__ == "__main__":
    app = LoginWindow()
    app.mainloop()