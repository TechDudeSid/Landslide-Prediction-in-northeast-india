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
def fetch_elevation(coordinates):
    print("Fetching elevation data for generated points...")
    elevations = []
    for lat, lon in coordinates:
        response = requests.get(f"https://api.open-meteo.com/v1/elevation?latitude={lat}&longitude={lon}")
        if response.status_code == 200:
            data = response.json()
            elevation = data.get("elevation", 0)
            elevations.append(elevation)
            print(f"Fetched elevation: {elevation} meters for point ({lat}, {lon})")
        else:
            print(f"Failed to fetch elevation for point ({lat}, {lon}). Using default 0.")
            elevations.append(0)
    return elevations

# Function to calculate haversine distance
def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    R = 6371000  # Earth radius in meters
    return R * c

# Function to calculate slope
def calculate_slope(row, index, total):
    center_lat, center_lon, center_elevation = row['latitude'], row['longitude'], row['elevation(m)']
    print(f"\n[{index}/{total}] Processing center point ({center_lat}, {center_lon}) with elevation {center_elevation} meters...")
    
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
        print(f"Selected point with max elevation difference: ({lat2}, {lon2}, {max_elevation})")
        
        horizontal_distance = haversine(center_lat, center_lon, lat2, lon2)
        elevation_diff = abs(max_elevation - center_elevation)
        slope = np.degrees(np.arctan(elevation_diff / horizontal_distance))
        print(f"Calculated slope: {slope} degrees")
        return slope
    else:
        print("No valid points found. Setting slope to 0.")
        return 0  # Default slope if no valid points

# Load your dataset
file_path = 'SETA.xlsx'  # Replace with your file path
df = pd.read_excel(file_path)

# Add the slope column with progress tracking and estimated time
print("Calculating slopes for all rows...")
total_rows = len(df)

# Start time to calculate the estimated time to complete
start_time = time.time()

# Create a tqdm progress bar and calculate the slope for each row
slope_values = []
for idx, row in tqdm(df.iterrows(), total=total_rows, desc="Calculating Slopes", ncols=100):
    slope_values.append(calculate_slope(row, idx + 1, total_rows))

# Add the slopes to the dataframe
df['slope(degrees)'] = slope_values

# Save the updated dataset to a CSV file
output_file_path = 'A_coordinates_with_slope.csv'
df.to_csv(output_file_path, index=False)

# Calculate the elapsed time and estimated time to completion
elapsed_time = time.time() - start_time
estimated_time = (elapsed_time / (idx + 1)) * (total_rows - (idx + 1))

print(f"\nAll calculations completed. Updated dataset saved to {output_file_path}")
print(f"Elapsed time: {elapsed_time:.2f} seconds")
print(f"Estimated time to complete: {estimated_time:.2f} seconds")
