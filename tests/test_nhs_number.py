import pytest

from fhircheck.nhs_number import is_valid_nhs_number


@pytest.mark.parametrize("value", ["9000000009", "9434765919", "943 476 5919"])
def test_valid(value):
    assert is_valid_nhs_number(value)


@pytest.mark.parametrize("value", ["1234567890", "900000000", "90000000AB", ""])
def test_invalid(value):
    assert not is_valid_nhs_number(value)
