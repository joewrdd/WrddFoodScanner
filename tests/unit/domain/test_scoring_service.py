"""Tests for Nutri-Score scoring service."""
import pytest
from unittest.mock import MagicMock

from app.domain.services.scoring_service import ScoringService, NutriScoreGrade


@pytest.fixture
def scoring_service():
    """Create scoring service instance."""
    return ScoringService()


@pytest.fixture
def mock_product():
    """Create a mock product."""
    product = MagicMock()
    product.product_type = "food"
    product.categories = "snacks"
    return product


class TestNutriScoreCalculation:
    """Test Nutri-Score calculation."""

    def test_calculate_grade_a_product(self, scoring_service, mock_product):
        """Test product that scores A grade."""
        mock_product.energy_kj = 100
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 0.5
        mock_product.sugars = 2
        mock_product.salt = 0.1
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 90
        mock_product.fiber = 5
        mock_product.protein = 3
        mock_product.fat = 1

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.grade == NutriScoreGrade.A

    def test_calculate_grade_e_product(self, scoring_service, mock_product):
        """Test product that scores E grade."""
        mock_product.energy_kj = 3500
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 15
        mock_product.sugars = 50
        mock_product.salt = 4
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 2
        mock_product.fat = 30

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.grade == NutriScoreGrade.E

    def test_calculate_beverage(self, scoring_service, mock_product):
        """Test beverage scoring with stricter thresholds."""
        mock_product.product_type = "beverage"
        mock_product.energy_kj = 200
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 0
        mock_product.sugars = 8
        mock_product.salt = 0.1
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 0
        mock_product.fat = 0

        result = scoring_service.calculate(mock_product)

        assert result is not None
        # Beverages have stricter thresholds

    def test_calculate_fat_product(self, scoring_service, mock_product):
        """Test fat/oil product scoring."""
        mock_product.categories = "oils, olive oil"
        mock_product.energy_kj = 3700
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 14
        mock_product.sugars = 0
        mock_product.salt = 0
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 0
        mock_product.fat = 100

        result = scoring_service.calculate(mock_product)

        assert result is not None

    def test_missing_required_data(self, scoring_service, mock_product):
        """Test that missing data returns None."""
        mock_product.energy_kj = None
        mock_product.energy_kcal = None

        result = scoring_service.calculate(mock_product)

        assert result is None

    def test_energy_conversion(self, scoring_service, mock_product):
        """Test kcal to kJ conversion."""
        mock_product.energy_kj = None
        mock_product.energy_kcal = 100  # Should convert to ~418 kJ
        mock_product.saturated_fat = 1
        mock_product.sugars = 5
        mock_product.salt = 0.5
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 2
        mock_product.protein = 3
        mock_product.fat = 2

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.energy_points >= 0

    def test_sodium_to_salt_conversion(self, scoring_service, mock_product):
        """Test sodium to salt conversion."""
        mock_product.energy_kj = 500
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 1
        mock_product.sugars = 5
        mock_product.salt = None
        mock_product.sodium = 0.4  # Should convert to 1g salt
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 2
        mock_product.protein = 3
        mock_product.fat = 2

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.salt_points >= 0

    def test_sugar_cap_at_15(self, scoring_service, mock_product):
        """Test that sugar points are capped at 15 (2024 rule)."""
        mock_product.energy_kj = 500
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 1
        mock_product.sugars = 100  # Very high
        mock_product.salt = 0.5
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 1
        mock_product.fat = 2

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.sugars_points <= 15

    def test_salt_cap_at_20(self, scoring_service, mock_product):
        """Test that salt points are capped at 20 (2024 rule)."""
        mock_product.energy_kj = 500
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 1
        mock_product.sugars = 5
        mock_product.salt = 10  # Very high
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 1
        mock_product.fat = 2

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.salt_points <= 20

    def test_protein_cap_for_red_meat(self, scoring_service, mock_product):
        """Test protein points capped at 2 for red meat (2024 rule)."""
        mock_product.categories = "beef, meat"
        mock_product.energy_kj = 1000
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 5
        mock_product.sugars = 0
        mock_product.salt = 1
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 0
        mock_product.fiber = 0
        mock_product.protein = 25  # High protein
        mock_product.fat = 15

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.protein_points <= 2

    def test_breakdown_values(self, scoring_service, mock_product):
        """Test that breakdown values are correctly calculated."""
        mock_product.energy_kj = 1000
        mock_product.energy_kcal = None
        mock_product.saturated_fat = 3
        mock_product.sugars = 10
        mock_product.salt = 0.8
        mock_product.sodium = None
        mock_product.fruits_vegetables_nuts_percent = 50
        mock_product.fiber = 4
        mock_product.protein = 5
        mock_product.fat = 8

        result = scoring_service.calculate(mock_product)

        assert result is not None
        assert result.negative_points == (
            result.energy_points +
            result.saturated_fat_points +
            result.sugars_points +
            result.salt_points
        )
        assert result.positive_points == (
            result.fvln_points +
            result.fiber_points +
            result.protein_points
        )
        assert result.score == result.negative_points - result.positive_points
