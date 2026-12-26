"""Validate a processed road GeoJSON file without silently repairing or inventing fields."""
import argparse
from shapely.geometry import shape
from common import read_geojson
def validate(path):
 data=read_geojson(path);errors=[];seen=set()
 for i,f in enumerate(data["features"]):
  p=f.get("properties",{});g=shape(f["geometry"]) if f.get("geometry") else None
  if g is None or g.is_empty:errors.append(f"feature {i}: empty geometry");continue
  if not g.is_valid:errors.append(f"feature {i}: invalid geometry")
  if g.geom_type not in ("LineString","MultiLineString"):errors.append(f"feature {i}: expected line geometry")
  if not p.get("source_id"):errors.append(f"feature {i}: missing source_id")
  sid=p.get("source_id")
  if sid in seen:errors.append(f"feature {i}: duplicate source_id {sid}")
  seen.add(sid)
  if not p.get("source"):errors.append(f"feature {i}: missing source")
  if p.get("length_m") is None or p.get("length_m",0)<=0:errors.append(f"feature {i}: missing or invalid length_m")
  if g.bounds[0]<-180 or g.bounds[2]>180 or g.bounds[1]<-90 or g.bounds[3]>90:errors.append(f"feature {i}: coordinates outside EPSG:4326 range")
 if errors:raise ValueError("\n".join(errors[:100]))
 print(f"Valid: {len(data['features'])} roads; source={data.get('metadata',{}).get('source','unspecified')}; boundary={data.get('metadata',{}).get('boundary_verification','unspecified')}")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("geojson");args=p.parse_args();validate(args.geojson)
