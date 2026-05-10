# BurgerCity Daten-API.
# FastAPI vor SQLite. Liefert Bestellungen (mit JOIN über Stores/Produkte/Items),
# Kampagnen-Auswertungen, Bevölkerungs- und Wettbewerbsdaten.
# Wird vom React-Dashboard via HTTPS aufgerufen.

import csv
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
from datetime import datetime, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB- und CSV-Pfade auf dem Linux-Server. Lokal entsprechend anpassen.
DB_NAME = '/root/Joshua/burgercity_data.db'
CSV_PATH = '/root/Joshua/data/restaurants_berlin.csv'

CAMPAIGNS = [
    {
        "id": 1,
        "title": "Halloween Burger Boost",
        "start_date": "2025-10-25",
        "end_date": "2025-10-31",
        "views": 45230,
        "clicks": 3100,
    },
    {
        "id": 2,
        "title": "Neujahrs-Special 2026",
        "start_date": "2026-01-01",
        "end_date": "2026-01-07",
        "views": 68900,
        "clicks": 5420,
    }
]

def init_population_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS population (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            district TEXT, district_key TEXT, 
            population INTEGER, population_index INTEGER
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM population")
    if cursor.fetchone()[0] == 0:
        if os.path.exists(POPULATION_CSV_PATH):
            with open(POPULATION_CSV_PATH, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data_to_insert = []
                for row in reader:
                    data_to_insert.append((
                        row.get('district', '').strip(),
                        row.get('district_key', '').strip(),
                        int(row.get('population', 0)),
                        int(row.get('population_index', 0))
                    ))
                
                cursor.executemany("""
                    INSERT INTO population (district, district_key, population, population_index)
                    VALUES (?, ?, ?, ?)
                """, data_to_insert)
                conn.commit()
                print(f"✅ {len(data_to_insert)} Bevölkerungsdaten aus CSV in DB importiert!")
        else:
            print(f"⚠️ Bevölkerungs-CSV nicht gefunden unter: {POPULATION_CSV_PATH}")
    conn.close()

# --- CSV IMPORT LOGIK (Läuft einmalig beim Serverstart) ---
def init_competitors_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT, name TEXT, amenity TEXT, 
            postal_code TEXT, suburb TEXT, lat REAL, lon REAL
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM competitors")
    if cursor.fetchone()[0] == 0:
        if os.path.exists(CSV_PATH):
            with open(CSV_PATH, 'r', encoding='latin1') as f:
                reader = csv.DictReader(f)
                data_to_insert = []
                for row in reader:
                    lat_val = row.get('@lat') or row.get('lat')
                    lon_val = row.get('@lon') or row.get('lon')
                    try:
                        lat = float(lat_val) if lat_val else None
                        lon = float(lon_val) if lon_val else None
                    except ValueError:
                        continue
                        
                    if lat is None or lon is None: continue
                    amenity = (row.get('amenity') or '').strip().lower().replace('_', ' ')
                    if amenity not in ['fast food', 'restaurant']: continue
                    if not (52.33 <= lat <= 52.68 and 13.05 <= lon <= 13.80): continue
                        
                    data_to_insert.append((
                        (row.get('@type') or row.get('type') or '').strip().lower(),
                        (row.get('name') or '').strip(),
                        amenity,
                        (row.get('addr:postcode') or '').strip(),
                        (row.get('addr:suburb') or '').strip(),
                        lat, lon
                    ))
                
                cursor.executemany("""
                    INSERT INTO competitors (type, name, amenity, postal_code, suburb, lat, lon)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, data_to_insert)
                conn.commit()
                print(f"✅ {len(data_to_insert)} Konkurrenten aus CSV in DB importiert!")
        else:
            print(f"⚠️ CSV nicht gefunden unter: {CSV_PATH}")
    conn.close()

init_competitors_db()
init_population_db()

# --- ENDPUNKTE ---

@app.get("/orders")
async def read_orders(start_date: str, end_date: str):
    conn = sqlite3.connect(DB_NAME, timeout=10.0)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # DER MAGISCHE JOIN: Berechnet den unit_price live aus den Relationen!
    query = """
        SELECT 
            o.order_id, 
            o.user_id, 
            o.datetime, 
            s.name as store, 
            s.district, 
            s.postal_code, 
            p.name as product, 
            p.category, 
            oi.qty, 
            ROUND(p.base_price * s.income_index, 2) as unit_price 
        FROM orders o
        JOIN stores s ON o.store_id = s.store_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE o.datetime BETWEEN ? AND ?
        ORDER BY o.datetime ASC
    """
    cursor.execute(query, (start_date, end_date))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/campaigns")
async def get_campaigns():
    conn = sqlite3.connect(DB_NAME, timeout=10.0)
    cursor = conn.cursor()
    
    enriched_campaigns = []
    
    for camp in CAMPAIGNS:
        # 1. Zeitraum der Kampagne
        c_start = camp["start_date"] + "T00:00:00"
        c_end = camp["end_date"] + "T23:59:59"
        
        # 2. Zeitraum für das Vorjahr berechnen (-365 Tage)
        start_dt = datetime.strptime(camp["start_date"], "%Y-%m-%d")
        end_dt = datetime.strptime(camp["end_date"], "%Y-%m-%d")
        
        p_start = (start_dt - timedelta(days=365)).strftime("%Y-%m-%d") + "T00:00:00"
        p_end = (end_dt - timedelta(days=365)).strftime("%Y-%m-%d") + "T23:59:59"
        
        # 3. SQL Abfrage (identisch zum /orders Endpunkt, aber summiert)
        query = """
            SELECT SUM(oi.qty * ROUND(p.base_price * s.income_index, 2))
            FROM orders o
            JOIN stores s ON o.store_id = s.store_id
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.datetime BETWEEN ? AND ?
        """
        
        # Kampagnen-Umsatz abfragen
        cursor.execute(query, (c_start, c_end))
        rev_camp = cursor.fetchone()[0] or 0.0
        
        # Vorjahres-Umsatz abfragen
        cursor.execute(query, (p_start, p_end))
        rev_prev = cursor.fetchone()[0] or 0.0
        
        # Wachstum in % berechnen
        growth = 0.0
        if rev_prev > 0:
            growth = ((rev_camp - rev_prev) / rev_prev) * 100
            
        # Daten zusammenpacken
        enriched = dict(camp)
        enriched["revenue_campaign"] = rev_camp
        enriched["revenue_previous"] = rev_prev
        enriched["growth_percent"] = growth
        
        enriched_campaigns.append(enriched)
        
    conn.close()
    
    return {
        "status": "success",
        "total_campaigns": len(enriched_campaigns),
        "data": enriched_campaigns
    }


@app.get("/population")
async def get_population():
    conn = sqlite3.connect(DB_NAME, timeout=10.0)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT district, district_key, population, population_index FROM population")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/competitors")
async def get_competitors():
    conn = sqlite3.connect(DB_NAME, timeout=10.0)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT type, name, amenity, postal_code, suburb, lat, lon FROM competitors")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)