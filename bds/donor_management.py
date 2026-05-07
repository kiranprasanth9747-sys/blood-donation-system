from flask import Blueprint, jsonify, request

from .core import (
    ALLOWED_BLOOD_GROUPS,
    current_user,
    donor_private_payload,
    donor_public_payload,
    load_data,
    normalize_indian_phone,
    role_required,
    save_data,
)

donor_mgmt_bp = Blueprint("donor_mgmt", __name__)


@donor_mgmt_bp.get("/api/donors/search")
def search_donors():
    user = current_user()
    blood_group = (request.args.get("blood_group") or "").strip().upper()
    city = (request.args.get("city") or "").strip().lower()

    if not blood_group or blood_group not in ALLOWED_BLOOD_GROUPS:
        return jsonify({"error": "Valid blood_group is required"}), 400
    if not city:
        return jsonify({"error": "city is required"}), 400

    data = load_data()
    show_contact = bool(user and user.get("role") in {"requester", "admin"})
    donors = []
    for donor in data["donors"]:
        if (
            donor.get("available")
            and donor["blood_group"] == blood_group
            and city in donor["city"].lower()
        ):
            donors.append(donor_private_payload(donor) if show_contact else donor_public_payload(donor))
    return jsonify({"count": len(donors), "donors": donors})


@donor_mgmt_bp.get("/api/donor/profile")
@role_required("donor")
def get_donor_profile():
    user = current_user()
    data = load_data()
    donor = next((d for d in data["donors"] if d["id"] == user["id"]), None)
    if not donor:
        return jsonify({"error": "Donor profile not found"}), 404
    return jsonify({"donor": donor})


@donor_mgmt_bp.get("/api/donor/notifications")
@role_required("donor")
def donor_notifications():
    user = current_user()
    data = load_data()
    rows = [n for n in data.get("notifications", []) if n.get("donor_id") == user["id"]]
    rows.sort(key=lambda n: n.get("created_at", ""), reverse=True)
    return jsonify({"notifications": rows})


@donor_mgmt_bp.put("/api/donor/profile")
@role_required("donor")
def save_donor_profile():
    user = current_user()
    payload = request.get_json(silent=True) or {}

    blood_group = (payload.get("blood_group") or "").strip().upper()
    city = (payload.get("city") or "").strip()
    phone = normalize_indian_phone((payload.get("phone") or "").strip())

    try:
        age = int(payload.get("age"))
    except (TypeError, ValueError):
        return jsonify({"error": "age must be a number"}), 400

    available = payload.get("available")
    if isinstance(available, str):
        available = available.lower() in {"true", "1", "yes"}
    available = bool(available)

    if blood_group not in ALLOWED_BLOOD_GROUPS:
        return jsonify({"error": "Invalid blood group"}), 400
    if not city:
        return jsonify({"error": "City is required"}), 400
    if not phone:
        return jsonify({"error": "Phone must be exactly 10 digits"}), 400
    if age < 18 or age > 65:
        return jsonify({"error": "Age must be between 18 and 65"}), 400

    data = load_data()
    donor = next((d for d in data["donors"] if d["id"] == user["id"]), None)

    if donor:
        donor["blood_group"] = blood_group
        donor["city"] = city
        donor["age"] = age
        donor["available"] = available
        donor["name"] = user["name"]
        donor["phone"] = phone
        donor["email"] = user["email"]
    else:
        data["donors"].append(
            {
                "id": user["id"],
                "name": user["name"],
                "phone": phone,
                "email": user["email"],
                "blood_group": blood_group,
                "city": city,
                "age": age,
                "available": available,
            }
        )

    save_data(data)
    return jsonify({"message": "Donor profile saved"})

