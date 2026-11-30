import os
import sqlite3
from pathlib import Path
from flask import Flask, flash, g, jsonify, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "bike_parts.db"

CATEGORIES = [
    "Drivetrain",
    "Brakes",
    "Wheels & Tires",
    "Suspension",
    "Cockpit",
    "Frame & Pedals",
]

SEED_PARTS = [
    (
        "Shimano XT M8100 12-Speed Rear Derailleur",
        "Drivetrain",
        "Shimano",
        "SHM-RD-M8100",
        119.99,
        14,
        "Shadow RD+ clutch rear derailleur for 10-51T 12-speed cassettes.",
    ),
    (
        "SRAM GX Eagle 12-Speed Chain",
        "Drivetrain",
        "SRAM",
        "SRM-CN-GX12",
        38.50,
        28,
        "126-link Eagle chain with PowerLock connector for smooth shifting.",
    ),
    (
        "Shimano Deore M6120 4-Piston Disc Brake Set",
        "Brakes",
        "Shimano",
        "SHM-BR-M6120",
        165.00,
        6,
        "Powerful 4-piston hydraulic disc brake caliper and lever assembly.",
    ),
    (
        "Maxxis Minion DHF 29x2.50 WT EXO Tire",
        "Wheels & Tires",
        "Maxxis",
        "MXS-TR-DHF29",
        74.00,
        18,
        "Tubeless-ready trail/enduro front tire with 3C MaxxTerra compound.",
    ),
    (
        "RockShox Pike Select 140mm Fork",
        "Suspension",
        "RockShox",
        "RSX-FK-PIKE140",
        699.00,
        3,
        "29-inch DebonAir+ suspension fork with Charger RC damper.",
    ),
    (
        "Race Face Turbine R 35 Handlebar",
        "Cockpit",
        "Race Face",
        "RCF-HB-TURB35",
        94.95,
        9,
        "780mm wide 7075 aluminum riser bar with 35mm clamp diameter.",
    ),
    (
        "OneUp Components Composite Pedals",
        "Frame & Pedals",
        "OneUp",
        "ONE-PD-COMP",
        59.50,
        4,
        "Thin convex nylon composite platform pedals with 10 steel pins per side.",
    ),
    (
        "DT Swiss 350 Rear Hub 148x12 Boost",
        "Wheels & Tires",
        "DT Swiss",
        "DTS-HB-350B",
        249.00,
        5,
        "36T Ratchet SL engagement rear hub, 32-hole, Micro Spline freehub.",
    ),
]


def create_app(db_path=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-bike-parts-secret")
    app.config["DATABASE"] = str(db_path or os.environ.get("BIKE_PARTS_DB", DEFAULT_DB_PATH))

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(exception=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = sqlite3.connect(app.config["DATABASE"])
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS parts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                brand TEXT NOT NULL,
                sku TEXT NOT NULL UNIQUE,
                price REAL NOT NULL,
                stock INTEGER NOT NULL DEFAULT 0,
                description TEXT DEFAULT ''
            )
            """
        )
        count = db.execute("SELECT COUNT(*) FROM parts").fetchone()[0]
        if count == 0:
            db.executemany(
                """
                INSERT INTO parts (name, category, brand, sku, price, stock, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                SEED_PARTS,
            )
        db.commit()
        db.close()

    with app.app_context():
        init_db()

    def query_parts(search="", category="", stock_filter=""):
        db = get_db()
        sql = "SELECT * FROM parts WHERE 1=1"
        params = []
        if search:
            sql += " AND (name LIKE ? OR brand LIKE ? OR sku LIKE ? OR description LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like, like])
        if category:
            sql += " AND category = ?"
            params.append(category)
        if stock_filter == "low":
            sql += " AND stock > 0 AND stock <= 5"
        elif stock_filter == "out":
            sql += " AND stock = 0"
        sql += " ORDER BY category, name"
        return db.execute(sql, params).fetchall()

    def parse_part_form(form):
        name = form.get("name", "").strip()
        category = form.get("category", "").strip()
        brand = form.get("brand", "").strip()
        sku = form.get("sku", "").strip().upper()
        description = form.get("description", "").strip()
        errors = []

        if not name:
            errors.append("Part name is required.")
        if category not in CATEGORIES:
            errors.append("Please select a valid category.")
        if not brand:
            errors.append("Brand is required.")
        if not sku:
            errors.append("SKU is required.")

        try:
            price = float(form.get("price", ""))
            if price < 0:
                errors.append("Price must be 0 or greater.")
        except ValueError:
            price = 0.0
            errors.append("Price must be a valid number.")

        try:
            stock = int(form.get("stock", ""))
            if stock < 0:
                errors.append("Stock must be 0 or greater.")
        except ValueError:
            stock = 0
            errors.append("Stock must be a whole number.")

        data = {
            "name": name,
            "category": category,
            "brand": brand,
            "sku": sku,
            "price": round(price, 2),
            "stock": stock,
            "description": description,
        }
        return data, errors

    @app.route("/")
    def index():
        search = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        stock_filter = request.args.get("stock", "").strip()

        parts = query_parts(search, category, stock_filter)
        db = get_db()
        stats = db.execute(
            """
            SELECT
                COUNT(*) AS total_parts,
                COALESCE(SUM(stock), 0) AS total_units,
                COALESCE(SUM(price * stock), 0) AS inventory_value,
                COALESCE(SUM(CASE WHEN stock <= 5 THEN 1 ELSE 0 END), 0) AS low_stock_count
            FROM parts
            """
        ).fetchone()

        return render_template(
            "index.html",
            parts=parts,
            categories=CATEGORIES,
            search=search,
            selected_category=category,
            stock_filter=stock_filter,
            stats=stats,
        )

    @app.route("/parts/<int:part_id>")
    def part_detail(part_id):
        part = get_db().execute("SELECT * FROM parts WHERE id = ?", (part_id,)).fetchone()
        if part is None:
            flash("Bike part not found.", "error")
            return redirect(url_for("index"))
        return render_template("part_detail.html", part=part)

    @app.route("/parts/new", methods=["GET", "POST"])
    def create_part():
        if request.method == "POST":
            data, errors = parse_part_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "error")
                return render_template(
                    "part_form.html",
                    part=data,
                    categories=CATEGORIES,
                    is_edit=False,
                ), 400

            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO parts (name, category, brand, sku, price, stock, description)
                    VALUES (:name, :category, :brand, :sku, :price, :stock, :description)
                    """,
                    data,
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash(f"A part with SKU '{data['sku']}' already exists.", "error")
                return render_template(
                    "part_form.html",
                    part=data,
                    categories=CATEGORIES,
                    is_edit=False,
                ), 400

            flash(f"Added '{data['name']}' to inventory.", "success")
            return redirect(url_for("index"))

        return render_template(
            "part_form.html",
            part={"category": CATEGORIES[0], "stock": 0},
            categories=CATEGORIES,
            is_edit=False,
        )

    @app.route("/parts/<int:part_id>/edit", methods=["GET", "POST"])
    def edit_part(part_id):
        db = get_db()
        existing = db.execute("SELECT * FROM parts WHERE id = ?", (part_id,)).fetchone()
        if existing is None:
            flash("Bike part not found.", "error")
            return redirect(url_for("index"))

        if request.method == "POST":
            data, errors = parse_part_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "error")
                data["id"] = part_id
                return render_template(
                    "part_form.html",
                    part=data,
                    categories=CATEGORIES,
                    is_edit=True,
                ), 400

            data["id"] = part_id
            try:
                db.execute(
                    """
                    UPDATE parts
                    SET name = :name,
                        category = :category,
                        brand = :brand,
                        sku = :sku,
                        price = :price,
                        stock = :stock,
                        description = :description
                    WHERE id = :id
                    """,
                    data,
                )
                db.commit()
            except sqlite3.IntegrityError:
                flash(f"A part with SKU '{data['sku']}' already exists.", "error")
                return render_template(
                    "part_form.html",
                    part=data,
                    categories=CATEGORIES,
                    is_edit=True,
                ), 400

            flash(f"Updated '{data['name']}'.", "success")
            return redirect(url_for("part_detail", part_id=part_id))

        return render_template(
            "part_form.html",
            part=existing,
            categories=CATEGORIES,
            is_edit=True,
        )

    @app.route("/parts/<int:part_id>/delete", methods=["POST"])
    def delete_part(part_id):
        db = get_db()
        part = db.execute("SELECT name FROM parts WHERE id = ?", (part_id,)).fetchone()
        if part is None:
            flash("Bike part not found.", "error")
            return redirect(url_for("index"))

        db.execute("DELETE FROM parts WHERE id = ?", (part_id,))
        db.commit()
        flash(f"Deleted '{part['name']}'.", "success")
        return redirect(url_for("index"))

    @app.route("/parts/<int:part_id>/adjust-stock", methods=["POST"])
    def adjust_stock(part_id):
        db = get_db()
        part = db.execute("SELECT id, stock FROM parts WHERE id = ?", (part_id,)).fetchone()
        if part is None:
            flash("Bike part not found.", "error")
            return redirect(url_for("index"))

        try:
            delta = int(request.form.get("delta", 0))
        except ValueError:
            delta = 0

        new_stock = max(0, part["stock"] + delta)
        db.execute("UPDATE parts SET stock = ? WHERE id = ?", (new_stock, part_id))
        db.commit()
        return redirect(request.referrer or url_for("index"))

    @app.route("/api/parts")
    def api_list_parts():
        search = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        stock_filter = request.args.get("stock", "").strip()
        rows = query_parts(search, category, stock_filter)
        return jsonify([dict(row) for row in rows])

    @app.route("/api/parts/<int:part_id>")
    def api_get_part(part_id):
        row = get_db().execute("SELECT * FROM parts WHERE id = ?", (part_id,)).fetchone()
        if row is None:
            return jsonify({"error": "Part not found"}), 404
        return jsonify(dict(row))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
