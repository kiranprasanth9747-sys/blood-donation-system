import os

from flask import Flask

from bds.admin_reporting import admin_reporting_bp
from bds.blood_request_search import request_search_bp
from bds.core import ensure_data_file, print_access_urls
from bds.donor_management import donor_mgmt_bp
from bds.pages import pages_bp
from bds.user_management import user_mgmt_bp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "college-project-secret-key")

app.register_blueprint(pages_bp)
app.register_blueprint(user_mgmt_bp)
app.register_blueprint(donor_mgmt_bp)
app.register_blueprint(request_search_bp)
app.register_blueprint(admin_reporting_bp)


if __name__ == "__main__":
    ensure_data_file()
    port = int(os.environ.get("PORT", 5000))
    if os.environ.get("WERKZEUG_RUN_MAIN") is None:
        print_access_urls(port)
    app.run(host="0.0.0.0", port=port, debug=True)
