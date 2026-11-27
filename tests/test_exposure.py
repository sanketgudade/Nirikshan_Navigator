"""Tests for Personal Exposure Intelligence and EcoImpact CO2 calculations."""

import pytest
from backend.services.exposure_service import EXPOSURE_DISCLAIMER, calculate_exposure
from backend.services.sustainability_service import calculate_co2_savings


def test_exposure_calculation_valid():
    """14. Exposure indicator = PM2.5 * duration with mandatory disclaimer."""
    res = calculate_exposure(pm2_5=30.0, duration_hours=2.0, activity_type="jogging", location_name="Pune")
    assert res["exposure_indicator"] == 60.0
    assert res["exposure_unit"] == "µg/m³·hours"
    assert res["disclaimer"] == EXPOSURE_DISCLAIMER


def test_exposure_refuses_when_pm25_missing():
    """14b. Exposure calculator refuses when PM2.5 is None (cannot use AQI alone)."""
    with pytest.raises(ValueError, match="PM2.5"):
        calculate_exposure(pm2_5=None, duration_hours=1.5)


def test_sustainability_co2_calculation_defra():
    """15. EcoImpact uses UK DEFRA 2023 factors: (192 - mode_factor) * km."""
    metro = calculate_co2_savings("metro", 10.0)
    assert metro["co2_saved_g"] == 1510.0  # (192 - 41) * 10
    assert "UK DEFRA 2023" in metro["disclaimer"]

    cycle = calculate_co2_savings("cycle", 5.0)
    assert cycle["co2_saved_g"] == 960.0  # (192 - 0) * 5
