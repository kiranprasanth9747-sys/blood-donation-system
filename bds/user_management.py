from flask import Blueprint, jsonify, request, session

from .core import (
    ALLOWED_BLOOD_GROUPS,
    ALLOWED_USER_ROLES,
    current_user,
    load_data,
    next_id,
    normalize_indian_phone,
    save_data,
)

user_mgmt_bp = Blueprint("user_mgmt", __name__)


@user_mgmt_bp.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = (payload.get("password") or "").strip()
    expected_role = (payload.get("expected_role") or "").strip().lower()

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    if expected_role and expected_role not in {"donor", "requester", "admin"}:
        return jsonify({"error": "Invalid login role selected"}), 400

    data = load_data()
    found = next(
        (u for u in data["users"] if u["email"].lower() == email and u["password"] == password),
        None,
    )

    if not found:
        return jsonify({"error": "Invalid email or password"}), 401
    if expected_role and found.get("role") != expected_role:
        return (
            jsonify(
                {
                    "error": f"This account is registered as {found.get('role')}. Use the correct login option."
                }
            ),
            403,
        )

    user_session = {
        "id": found["id"],
        "name": found["name"],
        "email": found["email"],
        "role": found["role"],
    }
    session["user"] = user_session
    return jsonify({"message": "Login successful", "user": user_session})


@user_mgmt_bp.post("/api/auth/register")
def register():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = (payload.get("password") or "").strip()
    role = (payload.get("role") or "").strip().lower()

    if len(name) < 2:
        return jsonify({"error": "Name must be at least 2 characters"}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Valid email is required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if role not in ALLOWED_USER_ROLES:
        return jsonify({"error": "Role must be donor or requester"}), 400

    data = load_data()
    if any((u.get("email") or "").lower() == email for u in data.get("users", [])):
        return jsonify({"error": "Email already exists. Please login."}), 409

    user_id = next_id(data["users"], default_start=0)
    user_row = {"id": user_id, "name": name, "email": email, "password": password, "role": role}
    data["users"].append(user_row)

    phone = normalize_indian_phone((payload.get("phone") or "").strip())
    if not phone:
        return jsonify({"error": "Phone must be exactly 10 digits"}), 400

    if role == "donor":
        blood_group = (payload.get("blood_group") or "").strip().upper()
        city = (payload.get("city") or "").strip()
        address = (payload.get("address") or "").strip()
        try:
            age = int(payload.get("age"))
        except (TypeError, ValueError):
            return jsonify({"error": "Age must be a number"}), 400

        if blood_group not in ALLOWED_BLOOD_GROUPS:
            return jsonify({"error": "Invalid blood group"}), 400
        if not city:
            return jsonify({"error": "City is required for donor registration"}), 400
        if age < 18 or age > 65:
            return jsonify({"error": "Age must be between 18 and 65"}), 400

        data["donors"].append(
            {
                "id": user_id,
                "name": name,
                "phone": phone,
                "email": email,
                "blood_group": blood_group,
                "city": city,
                "age": age,
                "available": True,
                "address": address,
                "last_donation_date": None,
            }
        )
    else:
        data["hospitals"].append(
            {
                "id": user_id,
                "name": name,
                "email": email,
                "phone": phone,
                "city": (payload.get("city") or "").strip(),
                "address": (payload.get("address") or "").strip(),
            }
        )

    save_data(data)

    user_session = {"id": user_id, "name": name, "email": email, "role": role}
    session["user"] = user_session
    return jsonify({"message": "Registration successful", "user": user_session}), 201


@user_mgmt_bp.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@user_mgmt_bp.get("/api/auth/me")
def me():
    user = current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None})
    return jsonify({"authenticated": True, "user": user})
