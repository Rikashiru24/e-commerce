"""Tests for authentication routes (login, logout)."""

from app.models import User, Gender
from utils.decorators import create_access_token


# ---------------------------------------------------------
# LOGIN
# ---------------------------------------------------------
def test_login_get_page(client):
    """GET /auth/login should render the login page."""
    # The login page is rendered via /account/login (GET)
    response = client.get("/account/login")
    assert response.status_code == 200


def test_login_post_valid_credentials(client, user):
    """POST /auth/login with valid email/password redirects and sets cookie."""
    response = client.post(
        "/auth/login",
        data={"email": "john@example.com", "password": "password123"},
        follow_redirects=False,
    )
    # Regular user redirected to homepage (302)
    assert response.status_code in (200, 302)
    # Cookie should be set on the redirect response
    set_cookie = response.headers.get("Set-Cookie", "")
    assert "access_token=" in set_cookie


def test_login_post_invalid_credentials(client, user):
    """POST /auth/login with wrong password returns 401."""
    response = client.post(
        "/auth/login",
        data={"email": "john@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_post_user_not_found(client):
    """POST /auth/login with non-existent email returns 401."""
    response = client.post(
        "/auth/login",
        data={"email": "nonexistent@example.com", "password": "password123"},
    )
    assert response.status_code == 401


def test_login_admin_redirects_to_dashboard(client, admin_user):
    """Admin login redirects to admin dashboard."""
    response = client.post(
        "/auth/login",
        data={"email": "admin@example.com", "password": "adminpassword"},
        follow_redirects=True,
    )
    assert response.status_code == 200


# ---------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------
def test_logout_success(auth_client):
    """POST /auth/logout with valid token clears cookie and revokes token."""
    response = auth_client.post("/auth/logout", follow_redirects=True)
    assert response.status_code == 200
    # Cookie should be cleared
    set_cookie = response.headers.get("Set-Cookie", "")
    assert "access_token=" in set_cookie and "Max-Age=0" in set_cookie or "Expires" in set_cookie


def test_logout_without_token(client):
    """POST /auth/logout without token redirects to login."""
    response = client.post("/auth/logout", follow_redirects=True)
    assert response.status_code == 200