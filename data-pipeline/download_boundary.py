"""Fetch OSM administrative boundary candidate; verify against official district boundary before official use."""
import argparse,requests
from shapely.geometry import LineString,mapping
from shapely.ops import polygonize,unary_union
from common import write_geojson,source_metadata
URL="https://overpass.kumi.systems/api/interpreter"
def main():
 p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--endpoint",default=URL);a=p.parse_args()
 query='[out:json][timeout:90];relation["boundary"="administrative"]["name"~"Gwalior"]["admin_level"~"5|6|7"](25.0,77.0,27.0,80.0);out geom;'
 r=requests.post(a.endpoint,data={"data":query},headers={"User-Agent":"MargAudit-data-pipeline/0.1 (modest district boundary lookup)"},timeout=120);r.raise_for_status()
 try:elements=r.json().get("elements",[])
 except ValueError:raise SystemExit(f"Overpass returned a non-JSON response at {a.endpoint}; use a manually obtained boundary.")
 features=[]
 for relation in elements:
  outer=[];inner=[]
  for member in relation.get("members",[]):
   pts=[(pt["lon"],pt["lat"]) for pt in member.get("geometry",[]) if "lon" in pt and "lat" in pt]
   if len(pts)>1:(inner if member.get("role")=="inner" else outer).append(LineString(pts))
  if not outer:continue
  geom=unary_union(list(polygonize(unary_union(outer))))
  if inner:geom=geom.difference(unary_union(list(polygonize(unary_union(inner)))))
  if geom.is_empty or not geom.is_valid:continue
  features.append({"type":"Feature","geometry":mapping(geom),"properties":{"source_id":f"relation/{relation['id']}","name":relation.get("tags",{}).get("name"),"admin_level":relation.get("tags",{}).get("admin_level"),"verification_status":"unverified_osm_candidate","source":"OpenStreetMap","source_url":f"https://www.openstreetmap.org/relation/{relation['id']}","license":"ODbL-1.0"}})
 if not features:raise SystemExit("No matching OSM administrative relation found; use an authoritative manual district boundary.")
 write_geojson({"type":"FeatureCollection","metadata":source_metadata(a.endpoint,"OpenStreetMap Overpass administrative relation"),"features":features},a.out)
 print(f"Saved {len(features)} OSM boundary candidate(s) to {a.out}; independently verify district extent against Gwalior GIS or another authoritative district source.")
if __name__=="__main__":main()
