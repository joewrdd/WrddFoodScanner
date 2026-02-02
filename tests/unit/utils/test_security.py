"""Tests for security utilities."""
import pytest

from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_token,
    hash_password,
    hash_token,
    validate_access_token,
    validate_password_strength,
    validate_refresh_token,
    verify_password,
)


class TestPasswordHashing:
    """Test password hashing functions."""

    def test_hash_password(self):
        """Test password hashing."""
        password = "SecurePass123"
        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 50  # bcrypt hash is long

    def test_verify_password_correct(self):
        """Test verifying correct password."""
        password = "SecurePass123"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test verifying incorrect password."""
        password = "SecurePass123"
        wrong_password = "WrongPass123"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_hash_token(self):
        """Test token hashing."""
        token = "some-secret-token"
        hashed = hash_token(token)

        assert hashed != token
        assert len(hashed) == 64  # SHA256 hex

    def test_generate_token(self):
        """Test token generation."""
        token1 = generate_token()
        token2 = generate_token()

        assert token1 != token2
        assert len(token1) > 20


class TestJWTTokens:
    """Test JWT token functions."""

    def test_create_access_token(self):
        """Test access token creation."""
        token = create_access_token("user-123")

        assert token is not None
        assert len(token) > 50

    def test_create_refresh_token(self):
        """Test refresh token creation."""
        token = create_refresh_token("user-123")

        assert token is not None
        assert len(token) > 50

    def test_decode_valid_token(self):
        """Test decoding valid token."""
        token = create_access_token("user-123", is_admin=True)
        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == "user-123"
        assert payload["type"] == "access"
        assert payload["admin"] is True

    def test_decode_invalid_token(self):
        """Test decoding invalid token."""
        payload = decode_token("invalid-token")

        assert payload is None

    def test_validate_access_token(self):
        """Test validating access token."""
        token = create_access_token("user-123")
        payload = validate_access_token(token)

        assert payload is not None
        assert payload["type"] == "access"

    def test_validate_refresh_token(self):
        """Test validating refresh token."""
        token = create_refresh_token("user-123")
        payload = validate_refresh_token(token)

        assert payload is not None
        assert payload["type"] == "refresh"

    def test_access_token_not_valid_as_refresh(self):
        """Test that access token is not valid as refresh token."""
        token = create_access_token("user-123")
        payload = validate_refresh_token(token)

        assert payload is None

    def test_refresh_token_not_valid_as_access(self):
        """Test that refresh token is not valid as access token."""
        token = create_refresh_token("user-123")
        payload = validate_access_token(token)

        assert payload is None


class TestPasswordValidation:
    """Test password strength validation."""

    def test_valid_password(self):
        """Test valid password."""
        is_valid, issues = validate_password_strength("SecurePass1")

        assert is_valid is True
        assert len(issues) == 0

    def test_password_too_short(self):
        """Test password too short."""
        is_valid, issues = validate_password_strength("Pass1")

        assert is_valid is False
        assert any("8 characters" in issue for issue in issues)

    def test_password_too_long(self):
        """Test password too long."""
        long_password = "A" * 129 + "a1"
        is_valid, issues = validate_password_strength(long_password)

        assert is_valid is False
        assert any("128 characters" in issue for issue in issues)

    def test_password_no_uppercase(self):
        """Test password without uppercase."""
        is_valid, issues = validate_password_strength("password123")

        assert is_valid is False
        assert any("uppercase" in issue for issue in issues)

    def test_password_no_lowercase(self):
        """Test password without lowercase."""
        is_valid, issues = validate_password_strength("PASSWORD123")

        assert is_valid is False
        assert any("lowercase" in issue for issue in issues)

    def test_password_no_digit(self):
        """Test password without digit."""
        is_valid, issues = validate_password_strength("PasswordOnly")

        assert is_valid is False
        assert any("digit" in issue for issue in issues)

    def test_password_multiple_issues(self):
        """Test password with multiple issues."""
        is_valid, issues = validate_password_strength("short")

        assert is_valid is False
        assert len(issues) >= 2  # Too short + no uppercase + no digit
