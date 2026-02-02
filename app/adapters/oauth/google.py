"""Google OAuth adapter."""
from typing import Optional

from google.auth.transport import requests
from google.oauth2 import id_token

from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class GoogleOAuthAdapter:
    """Google OAuth verification adapter."""

    def __init__(self):
        self.client_id = settings.google_client_id

    async def verify_token(self, token: str) -> Optional[dict]:
        """Verify Google ID token and return user info."""
        if not self.client_id:
            logger.warning("Google OAuth not configured")
            return None

        try:
            idinfo = id_token.verify_oauth2_token(
                token,
                requests.Request(),
                self.client_id,
            )

            # Verify issuer
            if idinfo["iss"] not in ["accounts.google.com", "https://accounts.google.com"]:
                logger.warning("Invalid Google token issuer")
                return None

            return {
                "google_id": idinfo["sub"],
                "email": idinfo.get("email"),
                "email_verified": idinfo.get("email_verified", False),
                "name": idinfo.get("name"),
                "picture": idinfo.get("picture"),
            }

        except ValueError as e:
            logger.warning("Invalid Google token", error=str(e))
            return None


# Singleton instance
google_oauth = GoogleOAuthAdapter()
