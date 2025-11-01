import pandas as pd
import requests
import numpy as np

# Function to fetch elevation using Open-Elevation API
def fetch_elevation(lat, lon):
    print(f"Fetching elevation for coordinates ({lat}, {lon})...")
    url = f"https://api.open-elevation.com/api/v1/lookup?locations={lat},{lon}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()['results'][0]['elevation']
    else:
        print("Failed to fetch elevation.")
        return np.nan

# Function to calculate slope (simplified estimation)
def calculate_slope(elevations):
    if len(elevations) > 1:
        return abs(elevations[-1] - elevations[-2])
    return 0

# Function to fetch precipitation data using Open-Meteo API
def fetch_precipitation(lat, lon, timestamp):
    print(f"Fetching precipitation for coordinates ({lat}, {lon}) on {timestamp}...")
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=precipitation&start={timestamp}&end={timestamp}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json().get('hourly', {}).get('precipitation', [])
        return data[0] if data else 0
    else:
        print("Failed to fetch precipitation.")
        return np.nan

# Function to fetch soil moisture using Open-Meteo API
def fetch_soil_moisture(lat, lon, timestamp):
    print(f"Fetching soil moisture for coordinates ({lat}, {lon}) on {timestamp}...")
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=soil_moisture_0_1cm&start={timestamp}&end={timestamp}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json().get('hourly', {}).get('soil_moisture_0_1cm', [])
        return data[0] if data else 0
    else:
        print("Failed to fetch soil moisture.")
        return np.nan

# Function to estimate landslide probability
def estimate_landslide_probability(slope, soil_moisture, precipitation):
    return min(1, (0.5 * slope + 0.3 * soil_moisture + 0.2 * precipitation) / 100)

# Main processing function
def process_data(input_file, output_file):
    # Load the dataset
    print("Loading input data...")
    data = pd.read_csv(input_file)
    results = []

    for index, row in data.iterrows():
        lat, lon = row['Lat'], row['Long']
        timestamp = row['Origin Time'].split()[0]  # Assuming format 'YYYY-MM-DD'

        # Fetch data
        elevation = fetch_elevation(lat, lon)
        precipitation = fetch_precipitation(lat, lon, timestamp)
        soil_moisture = fetch_soil_moisture(lat, lon, timestamp)
        slope = calculate_slope([elevation])  # Simplified slope calculation
        landslide_prob = estimate_landslide_probability(slope, soil_moisture, precipitation)

        # Append results, including all original columns
        results.append({
            **row.to_dict(),  # Include original data
            "Elevation (feet)": elevation,
            "Slope (degrees)": slope,
            "Precipitation (mm/hr)": precipitation,
            "Soil Moisture (mm/hr)": soil_moisture,
            "Landslide Probability (0-1)": landslide_prob
        })

        print(f"Processed row {index + 1}/{len(data)}.")

    # Save results to a CSV file
    print("Saving results to output CSV...")
    output_df = pd.DataFrame(results)
    output_df.to_csv(output_file, index=False)
    print(f"Data saved to {output_file}")

# Example usage
input_file = 'Official Website of National Center of Seismology 2018-2024.csv'  # Path to your input CSV
output_file = 'landslide_probability_results.csv'  # Path to save the output
process_data(input_file, output_file)
