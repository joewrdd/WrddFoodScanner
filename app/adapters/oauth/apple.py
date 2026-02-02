"""Apple Sign In adapter."""
from typing import Optional

import jwt
from jwt import PyJWKClient

from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"


class AppleOAuthAdapter:
    """Apple Sign In verification adapter."""

    def __init__(self):
        self.client_id = settings.apple_client_id
        self._jwk_client = PyJWKClient(APPLE_KEYS_URL)

    async def verify_token(self, identity_token: str) -> Optional[dict]:
        """Verify Apple identity token and return user info."""
        if not self.client_id:
            logger.warning("Apple Sign In not configured")
            return None

        try:
            # Get signing key from Apple
            signing_key = self._jwk_client.get_signing_key_from_jwt(identity_token)

            # Decode and verify
            payload = jwt.decode(
                identity_token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.client_id,
                issuer=APPLE_ISSUER,
            )

            return {
                "apple_id": payload["sub"],
                "email": payload.get("email"),
                "email_verified": payload.get("email_verified", False),
                "is_private_email": payload.get("is_private_email", False),
            }

        except jwt.PyJWTError as e:
            logger.warning("Invalid Apple token", error=str(e))
            return None
        except Exception as e:
            logger.error("Apple token verification error", error=str(e))
            return None


# Singleton instance
apple_oauth = AppleOAuthAdapter()
