import pandas as pd
import requests
from tqdm import tqdm
from datetime import datetime
import pytz

# Step 1: Define the function to fetch precipitation data from the Open-Meteo API
def fetch_precipitation(latitude, longitude, month, year):
    """
    Fetch monthly precipitation data from Open-Meteo API for a given latitude, longitude, and month/year.
    
    Args:
        latitude (float): Latitude of the location.
        longitude (float): Longitude of the location.
        month (int): Month for which precipitation data is required (1-12).
        year (int): Year for which precipitation data is required.
    
    Returns:
        float: Total precipitation in mm for the month (returns None if data is unavailable).
    """
    try:
        # Step 2: Construct API URL for daily precipitation data for the given month
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}"
            f"&daily=precipitation_sum&start={year}-{month:02d}-01&end={year}-{month:02d}-28&timezone=UTC"
        )
        
        # Step 3: Make the request to the Open-Meteo API
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            # Step 4: Extract daily precipitation data
            daily_precipitation = data.get("daily", {}).get("precipitation_sum", [])
            
            # Step 5: Calculate the total precipitation for the month
            total_precipitation = sum(daily_precipitation)
            return total_precipitation
        else:
            # Step 6: Handle failed request (non-200 status code)
            print(f"Failed to fetch data for ({latitude}, {longitude}) in {year}-{month:02d}. HTTP {response.status_code}")
    except requests.exceptions.RequestException as e:
        # Step 7: Handle exceptions (e.g., network issues)
        print(f"Error fetching data: {e}")
    
    # Step 8: Return None if data is unavailable or error occurred
    return None

# Step 9: Load your dataset (read CSV and clean the column names)
file_path = 'coordinates only.csv'  # Replace with your file path
print(f"Loading dataset from {file_path}...")
df = pd.read_csv(file_path)

# Step 10: Clean column names (remove leading/trailing spaces and extra commas)
df.columns = df.columns.str.strip().str.replace(',', '', regex=False)

# Step 11: Display the number of rows loaded
print(f"Loaded {len(df)} rows from dataset.")

# Step 12: Initialize output CSV with precipitation data
output_file_path = 'dataset_with_precipitation.csv'
print(f"Initializing output CSV at {output_file_path}...")
header = ['timestamp', 'latitude', 'longitude', 'precipitation(mm)']
pd.DataFrame(columns=header).to_csv(output_file_path, index=False)

# Step 13: Fetch precipitation data for each row and update the dataset
total_rows = len(df)
print("Fetching precipitation data for all rows...")

# Step 14: Use tqdm to show progress bar
for idx, row in tqdm(df.iterrows(), total=total_rows, desc="Processing rows"):
    timestamp = row['Origin Time']  # Ensure timestamp is in correct format
    latitude = row['latitude']
    longitude = row['longitude']

    # Step 15: Convert IST to UTC if the timestamp is in IST
    if 'IST' in timestamp:
        # Step 16: Parse the timestamp and convert to UTC
        timestamp = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S IST")
        timestamp = timestamp.replace(tzinfo=pytz.timezone('Asia/Kolkata')).astimezone(pytz.utc)
        timestamp = timestamp.isoformat()

    # Step 17: Extract year and month from the timestamp
    date = datetime.fromisoformat(timestamp)
    month = date.month
    year = date.year

    # Step 18: Fetch precipitation data for the entire month
    precipitation = fetch_precipitation(latitude, longitude, month, year)

    # Step 19: Save the fetched data to the output CSV file
    partial_data = {
        'timestamp': timestamp,
        'latitude': latitude,
        'longitude': longitude,
        'precipitation(mm)': precipitation
    }
    
    # Step 20: Append the data to the CSV file (without header, because it was initialized already)
    partial_data_df = pd.DataFrame([partial_data])
    partial_data_df.to_csv(output_file_path, mode='a', header=False, index=False)

# Step 21: Final output message indicating all data has been processed
print(f"\nAll precipitation data fetched. Updated dataset saved to {output_file_path}")
