from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"data-pipeline"))
from validate_data import validate
def test_processed_road_geojson(tmp_path):
 p=tmp_path/"roads.geojson";p.write_text(json.dumps({"type":"FeatureCollection","metadata":{"source":"test"},"features":[{"type":"Feature","geometry":{"type":"MultiLineString","coordinates":[[[78,26],[78.01,26.01]]]},"properties":{"source_id":"way/1","source":"test","length_m":100}}]}))
 validate(p)
