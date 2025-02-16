import argparse
import json

import pandas as pd
import requests


import geocode.sql as sql

parser = argparse.ArgumentParser()

parser.add_argument("--start-integer", default=1, type=int)
parser.add_argument("--end-integer", default=10, type=int)
parser.add_argument("--table-name", default="planning_applications", type=str)

args = parser.parse_args()

start = args.start_integer
end = args.end_integer
table_name = args.table_name

if end <= start:
    raise ValueError("end must be greater than start")

con = sql.create_connection("planning.db")
responses = []
failed_index = []
results_df = pd.DataFrame()

BASE_URL = "https://services.arcgis.com/NzlPQPKn5QF9v2US/arcgis/rest/services/IrishPlanningApplications/FeatureServer/0/query?where=1%3D1&objectIds={id}&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=json&token="


for x in range(start, end):
    try:
        r = requests.get(BASE_URL.format(id=x))
        res = json.loads(r.content)
        features = res["features"][0]
        print(f"{x}, {r}")
        responses.append(features)
        if x % 10 == 0:
            att = [x["attributes"] for x in responses]
            geom = [x["geometry"] for x in responses]
            geom_x = [x["x"] for x in geom]
            geom_y = [x["y"] for x in geom]
            att_df = pd.DataFrame(att)
            att_df["geometry_x"] = geom_x
            att_df["geometry_y"] = geom_y
            results_df = pd.concat([results_df, att_df])
            sql.load_data_into_table(
                con,
                table_name=table_name,
                data=results_df,
                if_exists="append",
            )
            ##reset state to avoid repeated applications
            responses = []
            # results_df = pd.DataFrame()
        else:
            continue
    except Exception as e:
        failed_index.append(x)
        print(e)
