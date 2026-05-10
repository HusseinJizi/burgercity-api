# Generator für synthetische Bestelldaten.
# Bildet realistische Berliner Filial-Patterns nach (Öffnungszeiten,
# Lateneight/Business/Premium-Vibes, Einkommensindex, Kampagnen-Boosts).
# Wird genutzt, solange echte POS-Daten noch nicht verfügbar sind.

import sqlite3
import random
import time
import uuid
from datetime import datetime, timedelta

# --- KONFIGURATION ---
DB_NAME = '/root/Joshua/burgercity_data.db'

# Marketingkampagnen
CAMPAIGNS = [
    ("2025-10-25", "2025-10-31", 1.15),
    ("2026-01-01", "2026-01-07", 1.23)
]

STORES = [
    {"id": 1, "name": "Frankfurter Allee 255", "district": "Lichtenberg", "postal_code": 10365, "incomeIndex": 0.92, "vibe": "residential", "hours": {0: ["11:00", "22:00"], 1: ["11:00", "22:00"], 2: ["11:00", "22:00"], 3: ["11:00", "22:00"], 4: ["11:00", "23:00"], 5: ["11:00", "23:00"], 6: ["11:00", "22:00"]}},
    {"id": 2, "name": "Scharnweberstr. 83", "district": "Reinickendorf", "postal_code": 13405, "incomeIndex": 0.95, "vibe": "lateNight", "hours": {0: ["10:30", "01:30"], 1: ["10:30", "01:30"], 2: ["10:30", "01:30"], 3: ["10:30", "02:30"], 4: ["10:30", "02:30"], 5: ["10:30", "02:30"], 6: ["10:30", "00:00"]}},
    {"id": 3, "name": "Großbeerenstr. 35", "district": "Kreuzberg", "postal_code": 10965, "incomeIndex": 1.0, "vibe": "lateNight", "hours": {0: ["10:30", "02:00"], 1: ["10:30", "02:00"], 2: ["10:30", "02:00"], 3: ["10:30", "03:00"], 4: ["10:30", "03:00"], 5: ["10:30", "03:00"], 6: ["10:30", "02:00"]}},
    {"id": 4, "name": "Brunsbütteler Damm 263", "district": "Spandau", "postal_code": 13591, "incomeIndex": 0.9, "vibe": "residential", "hours": {0: ["11:00", "00:00"], 1: ["11:00", "00:00"], 2: ["11:00", "00:00"], 3: ["11:00", "00:00"], 4: ["11:00", "01:00"], 5: ["11:00", "01:00"], 6: ["11:00", "00:00"]}},
    {"id": 5, "name": "Nonnendammallee 84", "district": "Spandau", "postal_code": 13629, "incomeIndex": 0.9, "vibe": "lateNight", "hours": {0: ["11:00", "01:00"], 1: ["11:00", "01:00"], 2: ["11:00", "01:00"], 3: ["11:00", "01:00"], 4: ["11:00", "03:00"], 5: ["12:00", "03:00"], 6: ["12:00", "01:00"]}},
    {"id": 6, "name": "Potsdamerstr. 129", "district": "Mitte", "postal_code": 10783, "incomeIndex": 1.2, "vibe": "business", "hours": {0: ["11:00", "22:00"], 1: ["11:00", "22:00"], 2: ["11:00", "22:00"], 3: ["11:00", "22:00"], 4: ["11:00", "23:00"], 5: ["11:00", "23:00"], 6: ["11:00", "22:00"]}},
    {"id": 7, "name": "Waldseeweg 31", "district": "Marzahn", "postal_code": 13467, "incomeIndex": 0.9, "vibe": "residential", "hours": {0: ["11:00", "22:00"], 1: ["11:00", "22:00"], 2: ["11:00", "22:00"], 3: ["11:00", "22:00"], 4: ["11:00", "23:00"], 5: ["11:00", "23:00"], 6: ["11:00", "22:00"]}},
    {"id": 8, "name": "Bornholmer Str. 93", "district": "Prenzlauer Berg", "postal_code": 10439, "incomeIndex": 1.08, "vibe": "lateNight", "hours": {0: ["11:00", "03:00"], 1: ["11:00", "03:00"], 2: ["11:00", "03:00"], 3: ["11:00", "03:00"], 4: ["11:00", "03:00"], 5: ["11:00", "03:00"], 6: ["11:00", "03:00"]}},
    {"id": 9, "name": "Friedrichshagener 1B", "district": "Köpenick", "postal_code": 12555, "incomeIndex": 0.96, "vibe": "lateNight", "hours": {0: ["11:00", "02:00"], 1: ["11:00", "02:00"], 2: ["11:00", "02:00"], 3: ["11:00", "03:00"], 4: ["11:00", "03:00"], 5: ["11:00", "03:00"], 6: ["11:00", "03:00"]}},
    {"id": 10, "name": "Neuendorferstr. 51", "district": "Spandau", "postal_code": 13585, "incomeIndex": 0.9, "vibe": "residential", "hours": {0: ["11:00", "00:00"], 1: ["11:00", "00:00"], 2: ["11:00", "00:00"], 3: ["11:00", "00:00"], 4: ["11:00", "01:00"], 5: ["11:00", "01:00"], 6: ["11:00", "00:00"]}},
    {"id": 11, "name": "Flughafenstr. 31", "district": "Neukölln", "postal_code": 12053, "incomeIndex": 0.88, "vibe": "lateNight", "hours": {0: ["11:00", "02:00"], 1: ["11:00", "02:00"], 2: ["11:00", "02:00"], 3: ["11:00", "02:00"], 4: ["11:00", "04:00"], 5: ["11:00", "04:00"], 6: ["11:00", "02:00"]}},
    {"id": 12, "name": "Kurfürstendamm 71", "district": "Charlottenburg", "postal_code": 10709, "incomeIndex": 1.3, "vibe": "premium", "hours": {0: ["10:00", "24:00"], 1: ["10:00", "24:00"], 2: ["10:00", "24:00"], 3: ["10:00", "24:00"], 4: ["10:00", "24:00"], 5: ["10:00", "24:00"], 6: ["10:00", "24:00"]}},
    {"id": 13, "name": "Heinrich-Mann-Allee 7", "district": "Potsdam", "postal_code": 14473, "incomeIndex": 1.04, "vibe": "business", "hours": {0: ["11:00", "24:00"], 1: ["11:00", "24:00"], 2: ["11:00", "24:00"], 3: ["11:00", "24:00"], 4: ["11:00", "01:00"], 5: ["11:00", "01:00"], 6: ["11:00", "24:00"]}},
    {"id": 14, "name": "Oberfeldstraße 10a", "district": "Biesdorf", "postal_code": 12683, "incomeIndex": 0.92, "vibe": "lateNight", "hours": {0: ["11:00", "02:00"], 1: ["11:00", "02:00"], 2: ["11:00", "02:00"], 3: ["11:00", "03:00"], 4: ["11:00", "03:00"], 5: ["11:00", "03:00"], 6: ["11:00", "02:00"]}},
    {"id": 15, "name": "Schlesische Str. 18", "district": "Kreuzberg", "postal_code": 10997, "incomeIndex": 1.02, "vibe": "lateNight", "hours": {0: ["11:00", "24:00"], 1: ["11:00", "24:00"], 2: ["11:00", "24:00"], 3: ["11:00", "24:00"], 4: ["11:00", "02:00"], 5: ["11:00", "02:00"], 6: ["11:00", "24:00"]}},
    {"id": 16, "name": "Janusz-Korczak-Straße 31c", "district": "Hellersdorf", "postal_code": 12627, "incomeIndex": 0.9, "vibe": "lateNight", "hours": {0: ["10:00", "02:00"], 1: ["10:00", "02:00"], 2: ["10:00", "02:00"], 3: ["10:00", "02:00"], 4: ["10:00", "02:00"], 5: ["10:00", "02:00"], 6: ["10:00", "02:00"]}},
    {"id": 17, "name": "Berliner Straße 8a", "district": "Umland", "postal_code": 14612, "incomeIndex": 1.0, "vibe": "residential", "hours": {0: ["11:00", "22:45"], 1: ["11:00", "22:45"], 2: ["11:00", "22:45"], 3: ["11:00", "22:45"], 4: ["11:00", "22:45"], 5: ["12:00", "22:45"], 6: ["12:00", "22:45"]}}
]

PRODUCTS = [
    {"id": 1, "name": "Lieferando Box (Family)", "category": "Menu", "basePrice": 34.90, "weight": 2}, 
    {"id": 2, "name": "Hamburger Menü", "category": "Menu", "basePrice": 17.90, "weight": 15},
    {"id": 3, "name": "Classic Cheese Burger Menü", "category": "Menu", "basePrice": 18.90, "weight": 25}, 
    {"id": 4, "name": "Germans Best Burger Menü", "category": "Menu", "basePrice": 19.50, "weight": 8},
    {"id": 5, "name": "Mamas Lieblings Burger Menü", "category": "Menu", "basePrice": 19.90, "weight": 10},
    {"id": 6, "name": "1001 Nacht Burger Menü (Sucuk)", "category": "Menu", "basePrice": 20.50, "weight": 8},
    {"id": 7, "name": "Tex Mex Burger Menü", "category": "Menu", "basePrice": 19.50, "weight": 12},
    {"id": 8, "name": "Chicago Burger Menü", "category": "Menu", "basePrice": 20.50, "weight": 10},
    {"id": 9, "name": "Burger in Blau Menü (Blauschimmel)", "category": "Menu", "basePrice": 20.50, "weight": 4}, 
    {"id": 10, "name": "Türkisch Deluxe Burger Menü", "category": "Menu", "basePrice": 20.90, "weight": 5},
    {"id": 11, "name": "Crispy Burger Menü", "category": "Menu", "basePrice": 18.90, "weight": 18},
    {"id": 12, "name": "Chicken Nugget Menü", "category": "Menu", "basePrice": 14.10, "weight": 10},
    {"id": 13, "name": "Hamburger", "category": "Burger", "basePrice": 9.90, "weight": 30},
    {"id": 14, "name": "Classic Cheese Burger", "category": "Burger", "basePrice": 10.90, "weight": 50}, 
    {"id": 15, "name": "Germans Best Burger", "category": "Burger", "basePrice": 11.50, "weight": 15},
    {"id": 16, "name": "Mamas Lieblings Burger", "category": "Burger", "basePrice": 11.90, "weight": 18},
    {"id": 17, "name": "1001 Nacht Burger", "category": "Burger", "basePrice": 12.50, "weight": 12},
    {"id": 18, "name": "Tex Mex Burger", "category": "Burger", "basePrice": 11.50, "weight": 20},
    {"id": 19, "name": "Chicago Burger", "category": "Burger", "basePrice": 12.50, "weight": 15},
    {"id": 20, "name": "Burger in Blau", "category": "Burger", "basePrice": 12.50, "weight": 5},
    {"id": 21, "name": "Türkisch Deluxe Burger", "category": "Burger", "basePrice": 12.90, "weight": 8},
    {"id": 22, "name": "Crispy Chicken Burger", "category": "Burger", "basePrice": 10.90, "weight": 35},
    {"id": 23, "name": "Pommes frites", "category": "Side", "basePrice": 4.50, "weight": 60}, 
    {"id": 24, "name": "Sweet Potato Fries", "category": "Side", "basePrice": 5.50, "weight": 25},
    {"id": 25, "name": "Chili Cheese Nuggets (4er)", "category": "Side", "basePrice": 4.50, "weight": 15},
    {"id": 26, "name": "Chicken Nuggets (6er)", "category": "Side", "basePrice": 5.50, "weight": 20},
    {"id": 27, "name": "Mozzarella Sticks (4er)", "category": "Side", "basePrice": 5.00, "weight": 12},
    {"id": 28, "name": "Zwiebelringe (6er)", "category": "Side", "basePrice": 4.50, "weight": 10},
    {"id": 29, "name": "Side Salad", "category": "Side", "basePrice": 5.50, "weight": 5},
    {"id": 30, "name": "Chicken Salad", "category": "Side", "basePrice": 9.50, "weight": 3},
    {"id": 31, "name": "Ketchup", "category": "Dip", "basePrice": 0.80, "weight": 40},
    {"id": 32, "name": "Mayonnaise", "category": "Dip", "basePrice": 0.80, "weight": 40},
    {"id": 33, "name": "Hausgemachtes Dressing", "category": "Dip", "basePrice": 1.50, "weight": 20},
    {"id": 34, "name": "Barbequesauce", "category": "Dip", "basePrice": 1.00, "weight": 15},
    {"id": 35, "name": "Coca-Cola 0.33l", "category": "Drink", "basePrice": 2.50, "weight": 45},
    {"id": 36, "name": "Coca-Cola Zero 0.33l", "category": "Drink", "basePrice": 2.50, "weight": 35},
    {"id": 37, "name": "Fanta 0.33l", "category": "Drink", "basePrice": 2.50, "weight": 20},
    {"id": 38, "name": "Sprite 0.33l", "category": "Drink", "basePrice": 2.50, "weight": 15},
    {"id": 39, "name": "Ayran 0.25l", "category": "Drink", "basePrice": 1.50, "weight": 25},
    {"id": 40, "name": "Wasser (still) 0.5l", "category": "Drink", "basePrice": 2.00, "weight": 10}
]
PRODUCT_WEIGHTS = [p["weight"] for p in PRODUCTS]

# --- DATENBANK & SCHEMA (3NF) ---

def setup_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Stores Tabelle MIT income_index für die SQL-Live-Berechnung
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            store_id INTEGER PRIMARY KEY,
            name TEXT, district TEXT, postal_code INTEGER, income_index REAL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            name TEXT, category TEXT, base_price REAL
        )
    """)
    # Users Tabelle OHNE Frequenz (rein deterministisch)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            preferred_store_id INTEGER,
            FOREIGN KEY (preferred_store_id) REFERENCES stores(store_id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            user_id TEXT, store_id INTEGER, datetime TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (store_id) REFERENCES stores(store_id)
        )
    """)
    # Order-Items OHNE unit_price (streng 3NF)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT, product_id INTEGER, qty INTEGER,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)
    
    cursor.execute("SELECT COUNT(*) FROM stores")
    if cursor.fetchone()[0] == 0:
        store_data = [(s['id'], s['name'], s['district'], s['postal_code'], s['incomeIndex']) for s in STORES]
        cursor.executemany("INSERT INTO stores VALUES (?,?,?,?,?)", store_data)
        
        prod_data = [(p['id'], p['name'], p['category'], p['basePrice']) for p in PRODUCTS]
        cursor.executemany("INSERT INTO products VALUES (?,?,?,?)", prod_data)
        
        user_data = []
        for i in range(1, 80001):
            uid = f"U{i:06d}"
            fav_store = random.choice(STORES)['id']
            user_data.append((uid, fav_store))
        cursor.executemany("INSERT INTO users VALUES (?,?)", user_data)
        
    conn.commit()
    conn.close()

# --- HILFSFUNKTIONEN ---

def get_user_freq(user_id):
    """Berechnet die Frequenz deterministisch aus der User-ID."""
    val = int(user_id[1:]) % 100
    if val < 1: return "company"      # Nur 1% Firmen
    elif val < 5: return "heavy"      # Nur 4% Stammkunden
    elif val < 20: return "normal"    # 15% Normale Kunden
    else: return "rare"               # Ganze 80% sind Eintagsfliegen / Touristen!

def get_users_by_store():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, preferred_store_id FROM users")
    all_users = cursor.fetchall()
    conn.close()
    
    users_dict = {s['id']: [] for s in STORES}
    for u in all_users:
        uid = u[0]
        store_id = u[1]
        freq = get_user_freq(uid)
        
        # --- DAS NEUE LOTTO-SYSTEM FÜR MAXIMALEN REALISMUS ---
        weight = 1                         # 80% der Leute haben nur 1 Los im Topf (bestellen 0 bis 1 Mal)
        if freq == "company": weight = 30  # Firmen bestellen massiv oft
        elif freq == "heavy": weight = 15  # Stammkunden bestellen sehr oft
        elif freq == "normal": weight = 4  # Normale Kunden bestellen ca. 2-3 Mal
        
        for _ in range(weight):
            users_dict[store_id].append({"id": uid, "freq": freq})
            
    return users_dict

def get_basket_size(user):
    r = random.random()
    if user["freq"] == "company":
        return random.randint(5, 8) # Firmen bestellen jetzt 5-8 Artikel (statt bis zu 15)
    
    # 90% der Bestellungen sind klein (1 bis 3 Artikel -> typischerweise unter 35 Euro)
    if r < 0.90: return random.randint(1, 3)   
    # 8% sind mittlere Bestellungen (4 bis 5 Artikel -> ca. 40-60 Euro)
    elif r < 0.98: return random.randint(4, 5) 
    # Nur 2% sind Ausreißer (6 bis 7 Artikel -> über 60 Euro)
    else: return random.randint(6, 7)       

def is_store_open(store, check_dt):
    weekday = check_dt.weekday()
    hours = store['hours'].get(weekday)
    if not hours: return False
    
    current_min = check_dt.hour * 60 + check_dt.minute
    oh, om = map(int, hours[0].split(':'))
    ch, cm = map(int, hours[1].split(':'))
    open_min = oh * 60 + om
    close_min = 24 * 60 if hours[1] == "24:00" else ch * 60 + cm
    
    if close_min <= open_min: 
        if current_min >= open_min or current_min < close_min: return True
    else:
        if open_min <= current_min < close_min: return True
            
    yesterday_weekday = (weekday - 1) % 7
    y_hours = store['hours'].get(yesterday_weekday)
    if y_hours:
        y_oh, y_om = map(int, y_hours[0].split(':'))
        y_ch, y_cm = map(int, y_hours[1].split(':'))
        if y_ch * 60 + y_cm <= y_oh * 60 + y_om: 
            y_close_min = y_ch * 60 + y_cm
            if current_min < y_close_min: return True
    return False

def get_campaign_factor(date_str):
    for start, end, multiplier in CAMPAIGNS:
        if start <= date_str <= end:
            return multiplier
    return 1.0

def get_random_order_time(store, base_date):
    weekday = base_date.weekday()
    hours = store['hours'].get(weekday)
    if not hours: return base_date.replace(hour=12, minute=0, second=0)

    open_str, close_str = hours
    oh, om = map(int, open_str.split(':'))
    ch, cm = map(int, close_str.split(':'))
    
    open_min = oh * 60 + om
    close_min = 24 * 60 if close_str == "24:00" else ch * 60 + cm
    
    if close_min <= open_min:
        close_min += 24 * 60

    rand_min = random.randint(open_min, close_min - 1)
    days_offset = rand_min // (24 * 60)
    mins_of_day = rand_min % (24 * 60)
    
    final_time = base_date.replace(hour=mins_of_day // 60, minute=mins_of_day % 60, second=random.randint(0, 59))
    final_time += timedelta(days=days_offset)
    return final_time

def generate_order_bundle(users_dict, specific_dt=None, store=None):
    if not store: store = random.choice(STORES)
    store_users = users_dict[store['id']]
    user = random.choice(store_users) 
    
    # UUID statt randint für garantierte Einzigartigkeit
    order_id = f"O-{uuid.uuid4().hex[:12].upper()}" 
    
    if specific_dt:
        dt = get_random_order_time(store, specific_dt)
        if dt > datetime.now(): return None, []
    else:
        dt = datetime.now()
        
    dt_str = dt.strftime("%Y-%m-%dT%H:%M:%S")
    items_count = get_basket_size(user)
    
    order_head = (order_id, user["id"], store['id'], dt_str)
    
    order_items = []
    for _ in range(items_count):
        prod = random.choices(PRODUCTS, weights=PRODUCT_WEIGHTS, k=1)[0]
        
        if user["freq"] == "company":
            qty = random.randint(1, 5) 
        else:
            qty = random.choices([1, 2, 3], weights=[85, 10, 5])[0] 
            if prod['category'] == 'Dip' and qty == 1:
                qty = random.randint(1, 3)
            
        # Speichert in order_items nur (order_id, product_id, qty) - Preis entfällt!
        order_items.append((order_id, prod['id'], qty))
        
    return order_head, order_items

# --- HISTORIE & LIVE-FEEDER ---

def backfill_history():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM orders")
    if cursor.fetchone()[0] > 0:
        print("💡 Datenbank ist bereits befüllt. Überspringe Historie.")
        conn.close()
        return

    print("⏳ Generiere relationale (3NF) Historie für 2 Jahre... (Das dauert einen Moment)")
    start_date = datetime.now() - timedelta(days=730)
    users_dict = get_users_by_store()
    
    all_order_heads = []
    all_order_items = []
    
    for day in range(731):
        current_date = start_date + timedelta(days=day)
        date_string = current_date.strftime("%Y-%m-%d")
        month = current_date.month
        weekday = current_date.weekday()
        
        progress = day / 730
        growth_factor = 0.95 + (0.10 * progress) 
        campaign_factor = get_campaign_factor(date_string)
        
        season_factor = 1.0
        if month in [11, 12]: season_factor = 1.15 
        if month == 1: season_factor = 0.85        
        if month in [7, 8]: season_factor = 0.95   
        
        for store in STORES:
            store_factor = 1.0
            if store['vibe'] == "lateNight" and weekday in [4, 5]: store_factor = 1.3 
            if store['vibe'] == "business" and weekday < 5: store_factor = 1.2        
            if store['vibe'] == "residential" and weekday == 6: store_factor = 1.2    
            
            # Basis-Bestellungen auf 7.5 gesenkt, um ~2 Mio. € Jahresumsatz zu erzielen
            daily_orders_float = 7.0 * growth_factor * season_factor * store_factor * campaign_factor
            daily_orders = int(daily_orders_float) + random.randint(-2, 3)
            
            for _ in range(max(1, daily_orders)):
                head, items = generate_order_bundle(users_dict, specific_dt=current_date, store=store)
                if head:
                    all_order_heads.append(head)
                    all_order_items.extend(items)
        
        if day % 30 == 0 and day > 0:
            print(f"   ... Tag {day}/730 verarbeitet")
            cursor.executemany("INSERT INTO orders (order_id, user_id, store_id, datetime) VALUES (?,?,?,?)", all_order_heads)
            cursor.executemany("INSERT INTO order_items (order_id, product_id, qty) VALUES (?,?,?)", all_order_items)
            conn.commit()
            all_order_heads = []
            all_order_items = []

    if all_order_heads:
        cursor.executemany("INSERT INTO orders (order_id, user_id, store_id, datetime) VALUES (?,?,?,?)", all_order_heads)
        cursor.executemany("INSERT INTO order_items (order_id, product_id, qty) VALUES (?,?,?)", all_order_items)
        conn.commit()
        
    conn.close()
    print("✅ 3NF Historie erfolgreich erstellt! Nutzer kaufen nun in lokalen Stores.")

def run_feeder():
    setup_database()
    backfill_history()
    
    users_dict = get_users_by_store()
    
    print("\n🚀 Live-Modus gestartet: Alle 100-300 Sekunden eine neue Bestellung...")
    try:
        while True:
            try:
                now = datetime.now()
                open_stores = [s for s in STORES if is_store_open(s, now)]
                
                if open_stores:
                    store = random.choice(open_stores)
                    head, items = generate_order_bundle(users_dict, store=store)
                    
                    if head: 
                        conn = sqlite3.connect(DB_NAME, timeout=10.0)
                        cursor = conn.cursor()
                        cursor.execute("INSERT INTO orders (order_id, user_id, store_id, datetime) VALUES (?,?,?,?)", head)
                        cursor.executemany("INSERT INTO order_items (order_id, product_id, qty) VALUES (?,?,?)", items)
                        conn.commit()
                        conn.close()
                        
                        current_time_str = now.strftime("%H:%M:%S")
                        print(f"[{current_time_str}] 🛒 Bestellung {head[0]} ({len(items)} Items) eingefügt in {store['name']}.")
                else:
                    print(f"[{now.strftime('%H:%M:%S')}] 💤 Aktuell haben alle Filialen geschlossen.")
            
            except sqlite3.OperationalError as e:
                print(f"[Warnung] DB gelockt, überspringe Zyklus... ({e})")

            time.sleep(random.randint(100, 300))
    except KeyboardInterrupt:
        print("\n🛑 Feeder beendet.")

if __name__ == "__main__":
    run_feeder()