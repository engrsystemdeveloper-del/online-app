try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    from tkinter import messagebox
except ImportError:
    import tkinter as tk
    from tkinter import ttk, messagebox
    from types import SimpleNamespace

    class CompatStyle(ttk.Style):
        def __init__(self, theme=None):
            super().__init__()
            if theme is not None:
                try:
                    self.theme_use(theme)
                except tk.TclError:
                    pass

    class CompatWidgetMixin:
        def __init__(self, *args, bootstyle=None, padding=None, **kwargs):
            kwargs.pop("bootstyle", None)
            if padding is not None:
                kwargs["padding"] = padding
            super().__init__(*args, **kwargs)

    class CompatFrame(CompatWidgetMixin, ttk.Frame):
        pass

    class CompatLabel(CompatWidgetMixin, ttk.Label):
        pass

    class CompatButton(CompatWidgetMixin, ttk.Button):
        pass

    class CompatEntry(CompatWidgetMixin, ttk.Entry):
        pass

    class CompatTreeview(CompatWidgetMixin, ttk.Treeview):
        pass

    class CompatCombobox(CompatWidgetMixin, ttk.Combobox):
        pass

    class CompatText(tk.Text):
        def __init__(self, *args, bootstyle=None, **kwargs):
            kwargs.pop("bootstyle", None)
            super().__init__(*args, **kwargs)

    tb = SimpleNamespace(
        Style=CompatStyle,
        Frame=CompatFrame,
        Label=CompatLabel,
        Button=CompatButton,
        Entry=CompatEntry,
        Treeview=CompatTreeview,
        Combobox=CompatCombobox,
        Text=CompatText,
    )

    PRIMARY = SECONDARY = DARK = LIGHT = INFO = SUCCESS = DANGER = ""


class POSUI:
    def __init__(self, root, app):
        self.root = root
        self.app = app
        self.root.title("Southstar Modern POS")
        self.root.geometry("1250x760")
        self.root.configure(bg="#edf2f7")

        self.style = tb.Style(theme="litera")
        try:
            self.style.configure("Header.TLabel", font=("Inter", 20, "bold"), foreground="#ffffff", background="#1f2937")
            self.style.configure("Card.TFrame", background="#ffffff")
            self.style.configure("Section.TLabel", font=("Inter", 12, "bold"), foreground="#111827", background="#ffffff")
            self.style.configure("Info.TLabel", font=("Inter", 10), foreground="#4b5563", background="#ffffff")
        except Exception:
            pass

        self.create_layout()

    def create_layout(self):
        top = tb.Frame(self.root, padding=16, bootstyle="dark")
        top.pack(fill="x")

        tb.Label(top, text="Southstar POS", font=("Inter", 20, "bold"), bootstyle="inverse-primary").pack(side="left")
        tb.Label(top, text="Modern Pharmacy Checkout", font=("Inter", 11), bootstyle="light").pack(side="left", padx=(12, 0), pady=4)
        self.status_lbl = tb.Label(top, text=self.app.status_text(), bootstyle="secondary", font=("Inter", 10))
        self.status_lbl.pack(side="right")

        main = tb.Frame(self.root, padding=16, bootstyle="light")
        main.pack(fill="both", expand=True)

        left = tb.Frame(main, bootstyle="secondary", padding=16)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)

        right = tb.Frame(main, bootstyle="light", padding=16)
        right.pack(side="right", fill="both", expand=True, pady=4)

        self.build_product_panel(left)
        self.build_cart_panel(right)
        self.build_footer(right)

    def build_product_panel(self, parent):
        tb.Label(parent, text="Product Entry", font=("Inter", 16, "bold"), bootstyle="primary").pack(anchor="w")

        form = tb.Frame(parent, bootstyle="light", padding=(18, 18, 18, 18))
        form.pack(fill="x", pady=12)

        tb.Label(form, text="Item Name", bootstyle="secondary").grid(row=0, column=0, sticky="w", pady=6)
        self.item_name = tb.Entry(form, width=36)
        self.item_name.grid(row=0, column=1, padx=10, sticky="ew")

        tb.Label(form, text="Price (PHP)", bootstyle="secondary").grid(row=1, column=0, sticky="w", pady=6)
        self.item_price = tb.Entry(form, width=36)
        self.item_price.grid(row=1, column=1, padx=10, sticky="ew")

        tb.Label(form, text="Qty", bootstyle="secondary").grid(row=2, column=0, sticky="w", pady=6)
        self.item_qty = tb.Entry(form, width=36)
        self.item_qty.grid(row=2, column=1, padx=10, sticky="ew")

        tb.Label(form, text="Customer Type", bootstyle="secondary").grid(row=3, column=0, sticky="w", pady=6)
        self.customer_type = tb.Combobox(form, values=["Regular", "Senior Citizen (SC)", "Person with Disability (PWD)"], state="readonly")
        self.customer_type.set(self.app.customer_type)
        self.customer_type.grid(row=3, column=1, padx=10, sticky="ew")
        self.customer_type.bind("<<ComboboxSelected>>", self.on_customer_type_change)

        tb.Button(form, text="Add Item", bootstyle="success-outline", command=self.add_item).grid(row=4, column=0, columnspan=2, pady=16, sticky="ew")

        self.product_feedback = tb.Label(parent, text="", bootstyle="info", font=("Inter", 10))
        self.product_feedback.pack(anchor="w", pady=4)

        form.columnconfigure(1, weight=1)

    def build_cart_panel(self, parent):
        header = tb.Frame(parent, bootstyle="light")
        header.pack(fill="x", pady=(0, 10))

        tb.Label(header, text="Transaction Cart", font=("Inter", 16, "bold"), bootstyle="primary").pack(side="left")
        tb.Button(header, text="Remove Item", bootstyle="warning-outline", command=self.remove_selected_item).pack(side="right", padx=(0, 8))
        tb.Button(header, text="Clear Cart", bootstyle="danger-outline", command=self.clear_cart).pack(side="right")

        table_card = tb.Frame(parent, bootstyle="light", padding=10)
        table_card.pack(fill="both", expand=True)

        columns = ("item", "price", "qty", "subtotal")
        self.cart_table = tb.Treeview(table_card, columns=columns, show="headings", bootstyle="secondary")
        for col in columns:
            self.cart_table.heading(col, text=col.title())
            self.cart_table.column(col, anchor="center")
        self.cart_table.pack(fill="both", expand=True)

        self.summary_frame = tb.Frame(parent, bootstyle="light", padding=(14, 14, 14, 14))
        self.summary_frame.pack(fill="x", pady=(14, 0))

        self.lbl_subtotal = tb.Label(self.summary_frame, text="Subtotal: ₱0.00", font=("Inter", 12, "bold"), bootstyle="dark")
        self.lbl_subtotal.pack(anchor="w", pady=(0, 4))
        self.lbl_discount = tb.Label(self.summary_frame, text="Discount: ₱0.00", font=("Inter", 12), bootstyle="secondary")
        self.lbl_discount.pack(anchor="w", pady=(0, 4))
        self.lbl_total = tb.Label(self.summary_frame, text="Total Due: ₱0.00", font=("Inter", 14, "bold"), bootstyle="primary")
        self.lbl_total.pack(anchor="w")

    def build_footer(self, parent):
        payment_card = tb.Frame(parent, bootstyle="light", padding=(18, 18, 18, 18))
        payment_card.pack(fill="x", pady=(12, 0))

        tb.Label(payment_card, text="Payment Method", font=("Inter", 12, "bold"), bootstyle="secondary").grid(row=0, column=0, pady=8, sticky="w")
        self.payment_method = tb.Combobox(payment_card, values=["Cash", "GCash", "Maya", "Card"], state="readonly")
        self.payment_method.set("Cash")
        self.payment_method.grid(row=0, column=1, sticky="ew", padx=8)

        tb.Label(payment_card, text="Tendered Amount", font=("Inter", 12, "bold"), bootstyle="secondary").grid(row=1, column=0, pady=8, sticky="w")
        self.tendered = tb.Entry(payment_card)
        self.tendered.grid(row=1, column=1, sticky="ew", padx=8)

        tb.Button(payment_card, text="Complete Sale", bootstyle="success", command=self.complete_sale).grid(row=2, column=0, columnspan=2, pady=16, sticky="ew")
        payment_card.columnconfigure(1, weight=1)

        report_card = tb.Frame(parent, bootstyle="light", padding=(16, 12, 16, 16))
        report_card.pack(fill="both", expand=True, pady=(12, 0))

        tb.Label(report_card, text="Receipt Preview", font=("Inter", 12, "bold"), bootstyle="primary").pack(anchor="w", pady=(0, 8))
        self.report_text = tb.Text(report_card, height=10, bootstyle="light")
        self.report_text.pack(fill="both", expand=True)

    def add_item(self):
        name = self.item_name.get().strip()
        price_text = self.item_price.get().strip()
        qty_text = self.item_qty.get().strip()

        if not name or not price_text or not qty_text:
            self.product_feedback.configure(text="All fields are required.", bootstyle="danger")
            return

        try:
            price = float(price_text)
            qty = int(qty_text)
            if price <= 0 or qty <= 0:
                raise ValueError
        except ValueError:
            self.product_feedback.configure(text="Enter valid numeric price and quantity.", bootstyle="danger")
            return

        self.app.add_cart_item(name, price, qty)
        self.refresh_cart()
        self.product_feedback.configure(text=f"Added {qty} × {name}.", bootstyle="success")
        self.item_name.delete(0, "end")
        self.item_price.delete(0, "end")
        self.item_qty.delete(0, "end")

    def refresh_cart(self):
        for row in self.cart_table.get_children():
            self.cart_table.delete(row)
        for idx, item in enumerate(self.app.cart):
            self.cart_table.insert("", "end", iid=str(idx), values=(item['name'], f"₱{item['price']:.2f}", item['qty'], f"₱{item['subtotal']:.2f}"))
        self.update_totals()

    def update_totals(self):
        self.lbl_subtotal.configure(text=f"Subtotal: ₱{self.app.subtotal():.2f}")
        self.lbl_discount.configure(text=f"Discount: ₱{self.app.discount():.2f}")
        self.lbl_total.configure(text=f"Total Due: ₱{self.app.total_due():.2f}")

    def clear_cart(self):
        self.app.clear_cart()
        self.refresh_cart()
        self.product_feedback.configure(text="Cart cleared.", bootstyle="info")

    def remove_selected_item(self):
        selection = self.cart_table.selection()
        if not selection:
            self.product_feedback.configure(text="Select an item to remove.", bootstyle="warning")
            return

        try:
            index = int(selection[0])
        except ValueError:
            self.product_feedback.configure(text="Unable to remove the selected item.", bootstyle="danger")
            return

        self.app.remove_cart_item(index)
        self.refresh_cart()
        self.product_feedback.configure(text="Item removed from cart.", bootstyle="info")

    def on_customer_type_change(self, event=None):
        self.app.set_customer_type(self.customer_type.get())
        self.refresh_cart()

    def complete_sale(self):
        if not self.app.cart:
            messagebox.showwarning("No Items", "Add items to the cart before completing the sale.")
            return

        tendered_text = self.tendered.get().strip()
        if not tendered_text:
            messagebox.showerror("Invalid Input", "Please enter the tendered amount.")
            return

        try:
            tendered = float(tendered_text)
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid tendered amount.")
            return

        result = self.app.complete_sale(tendered, self.payment_method.get())
        if not result[0]:
            messagebox.showerror("Payment Error", result[1])
            return

        messagebox.showinfo("Sale Complete", result[1])
        self.refresh_cart()
        self.status_lbl.configure(text=self.app.status_text())
        self.tendered.delete(0, "end")
        self.payment_method.set("Cash")
        self.report_text.insert("end", result[2] + "\n\n")
