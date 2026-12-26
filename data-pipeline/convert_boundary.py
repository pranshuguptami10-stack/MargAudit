"""Convert an authorized polygon boundary dataset (Shapefile, GeoPackage, or GeoJSON) to EPSG:4326."""
import argparse,geopandas as gpd
from common import write_geojson
def main():
 p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("--out",required=True);p.add_argument("--source-url",required=True);p.add_argument("--license",required=True);p.add_argument("--verified",action="store_true",help="Set only after confirming this is the official Gwalior district boundary");a=p.parse_args()
 frame=gpd.read_file(a.input)
 if frame.crs is None:raise SystemExit("Input CRS is missing. Coordinates are never guessed.")
 frame=frame.to_crs("EPSG:4326");features=[]
 for i,row in frame.iterrows():
  geom=row.geometry
  if geom is None or geom.is_empty or not geom.is_valid or geom.geom_type not in ("Polygon","MultiPolygon"):continue
  features.append({"type":"Feature","geometry":geom.__geo_interface__,"properties":{"source_id":str(row.get("id",row.get("ID",i))),"name":str(row.get("name",row.get("NAME",""))) or None,"verification_status":"verified" if a.verified else "unverified_candidate"}})
 if not features:raise SystemExit("No valid polygon geometries found.")
 write_geojson({"type":"FeatureCollection","metadata":{"source":"Manual GIS boundary import","source_url":a.source_url,"license":a.license,"output_crs":"EPSG:4326","verification_status":"verified" if a.verified else "unverified_candidate"},"features":features},a.out)
 print(f"Converted {len(features)} polygon features to {a.out}; verify source and district coverage before clipping roads.")
if __name__=="__main__":main()
