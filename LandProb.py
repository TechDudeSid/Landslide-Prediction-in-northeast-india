import pandas as pd
import requests
import numpy as np
from math import atan2, degrees, radians, sin, cos, sqrt
from time import sleep

# Haversine formula to calculate distance between two points on the Earth's surface
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Radius of Earth in kilometers
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))  # Correct usage of atan2
    return R * c * 1000  # Distance in meters


# Fetch elevation data
def fetch_elevation(lat, lon):
    url = f"https://api.open-elevation.com/api/v1/lookup?locations={lat},{lon}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()['results'][0]['elevation']
    except Exception as e:
        print(f"Error fetching elevation: {e}")
    return np.nan

# Fetch precipitation data
def fetch_precipitation(lat, lon, timestamp):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=precipitation&start={timestamp}&end={timestamp}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json().get('hourly', {}).get('precipitation', [])
            return data[0] if data else 0
    except Exception as e:
        print(f"Error fetching precipitation: {e}")
    return np.nan

# Fetch soil moisture data
def fetch_soil_moisture(lat, lon, timestamp):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=soil_moisture_0_1cm&start={timestamp}&end={timestamp}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json().get('hourly', {}).get('soil_moisture_0_1cm', [])
            return data[0] if data else 0
    except Exception as e:
        print(f"Error fetching soil moisture: {e}")
    return np.nan

# Calculate slope between two points
def calculate_slope(elev1, elev2, dist):
    if dist > 0:
        return degrees(atan2(abs(elev2 - elev1), dist))  # Corrected usage of atan2
    return 0


# Estimate landslide probability
def estimate_landslide_probability(slope, soil_moisture, precipitation):
    return min(1, (0.5 * slope + 0.3 * soil_moisture + 0.2 * precipitation) / 100)

# Main processing function
def process_data(input_file, output_file):
    print("Loading input data...")
    data = pd.read_csv(input_file)
    results = []

    for i in range(len(data)):
        row = data.iloc[i]
        lat, lon = row['Lat'], row['Long']
        timestamp = row['Origin Time'].split()[0]  # Assuming format 'YYYY-MM-DD'

        elevation = fetch_elevation(lat, lon)
        precipitation = fetch_precipitation(lat, lon, timestamp)
        soil_moisture = fetch_soil_moisture(lat, lon, timestamp)

        # Calculate slope (requires the next point, if available)
        if i < len(data) - 1:
            next_row = data.iloc[i + 1]
            dist = haversine(lat, lon, next_row['Lat'], next_row['Long'])
            slope = calculate_slope(elevation, fetch_elevation(next_row['Lat'], next_row['Long']), dist)
        else:
            slope = 0

        landslide_prob = estimate_landslide_probability(slope, soil_moisture, precipitation)

        # Append results, including all original columns
        results.append({
            **row.to_dict(),
            "Elevation (feet)": elevation,
            "Slope (degrees)": slope,
            "Precipitation (mm/hr)": precipitation,
            "Soil Moisture (mm/hr)": soil_moisture,
            "Landslide Probability (0-1)": landslide_prob
        })

        print(f"Processed row {i + 1}/{len(data)}.")

    # Save results to a CSV file
    print("Saving results to output CSV...")
    output_df = pd.DataFrame(results)
    output_df.to_csv(output_file, index=False)
    print(f"Data saved to {output_file}")

# Example usage
input_file = 'Official Website of National Center of Seismology 2018-2024.csv'
output_file = 'landslide_probability_results.csv'
process_data(input_file, output_file)
