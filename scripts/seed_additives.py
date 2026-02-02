"""Seed additives database."""
import asyncio

from sqlalchemy import select

from app.persistence.database import get_db_context
from app.persistence.models.additive import Additive, AdditiveCategory, RiskLevel

# Common food additives
ADDITIVES = [
    # Preservatives
    {"e_number": "E200", "name": "Sorbic acid", "category": "preservative", "risk_level": "safe"},
    {"e_number": "E202", "name": "Potassium sorbate", "category": "preservative", "risk_level": "safe"},
    {"e_number": "E210", "name": "Benzoic acid", "category": "preservative", "risk_level": "moderate", "health_concerns": "May trigger allergies in sensitive individuals"},
    {"e_number": "E211", "name": "Sodium benzoate", "category": "preservative", "risk_level": "moderate", "health_concerns": "May form benzene with vitamin C"},
    {"e_number": "E220", "name": "Sulphur dioxide", "category": "preservative", "risk_level": "moderate", "health_concerns": "May trigger asthma"},
    {"e_number": "E250", "name": "Sodium nitrite", "category": "preservative", "risk_level": "moderate", "health_concerns": "May form nitrosamines"},
    {"e_number": "E251", "name": "Sodium nitrate", "category": "preservative", "risk_level": "moderate", "health_concerns": "May form nitrosamines"},
    # Colorants
    {"e_number": "E100", "name": "Curcumin", "category": "colorant", "risk_level": "safe"},
    {"e_number": "E101", "name": "Riboflavin", "category": "colorant", "risk_level": "safe"},
    {"e_number": "E102", "name": "Tartrazine", "category": "colorant", "risk_level": "moderate", "health_concerns": "May cause hyperactivity in children"},
    {"e_number": "E110", "name": "Sunset Yellow FCF", "category": "colorant", "risk_level": "moderate", "health_concerns": "May cause hyperactivity in children"},
    {"e_number": "E120", "name": "Cochineal", "category": "colorant", "risk_level": "low", "health_concerns": "Not suitable for vegetarians"},
    {"e_number": "E122", "name": "Carmoisine", "category": "colorant", "risk_level": "moderate", "health_concerns": "May cause hyperactivity in children"},
    {"e_number": "E129", "name": "Allura Red AC", "category": "colorant", "risk_level": "moderate", "health_concerns": "May cause hyperactivity in children"},
    {"e_number": "E133", "name": "Brilliant Blue FCF", "category": "colorant", "risk_level": "low"},
    {"e_number": "E150a", "name": "Caramel color", "category": "colorant", "risk_level": "safe"},
    {"e_number": "E160a", "name": "Beta-carotene", "category": "colorant", "risk_level": "safe"},
    {"e_number": "E171", "name": "Titanium dioxide", "category": "colorant", "risk_level": "high", "health_concerns": "Banned in EU since 2022"},
    # Sweeteners
    {"e_number": "E950", "name": "Acesulfame K", "category": "sweetener", "risk_level": "low"},
    {"e_number": "E951", "name": "Aspartame", "category": "sweetener", "risk_level": "low", "health_concerns": "Not suitable for PKU patients"},
    {"e_number": "E952", "name": "Cyclamate", "category": "sweetener", "risk_level": "moderate", "health_concerns": "Banned in USA"},
    {"e_number": "E954", "name": "Saccharin", "category": "sweetener", "risk_level": "low"},
    {"e_number": "E955", "name": "Sucralose", "category": "sweetener", "risk_level": "safe"},
    {"e_number": "E960", "name": "Steviol glycosides", "category": "sweetener", "risk_level": "safe"},
    {"e_number": "E965", "name": "Maltitol", "category": "sweetener", "risk_level": "low", "health_concerns": "May cause digestive issues"},
    {"e_number": "E967", "name": "Xylitol", "category": "sweetener", "risk_level": "safe", "health_concerns": "Toxic to dogs"},
    # Emulsifiers
    {"e_number": "E322", "name": "Lecithin", "category": "emulsifier", "risk_level": "safe"},
    {"e_number": "E330", "name": "Citric acid", "category": "acidity_regulator", "risk_level": "safe"},
    {"e_number": "E331", "name": "Sodium citrate", "category": "acidity_regulator", "risk_level": "safe"},
    {"e_number": "E339", "name": "Sodium phosphates", "category": "emulsifier", "risk_level": "low"},
    {"e_number": "E450", "name": "Diphosphates", "category": "emulsifier", "risk_level": "low"},
    {"e_number": "E471", "name": "Mono- and diglycerides", "category": "emulsifier", "risk_level": "safe"},
    {"e_number": "E472", "name": "Esters of mono/diglycerides", "category": "emulsifier", "risk_level": "safe"},
    # Thickeners
    {"e_number": "E400", "name": "Alginic acid", "category": "thickener", "risk_level": "safe"},
    {"e_number": "E407", "name": "Carrageenan", "category": "thickener", "risk_level": "low", "health_concerns": "May cause digestive issues"},
    {"e_number": "E410", "name": "Locust bean gum", "category": "thickener", "risk_level": "safe"},
    {"e_number": "E412", "name": "Guar gum", "category": "thickener", "risk_level": "safe"},
    {"e_number": "E414", "name": "Gum arabic", "category": "thickener", "risk_level": "safe"},
    {"e_number": "E415", "name": "Xanthan gum", "category": "thickener", "risk_level": "safe"},
    {"e_number": "E440", "name": "Pectin", "category": "thickener", "risk_level": "safe"},
    # Antioxidants
    {"e_number": "E300", "name": "Ascorbic acid", "category": "antioxidant", "risk_level": "safe"},
    {"e_number": "E306", "name": "Tocopherol", "category": "antioxidant", "risk_level": "safe"},
    {"e_number": "E320", "name": "BHA", "category": "antioxidant", "risk_level": "moderate", "health_concerns": "Possible carcinogen"},
    {"e_number": "E321", "name": "BHT", "category": "antioxidant", "risk_level": "moderate", "health_concerns": "Possible carcinogen"},
    # Flavor enhancers
    {"e_number": "E620", "name": "Glutamic acid", "category": "flavor_enhancer", "risk_level": "low"},
    {"e_number": "E621", "name": "Monosodium glutamate (MSG)", "category": "flavor_enhancer", "risk_level": "low", "health_concerns": "May cause sensitivity in some people"},
    {"e_number": "E627", "name": "Disodium guanylate", "category": "flavor_enhancer", "risk_level": "low"},
    {"e_number": "E631", "name": "Disodium inosinate", "category": "flavor_enhancer", "risk_level": "low"},
    {"e_number": "E635", "name": "Disodium ribonucleotides", "category": "flavor_enhancer", "risk_level": "low"},
]


async def seed_additives():
    """Seed the additives table."""
    async with get_db_context() as db:
        for additive_data in ADDITIVES:
            # Check if exists
            result = await db.execute(
                select(Additive).where(Additive.e_number == additive_data["e_number"])
            )
            if result.scalar_one_or_none():
                print(f"Skipping {additive_data['e_number']} - already exists")
                continue

            additive = Additive(
                e_number=additive_data["e_number"],
                name=additive_data["name"],
                category=additive_data["category"],
                risk_level=additive_data["risk_level"],
                health_concerns=additive_data.get("health_concerns"),
                eu_approved=True,
                fda_approved=True,
            )
            db.add(additive)
            print(f"Added {additive_data['e_number']} - {additive_data['name']}")

        print(f"\nSeeded {len(ADDITIVES)} additives")


if __name__ == "__main__":
    asyncio.run(seed_additives())
