"""Integration tests for authentication flow."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestAuthFlow:
    """Test complete authentication flows."""

    async def test_signup_and_login(self, client: AsyncClient, test_user_data: dict):
        """Test signup followed by login."""
        # Signup
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

        # Login with same credentials
        login_data = {
            "email": test_user_data["email"],
            "password": test_user_data["password"],
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    async def test_signup_duplicate_email(self, client: AsyncClient, test_user_data: dict):
        """Test signup with duplicate email."""
        # First signup
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        assert response.status_code == 201

        # Second signup with same email
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()

    async def test_login_wrong_password(self, client: AsyncClient, test_user_data: dict):
        """Test login with wrong password."""
        # Signup first
        await client.post("/api/v1/auth/signup", json=test_user_data)

        # Login with wrong password
        login_data = {
            "email": test_user_data["email"],
            "password": "WrongPassword123",
        }
        response = await client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code == 401

    async def test_get_current_user(self, client: AsyncClient, test_user_data: dict):
        """Test getting current user info."""
        # Signup
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        token = response.json()["access_token"]

        # Get current user
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        user = response.json()
        assert user["email"] == test_user_data["email"]
        assert user["is_guest"] is False

    async def test_refresh_token(self, client: AsyncClient, test_user_data: dict):
        """Test refreshing access token."""
        # Signup
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        refresh_token = response.json()["refresh_token"]

        # Refresh token
        response = await client.post(
            "/api/v1/auth/refresh-token",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_logout(self, client: AsyncClient, test_user_data: dict):
        """Test logout revokes refresh token."""
        # Signup
        response = await client.post("/api/v1/auth/signup", json=test_user_data)
        refresh_token = response.json()["refresh_token"]

        # Logout
        response = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 204

        # Try to refresh - should fail
        response = await client.post(
            "/api/v1/auth/refresh-token",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 401

    async def test_guest_creation(self, client: AsyncClient):
        """Test guest account creation."""
        response = await client.post(
            "/api/v1/auth/guest",
            json={"device_id": "test-device-12345"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["scans_remaining"] == 3

    async def test_guest_returns_same_for_device(self, client: AsyncClient):
        """Test that same device gets same guest account."""
        device_id = "test-device-67890"

        # First request
        response1 = await client.post(
            "/api/v1/auth/guest",
            json={"device_id": device_id},
        )
        token1 = response1.json()["access_token"]

        # Get user info
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token1}"},
        )
        user_id_1 = response.json()["id"]

        # Second request with same device
        response2 = await client.post(
            "/api/v1/auth/guest",
            json={"device_id": device_id},
        )
        token2 = response2.json()["access_token"]

        # Get user info again
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token2}"},
        )
        user_id_2 = response.json()["id"]

        # Should be same user
        assert user_id_1 == user_id_2

    async def test_convert_guest_to_full_account(self, client: AsyncClient):
        """Test converting guest to full account."""
        # Create guest
        response = await client.post(
            "/api/v1/auth/guest",
            json={"device_id": "convert-test-device"},
        )
        token = response.json()["access_token"]

        # Convert to full account
        response = await client.post(
            "/api/v1/auth/convert-guest",
            json={
                "email": "converted@example.com",
                "password": "NewPassword123",
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        # Login with new credentials
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "converted@example.com",
                "password": "NewPassword123",
            },
        )
        assert response.status_code == 200

    async def test_unauthenticated_access(self, client: AsyncClient):
        """Test accessing protected endpoint without auth."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_invalid_token(self, client: AsyncClient):
        """Test accessing with invalid token."""
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert response.status_code == 401
