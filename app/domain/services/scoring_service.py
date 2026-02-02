"""Nutri-Score 2024 calculation service."""
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from app.persistence.models.product import Product, ProductType


class NutriScoreGrade(str, Enum):
    """Nutri-Score grades."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"


@dataclass
class NutriScoreBreakdown:
    """Detailed Nutri-Score breakdown."""

    grade: NutriScoreGrade
    score: int
    negative_points: int
    positive_points: int
    energy_points: int
    saturated_fat_points: int
    sugars_points: int
    salt_points: int
    fvln_points: int
    fiber_points: int
    protein_points: int
    algorithm_version: str = "2024"


class ScoringService:
    """Nutri-Score 2024 calculation service."""

    # 2024 thresholds for general foods (per 100g)
    ENERGY_THRESHOLDS = [335, 670, 1005, 1340, 1675, 2010, 2345, 2680, 3015, 3350]
    SATURATED_FAT_THRESHOLDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    SUGARS_THRESHOLDS = [3.4, 6.8, 10, 14, 17, 20, 24, 27, 31, 34, 37, 41, 44, 48, 51]
    SALT_THRESHOLDS = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0]

    # Positive components
    FVLN_THRESHOLDS = [40, 60, 80]  # Fruits, vegetables, legumes, nuts %
    FIBER_THRESHOLDS = [3.0, 4.1, 5.2, 6.3, 7.4]
    PROTEIN_THRESHOLDS = [2.4, 4.8, 7.2, 9.6, 12.0]

    # Beverage thresholds (per 100ml)
    BEV_ENERGY_THRESHOLDS = [30, 60, 90, 120, 150, 180, 210, 240, 270]
    BEV_SUGARS_THRESHOLDS = [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11]

    # Grade thresholds (2024)
    GRADE_THRESHOLDS_GENERAL = {
        NutriScoreGrade.A: (-15, -1),
        NutriScoreGrade.B: (0, 2),
        NutriScoreGrade.C: (3, 10),
        NutriScoreGrade.D: (11, 18),
        NutriScoreGrade.E: (19, 40),
    }

    GRADE_THRESHOLDS_BEVERAGE = {
        NutriScoreGrade.A: (-15, 1),
        NutriScoreGrade.B: (2, 5),
        NutriScoreGrade.C: (6, 9),
        NutriScoreGrade.D: (10, 13),
        NutriScoreGrade.E: (14, 40),
    }

    GRADE_THRESHOLDS_FATS = {
        NutriScoreGrade.A: (-15, -6),
        NutriScoreGrade.B: (-5, 2),
        NutriScoreGrade.C: (3, 10),
        NutriScoreGrade.D: (11, 18),
        NutriScoreGrade.E: (19, 40),
    }

    def calculate(self, product: Product) -> Optional[NutriScoreBreakdown]:
        """Calculate Nutri-Score for a product."""
        # Check if we have minimum required data
        if not self._has_required_data(product):
            return None

        is_beverage = product.product_type == ProductType.BEVERAGE.value
        is_fat = self._is_fat_product(product)

        # Calculate negative points
        energy_points = self._calculate_energy_points(product, is_beverage)
        sat_fat_points = self._calculate_saturated_fat_points(product, is_fat)
        sugars_points = self._calculate_sugars_points(product, is_beverage)
        salt_points = self._calculate_salt_points(product)

        negative_points = energy_points + sat_fat_points + sugars_points + salt_points

        # Calculate positive points
        fvln_points = self._calculate_fvln_points(product)
        fiber_points = self._calculate_fiber_points(product)
        protein_points = self._calculate_protein_points(product, negative_points, is_fat)

        positive_points = fvln_points + fiber_points + protein_points

        # Calculate final score
        score = negative_points - positive_points

        # Determine grade
        grade = self._determine_grade(score, is_beverage, is_fat)

        return NutriScoreBreakdown(
            grade=grade,
            score=score,
            negative_points=negative_points,
            positive_points=positive_points,
            energy_points=energy_points,
            saturated_fat_points=sat_fat_points,
            sugars_points=sugars_points,
            salt_points=salt_points,
            fvln_points=fvln_points,
            fiber_points=fiber_points,
            protein_points=protein_points,
        )

    def _has_required_data(self, product: Product) -> bool:
        """Check if product has minimum data for scoring."""
        # At minimum need energy and one of the negative components
        if product.energy_kj is None and product.energy_kcal is None:
            return False
        return True

    def _is_fat_product(self, product: Product) -> bool:
        """Check if product is a fat/oil product."""
        if not product.categories:
            return False
        fat_keywords = ["oil", "butter", "margarine", "fat", "cream", "huile", "beurre"]
        categories_lower = product.categories.lower()
        return any(kw in categories_lower for kw in fat_keywords)

    def _get_points_from_thresholds(self, value: Optional[float], thresholds: list) -> int:
        """Get points based on threshold list."""
        if value is None:
            return 0
        for i, threshold in enumerate(thresholds):
            if value <= threshold:
                return i
        return len(thresholds)

    def _calculate_energy_points(self, product: Product, is_beverage: bool) -> int:
        """Calculate energy negative points."""
        energy = product.energy_kj
        if energy is None and product.energy_kcal is not None:
            energy = product.energy_kcal * 4.184  # Convert kcal to kJ

        if is_beverage:
            return self._get_points_from_thresholds(energy, self.BEV_ENERGY_THRESHOLDS)
        return self._get_points_from_thresholds(energy, self.ENERGY_THRESHOLDS)

    def _calculate_saturated_fat_points(self, product: Product, is_fat: bool) -> int:
        """Calculate saturated fat negative points."""
        if is_fat and product.fat and product.fat > 0:
            # For fats, use sat fat / total fat ratio
            ratio = (product.saturated_fat or 0) / product.fat * 100
            thresholds = [10, 16, 22, 28, 34, 40, 46, 52, 58, 64]
            return self._get_points_from_thresholds(ratio, thresholds)
        return self._get_points_from_thresholds(
            product.saturated_fat, self.SATURATED_FAT_THRESHOLDS
        )

    def _calculate_sugars_points(self, product: Product, is_beverage: bool) -> int:
        """Calculate sugars negative points (max 15 in 2024)."""
        if is_beverage:
            points = self._get_points_from_thresholds(product.sugars, self.BEV_SUGARS_THRESHOLDS)
        else:
            points = self._get_points_from_thresholds(product.sugars, self.SUGARS_THRESHOLDS)
        return min(points, 15)  # Cap at 15 for 2024

    def _calculate_salt_points(self, product: Product) -> int:
        """Calculate salt negative points (max 20 in 2024)."""
        salt = product.salt
        if salt is None and product.sodium is not None:
            salt = product.sodium * 2.5  # Convert sodium to salt
        points = self._get_points_from_thresholds(salt, self.SALT_THRESHOLDS)
        return min(points, 20)  # Cap at 20 for 2024

    def _calculate_fvln_points(self, product: Product) -> int:
        """Calculate fruits/vegetables/legumes/nuts positive points."""
        fvln = product.fruits_vegetables_nuts_percent
        if fvln is None:
            # Try to estimate from ingredients
            fvln = 0
        return self._get_points_from_thresholds(fvln, self.FVLN_THRESHOLDS[::-1])

    def _calculate_fiber_points(self, product: Product) -> int:
        """Calculate fiber positive points."""
        return self._get_points_from_thresholds(product.fiber, self.FIBER_THRESHOLDS)

    def _calculate_protein_points(
        self, product: Product, negative_points: int, is_fat: bool
    ) -> int:
        """Calculate protein positive points (may be capped)."""
        points = self._get_points_from_thresholds(product.protein, self.PROTEIN_THRESHOLDS)

        # 2024 rule: cap protein points at 2 for red meat
        if self._is_red_meat(product):
            points = min(points, 2)

        # Traditional rule: if negative >= 11 and FVLN < 80%, protein capped
        # This is still in 2024 algorithm
        fvln = product.fruits_vegetables_nuts_percent or 0
        if negative_points >= 11 and fvln < 80:
            points = min(points, 0)  # Protein doesn't count

        return min(points, 7)  # Max 7 points

    def _is_red_meat(self, product: Product) -> bool:
        """Check if product is red meat."""
        if not product.categories:
            return False
        meat_keywords = ["beef", "pork", "lamb", "mutton", "veal", "boeuf", "porc", "agneau"]
        categories_lower = product.categories.lower()
        return any(kw in categories_lower for kw in meat_keywords)

    def _determine_grade(
        self, score: int, is_beverage: bool, is_fat: bool
    ) -> NutriScoreGrade:
        """Determine Nutri-Score grade from score."""
        if is_beverage:
            thresholds = self.GRADE_THRESHOLDS_BEVERAGE
        elif is_fat:
            thresholds = self.GRADE_THRESHOLDS_FATS
        else:
            thresholds = self.GRADE_THRESHOLDS_GENERAL

        for grade, (min_score, max_score) in thresholds.items():
            if min_score <= score <= max_score:
                return grade

        return NutriScoreGrade.E  # Default to E for very high scores


# Singleton instance
scoring_service = ScoringService()
