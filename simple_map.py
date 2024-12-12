import folium
from folium.plugins import MarkerCluster
import pandas as pd

from geocode import sql

con = sql.create_connection("planning.db")



# Get data with the columns you want to show in popups
query = """
SELECT latitude, longitude, ApplicationNumber, DevelopmentDescription, 
       DevelopmentAddress, ApplicationStatus, Decision 
FROM planning_applications_latlong
"""
points_df = pd.read_sql_query(query, con)

ireland_map = folium.Map(
    location=[53.4129, -8.2439],
    zoom_start=7
)

marker_cluster = MarkerCluster().add_to(ireland_map)



ireland_map = folium.Map(
    location=[53.4129, -8.2439],
    zoom_start=7
)

# Create a marker cluster
marker_cluster = MarkerCluster().add_to(ireland_map)


# Add points with popups
for idx, row in points_df.iterrows():
    # Create HTML for popup
    popup_html = f"""
    <b>Application:</b> {row['ApplicationNumber']}<br>
    <b>Status:</b> {row['ApplicationStatus']}<br>
    <b>Decision:</b> {row['Decision']}<br>
    <b>Address:</b> {row['DevelopmentAddress']}<br>
    <b>Description:</b> {row['DevelopmentDescription']}<br>
    """
    
    folium.CircleMarker(
        location=[row['latitude'], row['longitude']],
        radius=3,
        color='red',
        fill=True,
        popup=folium.Popup(popup_html, max_width=300)  # max_width controls popup width
    ).add_to(marker_cluster)

ireland_map.save('ireland_planning_applications_with_popups.html')



