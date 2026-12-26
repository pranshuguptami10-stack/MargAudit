"""Import processed roads to PostGIS; requires DATABASE_URL and a migrated database."""
import argparse,os,sys
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from shapely.geometry import shape,MultiLineString
from geoalchemy2.shape import from_shape
from common import read_geojson
def main():
 p=argparse.ArgumentParser();p.add_argument("geojson");p.add_argument("--dry-run",action="store_true");a=p.parse_args();data=read_geojson(a.geojson)
 if a.dry_run:print(f"Validated structure: {len(data['features'])} features; database unchanged.");return
 load_dotenv(Path(__file__).resolve().parents[1]/".env")
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
 from app.models import Road
 url=os.environ.get("DATABASE_URL")
 if not url:raise SystemExit("Set DATABASE_URL. Run Alembic migration before import.")
 engine=create_engine(url);inserted=0;updated=0
 with Session(engine) as session:
  for feature in data["features"]:
   props=feature.get("properties",{});geom=shape(feature["geometry"])
   if geom.geom_type=="LineString":geom=MultiLineString([geom])
   src=str(props.get("source_id") or "")
   if not src:raise ValueError("Every imported road requires a source_id")
   road=session.scalar(select(Road).where(Road.source_id==src))
   if road is None:road=Road(source_id=src);session.add(road);inserted+=1
   else:updated+=1
   road.name=props.get("name") or None;road.classification=props.get("classification") or None;road.surface=props.get("surface") or None;road.length_m=props.get("length_m");road.source=props.get("source",data.get("metadata",{}).get("source","unknown"));road.source_url=props.get("source_url") or data.get("metadata",{}).get("source_url");road.license=props.get("license",data.get("metadata",{}).get("license"));road.verified=False;road.geometry=from_shape(geom,srid=4326)
  session.commit()
 print(f"Import complete. Inserted {inserted}, updated {updated}; all road records remain unverified until reviewed.")
if __name__=="__main__":main()
