from flask import Blueprint, render_template, request, jsonify, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime

nutrition_bp = Blueprint('nutrition', __name__, template_folder='../templates/nutrition')

@nutrition_bp.route('/nutrition')
@login_required
def calorie_tracker():
    return render_template('nutrition/nutrition.html')