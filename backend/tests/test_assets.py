import pytest
from app.models.user import User
from app.models.project import Project
from app.models.data_asset import DataAsset
from app.core.security import get_password_hash


def get_auth_header(client, db, username="testuser", password="password123"):
    """Helper to get authentication header and create user."""
    user = User(
        username=username,
        email=f"{username}@example.com",
        password_hash=get_password_hash(password),
        role="admin"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    response = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, user.id


def create_test_project(client, db, headers, name="Test Project"):
    """Helper to create a test project."""
    response = client.post(
        "/api/v1/projects",
        json={"name": name, "storage_path": f"/data/{name.lower().replace(' ', '_')}"},
        headers=headers
    )
    return response.json()["id"]


class TestAssets:
    def test_create_asset(self, client, db):
        """Test asset creation."""
        headers, user_id = get_auth_header(client, db)
        project_id = create_test_project(client, db, headers)

        response = client.post(
            "/api/v1/assets",
            json={
                "file_name": "test_image.jpg",
                "file_path": "/data/test_project/test_image.jpg",
                "file_size": 1024,
                "file_type": "image/jpeg",
                "project_id": project_id
            },
            headers=headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["file_name"] == "test_image.jpg"
        assert data["file_size"] == 1024
        assert data["project_id"] == project_id

    def test_create_asset_invalid_project(self, client, db):
        """Test asset creation with invalid project."""
        headers, _ = get_auth_header(client, db)

        response = client.post(
            "/api/v1/assets",
            json={
                "file_name": "test_image.jpg",
                "file_path": "/data/test/test_image.jpg",
                "file_size": 1024,
                "file_type": "image/jpeg",
                "project_id": 9999
            },
            headers=headers
        )
        assert response.status_code == 404
        assert "Project not found" in response.json()["detail"]

    def test_list_assets(self, client, db):
        """Test listing assets."""
        headers, _ = get_auth_header(client, db)
        project_id = create_test_project(client, db, headers)

        # Create assets
        client.post(
            "/api/v1/assets",
            json={"file_name": "image1.jpg", "file_path": "/data/p/image1.jpg", "file_size": 100, "file_type": "image", "project_id": project_id},
            headers=headers
        )
        client.post(
            "/api/v1/assets",
            json={"file_name": "image2.jpg", "file_path": "/data/p/image2.jpg", "file_size": 200, "file_type": "image", "project_id": project_id},
            headers=headers
        )

        response = client.get(f"/api/v1/assets?project_id={project_id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_asset(self, client, db):
        """Test getting a single asset."""
        headers, _ = get_auth_header(client, db)
        project_id = create_test_project(client, db, headers)

        # Create asset
        create_response = client.post(
            "/api/v1/assets",
            json={"file_name": "test.jpg", "file_path": "/data/p/test.jpg", "file_size": 100, "file_type": "image", "project_id": project_id},
            headers=headers
        )
        asset_id = create_response.json()["id"]

        response = client.get(f"/api/v1/assets/{asset_id}", headers=headers)
        assert response.status_code == 200
        assert response.json()["file_name"] == "test.jpg"

    def test_update_asset(self, client, db):
        """Test updating an asset."""
        headers, _ = get_auth_header(client, db)
        project_id = create_test_project(client, db, headers)

        # Create asset
        create_response = client.post(
            "/api/v1/assets",
            json={"file_name": "original.jpg", "file_path": "/data/p/original.jpg", "file_size": 100, "file_type": "image", "project_id": project_id},
            headers=headers
        )
        asset_id = create_response.json()["id"]

        # Update asset status
        response = client.put(
            f"/api/v1/assets/{asset_id}",
            json={"status": "analyzed"},
            headers=headers
        )
        assert response.status_code == 200
        assert response.json()["status"] == "analyzed"

    def test_delete_asset(self, client, db):
        """Test deleting an asset."""
        headers, _ = get_auth_header(client, db)
        project_id = create_test_project(client, db, headers)

        # Create asset
        create_response = client.post(
            "/api/v1/assets",
            json={"file_name": "to_delete.jpg", "file_path": "/data/p/to_delete.jpg", "file_size": 100, "file_type": "image", "project_id": project_id},
            headers=headers
        )
        asset_id = create_response.json()["id"]

        # Delete asset
        response = client.delete(f"/api/v1/assets/{asset_id}", headers=headers)
        assert response.status_code == 204

        # Verify deleted
        response = client.get(f"/api/v1/assets/{asset_id}", headers=headers)
        assert response.status_code == 404
