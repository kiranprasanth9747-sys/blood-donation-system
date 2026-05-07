from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def root():
    return render_template("home.html")


@pages_bp.route("/home")
def home():
    return render_template("home.html")


@pages_bp.route("/login")
def login_page():
    return render_template("login.html")


@pages_bp.route("/register")
def register_page():
    return render_template("register.html")


@pages_bp.route("/search")
def search_page():
    return render_template("search.html")


@pages_bp.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


@pages_bp.route("/admin")
def admin_page():
    return render_template("admin.html")

