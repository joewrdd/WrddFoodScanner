"""Load testing with Locust."""
from locust import HttpUser, between, task


class WrddUser(HttpUser):
    """Simulated user for load testing."""

    wait_time = between(1, 3)
    token = None

    def on_start(self):
        """Setup - create guest account."""
        import uuid

        device_id = f"locust-{uuid.uuid4()}"
        response = self.client.post(
            "/api/v1/auth/guest",
            json={"device_id": device_id},
        )
        if response.status_code == 200:
            self.token = response.json()["access_token"]

    @task(10)
    def health_check(self):
        """Check health endpoint."""
        self.client.get("/api/v1/health")

    @task(5)
    def get_profile(self):
        """Get user profile."""
        if self.token:
            self.client.get(
                "/api/v1/users/profile",
                headers={"Authorization": f"Bearer {self.token}"},
            )

    @task(3)
    def get_progress(self):
        """Get avatar progress."""
        if self.token:
            self.client.get(
                "/api/v1/avatar/progress",
                headers={"Authorization": f"Bearer {self.token}"},
            )

    @task(2)
    def get_milestones(self):
        """Get milestones."""
        if self.token:
            self.client.get(
                "/api/v1/avatar/milestones",
                headers={"Authorization": f"Bearer {self.token}"},
            )

    @task(1)
    def scan_product(self):
        """Scan a product."""
        if self.token:
            # Use a well-known barcode
            self.client.post(
                "/api/v1/products/3017620422003/scan",
                headers={"Authorization": f"Bearer {self.token}"},
                json={},
            )


class AdminUser(HttpUser):
    """Simulated admin user."""

    wait_time = between(2, 5)
    token = None

    def on_start(self):
        """Setup - login as admin."""
        # In real test, would need pre-created admin
        pass

    @task
    def view_stats(self):
        """View admin stats."""
        if self.token:
            self.client.get(
                "/api/v1/admin/stats",
                headers={"Authorization": f"Bearer {self.token}"},
            )
