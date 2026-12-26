"""Convert an authorized PMGSY/GeoSadak Shapefile or GeoJSON to reviewable EPSG:4326 GeoJSON."""
import argparse,geopandas as gpd
from common import write_geojson
def main():
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--out",required=True);p.add_argument("--source-url",required=True);p.add_argument("--license",required=True);a=p.parse_args()
 frame=gpd.read_file(a.input)
 if frame.crs is None:raise SystemExit("Input CRS is missing. Supply a correctly tagged GIS file; coordinates are not guessed.")
 frame=frame.to_crs("EPSG:4326");features=[]
 for _,r in frame.iterrows():
  props={str(k):None if str(v)=="nan" else str(v) for k,v in r.drop(labels="geometry").items()};features.append({"type":"Feature","geometry":r.geometry.__geo_interface__,"properties":{"source_id":props.get("id") or props.get("ID") or props.get("objectid") or props.get("OBJECTID"),"name":props.get("name") or props.get("NAME"),"classification":props.get("road_type") or props.get("ROAD_TYPE"),"source":"PMGSY/GeoSadak (manual import)","source_url":a.source_url,"license":a.license,"original_attributes":props}})
 write_geojson({"type":"FeatureCollection","metadata":{"source":"PMGSY/GeoSadak (manual import)","source_url":a.source_url,"license":a.license,"crs":"EPSG:4326","verification_status":"unverified_import"},"features":features},a.out);print(f"Converted {len(features)} features. Review field mapping and license before importing.")
if __name__=="__main__":main()
