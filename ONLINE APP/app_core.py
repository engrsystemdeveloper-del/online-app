import datetime


class POSCore:
    def __init__(self):
        self.cashier_name = "J. Dela Cruz"
        self.cash_float = 1500.00
        self.customer_type = "Regular"
        self.cart = []

    def add_cart_item(self, name, price, qty):
        subtotal = price * qty
        self.cart.append({"name": name, "price": price, "qty": qty, "subtotal": subtotal})

    def subtotal(self):
        return sum(item["subtotal"] for item in self.cart)

    def discount(self):
        if self.customer_type in ["Senior Citizen (SC)", "Person with Disability (PWD)"]:
            return round(self.subtotal() * 0.20, 2)
        return 0.0

    def total_due(self):
        return round(self.subtotal() - self.discount(), 2)

    def clear_cart(self):
        self.cart = []

    def remove_cart_item(self, index):
        if 0 <= index < len(self.cart):
            self.cart.pop(index)

    def set_customer_type(self, customer_type):
        self.customer_type = customer_type

    def complete_sale(self, tendered, payment_method):
        total = self.total_due()
        if tendered < total:
            return False, "Tendered amount is less than total due.", None

        change = round(tendered - total, 2)
        receipt = self.generate_receipt(payment_method, tendered, change)
        self.cash_float += total
        self.clear_cart()
        return True, f"Payment accepted. Change due: ₱{change:.2f}", receipt

    def generate_receipt(self, payment_method, tendered, change):
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = ["=== SOUTHSTAR POS RECEIPT ===", f"Cashier: {self.cashier_name}", f"Time: {now}", "", "Items:"]
        for item in self.cart:
            lines.append(f"  {item['qty']} x {item['name']} @ ₱{item['price']:.2f} = ₱{item['subtotal']:.2f}")
        lines.append("")
        lines.append(f"Subtotal: ₱{self.subtotal():.2f}")
        lines.append(f"Discount: ₱{self.discount():.2f}")
        lines.append(f"Total Due: ₱{self.total_due():.2f}")
        lines.append(f"Payment: {payment_method}")
        lines.append(f"Tendered: ₱{tendered:.2f}")
        lines.append(f"Change: ₱{change:.2f}")
        lines.append("=============================")
        return "\n".join(lines)

    def status_text(self):
        return f"Cashier: {self.cashier_name} | Float: ₱{self.cash_float:.2f}"
