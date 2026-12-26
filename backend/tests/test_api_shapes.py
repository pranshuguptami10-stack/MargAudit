from pathlib import Path
def test_required_api_routes_are_declared():
 source=(Path(__file__).parents[1]/"app"/"main.py").read_text()
 for route in ("/api/roads","/api/roads/{road_id}","/api/roads/nearby","/api/projects","/api/contractors","/api/dashboard/statistics","/api/complaints","/api/admin/projects","/api/admin/documents","/api/health"):
  assert route in source
