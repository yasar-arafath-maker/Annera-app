# ==============================================================================
# app.py - The Complete Backend Server for the Annera AI Platform
# v5.0 - Final Version with API Landing Page & Live Stats
# ==============================================================================

from flask import Flask, request, jsonify, render_template, redirect, url_for
import mysql.connector
from decimal import Decimal
import pandas as pd
import joblib

from matcher import find_best_matches

app = Flask(__name__)

db_config = {
    'host': 'localhost', 'user': 'root', 'password': '', 'database': 'annera_db'
}

try:
    predictor_model = joblib.load('wastage_predictor.pkl')
    print("* INFO: Wastage Prediction Model loaded successfully.")
except FileNotFoundError:
    predictor_model = None
    print("* WARNING: 'wastage_predictor.pkl' not found. Run predictor.py to create it.")

# ==============================================================================
# Helper Functions
# ==============================================================================
def get_recipients_from_db():
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM recipients")
    recipients = cursor.fetchall()
    for r in recipients:
        r['latitude'] = float(r['latitude'])
        r['longitude'] = float(r['longitude'])
        if r.get('last_donation_date'):
            r['last_donation_date'] = r['last_donation_date']
    cursor.close()
    conn.close()
    return recipients

# ==============================================================================
# Web Page Routes & Form Handlers
# ==============================================================================
@app.route('/')
def index():
    """Renders the beautiful API landing page with live stats from the database."""
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT COUNT(*) as count FROM donations WHERE status = 'Delivered'")
        donations_completed = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM recipients")
        recipients_registered = cursor.fetchone()['count']
        
        cursor.execute("SELECT SUM(quantity) as total_quantity FROM donations WHERE status = 'Delivered'")
        result = cursor.fetchone()
        meals_served = result['total_quantity'] if result['total_quantity'] else 0
        
        cursor.close()
        conn.close()
        
        stats_data = {
            "donations_completed": donations_completed,
            "recipients_registered": recipients_registered,
            "meals_served": int(meals_served)
        }
        
        return render_template('index.html', stats=stats_data)
        
    except Exception as e:
        return f"<h1>Error</h1><p>Could not connect to the database: {e}</p>", 500

@app.route('/dashboard')
def dashboard():
    """Renders the main admin dashboard page."""
    try:
        recipients_list = get_recipients_from_db()
        return render_template('dashboard.html', recipients=recipients_list)
    except Exception as e:
        return f"An error occurred: {str(e)}"

@app.route('/add', methods=['POST'])
def add_recipient_from_dashboard():
    """Handles the 'Add New Recipient' form submission from the dashboard."""
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        query = ("INSERT INTO recipients (name, latitude, longitude, capacity, preference) VALUES (%s, %s, %s, %s, %s)")
        cursor.execute(query, (request.form['name'], request.form['latitude'], request.form['longitude'], request.form['capacity'], request.form['preference']))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('dashboard'))
    except Exception as e:
        return f"An error occurred: {str(e)}"

# ==============================================================================
# API Endpoints
# ==============================================================================

@app.route('/create_donation', methods=['POST'])
def create_donation_and_find_match():
    # ... (code is the same)
    data = request.get_json()
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        query = ("INSERT INTO donations (donor_name, donor_lat, donor_lon, quantity, food_type, status) VALUES (%s, %s, %s, %s, %s, 'Pending')")
        cursor.execute(query, (data.get('donor_name', 'Dashboard Donor'), data['latitude'], data['longitude'], data['quantity'], data['type']))
        conn.commit()
        new_donation_id = cursor.lastrowid
        cursor.close()
        conn.close()
        all_recipients = get_recipients_from_db()
        best_matches = find_best_matches(data, all_recipients)
        return jsonify({'message': f'Donation #{new_donation_id} created!', 'donation_id': new_donation_id, 'matches': best_matches}), 201
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/predict_wastage', methods=['POST'])
def handle_wastage_prediction():
    # ... (code is the same)
    if predictor_model is None: return jsonify({'error': 'Prediction model not loaded.'}), 503
    event_data = request.get_json()
    try:
        features = ['day_of_week', 'is_weekend', 'event_type', 'booked_guests', 'is_festival']
        input_data = pd.DataFrame([event_data], columns=features)
        prediction = predictor_model.predict(input_data)
        return jsonify({'predicted_wastage_kg': round(prediction[0], 2)})
    except Exception as e: return jsonify({'error': str(e)}), 500

# --- Delivery Management & Tracking API Endpoints ---
@app.route('/donations/live', methods=['GET'])
def get_live_donations():
    # ... (code is the same)
    try:
        conn = mysql.connector.connect(**db_config)
        query = "SELECT d.donation_id, d.donor_name, d.quantity, d.status, d.donor_lat, d.donor_lon, d.volunteer_lat, d.volunteer_lon, r.name as recipient_name, r.latitude as recipient_lat, r.longitude as recipient_lon FROM donations d LEFT JOIN recipients r ON d.assigned_recipient_id = r.recipient_id WHERE d.status IN ('Pending', 'Assigned', 'InTransit') ORDER BY d.created_at DESC"
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query)
        live_donations = cursor.fetchall()
        for d in live_donations:
            for key, value in d.items():
                if isinstance(value, Decimal): d[key] = float(value)
        cursor.close()
        conn.close()
        return jsonify(live_donations), 200
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/donations/<int:donation_id>/assign', methods=['POST'])
def assign_donation(donation_id):
    # ... (code is the same)
    recipient_id = request.get_json().get('recipient_id')
    if not recipient_id: return jsonify({'error': 'Recipient ID is required'}), 400
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        query = "UPDATE donations SET assigned_recipient_id = %s, status = 'Assigned' WHERE donation_id = %s"
        cursor.execute(query, (recipient_id, donation_id))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': f'Donation #{donation_id} assigned successfully!'}), 200
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/donations/<int:donation_id>/pickup', methods=['POST'])
def pickup_donation(donation_id):
    # ... (code is the same)
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT donor_lat, donor_lon FROM donations WHERE donation_id = %s", (donation_id,))
        donation = cursor.fetchone()
        if not donation: return jsonify({'error': 'Donation not found'}), 404
        volunteer_lat, volunteer_lon = donation['donor_lat'], donation['donor_lon']
        query = "UPDATE donations SET status = 'InTransit', volunteer_lat = %s, volunteer_lon = %s WHERE donation_id = %s"
        cursor.execute(query, (volunteer_lat, volunteer_lon, donation_id))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Donation is now In Transit!'}), 200
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/donations/<int:donation_id>/update_location', methods=['POST'])
def update_volunteer_location(donation_id):
    # ... (code is the same)
    data = request.get_json()
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        query = "UPDATE donations SET volunteer_lat = %s, volunteer_lon = %s WHERE donation_id = %s"
        cursor.execute(query, (data['lat'], data['lon'], donation_id))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Location updated'}), 200
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/donations/<int:donation_id>/deliver', methods=['POST'])
def deliver_donation(donation_id):
    # ... (code is the same)
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        query_donation = "UPDATE donations SET status = 'Delivered', delivered_at = NOW() WHERE donation_id = %s"
        cursor.execute(query_donation, (donation_id,))
        cursor.execute("SELECT assigned_recipient_id FROM donations WHERE donation_id = %s", (donation_id,))
        result = cursor.fetchone()
        recipient_id = result['assigned_recipient_id']
        if recipient_id:
            query_recipient = "UPDATE recipients SET last_donation_date = NOW() WHERE recipient_id = %s"
            cursor.execute(query_recipient, (recipient_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Donation successfully delivered!'}), 200
    except Exception as e: return jsonify({'error': str(e)}), 500

# --- Run the Flask Server ---
if __name__ == '__main__':
    app.run(debug=True)