from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
from geocode import sql

app = Flask(__name__)
CORS(app)
def connection():
    con = sql.create_connection("planning.db")
    return con
# Function to get database connection


@app.route('/')
def home():
    return send_file('map.html')

@app.route('/api/points')
def get_points():
    north = float(request.args.get('north'))
    south = float(request.args.get('south'))
    east = float(request.args.get('east'))
    west = float(request.args.get('west'))
    
    conn = connection()
    query = """
    SELECT latitude, longitude, ApplicationNumber, 
           ApplicationStatus, Decision, DevelopmentAddress
    FROM planning_applications_latlong
    WHERE latitude BETWEEN ? AND ?
    AND longitude BETWEEN ? AND ?
    LIMIT 1000
    """
    
    df = pd.read_sql_query(query, conn, params=[south, north, west, east])
    conn.close()
    return jsonify(df.to_dict('records'))

if __name__ == '__main__':
    app.run(debug=True)
