# ==============================================================================
# matcher.py - The Core AI Matching Engine for the Annera Platform
# ==============================================================================

import math
from datetime import datetime

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculates the geographical distance between two points in kilometers
    using the Haversine formula.
    """
    R = 6371  # Radius of Earth in kilometers
    
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    
    a = (math.sin(dLat / 2)**2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon / 2)**2)
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    
    return distance

def find_best_matches(donation, recipients_list):
    """
    Finds the best recipient matches using a smarter, weighted scoring model.
    The model considers three factors:
    1. Distance: How far the recipient is.
    2. Capacity: How well the donation size matches the recipient's need.
    3. Priority: How long it has been since the recipient last received a donation.
    """
    # Extract donation details
    donation_lat = donation['latitude']
    donation_lon = donation['longitude']
    donation_quantity = donation['quantity']
    donation_type = donation['type']
    
    # Filter by food preference first
    possible_recipients = recipients_list
    if donation_type == 'Non-Veg':
        possible_recipients = [r for r in possible_recipients if r['preference'] == 'Any']
        
    if not possible_recipients:
        return []

    scores = []
    current_time = datetime.now()

    for recipient in possible_recipients:
        # --- Factor 1: Distance (Weight: 50%) ---
        dist = calculate_distance(donation_lat, donation_lon, recipient['latitude'], recipient['longitude'])
        
        # --- Factor 2: Capacity Mismatch (Weight: 20%) ---
        capacity_diff = abs(recipient['capacity'] - donation_quantity)
        
        # --- Factor 3: Priority based on need (Weight: 30%) ---
        days_since_donation = 0 # Assume 0 if no previous donation record
        if recipient.get('last_donation_date') and isinstance(recipient['last_donation_date'], datetime):
            days_since_donation = (current_time - recipient['last_donation_date']).days
        
        # A simple bonus: for each day without a donation, the priority increases.
        priority_bonus = days_since_donation * 0.5 

        # --- Final Weighted Score Calculation (lower is better) ---
        # A bonus is given (by subtracting from the score) to those who haven't received donations recently.
        score = (0.5 * dist) + (0.2 * capacity_diff) - (0.3 * priority_bonus)
        
        scores.append({
            'id': recipient['recipient_id'], 
            'name': recipient['name'], 
            'distance_km': dist, 
            'days_since_last_donation': days_since_donation,
            'score': score,
            'latitude': recipient['latitude'],   # Pass lat/lon for map markers on the dashboard
            'longitude': recipient['longitude']
        })
        
    # Sort the results by the final score in ascending order
    scores.sort(key=lambda x: x['score'])
    
    # Return the top 3 best matches
    return scores[:3]