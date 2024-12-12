import pandas as pd
from pyproj import Transformer

import geocode.sql as sql

con = sql.create_connection("planning.db")

planning_data = sql.get_property_data(con, "planning_applications", 1e6)

# transformer = Transformer.from_crs("EPSG:2157", "EPSG:4326")
transformer = Transformer.from_crs("EPSG:3857", "EPSG:4326")


# Convert all coordinates at once using vectorized operation
lat, lon = transformer.transform(
    planning_data['geometry_x'].values,
    planning_data['geometry_y'].values
)

# Add new columns to DataFrame
planning_data['latitude'] = lat
planning_data['longitude'] = lon

sql.load_data_into_table(con, table_name="planning_applications_latlong", data=planning_data, if_exists="replace")
