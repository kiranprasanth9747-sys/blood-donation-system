import json
import os
import re
import socket
from datetime import datetime
from functools import wraps

from flask import jsonify, session

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(BASE_DIR, "data", "store.json")


ALLOWED_BLOOD_GROUPS = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}
ALLOWED_REQUEST_STATUS = {"pending", "approved", "rejected", "completed"}
ALLOWED_USER_ROLES = {"donor", "requester"}


DEFAULT_DATA = {
    "users": [
        {
            "id": 1,
            "name": "Demo Donor",
            "email": "donor@demo.com",
            "password": "donor123",
            "role": "donor",
        },
        {
            "id": 2,
            "name": "Demo Requester",
            "email": "requester@demo.com",
            "password": "req123",
            "role": "requester",
        },
        {
            "id": 999,
            "name": "Admin",
            "email": "admin@demo.com",
            "password": "admin123",
            "role": "admin",
        },
    ],
    "donors": [
        {
            "id": 1,
            "name": "Rahul",
            "phone": "9876543210",
            "email": "rahul.donor@example.com",
            "blood_group": "A+",
            "city": "Kannur",
            "age": 25,
            "available": True,
        },
        {
            "id": 10,
            "name": "Anjali",
            "phone": "9895123401",
            "email": "anjali.donor@example.com",
            "blood_group": "O+",
            "city": "Kochi",
            "age": 28,
            "available": True,
        },
        {
            "id": 11,
            "name": "Midhun",
            "phone": "9895123402",
            "email": "midhun.donor@example.com",
            "blood_group": "B-",
            "city": "Calicut",
            "age": 32,
            "available": False,
        },
        {
            "id": 12,
            "name": "Sneha",
            "phone": "9895123403",
            "email": "sneha.donor@example.com",
            "blood_group": "AB+",
            "city": "Kannur",
            "age": 24,
            "available": True,
        },
    ],
    "requests": [
        {
            "id": 101,
            "requester": "requester@demo.com",
            "requester_id": 2,
            "bg": "A+",
            "city": "Kannur",
            "units": 2,
            "status": "pending",
            "reason": "Emergency",
            "matched_donor_ids": [1],
            "created_at": "2026-03-01T10:00:00Z",
        }
    ],
    "hospitals": [
        {
            "id": 2,
            "name": "Demo Hospital",
            "email": "requester@demo.com",
            "phone": "9000000002",
            "city": "Kannur",
            "address": "Government Medical College Road",
        }
    ],
    "inventory": [
        {"id": 1, "blood_group": "A+", "quantity": 8, "status": "available"},
        {"id": 2, "blood_group": "B+", "quantity": 5, "status": "available"},
        {"id": 3, "blood_group": "O+", "quantity": 12, "status": "available"},
        {"id": 4, "blood_group": "AB-", "quantity": 0, "status": "critical"},
    ],
    "notifications": [],
}


def ensure_data_file():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_DATA, f, indent=2)


def load_data():
    ensure_data_file()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return normalize_data(data)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def now_iso():
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def detect_local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def print_access_urls(port):
    local_ip = detect_local_ip()
    print("\nServer is starting...")
    print(f"Local URL:    http://127.0.0.1:{port}/home")
    print(f"Laptop URL:   http://{local_ip}:{port}/home")
    print("Use the Laptop URL when laptop is connected to your phone hotspot.\n")


def normalize_data(data):
    changed = False
    for key in ("users", "donors", "requests", "hospitals", "inventory", "notifications"):
        if key not in data:
            data[key] = []
            changed = True

    for donor in data.get("donors", []):
        if "phone" not in donor:
            donor["phone"] = ""
            changed = True
        elif donor.get("phone"):
            normalized_phone = normalize_indian_phone(donor.get("phone"))
            if normalized_phone != donor.get("phone"):
                donor["phone"] = normalized_phone
                changed = True
        if "email" not in donor:
            donor["email"] = ""
            changed = True
        if "address" not in donor:
            donor["address"] = ""
            changed = True
        if "last_donation_date" not in donor:
            donor["last_donation_date"] = None
            changed = True
    for hospital in data.get("hospitals", []):
        normalized_phone = normalize_indian_phone(hospital.get("phone"))
        if normalized_phone != (hospital.get("phone") or ""):
            hospital["phone"] = normalized_phone
            changed = True

    users_by_id = {u.get("id"): u for u in data.get("users", [])}
    hospitals_by_id = {h.get("id"): h for h in data.get("hospitals", [])}

    for req in data.get("requests", []):
        if "matched_donor_ids" not in req:
            req["matched_donor_ids"] = []
            changed = True
        if "hospital_name" not in req or req.get("hospital_name") == req.get("requester"):
            rid = req.get("requester_id")
            if rid in hospitals_by_id and hospitals_by_id[rid].get("name"):
                req["hospital_name"] = hospitals_by_id[rid]["name"]
            elif rid in users_by_id and users_by_id[rid].get("name"):
                req["hospital_name"] = users_by_id[rid]["name"]
            else:
                req["hospital_name"] = req.get("requester", "Unknown Hospital")
            changed = True
        if "request_date" not in req:
            req["request_date"] = req.get("created_at", now_iso())[:10]
            changed = True

    for stock in data.get("inventory", []):
        if "status" not in stock:
            stock["status"] = inventory_status_for_quantity(int(stock.get("quantity") or 0))
            changed = True

    if changed:
        save_data(data)
    return data


def donor_public_payload(donor):
    return {
        "id": donor["id"],
        "name": donor["name"],
        "blood_group": donor["blood_group"],
        "city": donor["city"],
        "available": bool(donor["available"]),
        "age": donor.get("age"),
    }


def donor_private_payload(donor):
    payload = donor_public_payload(donor)
    payload["phone"] = donor.get("phone") or ""
    payload["email"] = donor.get("email") or ""
    return payload


def find_matches(data, bg, city):
    city_lower = city.strip().lower()
    matches = [
        donor
        for donor in data.get("donors", [])
        if donor.get("available")
        and donor.get("blood_group") == bg
        and city_lower in donor.get("city", "").lower()
    ]
    return matches


def next_id(rows, default_start=0):
    return max((row.get("id", 0) for row in rows), default=default_start) + 1


def inventory_status_for_quantity(quantity):
    if quantity <= 0:
        return "out_of_stock"
    if quantity <= 2:
        return "critical"
    return "available"


def normalize_indian_phone(phone):
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) != 10:
        return ""
    return digits


def build_approval_notification(req, donor_id, requester_name, requester_phone, requester_email):
    message = (
        f"Request #{req.get('id')} for {req.get('bg')} in {req.get('city')} "
        f"({req.get('units')} unit(s)) was approved. "
        f"Contact requester: {requester_name} | {requester_phone or requester_email or 'Contact unavailable'}."
    )
    return {
        "id": None,
        "donor_id": donor_id,
        "request_id": req.get("id"),
        "type": "request_approved",
        "title": "New Approved Blood Request",
        "message": message,
        "requester_name": requester_name,
        "requester_phone": requester_phone or "",
        "requester_email": requester_email or "",
        "read": False,
        "created_at": now_iso(),
    }


def current_user():
    user = session.get("user")
    if not user:
        return None
    return user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        return fn(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return jsonify({"error": "Authentication required"}), 401
            if user["role"] not in allowed_roles:
                return jsonify({"error": "Forbidden"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
