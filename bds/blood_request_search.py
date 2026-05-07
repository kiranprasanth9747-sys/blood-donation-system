from flask import Blueprint, jsonify, request, session

from .core import (
    ALLOWED_BLOOD_GROUPS,
    current_user,
    donor_private_payload,
    find_matches,
    load_data,
    now_iso,
    normalize_indian_phone,
    role_required,
    save_data,
)

request_search_bp = Blueprint("request_search", __name__)


@request_search_bp.get("/api/requester/profile")
@role_required("requester")
def get_requester_profile():
    user = current_user()
    data = load_data()
    hospital = next((h for h in data.get("hospitals", []) if h.get("id") == user["id"]), None)
    if not hospital:
        hospital = {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "phone": "",
            "city": "",
            "address": "",
        }
    return jsonify({"profile": hospital})


@request_search_bp.put("/api/requester/profile")
@role_required("requester")
def save_requester_profile():
    user = current_user()
    payload = request.get_json(silent=True) or {}
    phone = normalize_indian_phone((payload.get("phone") or "").strip())
    city = (payload.get("city") or "").strip()
    address = (payload.get("address") or "").strip()
    name = (payload.get("name") or user["name"]).strip()

    if len(name) < 2:
        return jsonify({"error": "Name must be at least 2 characters"}), 400
    if not phone:
        return jsonify({"error": "Phone must be exactly 10 digits"}), 400
    if not city:
        return jsonify({"error": "City is required"}), 400

    data = load_data()
    hospital = next((h for h in data.get("hospitals", []) if h.get("id") == user["id"]), None)
    if hospital:
        hospital["name"] = name
        hospital["phone"] = phone
        hospital["city"] = city
        hospital["address"] = address
        hospital["email"] = user["email"]
    else:
        data["hospitals"].append(
            {
                "id": user["id"],
                "name": name,
                "email": user["email"],
                "phone": phone,
                "city": city,
                "address": address,
            }
        )

    user_row = next((u for u in data.get("users", []) if u.get("id") == user["id"]), None)
    if user_row:
        user_row["name"] = name
    for req in data.get("requests", []):
        if req.get("requester_id") == user["id"]:
            req["hospital_name"] = name

    session["user"]["name"] = name
    save_data(data)
    return jsonify({"message": "Requester profile saved"})


@request_search_bp.post("/api/requests")
@role_required("requester")
def create_request():
    user = current_user()
    payload = request.get_json(silent=True) or {}

    bg = (payload.get("bg") or "").strip().upper()
    city = (payload.get("city") or "").strip()
    reason = (payload.get("reason") or "").strip()

    try:
        units = int(payload.get("units"))
    except (TypeError, ValueError):
        return jsonify({"error": "units must be a number"}), 400

    if bg not in ALLOWED_BLOOD_GROUPS:
        return jsonify({"error": "Invalid blood group"}), 400
    if not city:
        return jsonify({"error": "City is required"}), 400
    if units < 1 or units > 10:
        return jsonify({"error": "Units must be between 1 and 10"}), 400

    data = load_data()
    max_id = max((r["id"] for r in data["requests"]), default=100)
    matched_donor_ids = [d["id"] for d in find_matches(data, bg, city)]
    new_req = {
        "id": max_id + 1,
        "requester": user["email"],
        "requester_id": user["id"],
        "hospital_name": user["name"],
        "bg": bg,
        "city": city,
        "units": units,
        "status": "pending",
        "reason": reason or None,
        "request_date": now_iso()[:10],
        "matched_donor_ids": matched_donor_ids,
        "created_at": now_iso(),
    }
    data["requests"].insert(0, new_req)
    save_data(data)

    return (
        jsonify(
            {
                "message": "Request created",
                "request": new_req,
                "matches_count": len(matched_donor_ids),
            }
        ),
        201,
    )


@request_search_bp.get("/api/requests/mine")
@role_required("requester")
def my_requests():
    user = current_user()
    data = load_data()
    rows = [r for r in data["requests"] if r["requester_id"] == user["id"]]
    return jsonify({"requests": rows})


@request_search_bp.get("/api/requests/<int:request_id>/matches")
@role_required("requester", "admin")
def get_request_matches(request_id):
    user = current_user()
    data = load_data()
    req = next((r for r in data["requests"] if r["id"] == request_id), None)
    if not req:
        return jsonify({"error": "Request not found"}), 404

    if user["role"] == "requester" and req["requester_id"] != user["id"]:
        return jsonify({"error": "Forbidden"}), 403

    id_set = set(req.get("matched_donor_ids", []))
    donors = [donor_private_payload(d) for d in data["donors"] if d["id"] in id_set]

    return jsonify({"request_id": request_id, "matches_count": len(donors), "donors": donors})
