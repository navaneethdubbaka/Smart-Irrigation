from flask import Flask, render_template, request, jsonify,url_for
import pandas as pd
import os
import requests
from sklearn.ensemble import RandomForestClassifier
from datetime import datetime, timedelta


app = Flask(__name__)

crop_data = pd.read_csv(r"C:\Users\sushu\OneDrive\Desktop\datasets\stages_crops.csv")  # Replace with the actual path to stages_crops.csv

# Use an environment variable to store your API key for security
API_KEY = os.getenv('WEATHER_API_KEY', 'HMLYNR2QXH7RE7QBKKG38EE4H')
location = 'Visakhapatnam'

# Train RandomForest model (your existing code for weather prediction)
file_path = r"C:\Users\sushu\Downloads\Merged file.csv"  # Replace with your actual file path
data = pd.read_csv(file_path)
data_cleaned = data.drop(columns=['Unnamed: 9', 'dew'])
data_cleaned = data_cleaned.dropna()
X = data_cleaned.drop(columns=['conditions'])  # Features
y = data_cleaned['conditions']  # Target variable
rf_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
rf_classifier.fit(X, y)


# Weather API functions (unchanged)
def get_weather_data():
    try:
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d')
        url = f'https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/{location}/{start_date}/{end_date}?key={API_KEY}'
        response = requests.get(url)

        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error fetching weather data: {response.status_code}")
            return None
    except Exception as e:
        print(f"Exception during weather data fetch: {e}")
        return None
def predict_weather_condition(data):
    user_data = pd.DataFrame([[data['temperature'], data['humidity'], data['precip'], data['precipcover'],
                               data['windspeed'], data['sealevelpressure'], data['cloudcover']]],
                             columns=['temperature', 'humidity', 'precip', 'precipcover', 'windspeed',
                                      'sealevelpressure', 'cloudcover'])
    prediction = rf_classifier.predict(user_data)
    return prediction[0]


@app.route('/')
def index():
    return render_template('home.html')

@app.route('/sensors_data')
def sensors_data():
    # Your code here
    return render_template('sensors_data.html')


@app.route('/bluetooth')
def bluetooth():
    return render_template('bluetooth_control.html')


@app.route('/weather')
def weather():
    weather_data = get_weather_data()
    if weather_data:
        current_day_data = weather_data['days'][0]
        temp_fahrenheit = current_day_data.get('temp', 'N/A')
        temp_celsius = (temp_fahrenheit - 32) * 5 / 9 if temp_fahrenheit != 'N/A' else 'N/A'
        data = {
            'temperature': round(temp_celsius, 1),
            'description': current_day_data.get('conditions', 'N/A'),
            'humidity': current_day_data.get('humidity', 'N/A'),
            'wind': current_day_data.get('windspeed', 'N/A'),
            'precip': current_day_data.get('precip', 'N/A'),
            'precipcover': current_day_data.get('precipcover', 'N/A'),
            'pressure': current_day_data.get('pressure', 'N/A'),
            'cloudcover': current_day_data.get('cloudcover', 'N/A')
        }
        print("Processed Weather Data:", data)  # Debugging line
        return render_template('weather.html', data=data)
    else:
        return jsonify({'error': 'Unable to fetch weather data'}), 500


@app.route('/rainprediction', methods=['GET', 'POST'])
def rainprediction():
    if request.method == 'POST':
        try:
            weather_data = get_weather_data()
            if weather_data:
                predictions = []
                for day in weather_data.get('days', [])[:3]:
                    day_data = {
                        'temperature': (day.get('temp', 0) - 32) * 5 / 9,  # Convert to Celsius
                        'humidity': day.get('humidity', 0),
                        'precip': day.get('precip', 0),
                        'precipcover': day.get('precipcover', 0),
                        'windspeed': day.get('windspeed', 0),
                        'sealevelpressure': day.get('pressure', 0),
                        'cloudcover': day.get('cloudcover', 0)
                    }

                    condition = predict_weather_condition(day_data)
                    predictions.append({
                        'date': day.get('datetime', ''),
                        'temperature': day_data['temperature'],
                        'condition': condition
                    })

                return render_template('rainprediction.html', predictions=predictions)
            else:
                return jsonify({'error': 'Unable to fetch weather data'}), 500
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        return render_template('rainprediction.html')

@app.route('/cropstages', methods=['GET', 'POST'])
def cropstages():
    crops = crop_data['Crop Name'].unique()
    stages = ['Seed', 'Germination', 'Seedling', 'Vegetative Growth', 'Budding', 'Flowering', 'Fruiting', 'Yielding']
    selected_crop = None
    selected_stage = None
    stage_data = None

    if request.method == 'POST':
        selected_crop = request.form.get('crop')
        selected_stage = request.form.get('stage')

        if selected_crop and selected_stage:
            # Construct the column names based on the selected stage
            water_level_col = f'{selected_stage} Stage Water Level (mm)'
            n_col = f'{selected_stage} Stage N (ppm)'
            p_col = f'{selected_stage} Stage P (ppm)'
            k_col = f'{selected_stage} Stage K (ppm)'

            # Print column names for debugging
            print(f'Columns in DataFrame: {crop_data.columns.tolist()}')
            print(f'Selected Stage: {selected_stage}')
            print(f'Constructed Column Names: {water_level_col}, {n_col}, {p_col}, {k_col}')

            # Check if columns exist in the DataFrame
            if all(col in crop_data.columns for col in [water_level_col, n_col, p_col, k_col]):
                try:
                    # Retrieve data for the selected crop and stage
                    crop_stage_values = crop_data[crop_data['Crop Name'] == selected_crop].iloc[0]
                    stage_data = {
                        'Water Level (mm)': crop_stage_values[water_level_col],
                        'N (ppm)': crop_stage_values[n_col],
                        'P (ppm)': crop_stage_values[p_col],
                        'K (ppm)': crop_stage_values[k_col]
                    }
                except IndexError:
                    # Handle the case where the crop is not found in the DataFrame
                    stage_data = {
                        'Water Level (mm)': 'N/A',
                        'N (ppm)': 'N/A',
                        'P (ppm)': 'N/A',
                        'K (ppm)': 'N/A'
                    }
            else:
                # Handle the case where the columns do not exist
                stage_data = {
                    'Water Level (mm)': 'Column not found',
                    'N (ppm)': 'Column not found',
                    'P (ppm)': 'Column not found',
                    'K (ppm)': 'Column not found'
                }

    return render_template('cropstages.html', crops=crops, stages=stages, selected_crop=selected_crop,
                           selected_stage=selected_stage, stage_data=stage_data)



if __name__ == '__main__':
    app.run(debug=True)
