import json
from datetime import date
from pathlib import Path
OSM_LICENSE="OpenStreetMap contributors, ODbL 1.0"
def read_geojson(path):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("type")!="FeatureCollection":raise ValueError("Expected GeoJSON FeatureCollection")
    return data
def write_geojson(data,path):
    Path(path).parent.mkdir(parents=True,exist_ok=True);Path(path).write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
def source_metadata(url,source,license=OSM_LICENSE):return {"source":source,"source_url":url,"license":license,"collected_at":date.today().isoformat()}
