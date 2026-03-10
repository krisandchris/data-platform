import pytest
from app.models.user import User
from app.models.project import Project
from app.core.security import get_password_hash


def get_auth_header(client, db, username="testuser", password="password123"):
    """Helper to get authentication header."""
    # Create user
    user = User(
        username=username,
        email=f"{username}@example.com",
        password_hash=get_password_hash(password),
        role="admin"
    )
    db.add(user)
    db.commit()

    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestProjects:
    def test_create_project(self, client, db):
        """Test project creation."""
        headers = get_auth_header(client, db)

        response = client.post(
            "/api/v1/projects",
            json={
                "name": "Test Project",
                "description": "A test project",
                "storage_path": "/data/test"
            },
            headers=headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Project"
        assert data["description"] == "A test project"
        assert data["storage_path"] == "/data/test"
        assert "id" in data

    def test_list_projects(self, client, db):
        """Test listing projects."""
        headers = get_auth_header(client, db)

        # Create two projects
        client.post(
            "/api/v1/projects",
            json={"name": "Project 1", "storage_path": "/data/p1"},
            headers=headers
        )
        client.post(
            "/api/v1/projects",
            json={"name": "Project 2", "storage_path": "/data/p2"},
            headers=headers
        )

        response = client.get("/api/v1/projects", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_project(self, client, db):
        """Test getting a single project."""
        headers = get_auth_header(client, db)

        # Create project
        create_response = client.post(
            "/api/v1/projects",
            json={"name": "Test Project", "storage_path": "/data/test"},
            headers=headers
        )
        project_id = create_response.json()["id"]

        # Get project
        response = client.get(f"/api/v1/projects/{project_id}", headers=headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Test Project"

    def test_get_nonexistent_project(self, client, db):
        """Test getting a non-existent project."""
        headers = get_auth_header(client, db)

        response = client.get("/api/v1/projects/9999", headers=headers)
        assert response.status_code == 404

    def test_update_project(self, client, db):
        """Test updating a project."""
        headers = get_auth_header(client, db)

        # Create project
        create_response = client.post(
            "/api/v1/projects",
            json={"name": "Original Name", "storage_path": "/data/test"},
            headers=headers
        )
        project_id = create_response.json()["id"]

        # Update project
        response = client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "Updated Name"},
            headers=headers
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    def test_delete_project(self, client, db):
        """Test deleting a project."""
        headers = get_auth_header(client, db)

        # Create project
        create_response = client.post(
            "/api/v1/projects",
            json={"name": "To Delete", "storage_path": "/data/test"},
            headers=headers
        )
        project_id = create_response.json()["id"]

        # Delete project
        response = client.delete(f"/api/v1/projects/{project_id}", headers=headers)
        assert response.status_code == 204

        # Verify deleted
        response = client.get(f"/api/v1/projects/{project_id}", headers=headers)
        assert response.status_code == 404

    def test_unauthorized_access(self, client, db):
        """Test accessing projects without authentication."""
        response = client.get("/api/v1/projects")
        assert response.status_code == 401
