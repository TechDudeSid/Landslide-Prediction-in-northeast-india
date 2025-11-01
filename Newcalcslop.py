import numpy as np
import requests
import pandas as pd
from tqdm import tqdm
import time

# Function to generate 60 points on a circle
def generate_circle_coordinates(center_lat, center_lon, radius=100):
    print(f"Generating 60 points around center ({center_lat}, {center_lon}) with radius {radius} meters...")
    coordinates = []
    for angle in np.linspace(0, 2 * np.pi, 18, endpoint=False):
        delta_lat = (radius / 6371000) * np.cos(angle) * (180 / np.pi)
        delta_lon = (radius / 6371000) * np.sin(angle) * (180 / np.pi) / np.cos(np.radians(center_lat))
        coordinates.append((center_lat + delta_lat, center_lon + delta_lon))
    print(f"Generated {len(coordinates)} points.")
    return coordinates

# Function to fetch elevation for a list of coordinates using Open-Meteo API
def fetch_elevation(coordinates, retries=3, delay=5):
    print("Fetching elevation data for points...")
    elevations = []
    for lat, lon in coordinates:
        attempt = 0
        while attempt < retries:
            try:
                print(f"Attempting to fetch elevation for point ({lat}, {lon})...")
                response = requests.get(f"https://api.open-meteo.com/v1/elevation?latitude={lat}&longitude={lon}", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    elevation = data.get("elevation", 0)
                    elevations.append(elevation)
                    print(f"Successfully fetched elevation: {elevation} meters for point ({lat}, {lon})")
                    break
                else:
                    print(f"Failed to fetch elevation, retrying... ({attempt+1}/{retries})")
                    attempt += 1
                    time.sleep(delay)  # Retry after delay
            except requests.exceptions.Timeout:
                print(f"Timeout error, retrying... ({attempt+1}/{retries})")
                attempt += 1
                time.sleep(delay)  # Retry after delay
            except requests.exceptions.RequestException:
                print(f"Request error, retrying... ({attempt+1}/{retries})")
                attempt += 1
                time.sleep(delay)  # Retry after delay
        else:
            print(f"Failed to fetch elevation after {retries} attempts. Using default 0.")
            elevations.append(0)  # Default elevation if retries exceed
    return elevations

# Function to calculate haversine distance
def haversine(lat1, lon1, lat2, lon2):
    print(f"Calculating haversine distance between ({lat1}, {lon1}) and ({lat2}, {lon2})...")
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    R = 6371000  # Earth radius in meters
    distance = R * c
    print(f"Calculated haversine distance: {distance} meters.")
    return distance

# Function to calculate slope
def calculate_slope(row, index, total, output_file):
    print(f"\n[{index}/{total}] Processing center point ({row['latitude']}, {row['longitude']}) with elevation {row['elevation(m)']} meters...")
    center_lat, center_lon, center_elevation = row['latitude'], row['longitude'], row['elevation(m)']
    
    # Generate circle coordinates and fetch elevation data
    circle_coordinates = generate_circle_coordinates(center_lat, center_lon)
    elevations = fetch_elevation(circle_coordinates)

    # Find the point with the greatest elevation difference
    max_diff = -np.inf
    selected_point = None
    for i, (lat, lon) in enumerate(circle_coordinates):
        diff = abs(elevations[i] - center_elevation)
        if diff > max_diff:
            max_diff = diff
            selected_point = (lat, lon, elevations[i])

    if selected_point:
        lat2, lon2, max_elevation = selected_point
        print(f"Selected point with max elevation difference: ({lat2}, {lon2}) with elevation {max_elevation} meters.")
        
        # Calculate slope
        horizontal_distance = haversine(center_lat, center_lon, lat2, lon2)
        elevation_diff = abs(max_elevation - center_elevation)
        slope = np.degrees(np.arctan(elevation_diff / horizontal_distance))
        print(f"Calculated slope: {slope} degrees.")
    else:
        print("No valid points found. Setting slope to 0.")
        slope = 0  # Default slope if no valid points

    # Write partial data to CSV immediately to retain progress
    partial_data = {
        'latitude': row['latitude'],
        'longitude': row['longitude'],
        'slope(degrees)': slope
    }
    partial_data_df = pd.DataFrame([partial_data])
    partial_data_df.to_csv(output_file, mode='a', header=False, index=False)
    print(f"Partial data saved to CSV for point ({row['latitude']}, {row['longitude']}) with slope {slope} degrees.")

    return slope

# Load your dataset
file_path = 'set_b.xlsx'  # Replace with your file path
print(f"Loading dataset from {file_path}...")
df = pd.read_excel(file_path)
print(f"Loaded {len(df)} rows from dataset.")

# Initialize output CSV with column headers
output_file_path = 'B_with_slope.csv'
print(f"Initializing output CSV at {output_file_path}...")
header = ['latitude', 'longitude', 'slope(degrees)']
pd.DataFrame(columns=header).to_csv(output_file_path, index=False)

# Add the slope column with progress tracking
total_rows = len(df)
print("Calculating slopes for all rows...")

# Using tqdm for progress bar
for idx, row in tqdm(df.iterrows(), total=total_rows, desc="Processing rows"):
    calculate_slope(row, idx + 1, total_rows, output_file_path)

print(f"\nAll calculations completed. Updated dataset saved to {output_file_path}")
