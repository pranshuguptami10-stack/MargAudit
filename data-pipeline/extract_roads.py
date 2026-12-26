"""Retrieve OSM highway ways within the supplied boundary using public Overpass."""
import argparse,requests
from shapely.geometry import shape
from common import read_geojson,write_geojson,source_metadata
URL="https://overpass-api.de/api/interpreter"
def main():
 p=argparse.ArgumentParser();p.add_argument("--boundary",required=True);p.add_argument("--out",required=True);p.add_argument("--endpoint",default=URL);a=p.parse_args();boundary=read_geojson(a.boundary)
 geom=shape(boundary["features"][0]["geometry"]);coords=geom.exterior.coords if geom.geom_type=="Polygon" else geom.geoms[0].exterior.coords;poly=" ".join(f"{lat} {lon}" for lon,lat in coords)
 query=f'[out:json][timeout:180];way[highway](poly:"{poly}");out geom tags;'
 r=requests.post(a.endpoint,data={"data":query},headers={"User-Agent":"MargAudit-data-pipeline/0.1 (one-off district road inventory)"},timeout=240);r.raise_for_status();payload=r.json();features=[]
 for item in payload.get("elements",[]):
  pts=[[p["lon"],p["lat"]] for p in item.get("geometry",[]) if "lon" in p and "lat" in p]
  if len(pts)<2:continue
  tags=item.get("tags",{});features.append({"type":"Feature","geometry":{"type":"LineString","coordinates":pts},"properties":{"source_id":f"way/{item['id']}","name":tags.get("name"),"classification":tags.get("highway"),"surface":tags.get("surface"),"source":"OpenStreetMap","source_url":f"https://www.openstreetmap.org/way/{item['id']}","license":"ODbL-1.0"}})
 write_geojson({"type":"FeatureCollection","metadata":source_metadata(a.endpoint,"OpenStreetMap Overpass API"),"features":features},a.out);print(f"Saved {len(features)} mapped road features. Missing OSM tags were not inferred.")
if __name__=="__main__":main()
