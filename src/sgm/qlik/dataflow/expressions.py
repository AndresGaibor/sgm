"""Mapeos DataFlow básicos de nodos SAS y expresiones sencillas."""

from __future__ import annotations

import re
from decimal import Decimal

from sgm.qlik.dataflow.dates import qlik_date_expression
from sgm.qlik.dataflow.expression_concat import cats_expression
from sgm.qlik.dataflow.expression_counts import numeric_count_expression
from sgm.qlik.dataflow.expression_extrema import extrema_expression
from sgm.qlik.dataflow.expression_numeric import int_expression
from sgm.qlik.dataflow.expression_special import special_expression
from sgm.qlik.dataflow.expression_text import replacement_expression

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INTEGER = re.compile(r"^\d+$")
_SIGNED_INTEGER = re.compile(r"^[+-]?\d+$")
_TEXT_FUNCTIONS = {
    "UPCASE": "Upper",
    "LOWCASE": "Lower",
    "PROPCASE": "Capitalize",
    "STRIP": "Trim",
    "TRIM": "RTrim",
}
_NUMERIC_FUNCTIONS = {
    "ABS": "Fabs",
    "CEIL": "Ceil",
    "FLOOR": "Floor",
    "SQRT": "Sqrt",
    "LOG": "Log",
    "EXP": "Exp",
    "SIGN": "Sign",
}
_NUMERIC_FUNCTION = re.compile(
    r"(?i)(ABS|CEIL|FLOOR|SQRT|LOG|EXP|SIGN)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
)
_PUT_Z2 = re.compile(r"(?i)PUT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*Z2\.\s*\)")
_REPEAT_FUNCTION = re.compile(
    r"(?i)REPEAT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)"
)
_INDEX_FUNCTION = re.compile(
    r"(?i)INDEX\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(['\"])([^'\"]+)\2\s*\)"
)
_FIND_FUNCTION = re.compile(
    r"(?i)FIND\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<quote>['\"])(?P<substring>[^'\"]+)(?P=quote)"
    r"(?:\s*,\s*(?:(?P<modifier_quote>['\"])(?P<modifier>I)"
    r"(?P=modifier_quote)|(?P<start>[1-9]\d*)|,\s*(?P<empty_start>[1-9]\d*)))?\s*\)"
)
_SCAN_FUNCTION = re.compile(
    r"(?i)SCAN\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<count>[1-9]\d*)\s*,\s*(?P<quote>['\"])(?P<delimiters>[^'\"]+)"
    r"(?P=quote)\s*\)"
)
_UNSAFE_SCAN_DELIMITERS = frozenset("\\'\"$%&")
_RANGE_REDUCTION = re.compile(
    r"(?i)(?P<function>SUM|MEAN)\s*\(\s*(?P<fields>"
    r"[A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s*\)"
)


def _qlik_text_literal(expression: str) -> str | None:
    match = re.fullmatch(r"(['\"])([^'\"]+)\1", expression.strip())
    if match is None:
        return None
    value = match.group(2)
    if (
        not value.isascii()
        or not value.isprintable()
        or value != value.strip()
        or any(marker in value for marker in "&%")
    ):
        return None
    return f"'{value}'"

def _qlik_expression(expression: str, input_schema=None) -> tuple[str, set[str]] | None:
    expression = expression.strip()
    reverse = re.fullmatch(r"(?i)REVERSE\s*\(\s*([A-Za-z_]\w*)\s*\)", expression)
    if reverse and input_schema:
        field = reverse[1]
        column = next((c for c in input_schema if c.name.casefold() == field.casefold()), None)
        if column and column.type == "String" and column.length and 0 < column.length <= 64:
            # El ancho declarado limita la cantidad de posiciones que hay que invertir.
            value = f"RTrim([{field}])"
            parts = [
                f"If(Len({value}) >= {i}, Mid({value}, Len({value}) - {i} + 1, 1), '')"
                for i in range(1, column.length + 1)
            ]
            padding = f"Repeat(' ', RangeMax(0, {column.length} - Len({value})))"
            return f"{padding} & {' & '.join(parts)}", {field.casefold()}
    if "||" in expression:
        parts = re.findall(
            r"(?:TRIM\s*\(\s*[A-Za-z_]\w*\s*\)|'[^']*'|\"[^\"]*\")", expression, re.I
        )
        if parts and re.fullmatch(
            r"\s*" + r"\s*\|\|\s*".join(re.escape(part) for part in parts) + r"\s*",
            expression,
        ):
            rendered, fields = [], set()
            for part in parts:
                match = re.fullmatch(r"(?i)TRIM\s*\(\s*([A-Za-z_]\w*)\s*\)", part)
                if match:
                    fields.add(match[1].casefold())
                    rendered.append(f"RTrim([{match[1]}])")
                elif part[1:-1].isascii() and re.fullmatch(r"[A-Za-z0-9 _()/-]*", part[1:-1]):
                    rendered.append(f"'{part[1:-1]}'")
                else:
                    return None
            return " & ".join(rendered), fields
    # Composiciones de texto sin opciones conservan el orden de evaluacion.
    nested = re.fullmatch(
        r"(?i)(COMPBL|STRIP|UPCASE|LOWCASE|COMPRESS)\s*\((.*)\)", expression
    )
    if nested and "(" in nested[2]:
        inner = _qlik_expression(nested[2], input_schema)
        if inner is not None:
            name, value = nested[1].upper(), inner[0]
            functions = {
                "COMPBL": f"ReplaceRegEx({value}, ' {{2,}}', ' ')",
                "STRIP": f"Trim({value})",
                "UPCASE": f"Upper({value})",
                "LOWCASE": f"Lower({value})",
                "COMPRESS": f"PurgeChar({value}, ' ')",
            }
            return functions[name], inner[1]
    if _SIMPLE_FIELD.fullmatch(expression):
        return f"[{expression}]", {expression.casefold()}
    if re.fullmatch(r"[+-]?\d+", expression):
        return expression, set()
    text_literal = _qlik_text_literal(expression)
    if text_literal is not None:
        return text_literal, set()

    concatenation = cats_expression(expression, input_schema)
    if concatenation is not None:
        return concatenation

    extrema = extrema_expression(expression)
    if extrema is not None:
        return extrema

    numeric_count = numeric_count_expression(expression)
    if numeric_count is not None:
        return numeric_count

    special = special_expression(expression)
    if special is not None:
        return special

    scan = _SCAN_FUNCTION.fullmatch(expression)
    if scan is not None:
        field, count_text, delimiters = scan.group("field", "count", "delimiters")
        if (
            delimiters.isascii()
            and delimiters.isprintable()
            and not _UNSAFE_SCAN_DELIMITERS.intersection(delimiters)
        ):
            regex_chars = "".join(re.escape(char) for char in dict.fromkeys(delimiters))
            delimiter_pattern = f"[{regex_chars}]+"
            trimmed = (
                f"ReplaceRegEx([{field}], '^{delimiter_pattern}|{delimiter_pattern}$', '')"
            )
            extraction = f"SubFieldRegEx({trimmed}, '{delimiter_pattern}', {count_text})"
            return (
                f"If(IsNull({extraction}), ' ', {extraction})",
                {field.casefold()},
            )

    range_reduction = _RANGE_REDUCTION.fullmatch(expression)
    if range_reduction is not None:
        function = range_reduction.group("function").upper()
        fields = [field.strip() for field in range_reduction.group("fields").split(",")]
        arguments = ", ".join(f"[{field}]" for field in fields)
        all_missing = " and ".join(f"IsNull([{field}])" for field in fields)
        qlik_function = "RangeSum" if function == "SUM" else "RangeAvg"
        return (
            f"If({all_missing}, Null(), {qlik_function}({arguments}))",
            {field.casefold() for field in fields},
        )

    numeric_function = _NUMERIC_FUNCTION.fullmatch(expression)
    if numeric_function is not None:
        name, field = numeric_function.groups()
        return f"{_NUMERIC_FUNCTIONS[name.upper()]}([{field}])", {field.casefold()}

    int_result = int_expression(expression)
    if int_result is not None:
        return int_result

    date_expression = qlik_date_expression(expression)
    if date_expression is not None:
        return date_expression

    length = re.fullmatch(r"(?i)(LENGTHN?)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", expression)
    if length is not None:
        name, field = length.groups()
        trimmed_length = f"Len(RTrim([{field}]))"
        if name.upper() == "LENGTH":
            return (
                f"If(IsNull([{field}]) or {trimmed_length} = 0, 1, {trimmed_length})",
                {field.casefold()},
            )
        return f"If(IsNull([{field}]), 0, {trimmed_length})", {field.casefold()}

    coalescec_fallback = re.fullmatch(
        r"(?i)COALESCEC\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(['\"])([^'\"]+)\2\s*\)",
        expression,
    )
    if coalescec_fallback is not None:
        field, literal = coalescec_fallback.group(1, 3)
        if literal.isascii() and literal.isprintable():
            reference = f"[{field}]"
            return (
                f"If(IsNull({reference}) or Len(Trim({reference})) = 0, "
                f"'{literal}', {reference})",
                {field.casefold()},
            )

    coalescec = re.fullmatch(
        r"(?i)COALESCEC\s*\(\s*([A-Za-z_][A-Za-z0-9_]*"
        r"(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*){1,2})\s*\)",
        expression,
    )
    if coalescec is not None:
        fields = [field.strip() for field in coalescec.group(1).split(",")]
        rendered = "''"
        for field in reversed(fields):
            reference = f"[{field}]"
            rendered = (
                f"If(IsNull({reference}) or Len(Trim({reference})) = 0, "
                f"{rendered}, {reference})"
            )
        return rendered, {field.casefold() for field in fields}

    put_z2 = _PUT_Z2.fullmatch(expression)
    if put_z2 is not None:
        field = put_z2.group(1)
        return f"Num([{field}], '00')", {field.casefold()}

    repeat = _REPEAT_FUNCTION.fullmatch(expression)
    if repeat is not None:
        field, count = repeat.groups()
        return f"Repeat([{field}], {int(count) + 1})", {field.casefold()}

    index = _INDEX_FUNCTION.fullmatch(expression)
    if index is not None:
        field, _, excerpt = index.groups()
        if excerpt.isascii() and excerpt.isprintable():
            return f"Index([{field}], '{excerpt}')", {field.casefold()}

    find = _FIND_FUNCTION.fullmatch(expression)
    if find is not None:
        field, substring, modifier, start, empty_start = find.group(
            "field", "substring", "modifier", "start", "empty_start"
        )
        if substring.isascii() and substring.isprintable() and substring == substring.strip():
            haystack, needle = f"[{field}]", substring
            if modifier is not None:
                haystack, needle = f"Upper({haystack})", substring.upper()
            needle = f"'{needle}'"
            if start is None:
                start = empty_start
            if start is not None:
                result = f"Index(Mid({haystack}, {start}), {needle})"
                return (
                    f"If({result} = 0, 0, {result} + {int(start) - 1})",
                    {field.casefold()},
                )
            return f"Index({haystack}, {needle})", {field.casefold()}

    count = re.fullmatch(
        r"(?i)COUNT\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<quote>['\"])(?P<substring>[^'\"]+)(?P=quote)"
        r"(?:\s*,\s*(?P<modifier_quote>['\"])(?P<modifier>I)(?P=modifier_quote))?\s*\)",
        expression,
    )
    if count is not None:
        field, substring, modifier = count.group("field", "substring", "modifier")
        if substring.isascii() and substring.isprintable():
            if modifier:
                return (
                    f"SubStringCount(Upper([{field}]), '{substring.upper()}')",
                    {field.casefold()},
                )
            return f"SubStringCount([{field}], '{substring}')", {field.casefold()}

    rounded = re.fullmatch(
        r"(?i)ROUND\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*"
        r"(?:,\s*(?P<unit>\d+(?:\.\d+)?))?\s*\)",
        expression,
    )
    if rounded is not None:
        field, unit = rounded.group("field", "unit")
        valid_unit = unit is None or Decimal(unit) > 0
        if valid_unit:
            args = f"Fabs([{field}])"
            if unit is not None:
                args += f", {unit}"
            return f"Sign([{field}]) * Round({args})", {field.casefold()}

    substr = re.fullmatch(
        r"(?i)(?P<function>SUBSTRN?)\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<position>[1-9]\d*)(?:\s*,\s*(?P<length>[1-9]\d*))?\s*\)",
        expression,
    )
    if substr is not None:
        function, field, position, length = substr.group(
            "function", "field", "position", "length"
        )
        if length is not None:
            return f"Mid([{field}], {position}, {length})", {field.casefold()}
        if function.upper() == "SUBSTR":
            return f"Mid([{field}], {position})", {field.casefold()}

    numeric_input = re.fullmatch(
        r"(?i)INPUT\s*\(\s*(?:LEFT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
        r"|([A-Za-z_][A-Za-z0-9_]*))\s*,\s*(\d{1,2})\.0*\s*\)",
        expression,
    )
    if numeric_input is not None:
        left_field, plain_field, width_text = numeric_input.groups()
        field = left_field or plain_field
        width = int(width_text)
        if 1 <= width <= 32:
            value = f"LTrim([{field}])" if left_field else f"[{field}]"
            return (
                f"Num#(Trim(Left({value}, {width})), '#', '.', '')",
                {field.casefold()},
            )

    compress = re.fullmatch(
        r"(?i)COMPRESS\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*'([^']*)'"
        r"\s*(?:,\s*(['\"])(K|D|I|A|L|S)\3\s*)?\)",
        expression,
    )
    if compress is not None:
        field, characters, modifier = compress.group(1, 2, 4)
        if characters.isascii() and characters.isprintable():
            if modifier and modifier.upper() == "S" and not characters:
                return (
                    "PurgeChar(["
                    f"{field}], ' ' & Chr(9) & Chr(10) & Chr(11) & Chr(12) & Chr(13) & Chr(160))",
                    {field.casefold()},
                )
            letter_classes = {
                "A": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                "L": "abcdefghijklmnopqrstuvwxyz",
            }
            if modifier and modifier.upper() in letter_classes and not characters:
                return (
                    f"PurgeChar([{field}], '{letter_classes[modifier.upper()]}')",
                    {field.casefold()},
                )
            if modifier and modifier.upper() == "D" and not characters:
                return f"PurgeChar([{field}], '0123456789')", {field.casefold()}
            if modifier and modifier.upper() == "I" and characters:
                case_insensitive_characters = "".join(
                    dict.fromkeys(
                        variant
                        for character in characters
                        for variant in (character, character.swapcase())
                    )
                )
                return (
                    f"PurgeChar([{field}], '{case_insensitive_characters}')",
                    {field.casefold()},
                )
            function = "KeepChar" if modifier else "PurgeChar"
            if not modifier or modifier.upper() == "K":
                return f"{function}([{field}], '{characters}')", {field.casefold()}

    compbl = re.fullmatch(
        r"(?i)COMPBL\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", expression
    )
    if compbl is not None:
        field = compbl.group(1)
        return f"ReplaceRegEx([{field}], ' {{2,}}', ' ')", {field.casefold()}

    modulo = re.fullmatch(
        r"(?i)MOD\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        expression,
    )
    if modulo is not None:
        dividend, divisor = modulo.groups()
        return (
            f"Fmod([{dividend}], [{divisor}])",
            {dividend.casefold(), divisor.casefold()},
        )

    replacement = replacement_expression(expression)
    if replacement is not None:
        return replacement

    function = re.fullmatch(
        r"(?i)(UPCASE|LOWCASE|PROPCASE|STRIP|TRIM|COMPRESS)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        expression,
    )
    if function is not None:
        field = function.group(2)
        name = function.group(1).upper()
        rendered = (
            f"PurgeChar([{field}], ' ')"
            if name == "COMPRESS"
            else f"{_TEXT_FUNCTIONS[name]}([{field}])"
        )
        return rendered, {field.casefold()}

    operand = r"[A-Za-z_][A-Za-z0-9_]*|\d+"
    match = re.fullmatch(
        rf"(?P<left>{operand})\s*(?P<operator>[+*/\-])\s*(?P<right>{operand})",
        expression,
    )
    if match is None:
        return None
    if match["operator"] == "/" and (
        _INTEGER.fullmatch(match["right"]) is None or int(match["right"]) == 0
    ):
        return None

    rendered = []
    fields = set()
    for value in (match["left"], match["right"]):
        if _SIMPLE_FIELD.fullmatch(value):
            rendered.append(f"[{value}]")
            fields.add(value.casefold())
        elif _INTEGER.fullmatch(value):
            rendered.append(value)
        else:
            return None
    return f"{rendered[0]} {match['operator']} {rendered[1]}", fields
