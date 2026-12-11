"""Phone normalization rules (BUILD.md M1 validation rules, founder decisions S1)."""

import pytest
from django.core.exceptions import ValidationError

from apps.waitlist.phone import AR_INVALID_MESSAGE, normalize_phone, region_choices


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("261 555 1234", "+5492615551234"),  # national format, Mendoza
        ("2615551234", "+5492615551234"),
        ("+54 9 261 555-1234", "+5492615551234"),  # already international mobile
        ("+5492615551234", "+5492615551234"),
    ],
)
def test_valid_argentine_numbers_normalize_to_canonical_e164(raw, expected):
    assert normalize_phone(raw, "AR") == expected
    assert normalize_phone(raw) == expected  # AR is the default region


def test_national_and_international_forms_of_the_same_mobile_dedupe():
    assert normalize_phone("261 555 1234", "AR") == normalize_phone("+54 9 261 555 1234", "AR")


@pytest.mark.parametrize(
    ("raw", "region", "expected"),
    [
        ("9 6123 4567", "CL", "+56961234567"),  # Chilean mobile, national format
        ("+56 9 6123 4567", "CL", "+56961234567"),
        ("07911 123456", "GB", "+447911123456"),  # UK mobile
        ("+1 650 253 0000", "US", "+16502530000"),
        ("600 123 456", "ES", "+34600123456"),  # Spanish mobile
    ],
)
def test_valid_foreign_numbers_normalize_to_e164(raw, region, expected):
    assert normalize_phone(raw, region) == expected


def test_explicit_international_format_wins_over_the_selected_region():
    assert normalize_phone("+44 7911 123456", "AR") == "+447911123456"


@pytest.mark.parametrize("raw", ["11234567", "261 555 123", "abcdef", "", "12"])
def test_invalid_argentine_numbers_raise_the_rioplatense_error(raw):
    with pytest.raises(ValidationError) as exc:
        normalize_phone(raw, "AR")
    assert str(AR_INVALID_MESSAGE) in str(exc.value)


def test_invalid_number_for_a_foreign_region_raises_the_generic_error():
    with pytest.raises(ValidationError) as exc:
        normalize_phone("123", "CL")
    assert "no parece válido para ese país" in str(exc.value)


class TestRegionChoices:
    def test_argentina_comes_first_then_the_common_countries(self):
        regions = [r for r, _ in region_choices()[:10]]
        assert regions == ["AR", "CL", "UY", "PY", "BO", "BR", "PE", "ES", "MX", "US"]

    def test_the_rest_are_sorted_alphabetically_by_spanish_name(self):
        rest = [label for _, label in region_choices()[10:]]
        names = [label.rsplit(" (", 1)[0] for label in rest]  # "Name (+dial)"
        assert names == sorted(names, key=str.casefold)

    def test_every_label_is_name_plus_dial_code(self):
        """Labels are "Argentina (+54)": flags render as letters on Windows
        and the closed selector shows the compact dial code instead."""
        for region, label in region_choices():
            dial = str(__import__("phonenumbers").country_code_for_region(region))
            assert label.endswith(f"(+{dial})")

    def test_argentina_label(self):
        assert dict(region_choices())["AR"] == "Argentina (+54)"

    def test_covers_every_supported_region(self):
        import phonenumbers

        assert len(region_choices()) == len(phonenumbers.SUPPORTED_REGIONS)
