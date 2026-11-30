# Bike Parts Inventory (Flask)

A simple Flask + SQLite web application for managing a bike parts inventory.

## Features
- Catalog view with search, category filter, and low/out-of-stock filter
- Inventory summary metrics (part count, total units, inventory value, low stock)
- Create, view, edit, and delete bike parts
- Quick `+` / `-` stock adjustments
- JSON API endpoints (`/api/parts` and `/api/parts/<id>`)
- Automatic SQLite database initialization (`bike_parts.db`) with sample bike parts

## Setup & Run

```bash
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000` in your browser.

## Run Tests

```bash
python -m unittest test_app.py -v
```
