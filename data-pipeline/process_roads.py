"""Repair, clip, calculate metric lengths in UTM 43N, emit EPSG:4326 GeoJSON."""
import argparse,geopandas as gpd
from shapely.geometry import shape,mapping,MultiLineString
from common import read_geojson,write_geojson
def main():
 p=argparse.ArgumentParser();p.add_argument("--boundary",required=True);p.add_argument("--roads",required=True);p.add_argument("--out",required=True);p.add_argument("--boundary-verified",action="store_true");a=p.parse_args()
 bd=read_geojson(a.boundary);rd=read_geojson(a.roads);boundary=gpd.GeoDataFrame(geometry=[shape(f["geometry"]) for f in bd["features"]],crs="EPSG:4326").to_crs("EPSG:32643").geometry.union_all();rows=[]
 for f in rd["features"]:
  g=shape(f["geometry"])
  if g.is_empty:continue
  if not g.is_valid:g=g.make_valid()
  if g.geom_type not in ("LineString","MultiLineString"):continue
  clipped=gpd.GeoSeries([g],crs="EPSG:4326").to_crs("EPSG:32643").iloc[0].intersection(boundary)
  if clipped.is_empty or clipped.geom_type not in ("LineString","MultiLineString"):continue
  length=clipped.length;out=clipped.simplify(0.15,preserve_topology=True)
  if out.geom_type=="LineString":out=MultiLineString([out])
  rows.append({"type":"Feature","geometry":mapping(gpd.GeoSeries([out],crs="EPSG:32643").to_crs("EPSG:4326").iloc[0]),"properties":{**f.get("properties",{}),"length_m":round(length,2),"boundary_verification":"verified" if a.boundary_verified else "unverified_candidate"}})
 write_geojson({"type":"FeatureCollection","metadata":{**rd.get("metadata",{}),"boundary_source":bd.get("metadata",{}),"boundary_verification":"verified" if a.boundary_verified else "unverified_candidate","length_crs":"EPSG:32643","output_crs":"EPSG:4326"},"features":rows},a.out);print(f"Processed {len(rows)} roads into {a.out}")
if __name__=="__main__":main()
