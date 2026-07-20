import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
import joblib # To save our trained model

def train_wastage_prediction_model():
    """
    Creates a mock dataset, trains a linear regression model to predict food wastage,
    and saves the trained model to a file.
    """
    # Step 1: Create a mock historical dataset for a hotel
    data = {
        'day_of_week': [1, 2, 3, 4, 5, 6, 7, 5, 6, 7, 3, 6, 7], # 1=Monday, 7=Sunday
        'is_weekend':  [0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 1, 1], # 1=Yes, 0=No
        'event_type':  [1, 1, 2, 1, 3, 2, 1, 3, 1, 3, 1, 2, 3], # 1=Regular, 2=Party, 3=Wedding
        'booked_guests': [50, 45, 150, 60, 500, 200, 80, 450, 120, 600, 40, 250, 550],
        'is_festival': [0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1],
        'food_wasted_kg': [5, 4, 18, 7, 60, 25, 10, 55, 15, 75, 5, 30, 70] # Target variable
    }
    df = pd.DataFrame(data)

    # Step 2: Prepare the data for training
    # We use all columns except the target variable as our features (X)
    features = ['day_of_week', 'is_weekend', 'event_type', 'booked_guests', 'is_festival']
    X = df[features]
    y = df['food_wasted_kg'] # This is what we want to predict

    # Step 3: Train the Linear Regression model
    # The model will learn the relationship between the features and the food wasted
    print("Training the wastage prediction model...")
    model = LinearRegression()
    model.fit(X, y)
    print("Model training complete.")

    # Step 4: Save the trained model to a file for later use in our Flask app
    model_filename = 'wastage_predictor.pkl'
    joblib.dump(model, model_filename)
    print(f"Model saved to {model_filename}")

    return model

def predict_new_event(model, event_details):
    """Uses the trained model to predict wastage for a new event."""
    
    # Convert the new event details into a DataFrame
    input_df = pd.DataFrame([event_details])
    
    # Make a prediction
    predicted_wastage = model.predict(input_df)
    
    return predicted_wastage[0]


# --- This block runs when you execute `python predictor.py` ---
if __name__ == "__main__":
    # Train the model (this only needs to be done once, or whenever we have new data)
    trained_model = train_wastage_prediction_model()
    
    print("\n--- Making a Prediction for a New Event ---")
    
    # Let's predict for a new event: A wedding on a Sunday (weekend) with 350 guests, which is also a festival day.
    new_event = {
        'day_of_week': 7,
        'is_weekend': 1,
        'event_type': 3,
        'booked_guests': 350,
        'is_festival': 1
    }
    
    prediction = predict_new_event(trained_model, new_event)
    
    print(f"Details of the new event: {new_event}")
    print(f"\n>>> Predicted Food Wastage: {prediction:.2f} kg")