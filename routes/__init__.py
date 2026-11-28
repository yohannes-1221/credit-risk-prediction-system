from flask import Blueprint

auth_bp = Blueprint("auth", __name__)
applicants_bp = Blueprint("applicants", __name__)
loans_bp = Blueprint("loans", __name__)
predictions_bp = Blueprint("predictions", __name__)

from . import auth, applicants, loans, predictions  # noqa: E402, F401