"""
Locust Performance & Load Testing Suite
========================================
Standard Locust file for interactive visual concurrency testing.

Usage:
  locust -f test/locustfile.py --host http://localhost:8000
"""

from locust import HttpUser, task, between
import random


class AttendanceSystemUser(HttpUser):
    """Simulates active user or camera stream querying backend endpoints."""

    wait_time = between(0.1, 1.5)  # Pause between tasks

    @task(5)
    def health_check(self):
        """Health check endpoint."""
        self.client.get("/health", name="/health")

    @task(3)
    def get_persons_list(self):
        """Fetch list of enrolled persons."""
        self.client.get("/people/list?limit=50", name="/people/list")

    @task(4)
    def get_today_attendance(self):
        """Fetch today's attendance logs."""
        self.client.get("/attendance/today", name="/attendance/today")

    @task(2)
    def get_dashboard_summary(self):
        """Fetch dashboard summary report."""
        self.client.get("/reports/summary", name="/reports/summary")

    @task(1)
    def get_cameras_list(self):
        """Fetch active camera stream configurations."""
        self.client.get("/cameras/list", name="/cameras/list")


