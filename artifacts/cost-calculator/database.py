import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "costing.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate(conn):
    """Add missing columns to existing tables safely."""
    c = conn.cursor()
    migrations = [
        ("products", "store_id", "INTEGER DEFAULT 1"),
        ("monthly_costs", "store_id", "INTEGER DEFAULT 1"),
        ("stores", "tax_number", "TEXT"),
        ("stores", "city", "TEXT"),
    ]
    for table, col, col_def in migrations:
        try:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")
        except Exception:
            pass
    conn.commit()


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL DEFAULT 'متجري',
            logo_path TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            city TEXT,
            tax_number TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS store_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'admin',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (store_id) REFERENCES stores(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            name TEXT NOT NULL,
            pieces_per_batch INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(store_id, name)
        );

        CREATE TABLE IF NOT EXISTS initial_cost_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            ingredient TEXT NOT NULL,
            size_grams REAL NOT NULL,
            price REAL NOT NULL,
            qty_used REAL NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS initial_cost_meta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL UNIQUE,
            equipment_depreciation_pct REAL DEFAULT 5.0,
            other_costs_pct REAL DEFAULT 5.0,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS monthly_costs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            cost_name TEXT NOT NULL,
            amount REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS packaging_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            total_qty REAL NOT NULL,
            price REAL NOT NULL,
            qty_used REAL NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS pricing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL UNIQUE,
            cost_price REAL DEFAULT 0,
            shipping REAL DEFAULT 0,
            packaging_cost REAL DEFAULT 0,
            monthly_cost REAL DEFAULT 0,
            profit_pct REAL DEFAULT 30,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            invoice_number TEXT,
            supplier_id INTEGER,
            supplier_name TEXT,
            purchase_date TEXT NOT NULL,
            notes TEXT,
            subtotal REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            tax_pct REAL DEFAULT 0,
            total REAL DEFAULT 0,
            invoice_image_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        );

        CREATE TABLE IF NOT EXISTS purchase_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            category TEXT DEFAULT 'عام',
            qty REAL NOT NULL,
            unit TEXT DEFAULT 'كجم',
            unit_price REAL NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (purchase_id) REFERENCES purchases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            product_name TEXT NOT NULL,
            category TEXT DEFAULT 'عام',
            current_stock REAL DEFAULT 0,
            unit TEXT DEFAULT 'كجم',
            min_threshold REAL DEFAULT 0,
            cost_per_unit REAL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(store_id, product_name)
        );

        CREATE TABLE IF NOT EXISTS inventory_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            inventory_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            qty REAL NOT NULL,
            reference_type TEXT,
            reference_id INTEGER,
            notes TEXT,
            movement_date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (inventory_id) REFERENCES inventory(id)
        );

        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            invoice_number TEXT,
            customer_id INTEGER,
            customer_name TEXT,
            sale_date TEXT NOT NULL,
            notes TEXT,
            subtotal REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            tax_pct REAL DEFAULT 0,
            total REAL DEFAULT 0,
            payment_method TEXT DEFAULT 'نقدي',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            qty REAL NOT NULL,
            unit TEXT DEFAULT 'قطعة',
            unit_price REAL NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            invoice_number TEXT,
            invoice_type TEXT NOT NULL DEFAULT 'purchase',
            party_name TEXT,
            invoice_date TEXT NOT NULL,
            items_json TEXT,
            subtotal REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            tax_pct REAL DEFAULT 0,
            total REAL DEFAULT 0,
            image_path TEXT,
            notes TEXT,
            linked_purchase_id INTEGER,
            linked_sale_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    conn.commit()
    _migrate(conn)

    row = conn.execute("SELECT COUNT(*) as cnt FROM stores").fetchone()
    if row["cnt"] == 0:
        conn.execute(
            "INSERT INTO stores (name, email) VALUES (?, ?)",
            ("متجري", "admin@example.com")
        )
        conn.commit()

    conn.close()


def create_store(name, email):
    """Create a brand-new store and return its id."""
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO stores (name, email) VALUES (?, ?)", (name, email)
    )
    store_id = cur.lastrowid
    conn.commit()
    conn.close()
    return store_id


def get_store(store_id=1):
    conn = get_conn()
    row = conn.execute("SELECT * FROM stores WHERE id=?", (store_id,)).fetchone()
    conn.close()
    return dict(row) if row else {}


def save_store(store_id, data):
    conn = get_conn()
    conn.execute("""
        UPDATE stores SET name=?, email=?, phone=?, address=?, city=?, tax_number=?
        WHERE id=?
    """, (data.get("name",""), data.get("email",""), data.get("phone",""),
          data.get("address",""), data.get("city",""), data.get("tax_number",""),
          store_id))
    conn.commit()
    conn.close()


def save_store_logo(store_id, logo_path):
    conn = get_conn()
    conn.execute("UPDATE stores SET logo_path=? WHERE id=?", (logo_path, store_id))
    conn.commit()
    conn.close()


def get_user_by_email(email):
    conn = get_conn()
    row = conn.execute("SELECT * FROM store_users WHERE email=?", (email,)).fetchone()
    conn.close()
    return dict(row) if row else None


def create_user(store_id, email, password_hash, full_name, role="admin"):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO store_users (store_id, email, password_hash, full_name, role) VALUES (?,?,?,?,?)",
            (store_id, email, password_hash, full_name, role)
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "البريد الإلكتروني مسجّل مسبقاً"
    finally:
        conn.close()


def get_users_count():
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as cnt FROM store_users").fetchone()
    conn.close()
    return row["cnt"]


def get_products(store_id=1):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM products WHERE store_id=? ORDER BY name", (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_product(name, pieces_per_batch, store_id=1):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO products (name, pieces_per_batch, store_id) VALUES (?, ?, ?)",
            (name, pieces_per_batch, store_id)
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "اسم المنتج موجود مسبقاً"
    finally:
        conn.close()


def update_product(product_id, name, pieces_per_batch):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE products SET name=?, pieces_per_batch=? WHERE id=?",
            (name, pieces_per_batch, product_id)
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "اسم المنتج موجود مسبقاً"
    finally:
        conn.close()


def delete_product(product_id):
    conn = get_conn()
    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()


def get_initial_cost_items(product_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM initial_cost_items WHERE product_id=? ORDER BY id",
        (product_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_initial_cost_items(product_id, items):
    conn = get_conn()
    conn.execute("DELETE FROM initial_cost_items WHERE product_id=?", (product_id,))
    for item in items:
        conn.execute(
            "INSERT INTO initial_cost_items (product_id, ingredient, size_grams, price, qty_used) VALUES (?,?,?,?,?)",
            (product_id, item["ingredient"], item["size_grams"], item["price"], item["qty_used"])
        )
    conn.commit()
    conn.close()


def get_initial_cost_meta(product_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM initial_cost_meta WHERE product_id=?", (product_id,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"equipment_depreciation_pct": 5.0, "other_costs_pct": 5.0}


def save_initial_cost_meta(product_id, equip_pct, other_pct):
    conn = get_conn()
    conn.execute("""
        INSERT INTO initial_cost_meta (product_id, equipment_depreciation_pct, other_costs_pct)
        VALUES (?,?,?)
        ON CONFLICT(product_id) DO UPDATE SET
            equipment_depreciation_pct=excluded.equipment_depreciation_pct,
            other_costs_pct=excluded.other_costs_pct
    """, (product_id, equip_pct, other_pct))
    conn.commit()
    conn.close()


def get_monthly_costs(store_id=1):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM monthly_costs WHERE store_id=? ORDER BY id", (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_monthly_costs(items, store_id=1):
    conn = get_conn()
    conn.execute("DELETE FROM monthly_costs WHERE store_id=?", (store_id,))
    for item in items:
        conn.execute(
            "INSERT INTO monthly_costs (store_id, cost_name, amount) VALUES (?,?,?)",
            (store_id, item["cost_name"], item["amount"])
        )
    conn.commit()
    conn.close()


def get_packaging_items(product_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM packaging_items WHERE product_id=? ORDER BY id",
        (product_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_packaging_items(product_id, items):
    conn = get_conn()
    conn.execute("DELETE FROM packaging_items WHERE product_id=?", (product_id,))
    for item in items:
        conn.execute(
            "INSERT INTO packaging_items (product_id, item_name, total_qty, price, qty_used) VALUES (?,?,?,?,?)",
            (product_id, item["item_name"], item["total_qty"], item["price"], item["qty_used"])
        )
    conn.commit()
    conn.close()


def get_pricing(product_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM pricing WHERE product_id=?", (product_id,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"cost_price": 0, "shipping": 0, "packaging_cost": 0, "monthly_cost": 0, "profit_pct": 30}


def save_pricing(product_id, cost_price, shipping, packaging_cost, monthly_cost, profit_pct):
    conn = get_conn()
    conn.execute("""
        INSERT INTO pricing (product_id, cost_price, shipping, packaging_cost, monthly_cost, profit_pct)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(product_id) DO UPDATE SET
            cost_price=excluded.cost_price,
            shipping=excluded.shipping,
            packaging_cost=excluded.packaging_cost,
            monthly_cost=excluded.monthly_cost,
            profit_pct=excluded.profit_pct
    """, (product_id, cost_price, shipping, packaging_cost, monthly_cost, profit_pct))
    conn.commit()
    conn.close()


def get_all_pricing_summary(store_id=1):
    conn = get_conn()
    rows = conn.execute("""
        SELECT p.name AS product_name,
               pr.cost_price, pr.shipping, pr.packaging_cost, pr.monthly_cost, pr.profit_pct
        FROM products p
        LEFT JOIN pricing pr ON p.id = pr.product_id
        WHERE p.store_id=?
        ORDER BY p.name
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Suppliers ────────────────────────────────────────────
def get_suppliers(store_id=1):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM suppliers WHERE store_id=? ORDER BY name", (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_supplier(store_id, name, phone="", email="", address="", notes=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO suppliers (store_id, name, phone, email, address, notes) VALUES (?,?,?,?,?,?)",
        (store_id, name, phone, email, address, notes)
    )
    conn.commit()
    conn.close()


# ─── Purchases ────────────────────────────────────────────
def get_purchases(store_id=1):
    conn = get_conn()
    rows = conn.execute("""
        SELECT p.*, s.name as supplier_full_name
        FROM purchases p
        LEFT JOIN suppliers s ON p.supplier_id = s.id
        WHERE p.store_id=?
        ORDER BY p.purchase_date DESC, p.id DESC
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_purchase(store_id, invoice_number, supplier_id, supplier_name, purchase_date, notes, items, discount=0, tax_pct=0, invoice_image_path=None):
    conn = get_conn()
    subtotal = sum(i["qty"] * i["unit_price"] for i in items)
    tax_amount = (subtotal - discount) * tax_pct / 100
    total = subtotal - discount + tax_amount

    cur = conn.execute(
        """INSERT INTO purchases (store_id, invoice_number, supplier_id, supplier_name,
           purchase_date, notes, subtotal, discount, tax_pct, total, invoice_image_path)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (store_id, invoice_number, supplier_id or None, supplier_name,
         purchase_date, notes, subtotal, discount, tax_pct, total, invoice_image_path)
    )
    purchase_id = cur.lastrowid

    for item in items:
        item_total = item["qty"] * item["unit_price"]
        conn.execute(
            "INSERT INTO purchase_items (purchase_id, product_name, category, qty, unit, unit_price, total) VALUES (?,?,?,?,?,?,?)",
            (purchase_id, item["product_name"], item.get("category","عام"),
             item["qty"], item.get("unit","كجم"), item["unit_price"], item_total)
        )
        _update_inventory(conn, store_id, item["product_name"], item.get("category","عام"),
                          item["qty"], item.get("unit","كجم"),
                          item["unit_price"], "شراء", "purchase", purchase_id, purchase_date)

    conn.commit()
    conn.close()
    return purchase_id


def get_purchase_items(purchase_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM purchase_items WHERE purchase_id=? ORDER BY id", (purchase_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_purchase(purchase_id, store_id=1):
    conn = get_conn()
    items = conn.execute("SELECT * FROM purchase_items WHERE purchase_id=?", (purchase_id,)).fetchall()
    purchase = conn.execute("SELECT * FROM purchases WHERE id=?", (purchase_id,)).fetchone()
    if purchase:
        for item in items:
            _update_inventory(conn, store_id, item["product_name"], item["category"],
                              -item["qty"], item["unit"], item["unit_price"],
                              "إلغاء شراء", "purchase_delete", purchase_id,
                              dict(purchase)["purchase_date"])
    conn.execute("DELETE FROM purchases WHERE id=? AND store_id=?", (purchase_id, store_id))
    conn.commit()
    conn.close()


# ─── Inventory ─────────────────────────────────────────────
def _update_inventory(conn, store_id, product_name, category, qty_delta, unit, cost_per_unit, notes, ref_type, ref_id, movement_date):
    row = conn.execute(
        "SELECT * FROM inventory WHERE store_id=? AND product_name=?",
        (store_id, product_name)
    ).fetchone()
    if row:
        new_stock = row["current_stock"] + qty_delta
        new_cost = cost_per_unit if qty_delta > 0 else row["cost_per_unit"]
        conn.execute(
            "UPDATE inventory SET current_stock=?, cost_per_unit=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (new_stock, new_cost, row["id"])
        )
        inv_id = row["id"]
    else:
        cur = conn.execute(
            "INSERT INTO inventory (store_id, product_name, category, current_stock, unit, cost_per_unit) VALUES (?,?,?,?,?,?)",
            (store_id, product_name, category, max(0, qty_delta), unit, cost_per_unit)
        )
        inv_id = cur.lastrowid

    conn.execute(
        """INSERT INTO inventory_movements (store_id, inventory_id, movement_type, qty,
           reference_type, reference_id, notes, movement_date)
           VALUES (?,?,?,?,?,?,?,?)""",
        (store_id, inv_id, "in" if qty_delta > 0 else "out",
         abs(qty_delta), ref_type, ref_id, notes, movement_date)
    )


def get_inventory(store_id=1):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM inventory WHERE store_id=?
        ORDER BY category, product_name
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_inventory_item(item_id, product_name, category, current_stock, unit, min_threshold, cost_per_unit):
    conn = get_conn()
    conn.execute("""
        UPDATE inventory SET product_name=?, category=?, current_stock=?,
        unit=?, min_threshold=?, cost_per_unit=?, updated_at=CURRENT_TIMESTAMP
        WHERE id=?
    """, (product_name, category, current_stock, unit, min_threshold, cost_per_unit, item_id))
    conn.commit()
    conn.close()


def add_inventory_item(store_id, product_name, category, current_stock, unit, min_threshold, cost_per_unit):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO inventory (store_id, product_name, category, current_stock, unit, min_threshold, cost_per_unit) VALUES (?,?,?,?,?,?,?)",
            (store_id, product_name, category, current_stock, unit, min_threshold, cost_per_unit)
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "هذا الصنف موجود مسبقاً"
    finally:
        conn.close()


def get_inventory_movements(store_id=1, inventory_id=None, limit=100):
    conn = get_conn()
    if inventory_id:
        rows = conn.execute("""
            SELECT m.*, i.product_name, i.unit
            FROM inventory_movements m
            JOIN inventory i ON m.inventory_id = i.id
            WHERE m.store_id=? AND m.inventory_id=?
            ORDER BY m.created_at DESC LIMIT ?
        """, (store_id, inventory_id, limit)).fetchall()
    else:
        rows = conn.execute("""
            SELECT m.*, i.product_name, i.unit
            FROM inventory_movements m
            JOIN inventory i ON m.inventory_id = i.id
            WHERE m.store_id=?
            ORDER BY m.created_at DESC LIMIT ?
        """, (store_id, limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Customers ────────────────────────────────────────────
def get_customers(store_id=1):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM customers WHERE store_id=? ORDER BY name", (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_customer(store_id, name, phone="", email="", address="", notes=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO customers (store_id, name, phone, email, address, notes) VALUES (?,?,?,?,?,?)",
        (store_id, name, phone, email, address, notes)
    )
    conn.commit()
    conn.close()


# ─── Sales ────────────────────────────────────────────────
def get_sales(store_id=1):
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.*, c.name as customer_full_name
        FROM sales s
        LEFT JOIN customers c ON s.customer_id = c.id
        WHERE s.store_id=?
        ORDER BY s.sale_date DESC, s.id DESC
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_sale(store_id, invoice_number, customer_id, customer_name, sale_date, notes, items, discount=0, tax_pct=0, payment_method="نقدي"):
    conn = get_conn()
    subtotal = sum(i["qty"] * i["unit_price"] for i in items)
    tax_amount = (subtotal - discount) * tax_pct / 100
    total = subtotal - discount + tax_amount

    cur = conn.execute(
        """INSERT INTO sales (store_id, invoice_number, customer_id, customer_name,
           sale_date, notes, subtotal, discount, tax_pct, total, payment_method)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (store_id, invoice_number, customer_id or None, customer_name,
         sale_date, notes, subtotal, discount, tax_pct, total, payment_method)
    )
    sale_id = cur.lastrowid

    for item in items:
        item_total = item["qty"] * item["unit_price"]
        conn.execute(
            "INSERT INTO sale_items (sale_id, product_name, qty, unit, unit_price, total) VALUES (?,?,?,?,?,?)",
            (sale_id, item["product_name"], item["qty"],
             item.get("unit","قطعة"), item["unit_price"], item_total)
        )
        _update_inventory(conn, store_id, item["product_name"], "منتجات",
                          -item["qty"], item.get("unit","قطعة"),
                          item["unit_price"], "بيع", "sale", sale_id, sale_date)

    conn.commit()
    conn.close()
    return sale_id


def get_sale_items(sale_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM sale_items WHERE sale_id=? ORDER BY id", (sale_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_sale(sale_id, store_id=1):
    conn = get_conn()
    items = conn.execute("SELECT * FROM sale_items WHERE sale_id=?", (sale_id,)).fetchall()
    sale = conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()
    if sale:
        for item in items:
            _update_inventory(conn, store_id, item["product_name"], "منتجات",
                              item["qty"], item.get("unit","قطعة"),
                              item["unit_price"], "إلغاء بيع", "sale_delete", sale_id,
                              dict(sale)["sale_date"])
    conn.execute("DELETE FROM sales WHERE id=? AND store_id=?", (sale_id, store_id))
    conn.commit()
    conn.close()


# ─── Invoices ─────────────────────────────────────────────
def get_invoices(store_id=1):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM invoices WHERE store_id=?
        ORDER BY invoice_date DESC, id DESC
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_invoice(store_id, invoice_number, invoice_type, party_name, invoice_date,
                items_json, subtotal, discount, tax_pct, total, image_path, notes,
                linked_purchase_id=None, linked_sale_id=None):
    conn = get_conn()
    conn.execute("""
        INSERT INTO invoices (store_id, invoice_number, invoice_type, party_name, invoice_date,
            items_json, subtotal, discount, tax_pct, total, image_path, notes,
            linked_purchase_id, linked_sale_id)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (store_id, invoice_number, invoice_type, party_name, invoice_date,
          items_json, subtotal, discount, tax_pct, total, image_path, notes,
          linked_purchase_id, linked_sale_id))
    conn.commit()
    conn.close()


def delete_invoice(invoice_id, store_id=1):
    conn = get_conn()
    conn.execute("DELETE FROM invoices WHERE id=? AND store_id=?", (invoice_id, store_id))
    conn.commit()
    conn.close()


# ─── Dashboard stats ──────────────────────────────────────
def get_dashboard_stats(store_id=1):
    conn = get_conn()
    purchases_total = conn.execute(
        "SELECT COALESCE(SUM(total),0) as t FROM purchases WHERE store_id=?", (store_id,)
    ).fetchone()["t"]
    sales_total = conn.execute(
        "SELECT COALESCE(SUM(total),0) as t FROM sales WHERE store_id=?", (store_id,)
    ).fetchone()["t"]
    inventory_count = conn.execute(
        "SELECT COUNT(*) as c FROM inventory WHERE store_id=?", (store_id,)
    ).fetchone()["c"]
    low_stock = conn.execute(
        "SELECT COUNT(*) as c FROM inventory WHERE store_id=? AND current_stock <= min_threshold AND min_threshold > 0",
        (store_id,)
    ).fetchone()["c"]
    products_count = conn.execute(
        "SELECT COUNT(*) as c FROM products WHERE store_id=?", (store_id,)
    ).fetchone()["c"]
    conn.close()
    return {
        "purchases_total": purchases_total,
        "sales_total": sales_total,
        "profit": sales_total - purchases_total,
        "inventory_count": inventory_count,
        "low_stock": low_stock,
        "products_count": products_count,
    }
