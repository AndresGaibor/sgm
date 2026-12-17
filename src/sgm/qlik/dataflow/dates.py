"""Mapeos de fechas SAS a expresiones Qlik para DataFlow."""

from __future__ import annotations

import re

_SAS_DATE_SERIAL_OFFSET = 21916
_MDY_FUNCTION = re.compile(
    r"(?i)MDY\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"([A-Za-z_][A-Za-z0-9_]*)\s*,\s*([1-9]\d{3})\s*\)"
)
_DATE_COMPONENT_FUNCTIONS = {"YEAR": "Year", "MONTH": "Month", "DAY": "Day"}
_DATE_COMPONENT_FUNCTION = re.compile(
    r"(?i)(YEAR|MONTH|DAY|QTR)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
)
_WEEKDAY_FUNCTION = re.compile(r"(?i)WEEKDAY\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)")
_DATDIF_FUNCTION = re.compile(
    r"(?i)DATDIF\s*\(\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*(?P<quote>['\"])(?P<basis>"
    r"ACT/ACT|ACT/360|ACT/365|30/360)(?P=quote)\s*\)"
)
_INTCK_FUNCTION = re.compile(
    r"(?i)INTCK\s*\(\s*(?P<quote>['\"])(?P<interval>day|week|month|year)"
    r"(?P=quote)\s*,\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*\)"
)
_INTNX_FUNCTION = re.compile(
    r"(?i)INTNX\s*\(\s*'(?P<interval>day|week|month|qtr|year)'\s*,\s*"
    r"(?P<date>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<increment>[A-Za-z_][A-Za-z0-9_]*|[+-]?\d+)\s*"
    r"(?:,\s*'(?P<alignment>b|beginning|s|same|e|end)'\s*)?\)"
)
_YRDIF_FUNCTION = re.compile(
    r"(?i)YRDIF\s*\(\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*(?P<quote>['\"])(?P<basis>"
    r"30/360|ACT/ACT|ACT/360|ACT/365|AGE)(?P=quote)\s*\)"
)


def date_expression_kind(expression: str) -> str | None:
    """Identifica los subconjuntos de fechas que generan una expresión candidata."""
    for kind, pattern in (
        ("intck", _INTCK_FUNCTION),
        ("datdif", _DATDIF_FUNCTION),
        ("intnx", _INTNX_FUNCTION),
        ("mdy", _MDY_FUNCTION),
        ("weekday", _WEEKDAY_FUNCTION),
        ("date_component", _DATE_COMPONENT_FUNCTION),
        ("yrdif", _YRDIF_FUNCTION),
    ):
        if pattern.fullmatch(expression.strip()):
            return kind
    return None


def _thirty_360_days(start: str, end: str) -> str:
    """Renderiza DATDIF 30/360 con las reglas de fin de mes y orden SAS."""
    def forward(first: str, last: str) -> str:
        first_q = f"[{first}] + {_SAS_DATE_SERIAL_OFFSET}"
        last_q = f"[{last}] + {_SAS_DATE_SERIAL_OFFSET}"
        first_feb_eom = (
            f"(Month({first_q}) = 2 and Day({first_q}) = Day(MonthEnd({first_q})))"
        )
        last_feb_eom = f"(Month({last_q}) = 2 and Day({last_q}) = Day(MonthEnd({last_q})))"
        first_day = f"If({first_feb_eom} or Day({first_q}) = 31, 30, Day({first_q}))"
        last_day = (
            f"If(({first_feb_eom} and {last_feb_eom}) or "
            f"(Day({last_q}) = 31 and ({first_feb_eom} or Day({first_q}) >= 30)), "
            f"30, Day({last_q}))"
        )
        return (
            f"((Year({last_q}) - Year({first_q})) * 360 "
            f"+ (Month({last_q}) - Month({first_q})) * 30 "
            f"+ ({last_day} - {first_day}))"
        )

    return f"If([{end}] < [{start}], -{forward(end, start)}, {forward(start, end)})"


def _is_leap_year(year: str) -> str:
    """Renderiza la regla gregoriana de año bisiesto como condición Qlik."""
    return (
        f"(Floor(({year}) / 4) = ({year}) / 4 and "
        f"(Floor(({year}) / 100) <> ({year}) / 100 or "
        f"Floor(({year}) / 400) = ({year}) / 400))"
    )


def _leap_years_through(year: str) -> str:
    """Cuenta múltiplos bisiestos hasta un año usando la regla gregoriana."""
    return (
        f"(Floor(({year}) / 4) - Floor(({year}) / 100) "
        f"+ Floor(({year}) / 400))"
    )


def _act_act_year_fraction(start: str, end: str) -> str:
    """Calcula ACT/ACT separando días que caen en años de 365 y 366 días."""
    def forward(first: str, last: str) -> str:
        first_date = f"[{first}] + {_SAS_DATE_SERIAL_OFFSET}"
        last_date = f"[{last}] + {_SAS_DATE_SERIAL_OFFSET}"
        first_year = f"Year({first_date})"
        last_year = f"Year({last_date})"
        first_is_leap = _is_leap_year(first_year)
        last_is_leap = _is_leap_year(last_year)
        same_year_leap_days = f"If({first_is_leap}, {last_date} - {first_date}, 0)"
        first_year_leap_days = (
            f"If({first_is_leap}, MakeDate({first_year} + 1, 1, 1) - {first_date}, 0)"
        )
        last_year_leap_days = (
            f"If({last_is_leap}, {last_date} - MakeDate({last_year}, 1, 1), 0)"
        )
        full_year_leap_count = (
            f"({_leap_years_through(f'({last_year} - 1)')} "
            f"- {_leap_years_through(first_year)})"
        )
        full_year_leap_days = (
            f"If({last_year} - {first_year} > 1, "
            f"366 * {full_year_leap_count}, 0)"
        )
        leap_days = (
            f"If({last_year} = {first_year}, {same_year_leap_days}, "
            f"{first_year_leap_days} + {last_year_leap_days} + {full_year_leap_days})"
        )
        actual_days = f"({last_date} - {first_date})"
        return f"({actual_days} / 365 - ({leap_days}) / (365 * 366))"

    return f"If([{end}] < [{start}], -{forward(end, start)}, {forward(start, end)})"


def qlik_date_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce solo formas de fecha cuyo intervalo o base SAS es explícito."""
    date_input = re.fullmatch(
        r"(?i)INPUT\s*\(\s*([A-Za-z_]\w*)\s*,\s*YYMMDD10\.\s*\)", expression
    )
    if date_input:
        field = date_input[1]
        return f"Date#([{field}], 'YYYY-MM-DD') - {_SAS_DATE_SERIAL_OFFSET}", {field.casefold()}
    date_output = re.fullmatch(
        r"(?i)PUT\s*\(\s*([A-Za-z_]\w*)\s*,\s*DATE9\.\s*\)", expression
    )
    if date_output:
        field = date_output[1]
        return (
            f"Upper(Text(Date([{field}] + {_SAS_DATE_SERIAL_OFFSET}, 'DDMMMYYYY')))",
            {field.casefold()},
        )
    constant_mdy = re.fullmatch(
        r"(?i)MDY\s*\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*,\s*(\d{4})\s*\)", expression
    )
    if constant_mdy:
        from datetime import date

        month, day, year = map(int, constant_mdy.groups())
        try:
            date(year, month, day)
        except ValueError:
            return None
        if year < 1582:
            return None
        return f"MakeDate({year}, {month}, {day}) - {_SAS_DATE_SERIAL_OFFSET}", set()
    weekday = _WEEKDAY_FUNCTION.fullmatch(expression)
    if weekday is not None:
        field = weekday.group(1)
        return (
            f"WeekDay([{field}] + {_SAS_DATE_SERIAL_OFFSET}, 6) + 1",
            {field.casefold()},
        )

    mdy = _MDY_FUNCTION.fullmatch(expression)
    if mdy is not None:
        month, day, year = mdy.groups()
        return (
            f"MakeDate({year}, [{month}], [{day}]) - {_SAS_DATE_SERIAL_OFFSET}",
            {month.casefold(), day.casefold()},
        )

    date_component = _DATE_COMPONENT_FUNCTION.fullmatch(expression)
    if date_component is not None:
        name, field = date_component.groups()
        qlik_date = f"[{field}] + {_SAS_DATE_SERIAL_OFFSET}"
        if name.upper() == "QTR":
            rendered = f"Ceil(Month({qlik_date}) / 3)"
        else:
            rendered = f"{_DATE_COMPONENT_FUNCTIONS[name.upper()]}({qlik_date})"
        return rendered, {field.casefold()}

    datdif = _DATDIF_FUNCTION.fullmatch(expression)
    if datdif is not None:
        start, end, basis = datdif.group("start", "end", "basis")
        if basis.upper() == "30/360":
            return _thirty_360_days(start, end), {start.casefold(), end.casefold()}
        return f"[{end}] - [{start}]", {start.casefold(), end.casefold()}

    intck = _INTCK_FUNCTION.fullmatch(expression)
    if intck is not None:
        interval, start, end = intck.group("interval", "start", "end")
        start_date = f"[{start}] + {_SAS_DATE_SERIAL_OFFSET}"
        end_date = f"[{end}] + {_SAS_DATE_SERIAL_OFFSET}"
        if interval.lower() == "day":
            rendered = f"[{end}] - [{start}]"
        elif interval.lower() == "week":
            rendered = (
                f"(WeekStart({end_date}, 0, 6) - WeekStart({start_date}, 0, 6)) / 7"
            )
        elif interval.lower() == "month":
            rendered = (
                f"12 * (Year({end_date}) - Year({start_date})) "
                f"+ Month({end_date}) - Month({start_date})"
            )
        else:
            rendered = f"Year({end_date}) - Year({start_date})"
        return rendered, {start.casefold(), end.casefold()}

    yrdif = _YRDIF_FUNCTION.fullmatch(expression)
    if yrdif is not None:
        start, end, basis = yrdif.group("start", "end", "basis")
        if basis.upper() == "30/360":
            return f"{_thirty_360_days(start, end)} / 360", {
                start.casefold(), end.casefold()
            }
        if basis.upper() in {"ACT/ACT", "AGE"}:
            return _act_act_year_fraction(start, end), {
                start.casefold(), end.casefold()
            }
        denominator = 360 if basis.upper() == "ACT/360" else 365
        return (
            f"([{end}] - [{start}]) / {denominator}",
            {start.casefold(), end.casefold()},
        )

    intnx = _INTNX_FUNCTION.fullmatch(expression)
    if intnx is None:
        return None
    interval, date, increment, alignment = intnx.group(
        "interval", "date", "increment", "alignment"
    )
    interval, alignment = interval.lower(), (alignment or "beginning").lower()
    date_ref = f"[{date}]"
    increment_ref = increment if re.fullmatch(r"[+-]?\d+", increment) else f"[{increment}]"
    fields = {date.casefold()}
    if increment_ref.startswith("["):
        fields.add(increment.casefold())
    if interval == "day":
        rendered = f"{date_ref} + {increment_ref}"
    elif interval == "week" and alignment in {"s", "same"}:
        rendered = f"{date_ref} + 7 * {increment_ref}"
    else:
        qlik_date = f"{date_ref} + {_SAS_DATE_SERIAL_OFFSET}"
        offset = f" - {_SAS_DATE_SERIAL_OFFSET}"
        if interval == "week":
            function = "WeekEnd" if alignment in {"e", "end"} else "WeekStart"
            value = f"{function}({qlik_date}, {increment_ref}, 6)"
            rendered = f"Floor({value}){offset}" if function == "WeekEnd" else f"{value}{offset}"
        elif alignment in {"s", "same"}:
            months = {"month": "1", "qtr": "3", "year": "12"}[interval]
            count = increment_ref if months == "1" else f"{months} * {increment_ref}"
            rendered = f"AddMonths({qlik_date}, {count}){offset}"
        else:
            suffix = "End" if alignment in {"e", "end"} else "Start"
            period = {"month": "Month", "qtr": "Quarter", "year": "Year"}[interval]
            function = f"{period}{suffix}"
            args = f"{qlik_date}, {increment_ref}"
            if interval in {"qtr", "year"}:
                args += ", 1"
            value = f"{function}({args})"
            rendered = f"Floor({value}){offset}" if suffix == "End" else f"{value}{offset}"
    return rendered, fields
