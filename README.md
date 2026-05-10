# burgercity-api

FastAPI-Server für das BurgerCity-Dashboard. Liefert Bestelldaten,
Kampagnen-Auswertungen, Bevölkerungs- und Wettbewerbsdaten aus einer
SQLite-Datenbank. Läuft als systemd-Service auf demselben Linux-Server
wie das Frontend und ist über Cloudflare Tunnel auf https://seiz.ing
erreichbar.

Frontend: [`BurgerCity`](https://github.com/J0shu4A/BurgerCity) (anderer Account)

## Endpoints

| Methode | Pfad           | Zweck                                                   |
|---------|----------------|---------------------------------------------------------|
| GET     | `/orders`      | Bestellungen im Zeitraum, mit JOIN über Stores/Produkte |
| GET     | `/campaigns`   | Kampagnen mit Umsatz und Vorjahresvergleich             |
| GET     | `/population`  | Bevölkerungsdaten je Berliner Bezirk                    |
| GET     | `/competitors` | Restaurants/Fast-Food im Stadtgebiet (aus OSM-Export)   |

## Stack

- Python 3.11+
- FastAPI + uvicorn
- SQLite (Datei-basiert)
- CSV-Importer (OpenStreetMap-Export, Bezirks-Daten)

## Datenstruktur

Die Datenbank hat folgende Tabellen:

- `orders` – Bestellung (id, user, store, datetime)
- `order_items` – Position einer Bestellung (order, product, qty)
- `products` – Produkt (id, name, category, base_price)
- `stores` – Filiale (id, name, district, postcode, income_index)
- `competitors` – Konkurrenz aus OSM-Export
- `population` – Bevölkerungsdaten pro Bezirk

Beim Serverstart werden `competitors` und `population` aus CSV-Dateien
importiert, sofern die Tabellen leer sind.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn
```

DB-Pfad und CSV-Pfad oben in `Server.py` anpassen
(`DB_NAME`, `CSV_PATH`).

## Entwicklung

```bash
uvicorn Server:app --reload --host 127.0.0.1 --port 8000
```

API-Docs sind anschließend unter `http://127.0.0.1:8000/docs` verfügbar
(Swagger-UI, automatisch von FastAPI generiert).

## Synthetische Testdaten

`Gernerate.py` erzeugt realistische Bestelldaten für die Berliner Filialen,
solange echte POS-Daten nicht verfügbar sind. Berücksichtigt Öffnungszeiten,
Filial-Vibes (Late-Night, Business, Premium, …), Einkommensindex und
Kampagnen-Boost-Faktoren.

```bash
python Gernerate.py
```

Schreibt direkt in die SQLite-DB.

## Deployment (Linux + systemd)

Beispiel-Unit `/etc/systemd/system/burgercity-api.service`:

```ini
[Unit]
Description=BurgerCity FastAPI
After=network.target

[Service]
WorkingDirectory=/root/Joshua/api
ExecStart=/root/Joshua/api/venv/bin/uvicorn Server:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Cloudflare-Tunnel-Route auf `https://seiz.ing` → `http://localhost:8000`.
