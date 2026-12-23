"""Tests for account routes (registration, profile, addresses, settings)."""

from app.models import User, Gender, Address
from app.extensions import db
from sqlalchemy import func
from unittest.mock import patch
import pytest

# ---------------------------------------------------------
# REGISTRATION
# ---------------------------------------------------------
def test_register_page_loads(client):
    """GET /account/register should render the registration page."""
    response = client.get("/account/register")
    assert response.status_code == 200


def test_login_page_loads(client):
    """GET /account/login should render the login page."""
    response = client.get("/account/login")
    assert response.status_code == 200


@patch("app.account.routes.check_email_validity")
def test_successful_registration(mock_email, client, app):
    mock_email.return_value = (
        True,
        "jane.smith@gmail.com"
    )

    data = {
        "first-name": "Jane",
        "middle-name": "Marie",
        "last-name": "Smith",
        "suffix": "Jr.",
        "gender": "Female",
        "email": "jane.smith@gmail.com",
        "phone": "9123456789",
        "password": "securepass123",
        "confirm_password": "securepass123",
    }

    response = client.post(
        "/account/register-account",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200

    mock_email.assert_called_once_with(
        "jane.smith@gmail.com"
    )

    with app.app_context():
        user = User.query.filter_by(
            email="jane.smith@gmail.com"
        ).first()

        assert user is not None
        assert user.first_name == "Jane"
        assert user.middle_name == "Marie"
        assert user.last_name == "Smith"
        assert user.suffix == "Jr."
        assert user.gender == Gender.FEMALE
        assert user.phone == "+639123456789"
        assert user.is_admin is False
        assert user.check_password("securepass123")

def test_registration_duplicate_email(client, user, app):
    """POST /account/register-account with existing email flashes error."""
    data = {
        "first-name": "Jane",
        "last-name": "Smith",
        "gender": "Female",
        "email": "john@example.com",
        "password": "securepass123",
    }
    response = client.post(
        "/account/register-account", data=data, follow_redirects=True
    )
    assert response.status_code == 200

    # Verify no duplicate was created
    with app.app_context():
        count = User.query.filter_by(email="john@example.com").count()
        assert count == 1


def test_registration_invalid_email(client):
    """POST /account/register-account with invalid email flashes error."""
    data = {
        "first-name": "Jane",
        "last-name": "Smith",
        "gender": "Female",
        "email": "not-an-email",
        "password": "securepass123",
    }
    response = client.post(
        "/account/register-account", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"error" in response.data.lower() or b"invalid" in response.data.lower()


def test_registration_missing_fields(client):
    """POST /account/register-account with missing required fields flashes error."""
    data = {
        "first-name": "",
        "last-name": "Smith",
        "gender": "Female",
        "email": "jane@example.com",
        "password": "",
    }
    response = client.post(
        "/account/register-account", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"required fields" in response.data.lower()


# ---------------------------------------------------------
# ACCOUNT SETTINGS (password change)
# ---------------------------------------------------------
def test_account_settings_requires_auth(client):
    """GET /account/settings without token redirects to login."""
    response = client.get("/account/settings", follow_redirects=True)
    assert response.status_code == 200


def test_account_settings_get(auth_client, user):
    """GET /account/settings renders settings page for authenticated user."""
    response = auth_client.get("/account/settings")
    assert response.status_code == 200


def test_account_settings_change_password(auth_client, user, app):
    """POST /account/settings updates the user's password."""
    data = {
        "current_password": "password123",
        "new_password": "newpassword456",
        "confirm_password": "newpassword456",
    }
    response = auth_client.post(
        "/account/settings", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"updated successfully" in response.data

    with app.app_context():
        updated = User.query.get(user.id)
        assert updated.check_password("newpassword456")


def test_account_settings_wrong_current_password(auth_client, user):
    """POST /account/settings with wrong current password flashes error."""
    data = {
        "current_password": "wrongpassword",
        "new_password": "newpassword456",
        "confirm_password": "newpassword456",
    }
    response = auth_client.post(
        "/account/settings", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"incorrect" in response.data.lower()


def test_account_settings_password_mismatch(auth_client, user):
    """POST /account/settings with mismatched new passwords flashes error."""
    data = {
        "current_password": "password123",
        "new_password": "newpassword456",
        "confirm_password": "differentpassword",
    }
    response = auth_client.post(
        "/account/settings", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"do not match" in response.data.lower()


def test_account_settings_short_password(auth_client, user):
    """POST /account/settings with too-short password flashes error."""
    data = {
        "current_password": "password123",
        "new_password": "short",
        "confirm_password": "short",
    }
    response = auth_client.post(
        "/account/settings", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"8 characters" in response.data


# ---------------------------------------------------------
# CUSTOMER PROFILE
# ---------------------------------------------------------
def test_customer_profile_requires_auth(client):
    """GET /account/customer-profile without token redirects."""
    response = client.get("/account/customer-profile", follow_redirects=True)
    assert response.status_code == 200


def test_customer_profile_get(auth_client, user):
    """GET /account/customer-profile renders profile page."""
    response = auth_client.get("/account/customer-profile")
    assert response.status_code == 200


@patch("app.account.routes.check_email_validity")
def test_customer_profile_update(
    mock_email, auth_client, user, app
):
    mock_email.return_value = (
        True,
        "johnny@example.com"
    )

    data = {
        "first_name": "Johnny",
        "middle_name": "Q.",
        "last_name": "Doe",
        "suffix": "Sr.",
        "gender": "Male",
        "email": "johnny@example.com",
        "phone": "+639876543210",
    }

    response = auth_client.post(
        "/account/customer-profile",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"updated successfully" in response.data

    mock_email.assert_called_once_with(
        "johnny@example.com"
    )

    with app.app_context():
        updated = db.session.get(User, user.id)

        assert updated is not None
        assert updated.first_name == "Johnny"
        assert updated.middle_name == "Q."
        assert updated.last_name == "Doe"
        assert updated.suffix == "Sr."
        assert updated.gender == Gender.MALE
        assert updated.email == "johnny@example.com"
        assert updated.phone == "+639876543210"

def test_customer_profile_duplicate_email(auth_client, user, app):
    """POST /account/customer-profile with existing email flashes error."""
    with app.app_context():
        other = User(
            first_name="Other",
            last_name="Person",
            gender=Gender.FEMALE,
            email="other@example.com",
            is_admin=False,
        )
        other.set_password("pass")
        db.session.add(other)
        db.session.commit()

    data = {
        "first_name": "Johnny",
        "last_name": "Doe",
        "gender": "Male",
        "email": "other@example.com",
    }
    response = auth_client.post(
        "/account/customer-profile", data=data, follow_redirects=True
    )
    assert response.status_code == 200

    # Verify email was not changed
    with app.app_context():
        updated = User.query.get(user.id)
        assert updated.email != "other@example.com"


# ---------------------------------------------------------
# ADDRESSES
# ---------------------------------------------------------
def test_add_address(auth_client, user, app):
    """POST /account/customer-addresses/add creates a new address."""
    data = {
        "recipient_name": "John Doe",
        "phone": "9123456789",
        "street_address": "123 Main St",
        "city": "Manila",
        "province": "Metro Manila",
        "postal_code": "1000",
    }
    response = auth_client.post(
        "/account/customer-addresses/add", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"added successfully" in response.data

    with app.app_context():
        addr = Address.query.filter_by(user_id=user.id).first()
        assert addr is not None
        assert addr.recipient_name == "John Doe"
        assert addr.phone == "+639123456789"
        assert addr.is_default is True


def test_add_address_missing_fields(auth_client, user):
    """POST /account/customer-addresses/add with missing fields flashes error."""
    data = {
        "recipient_name": "",
        "phone": "1234567890",
        "street_address": "123 Main St",
        "city": "Manila",
        "province": "Metro Manila",
        "postal_code": "1000",
    }
    response = auth_client.post(
        "/account/customer-addresses/add", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"complete all address fields" in response.data.lower()


def test_edit_address(auth_client, user, app):
    """POST /account/customer-addresses/<id>/edit updates an address."""
    with app.app_context():
        addr = Address(
            user_id=user.id,
            recipient_name="Old Name",
            phone="1234567890",
            street_address="Old St",
            city="Old City",
            province="Old Province",
            postal_code="1000",
            is_default=True,
        )
        db.session.add(addr)
        db.session.commit()
        addr_id = addr.id

    data = {
        "recipient_name": "New Name",
        "phone": "9876543210",
        "street_address": "New St",
        "city": "New City",
        "province": "New Province",
        "postal_code": "2000",
    }
    response = auth_client.post(
        f"/account/customer-addresses/{addr_id}/edit",
        data=data,
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"updated successfully" in response.data

    with app.app_context():
        updated = Address.query.get(addr_id)
        assert updated.recipient_name == "New Name"
        assert updated.city == "New City"
        assert updated.phone == "+639876543210"


@pytest.mark.parametrize("invalid_phone", ["912345678a", "912345678", "91234567890", "+649123456789", "8123456789"])
def test_rejects_invalid_phone_updates(auth_client, user, app, invalid_phone):
    with app.app_context():
        address = Address(
            user_id=user.id,
            recipient_name="John Doe",
            phone="+639123456789",
            street_address="Old Street",
            city="Manila",
            province="Metro Manila",
            postal_code="1000",
        )
        db.session.add(address)
        db.session.commit()
        address_id = address.id

    address_data = {
        "recipient_name": "New Name",
        "phone": invalid_phone,
        "street_address": "New Street",
        "city": "Manila",
        "province": "Metro Manila",
        "postal_code": "1000",
    }
    profile_data = {
        "first_name": "Johnny",
        "last_name": "Doe",
        "gender": "Male",
        "email": "john@example.com",
        "phone": invalid_phone,
    }

    for path, data in (
        ("/account/customer-profile", profile_data),
        ("/account/customer-addresses/add", address_data),
        (f"/account/customer-addresses/{address_id}/edit", address_data),
    ):
        response = auth_client.post(path, data=data, follow_redirects=True)
        assert response.status_code == 200
        assert b'class="profile-flash danger"' in response.data
        assert b"Enter 10 digits starting with 9 after +63." in response.data

    with app.app_context():
        assert db.session.get(User, user.id).first_name == "John"
        addresses = Address.query.filter_by(user_id=user.id).all()
        assert len(addresses) == 1
        assert addresses[0].phone == "+639123456789"
        assert addresses[0].street_address == "Old Street"


def test_edit_address_not_found(auth_client, user):
    """POST /account/customer-addresses/<id>/edit with invalid id flashes error."""
    data = {
        "recipient_name": "Name",
        "phone": "1234567890",
        "street_address": "St",
        "city": "City",
        "province": "Province",
        "postal_code": "1000",
    }
    response = auth_client.post(
        "/account/customer-addresses/99999/edit",
        data=data,
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"not found" in response.data.lower()


def test_delete_address(auth_client, user, app):
    """POST /account/customer-addresses/<id>/delete removes an address."""
    with app.app_context():
        addr = Address(
            user_id=user.id,
            recipient_name="To Delete",
            phone="1234567890",
            street_address="St",
            city="City",
            province="Province",
            postal_code="1000",
            is_default=False,
        )
        db.session.add(addr)
        db.session.commit()
        addr_id = addr.id

    response = auth_client.post(
        f"/account/customer-addresses/{addr_id}/delete",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"deleted successfully" in response.data

    with app.app_context():
        assert Address.query.get(addr_id) is None


def test_set_default_address(auth_client, user, app):
    """POST /account/customer-addresses/<id>/set-default sets default address."""
    with app.app_context():
        addr1 = Address(
            user_id=user.id,
            recipient_name="Addr 1",
            phone="111",
            street_address="St 1",
            city="City 1",
            province="Province 1",
            postal_code="1000",
            is_default=True,
        )
        addr2 = Address(
            user_id=user.id,
            recipient_name="Addr 2",
            phone="222",
            street_address="St 2",
            city="City 2",
            province="Province 2",
            postal_code="2000",
            is_default=False,
        )
        db.session.add_all([addr1, addr2])
        db.session.commit()
        db.session.refresh(addr1)
        db.session.refresh(addr2)
        db.session.expunge(addr1)
        db.session.expunge(addr2)
        addr1_id = addr1.id
        addr2_id = addr2.id

    response = auth_client.post(
        f"/account/customer-addresses/{addr2_id}/set-default",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"updated successfully" in response.data

    with app.app_context():
        a1 = Address.query.get(addr1_id)
        a2 = Address.query.get(addr2_id)
        assert a1.is_default is False
        assert a2.is_default is True
