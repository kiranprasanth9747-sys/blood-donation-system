from flask import Blueprint, jsonify, request

from .core import (
    ALLOWED_BLOOD_GROUPS,
    ALLOWED_REQUEST_STATUS,
    build_approval_notification,
    donor_private_payload,
    inventory_status_for_quantity,
    load_data,
    next_id,
    now_iso,
    role_required,
    save_data,
)

admin_reporting_bp = Blueprint("admin_reporting", __name__)


@admin_reporting_bp.get("/api/admin/requests")
@role_required("admin")
def admin_requests():
    data = load_data()
    return jsonify({"requests": data["requests"]})


@admin_reporting_bp.get("/api/admin/donors")
@role_required("admin")
def admin_donors():
    data = load_data()
    donors = [donor_private_payload(d) for d in data["donors"]]
    return jsonify({"donors": donors})


@admin_reporting_bp.get("/api/admin/overview")
@role_required("admin")
def admin_overview():
    data = load_data()
    requests = data["requests"]
    donors = data["donors"]
    stats = {
        "total_requests": len(requests),
        "pending_requests": len([r for r in requests if r.get("status") == "pending"]),
        "available_donors": len([d for d in donors if d.get("available")]),
        "total_donors": len(donors),
        "total_hospitals": len(data.get("hospitals", [])),
        "inventory_units": sum(int(i.get("quantity", 0) or 0) for i in data.get("inventory", [])),
    }
    return jsonify({"stats": stats})


@admin_reporting_bp.get("/api/admin/inventory")
@role_required("admin")
def admin_inventory():
    data = load_data()
    return jsonify({"inventory": data.get("inventory", [])})


@admin_reporting_bp.put("/api/admin/inventory")
@role_required("admin")
def upsert_inventory():
    payload = request.get_json(silent=True) or {}
    blood_group = (payload.get("blood_group") or "").strip().upper()

    try:
        quantity = int(payload.get("quantity"))
    except (TypeError, ValueError):
        return jsonify({"error": "Quantity must be a number"}), 400

    status = (payload.get("status") or "").strip().lower()
    if blood_group not in ALLOWED_BLOOD_GROUPS:
        return jsonify({"error": "Invalid blood group"}), 400
    if quantity < 0:
        return jsonify({"error": "Quantity must be 0 or more"}), 400
    if status not in {"available", "critical", "out_of_stock"}:
        return jsonify({"error": "Status must be available, critical, or out_of_stock"}), 400

    data = load_data()
    row = next((i for i in data["inventory"] if i.get("blood_group") == blood_group), None)
    if row:
        row["quantity"] = quantity
        row["status"] = status
    else:
        data["inventory"].append(
            {
                "id": next_id(data["inventory"], default_start=0),
                "blood_group": blood_group,
                "quantity": quantity,
                "status": status,
            }
        )
    save_data(data)
    return jsonify({"message": "Inventory updated"})


@admin_reporting_bp.get("/api/admin/reports")
@role_required("admin")
def admin_reports():
    data = load_data()
    requests = data.get("requests", [])
    donors = data.get("donors", [])
    report = {
        "generated_at": now_iso(),
        "total_requests": len(requests),
        "approved_requests": len([r for r in requests if r.get("status") == "approved"]),
        "rejected_requests": len([r for r in requests if r.get("status") == "rejected"]),
        "completed_requests": len([r for r in requests if r.get("status") == "completed"]),
        "available_donors": len([d for d in donors if d.get("available")]),
        "total_hospitals": len(data.get("hospitals", [])),
    }
    return jsonify({"report": report})


@admin_reporting_bp.patch("/api/admin/requests/<int:request_id>/status")
@role_required("admin")
def update_request_status(request_id):
    payload = request.get_json(silent=True) or {}
    status = (payload.get("status") or "").strip().lower()

    if status not in ALLOWED_REQUEST_STATUS:
        return jsonify({"error": "Invalid status"}), 400

    data = load_data()
    req = next((r for r in data["requests"] if r["id"] == request_id), None)
    if not req:
        return jsonify({"error": "Request not found"}), 404

    old_status = req.get("status")
    req["status"] = status
    req["updated_at"] = now_iso()

    if old_status != "approved" and status == "approved":
        requester_row = next(
            (h for h in data.get("hospitals", []) if h.get("id") == req.get("requester_id")), None
        )
        if not requester_row:
            requester_row = next(
                (u for u in data.get("users", []) if u.get("id") == req.get("requester_id")), None
            )
        requester_name = (
            (requester_row or {}).get("name")
            or req.get("hospital_name")
            or req.get("requester")
            or "Requester"
        )
        requester_phone = (requester_row or {}).get("phone", "")
        requester_email = (requester_row or {}).get("email", req.get("requester", ""))

        existing_pairs = {
            (n.get("donor_id"), n.get("request_id"), n.get("type"))
            for n in data.get("notifications", [])
        }
        next_notification_id = next_id(data.get("notifications", []), default_start=0)

        for donor_id in req.get("matched_donor_ids", []):
            key = (donor_id, req.get("id"), "request_approved")
            if key in existing_pairs:
                continue
            row = build_approval_notification(req, donor_id, requester_name, requester_phone, requester_email)
            row["id"] = next_notification_id
            next_notification_id += 1
            data["notifications"].insert(0, row)

    if old_status != "completed" and status == "completed":
        bg = req.get("bg")
        units = int(req.get("units", 0) or 0)
        row = next((i for i in data.get("inventory", []) if i.get("blood_group") == bg), None)
        if row:
            row["quantity"] = max(0, int(row.get("quantity", 0) or 0) - units)
            row["status"] = inventory_status_for_quantity(int(row.get("quantity", 0) or 0))
        else:
            data["inventory"].append(
                {
                    "id": next_id(data.get("inventory", []), default_start=0),
                    "blood_group": bg,
                    "quantity": 0,
                    "status": "out_of_stock",
                }
            )

    if old_status == "completed" and status != "completed":
        bg = req.get("bg")
        units = int(req.get("units", 0) or 0)
        row = next((i for i in data.get("inventory", []) if i.get("blood_group") == bg), None)
        if row:
            row["quantity"] = int(row.get("quantity", 0) or 0) + units
            row["status"] = inventory_status_for_quantity(int(row.get("quantity", 0) or 0))

    save_data(data)
    return jsonify({"message": "Request status updated", "request": req})

