from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db

class FakeDb:
    def execute(self, query): return 1

def fake_db():
    yield FakeDb()

def test_health_uses_database_session_override():
    app.dependency_overrides[get_db]=fake_db
    try:
        response=TestClient(app).get("/api/health")
        assert response.status_code==200
        assert response.json()=={"status":"ok","database":"connected"}
    finally:
        app.dependency_overrides.clear()

def test_complaint_read_requires_login():
    response=TestClient(app).get("/api/complaints")
    assert response.status_code==401

def test_admin_write_requires_login():
    response=TestClient(app).post("/api/admin/projects",json={"name":"Test"})
    assert response.status_code==401
