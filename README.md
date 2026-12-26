# MargAudit

MargAudit is a civic transparency MVP for exploring mapped roads, tracing sourced public works information, and reporting road conditions in Gwalior district, Madhya Pradesh.

## Current implementation

- **Backend:** FastAPI, SQLAlchemy 2, Pydantic, PostgreSQL/PostGIS, Alembic migrations, role-aware JWT authentication, and REST/GeoJSON endpoints.
- **Frontend:** Next.js App Router, TypeScript, Tailwind CSS, MapLibre GL JS, Recharts, and Lucide icons.
- **Data pipeline:** OSM boundary and road retrieval, GeoJSON normalization/clipping/length calculation, PMGSY manual conversion, validation, and PostGIS import.
- **Workflow:** Road exploration, project and finance provenance, complaint submission and tracking, admin record/document/complaint tools, and append-only audit entries.
- **Data integrity:** Seeded records are explicitly identified as demo data. Financial statistics include only verified, sourced records. No project or contractor claims are fabricated.

## Architecture

```text
frontend (Next.js) ── REST/GeoJSON ── backend (FastAPI)
                                          │
                                      SQLAlchemy
                                          │
                              PostgreSQL 16 + PostGIS
                                          │
                          data-pipeline (OSM / PMGSY)
```

## Requirements

- Docker Desktop with Docker Compose
- Node.js 20+ and npm (for frontend development outside Docker)
- Python 3.11+ (for backend/pipeline development outside Docker)

## Run locally

1. Copy `.env.example` to `.env` and set a unique `JWT_SECRET` and `ADMIN_PASSWORD`.
2. Start the database and API: `docker compose up --build`
3. Start the frontend in another terminal: `cd frontend; npm install; npm run dev`
4. Open `http://localhost:3000`. API docs are at `http://localhost:8000/docs`.
5. Create the initial admin with `docker compose exec api python -m app.seed_admin` using the credentials configured in `.env`.

The API can start before the first Alembic migration; apply it with `docker compose exec api alembic upgrade head`. Do not use the development JWT secret or demo credentials in deployment. Configure `NEXT_PUBLIC_API_URL` for the browser and `DATABASE_URL`, `CORS_ORIGINS`, and `UPLOAD_DIR` for the API.

## Data collection and attribution

The included scripts never invent roads. Run from the repository root:

```powershell
python -m pip install -r data-pipeline/requirements.txt
python data-pipeline/download_boundary.py --out data/raw/gwalior-boundary.geojson
python data-pipeline/extract_roads.py --boundary data/raw/gwalior-boundary.geojson --out data/raw/gwalior-roads.geojson
python data-pipeline/process_roads.py --boundary data/raw/gwalior-boundary.geojson --roads data/raw/gwalior-roads.geojson --out data/processed/roads.geojson
python data-pipeline/validate_data.py data/processed/roads.geojson
python data-pipeline/import_database.py data/processed/roads.geojson
```

Retrieval uses OpenStreetMap Nominatim and Overpass public services, which are rate-limited and are intended for modest one-off collection. Respect service policies, set a descriptive user agent, cache results, and use a regional Geofabrik extract for larger refreshes. OSM data is © OpenStreetMap contributors under the ODbL; preserve attribution and source metadata. PMGSY and MP portal data are not assumed to have an open API. Download an authorized dataset manually and convert it with `convert_pmgsy.py`; check its terms and document source URL, date, and license before import. The pipeline writes source metadata and rejects empty/invalid geometries. Length is calculated in a local metric CRS (UTM 43N) and geometries are served as EPSG:4326.

No verified Gwalior boundary or road file was present in the initial workspace. Obtain boundary from the OSM administrative relation as a convenience and cross-check against an authoritative district source before treating it as official. A successful network download is not represented as a verified government boundary.

## Government projects and financial data

`data-pipeline/templates/` contains CSV headers for projects, tenders, contractors, finances, documents, and road-project links. Import only records supported by public official documents. Keep unsupported values blank. A financial record is counted only when it is marked verified and has a linked source document; sanctioned, awarded, and actual expenditure are separate amounts. The project directory and complaint workflow remain useful when official datasets are unavailable.

For an authorized boundary Shapefile/GeoPackage, use `convert_boundary.py --source-url <URL> --license <license> --out <file.geojson> <file>`; the converter requires a declared CRS and labels the output unverified unless `--verified` is explicitly supplied after independent source review. The GeoSadak open-data instructions require accepting terms and entering a CAPTCHA, so the pipeline does not automate that portal.

## Authentication and administration

Users register and log in through `/api/auth/register` and `/api/auth/token`. JWT bearer tokens carry the database user role; admin writes are server-side protected. Set a unique `JWT_SECRET` of at least 32 characters, set the first admin password through the environment, and run `python -m app.seed_admin`. Uploads are size-limited and type/signature checked; complaint photos require owner/admin access, while uploaded project PDFs have public document routes. Configure durable private object storage and malware scanning before production. Authentication and general API requests have in-process rate limits; configure a shared limiter at the edge for multi-worker deployment. Change events are recorded in `audit_logs`.

## Geographical API

- `GET /api/roads?bbox=minLon,minLat,maxLon,maxLat&classification=...&search=...&limit=...` — GeoJSON FeatureCollection
- `GET /api/roads/{id}` and `/api/roads/{id}/projects`
- `GET /api/roads/nearby?lat=...&lon=...&radius_m=...`
- `GET /api/projects`, `/api/projects/{id}`, `/api/contractors`
- `GET /api/dashboard/statistics`
- `POST /api/complaints`, `GET /api/complaints`, `GET /api/complaints/{id}`
- Admin endpoints under `/api/admin`; schema at `/docs`

Map tiles use the configurable MapTiler style URL. Supply `NEXT_PUBLIC_MAP_STYLE_URL` with a suitable provider key or use a locally hosted style. Do not rely on OSM standard tiles for high-volume production traffic.

## Tests

Run backend tests with `cd backend; python -m pip install -r requirements.txt; pytest`. Run frontend checks with `cd frontend; npm install; npm run lint; npm run build`. Pipeline validation can be exercised with `python data-pipeline/validate_data.py <geojson>`. Spatial integration testing requires a running PostGIS database; the workspace did not include Docker/PostGIS.

## Deployment

Deploy the frontend to Vercel with `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_MAP_STYLE_URL`. Deploy the API and PostGIS to a managed Python/container host and managed PostgreSQL/PostGIS. Use TLS, private file storage, managed secrets, restrictive CORS, backups, and rate limiting at the edge. Never expose Supabase/service credentials or JWT secrets in `NEXT_PUBLIC_*` variables. Supabase Auth/Storage and Gemini document extraction are not required by this local MVP; a Gemini key can be integrated later without blocking core workflows.

## Hackathon demo

1. Start PostGIS/API and apply migrations.
2. Load actual OSM features through the pipeline, or explore the map when the data file is populated.
3. Register a citizen account, submit a complaint, and retain the returned reference.
4. Seed an admin locally and sign in to review the complaint and add project/document records.
5. Mark finance verified only after attaching a source document; observe the financial dashboard include only eligible records.

Until official records are imported, the application shows “Not available” for government finance/project information. There is no built-in demo financial dataset.

## Known limitations

- Public OSM retrieval can be unavailable or rate-limited; manual regional extract workflow is documented.
- PMGSY/MP systems have no assumed public download API; authorized manual import is supported.
- Local file uploads are for development; configure private object storage and malware scanning for production.
- AI PDF extraction is not enabled unless a future provider adapter and credentials are configured; manual review remains the publishing gate.
- Integration testing against a running PostGIS instance is required for spatial query changes.
