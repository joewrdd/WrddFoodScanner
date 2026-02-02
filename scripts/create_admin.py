"""Create an admin user."""
import asyncio
import sys

from sqlalchemy import select

from app.persistence.database import get_db_context
from app.persistence.models.user import AccountType, User
from app.utils.security import hash_password


async def create_admin(email: str, password: str):
    """Create an admin user."""
    async with get_db_context() as db:
        # Check if exists
        result = await db.execute(select(User).where(User.email == email.lower()))
        existing = result.scalar_one_or_none()

        if existing:
            if existing.is_admin:
                print(f"User {email} is already an admin")
            else:
                existing.is_admin = True
                print(f"Updated {email} to admin")
            return

        # Create admin user
        user = User(
            email=email.lower(),
            password_hash=hash_password(password),
            account_type=AccountType.EMAIL.value,
            is_admin=True,
            email_verified=True,
        )
        db.add(user)
        print(f"Created admin user: {email}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python scripts/create_admin.py <email> <password>")
        sys.exit(1)

    email = sys.argv[1]
    password = sys.argv[2]

    if len(password) < 8:
        print("Password must be at least 8 characters")
        sys.exit(1)

    asyncio.run(create_admin(email, password))
