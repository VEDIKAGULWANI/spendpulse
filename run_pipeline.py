import csv
import json
import random
import sqlite3
from datetime import date, timedelta


def generate_raw_data(days=180):
    """Step 1: Generate correlated UPI expenses (CSV) and Sleep logs (JSON)."""
    merchants = [
        ("Swiggy", "Food"),
        ("Zomato", "Food"),
        ("Blinkit", "Groceries"),
        ("Zepto", "Groceries"),
        ("Uber Auto", "Transport"),
        ("Chai Point", "Food"),
    ]

    upi_rows = []
    sleep_rows = []
    start_date = date(2026, 6, 1)

    for day in range(days):
        current_date = str(start_date + timedelta(days=day))
        sleep_hrs = round(random.uniform(4.5, 8.5), 1)
        sleep_rows.append({
            "id": f"SLP-{day+1}",
            "date": current_date,
            "sleep_hours": sleep_hrs,
        })

        # Simulate higher discretionary spending when sleep is under 6 hours
        amount = random.randint(350, 750) if sleep_hrs < 6.0 else random.randint(80, 260)
        merchant, category = random.choice(merchants)
        upi_rows.append({
            "id": f"UPI-{day+1}",
            "date": current_date,
            "amount": amount,
            "category": category,
            "merchant": merchant,
        })

    # Inject intentional malformed & duplicate records for quality testing
    upi_rows.extend([
        {"id": "UPI-999", "date": "2026-08-15", "amount": -150, "category": "Food", "merchant": "Swiggy"},
        {"id": "UPI-1000", "date": "2026-08-16", "amount": 220, "category": "Food", "merchant": ""},
        {"id": "UPI-1001", "date": "2026-08-17", "amount": 85000, "category": "Shopping", "merchant": "Amazon"},
        {"id": "UPI-1", "date": "2026-06-01", "amount": 150, "category": "Food", "merchant": "Swiggy"},
    ])
    sleep_rows.append({"id": "SLP-999", "date": "2026-08-15", "sleep_hours": 28.0})

    with open("upi_expenses.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "date", "amount", "category", "merchant"])
        writer.writeheader()
        writer.writerows(upi_rows)

    with open("sleep_logs.json", "w") as f:
        json.dump(sleep_rows, f, indent=2)


def validate_and_quarantine():
    """Step 2: Validate schema rules, deduplicate IDs, and isolate bad rows."""
    clean_upi = []
    clean_sleep = []
    quarantine_logs = []
    seen_ids = set()

    with open("upi_expenses.csv", "r") as f:
        for row in csv.DictReader(f):
            row_id = row["id"]
            amount = float(row["amount"])
            merchant = row["merchant"].strip()

            if row_id in seen_ids:
                quarantine_logs.append({"source": "UPI", "data": row, "reason": "Duplicate ID"})
            elif amount <= 0 or amount > 50000:
                quarantine_logs.append({"source": "UPI", "data": row, "reason": "Amount out of valid range"})
            elif merchant == "":
                quarantine_logs.append({"source": "UPI", "data": row, "reason": "Missing merchant name"})
            else:
                seen_ids.add(row_id)
                row["amount"] = amount
                clean_upi.append(row)

    with open("sleep_logs.json", "r") as f:
        for row in json.load(f):
            row_id = row["id"]
            hours = float(row["sleep_hours"])

            if row_id in seen_ids:
                quarantine_logs.append({"source": "Sleep", "data": row, "reason": "Duplicate ID"})
            elif hours < 0.5 or hours > 18.0:
                quarantine_logs.append({"source": "Sleep", "data": row, "reason": "Unrealistic sleep hours"})
            else:
                seen_ids.add(row_id)
                clean_sleep.append(row)

    return clean_upi, clean_sleep, quarantine_logs


def load_to_sqlite(clean_upi, clean_sleep, quarantine_logs):
    """Step 3: Load clean and quarantined records into SQLite warehouse."""
    conn = sqlite3.connect("spendpulse.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS upi_expenses (
        id TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        merchant TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sleep_logs (
        id TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        sleep_hours REAL NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quarantine_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source TEXT NOT NULL,
        raw_data TEXT NOT NULL,
        reason TEXT NOT NULL
    )
    """)

    for row in clean_upi:
        cursor.execute(
            "INSERT OR REPLACE INTO upi_expenses (id, date, amount, category, merchant) VALUES (?, ?, ?, ?, ?)",
            (row["id"], row["date"], row["amount"], row["category"], row["merchant"]),
        )

    for row in clean_sleep:
        cursor.execute(
            "INSERT OR REPLACE INTO sleep_logs (id, date, sleep_hours) VALUES (?, ?, ?)",
            (row["id"], row["date"], row["sleep_hours"]),
        )

    cursor.execute("DELETE FROM quarantine_logs")
    for item in quarantine_logs:
        cursor.execute(
            "INSERT INTO quarantine_logs (source, raw_data, reason) VALUES (?, ?, ?)",
            (item["source"], json.dumps(item["data"]), item["reason"]),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    generate_raw_data(days=180)
    upi_clean, sleep_clean, quarantined = validate_and_quarantine()
    load_to_sqlite(upi_clean, sleep_clean, quarantined)

    total_clean = len(upi_clean) + len(sleep_clean)
    print("SpendPulse ETL Pipeline Complete!")
    print(f"Clean Records Loaded  : {total_clean}")
    print(f"Quarantined (Blocked) : {len(quarantined)}")