import datetime as dt
import json
# import sqlite3


import pandas as pd
import requests


responses = []
failed_index = []
results_df = pd.DataFrame()
BASE_URL = "https://services.arcgis.com/NzlPQPKn5QF9v2US/arcgis/rest/services/IrishPlanningApplications/FeatureServer/0/query?where=1%3D1&objectIds={id}&geometry=&geometryType=esriGeometryEnvelope&inSR=&spatialRel=esriSpatialRelIntersects&resultType=none&distance=0.0&units=esriSRUnit_Meter&relationParam=&returnGeodetic=false&outFields=*&returnGeometry=true&featureEncoding=esriDefault&multipatchOption=xyFootprint&maxAllowableOffset=&geometryPrecision=&outSR=&defaultSR=&datumTransformation=&applyVCSProjection=false&returnIdsOnly=false&returnUniqueIdsOnly=false&returnCountOnly=false&returnExtentOnly=false&returnQueryGeometry=false&returnDistinctValues=false&cacheHint=false&collation=&orderByFields=&groupByFieldsForStatistics=&outStatistics=&having=&resultOffset=&resultRecordCount=&returnZ=false&returnM=false&returnTrueCurves=false&returnExceededLimitFeatures=true&quantizationParameters=&sqlFormat=none&f=json&token="

# BASE_URL = "https://services.arcgis.com/NzlPQPKn5QF9v2US/arcgis/rest/services/IrishPlanningApplications/FeatureServer/0/query?where=1%3D1&objectIds={id}"

for x in range(1, 100000):
    try:
        r = requests.get(BASE_URL.format(id=x))
        res = json.loads(r.content)
        features = res['features'][0]
        print(f"{x}, {r}")
        responses.append(features)
        att = [x['attributes'] for x in responses]
        geom = [x['geometry'] for x in responses]
        att_df = pd.DataFrame(att)
        att_df['geometry'] = geom
        results_df = pd.concat([results_df, att_df])
    except Exception as e:
        failed_index.append(x)
        print(e)
    finally:
        att_df.to_parquet(f'results/planning_results_{dt.datetime.now(dt.UTC).isoformat()}.parquet')
