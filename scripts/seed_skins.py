"""Seed skins and milestones database."""
import asyncio

from sqlalchemy import select

from app.persistence.database import get_db_context
from app.persistence.models.avatar import Milestone, MilestoneType, Skin, UnlockType

# Avatar skins
SKINS = [
    {
        "code": "default_green",
        "name": "Green Sprout",
        "description": "The default avatar - a friendly green sprout",
        "image_url": "/assets/avatars/green_sprout.png",
        "unlock_type": "default",
        "is_default": True,
        "sort_order": 0,
    },
    {
        "code": "apple",
        "name": "Happy Apple",
        "description": "A shiny red apple with a cheerful smile",
        "image_url": "/assets/avatars/apple.png",
        "unlock_type": "milestone",
        "sort_order": 1,
    },
    {
        "code": "carrot",
        "name": "Cool Carrot",
        "description": "An orange carrot wearing sunglasses",
        "image_url": "/assets/avatars/carrot.png",
        "unlock_type": "milestone",
        "sort_order": 2,
    },
    {
        "code": "broccoli",
        "name": "Super Broccoli",
        "description": "A mighty broccoli superhero",
        "image_url": "/assets/avatars/broccoli.png",
        "unlock_type": "milestone",
        "sort_order": 3,
    },
    {
        "code": "banana",
        "name": "Dancing Banana",
        "description": "A groovy banana ready to dance",
        "image_url": "/assets/avatars/banana.png",
        "unlock_type": "milestone",
        "sort_order": 4,
    },
    {
        "code": "avocado",
        "name": "Zen Avocado",
        "description": "A peaceful avocado in meditation",
        "image_url": "/assets/avatars/avocado.png",
        "unlock_type": "milestone",
        "sort_order": 5,
    },
    {
        "code": "strawberry",
        "name": "Sweet Strawberry",
        "description": "A cute strawberry with sparkles",
        "image_url": "/assets/avatars/strawberry.png",
        "unlock_type": "milestone",
        "sort_order": 6,
    },
    {
        "code": "orange",
        "name": "Citrus Champion",
        "description": "An energetic orange slice",
        "image_url": "/assets/avatars/orange.png",
        "unlock_type": "milestone",
        "sort_order": 7,
    },
    {
        "code": "golden_leaf",
        "name": "Golden Leaf",
        "description": "A rare golden leaf for dedicated scanners",
        "image_url": "/assets/avatars/golden_leaf.png",
        "unlock_type": "milestone",
        "sort_order": 8,
    },
    {
        "code": "rainbow_fruit",
        "name": "Rainbow Fruit Bowl",
        "description": "The ultimate reward - a magical rainbow fruit bowl",
        "image_url": "/assets/avatars/rainbow.png",
        "unlock_type": "milestone",
        "sort_order": 9,
    },
]

# Milestones
MILESTONES = [
    {
        "code": "first_scan",
        "name": "First Steps",
        "description": "Scan your first product",
        "milestone_type": "first_scan",
        "requirement_value": 1,
        "reward_skin": "apple",
        "icon": "star",
        "sort_order": 0,
    },
    {
        "code": "scan_10",
        "name": "Getting Started",
        "description": "Scan 10 products",
        "milestone_type": "total_scans",
        "requirement_value": 10,
        "reward_skin": "carrot",
        "icon": "flame",
        "sort_order": 1,
    },
    {
        "code": "scan_50",
        "name": "Health Explorer",
        "description": "Scan 50 products",
        "milestone_type": "total_scans",
        "requirement_value": 50,
        "reward_skin": "broccoli",
        "icon": "compass",
        "sort_order": 2,
    },
    {
        "code": "scan_100",
        "name": "Nutrition Ninja",
        "description": "Scan 100 products",
        "milestone_type": "total_scans",
        "requirement_value": 100,
        "reward_skin": "banana",
        "icon": "trophy",
        "sort_order": 3,
    },
    {
        "code": "unique_25",
        "name": "Variety Seeker",
        "description": "Scan 25 unique products",
        "milestone_type": "unique_scans",
        "requirement_value": 25,
        "reward_skin": "avocado",
        "icon": "grid",
        "sort_order": 4,
    },
    {
        "code": "unique_100",
        "name": "Product Master",
        "description": "Scan 100 unique products",
        "milestone_type": "unique_scans",
        "requirement_value": 100,
        "reward_skin": "strawberry",
        "icon": "crown",
        "sort_order": 5,
    },
    {
        "code": "streak_7",
        "name": "Week Warrior",
        "description": "Maintain a 7-day scanning streak",
        "milestone_type": "streak_days",
        "requirement_value": 7,
        "reward_skin": "orange",
        "icon": "calendar",
        "sort_order": 6,
    },
    {
        "code": "streak_30",
        "name": "Month Master",
        "description": "Maintain a 30-day scanning streak",
        "milestone_type": "streak_days",
        "requirement_value": 30,
        "reward_skin": "golden_leaf",
        "icon": "medal",
        "sort_order": 7,
    },
    {
        "code": "healthy_50",
        "name": "Healthy Hero",
        "description": "Scan 50 products with A or B Nutri-Score",
        "milestone_type": "healthy_choices",
        "requirement_value": 50,
        "reward_skin": "rainbow_fruit",
        "icon": "heart",
        "sort_order": 8,
    },
]


async def seed_skins_and_milestones():
    """Seed the skins and milestones tables."""
    async with get_db_context() as db:
        skin_map = {}

        # Seed skins
        print("Seeding skins...")
        for skin_data in SKINS:
            result = await db.execute(
                select(Skin).where(Skin.code == skin_data["code"])
            )
            existing = result.scalar_one_or_none()
            if existing:
                print(f"  Skipping {skin_data['code']} - already exists")
                skin_map[skin_data["code"]] = existing.id
                continue

            skin = Skin(
                code=skin_data["code"],
                name=skin_data["name"],
                description=skin_data.get("description"),
                image_url=skin_data["image_url"],
                unlock_type=skin_data["unlock_type"],
                is_default=skin_data.get("is_default", False),
                sort_order=skin_data["sort_order"],
            )
            db.add(skin)
            await db.flush()
            skin_map[skin_data["code"]] = skin.id
            print(f"  Added {skin_data['code']} - {skin_data['name']}")

        # Seed milestones
        print("\nSeeding milestones...")
        for milestone_data in MILESTONES:
            result = await db.execute(
                select(Milestone).where(Milestone.code == milestone_data["code"])
            )
            if result.scalar_one_or_none():
                print(f"  Skipping {milestone_data['code']} - already exists")
                continue

            reward_skin_id = None
            if "reward_skin" in milestone_data:
                reward_skin_id = skin_map.get(milestone_data["reward_skin"])

            milestone = Milestone(
                code=milestone_data["code"],
                name=milestone_data["name"],
                description=milestone_data["description"],
                milestone_type=milestone_data["milestone_type"],
                requirement_value=milestone_data["requirement_value"],
                reward_skin_id=reward_skin_id,
                icon=milestone_data.get("icon"),
                sort_order=milestone_data["sort_order"],
            )
            db.add(milestone)
            print(f"  Added {milestone_data['code']} - {milestone_data['name']}")

        print(f"\nSeeded {len(SKINS)} skins and {len(MILESTONES)} milestones")


if __name__ == "__main__":
    asyncio.run(seed_skins_and_milestones())
