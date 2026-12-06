CENTURY_YEARS = 100


def century_years(century):
    return (century - 1) * CENTURY_YEARS + 1, century * CENTURY_YEARS


def century_of(year):
    return (year - 1) // CENTURY_YEARS + 1


def ordinal(number):
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def describe(precision, year_from, year_to):
    if precision == "exact" and year_from:
        return str(year_from)
    if precision == "around" and year_from:
        return f"c. {year_from}"
    if precision == "between" and year_from and year_to:
        return f"{year_from}\u2013{year_to}"
    if precision == "century" and year_from:
        return f"{ordinal(century_of(year_from))} century"
    if precision == "unknown":
        return "Date unknown"
    return ""


def normalize(precision, year_from, year_to):
    if precision in ("", "unknown"):
        return None, None
    if precision in ("exact", "around"):
        return year_from, None
    return year_from, year_to


def problems(precision, year_from, year_to, this_year):
    found = {}
    if precision in ("exact", "around"):
        if year_from is None:
            found["year_from"] = "Enter the year."
        elif year_from > this_year:
            found["year_from"] = "The date made can't be in the future."
    elif precision == "between":
        if year_from is None:
            found["year_from"] = "Enter the first year."
        if year_to is None:
            found["year_to"] = "Enter the second year."
        if year_from is not None and year_to is not None:
            if year_to <= year_from:
                found["year_to"] = "The second year has to be after the first."
            elif year_to > this_year:
                found["year_to"] = "The date made can't be in the future."
    elif precision == "century":
        if year_from is None or year_to is None or (year_from, year_to) != century_years(century_of(year_from)):
            found["year_from"] = "Give the century."
        elif century_of(year_from) > century_of(this_year):
            found["year_from"] = "The date made can't be in the future."
    return found
