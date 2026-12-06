from decimal import ROUND_HALF_UP, Decimal

LENGTH_UNITS = ["mm", "cm", "m", "in"]
WEIGHT_UNITS = ["g", "kg"]
FACTORS = {
    "mm": Decimal("1"),
    "cm": Decimal("10"),
    "m": Decimal("1000"),
    "in": Decimal("25.4"),
    "g": Decimal("1"),
    "kg": Decimal("1000"),
}
BASE_STEP = Decimal("0.001")
SHOWN_STEP = Decimal("0.01")


def units_for(kind):
    return WEIGHT_UNITS if kind == "weight" else LENGTH_UNITS


def to_base(amount, unit):
    return (Decimal(str(amount)) * FACTORS[unit]).quantize(BASE_STEP, rounding=ROUND_HALF_UP)


def from_base(value, unit):
    return (Decimal(value) / FACTORS[unit]).quantize(SHOWN_STEP, rounding=ROUND_HALF_UP)


def plain(number):
    text = format(Decimal(number).normalize(), "f")
    return text
