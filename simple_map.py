import folium
import pandas as pd

from geocode import sql

con = create_connection("planning.db")

# Assuming you already have your database connection
# Get the data
query = "SELECT latitude, longitude FROM planning_applications_latlong"
points_df = pd.read_sql_query(query, con)

# Create a map centered on Ireland
ireland_map = folium.Map(
    location=[53.4129, -8.2439],  # Center of Ireland approximately
    zoom_start=7
)

# Add points to the map
for idx, row in points_df.iterrows():
    folium.CircleMarker(
        location=[row['latitude'], row['longitude']],
        radius=3,
        color='red',
        fill=True
    ).add_to(ireland_map)

# Save the map
ireland_map.save('ireland_planning_applications.html')
