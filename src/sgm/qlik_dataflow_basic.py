"""Mapeos DataFlow básicos de nodos SAS y expresiones sencillas."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik_dataflow_models import DataFlowNode

_MAPPED_KINDS = {
    "read": "Source",
    "read_file": "Source",
    "filter": "Filter",
    "select": "Select fields",
    "rename": "Select fields",
    "aggregate": "Aggregate",
    "write": "Target",
    "write_file": "Target",
}

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INTEGER = re.compile(r"^\d+$")
_TEXT_FUNCTIONS = {
    "UPCASE": "Upper",
    "LOWCASE": "Lower",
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
_MDY_FUNCTION = re.compile(
    r"(?i)MDY\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"([A-Za-z_][A-Za-z0-9_]*)\s*,\s*([1-9]\d{3})\s*\)"
)
_DATE_COMPONENT_FUNCTIONS = {"YEAR": "Year", "MONTH": "Month", "DAY": "Day"}
_DATE_COMPONENT_FUNCTION = re.compile(
    r"(?i)(YEAR|MONTH|DAY|QTR)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
)
_PUT_Z2 = re.compile(r"(?i)PUT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*Z2\.\s*\)")
_REPEAT_FUNCTION = re.compile(
    r"(?i)REPEAT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)"
)
_INDEX_FUNCTION = re.compile(
    r"(?i)INDEX\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(['\"])([^'\"]+)\2\s*\)"
)
_DATDIF_FUNCTION = re.compile(
    r"(?i)DATDIF\s*\(\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*(?P<quote>['\"])"
    r"(?P<basis>ACT/ACT|ACT/360|ACT/365)(?P=quote)\s*\)"
)
_INTCK_FUNCTION = re.compile(
    r"(?i)INTCK\s*\(\s*(?P<quote>['\"])(?P<interval>day|week|month|year)"
    r"(?P=quote)\s*,\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*\)"
)
_YRDIF_FUNCTION = re.compile(
    r"(?i)YRDIF\s*\(\s*(?P<start>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<end>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*(?P<quote>['\"])(?P<basis>ACT/360|ACT/365)"
    r"(?P=quote)\s*\)"
)
_SAS_DATE_SERIAL_OFFSET = 21916


def _qlik_expression(expression: str) -> tuple[str, set[str]] | None:
    expression = expression.strip()
    if _SIMPLE_FIELD.fullmatch(expression):
        return f"[{expression}]", {expression.casefold()}

    numeric_function = _NUMERIC_FUNCTION.fullmatch(expression)
    if numeric_function is not None:
        name, field = numeric_function.groups()
        return f"{_NUMERIC_FUNCTIONS[name.upper()]}([{field}])", {field.casefold()}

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

    datdif = _DATDIF_FUNCTION.fullmatch(expression)
    if datdif is not None:
        start, end = datdif.group("start", "end")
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
        denominator = 360 if basis.upper() == "ACT/360" else 365
        return (
            f"([{end}] - [{start}]) / {denominator}",
            {start.casefold(), end.casefold()},
        )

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

    intnx = re.fullmatch(
        r"(?i)INTNX\s*\(\s*'(?P<interval>day|week|month|qtr|year)'\s*,\s*"
        r"(?P<date>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<increment>[A-Za-z_][A-Za-z0-9_]*|[+-]?\d+)\s*"
        r"(?:,\s*'(?P<alignment>b|beginning|s|same|e|end)'\s*)?\)",
        expression,
    )
    if intnx is not None:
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
                rendered = (
                    f"Floor({value}){offset}" if function == "WeekEnd" else f"{value}{offset}"
                )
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

    rounded = re.fullmatch(
        r"(?i)ROUND\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*"
        r"(?:,\s*(?P<unit>\d+(?:\.\d+)?))?\s*\)",
        expression,
    )
    if rounded is not None:
        field, unit = rounded.group("field", "unit")
        valid_unit = (
            unit is None
            or (_INTEGER.fullmatch(unit) is not None and int(unit) > 0)
            or re.fullmatch(r"0\.0*1(?:0*)?", unit) is not None
        )
        if valid_unit:
            args = f"Fabs([{field}])"
            if unit is not None:
                args += f", {unit}"
            return f"Sign([{field}]) * Round({args})", {field.casefold()}

    substr = re.fullmatch(
        r"(?i)SUBSTRN?\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<position>[1-9]\d*)\s*,\s*(?P<length>[1-9]\d*)\s*\)",
        expression,
    )
    if substr is not None:
        field, position, length = substr.group("field", "position", "length")
        return f"Mid([{field}], {position}, {length})", {field.casefold()}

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
        r"\s*(?:,\s*(['\"])(K|D|I|A|L)\3\s*)?\)",
        expression,
    )
    if compress is not None:
        field, characters, modifier = compress.group(1, 2, 4)
        if characters.isascii() and characters.isprintable():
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

    tranwrd = re.fullmatch(
        r"(?i)TRANWRD\s*\(\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<target_quote>['\"])(?P<target>[^'\"]+)(?P=target_quote)\s*,\s*"
        r"(?P<replacement_quote>['\"])(?P<replacement>[^'\"]+)"
        r"(?P=replacement_quote)\s*\)",
        expression,
    )
    if tranwrd is not None:
        field, target, replacement = tranwrd.group("field", "target", "replacement")
        if all(value.isascii() and value.isprintable() for value in (target, replacement)):
            return (
                f"Replace([{field}], '{target}', '{replacement}')",
                {field.casefold()},
            )

    function = re.fullmatch(
        r"(?i)(UPCASE|LOWCASE|STRIP|TRIM|COMPRESS)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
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
        rf"(?P<left>{operand})\s*(?P<operator>[+*\-])\s*(?P<right>{operand})",
        expression,
    )
    if match is None:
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


def _node(node_id: str, kind: str, params: dict, evidence: list[Evidence]) -> DataFlowNode:
    component = _MAPPED_KINDS.get(kind)
    if kind == "filter":
        status = "parcial"
        notes = ["La equivalencia de la expresión SAS no está validada para Qlik DataFlow."]
    elif kind in {"read", "read_file"}:
        status = "pendiente"
        notes = ["Falta configurar el recurso de origen en Qlik DataFlow."]
    elif kind in {"write", "write_file"}:
        status = "pendiente"
        notes = ["Falta configurar el recurso de destino en Qlik DataFlow."]
    elif kind == "aggregate":
        status = "pendiente"
        notes = ["El tipo de entrada requerido por el agregado no está demostrado."]
    elif kind == "select" and params.get("mode") == "drop":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para enumerar los campos que deben conservarse."]
    elif kind == "rename":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para preservar las columnas no renombradas."]
    elif kind == "select":
        status = "parcial"
        notes = ["La configuración de campos debe validarse en un DataFlow real."]
    else:
        status = "pendiente"
        component = f"Pending:{kind}"
        notes = [f"No hay un mapeo Qlik DataFlow confirmado para {kind}."]

    return DataFlowNode(
        id=node_id,
        kind=component or f"Pending:{kind}",
        params=deepcopy(params),
        status=status,
        notes=notes,
        evidence=list(evidence),
    )


def _derive_nodes(
    node_id: str, params: dict[str, Any], evidence: list[Evidence]
) -> list[DataFlowNode]:
    assignments = params.get("assignments")
    if not isinstance(assignments, list) or not assignments:
        return [_node(node_id, "derive", params, evidence)]

    nodes = []
    for index, assignment in enumerate(assignments, 1):
        assignment_id = f"{node_id}:field:{index}" if len(assignments) > 1 else node_id
        if not isinstance(assignment, dict):
            nodes.append(_pending_derive(assignment_id, {"value": assignment}, evidence))
            continue

        target = assignment.get("target")
        expression = assignment.get("expression")
        translated = _qlik_expression(expression) if isinstance(expression, str) else None
        extra_assignment_params = set(assignment) - {"target", "expression", "origin"}
        declared = params.get("declared") or {}
        declared_matches_target = isinstance(target, str) and (
            not declared or declared == {target.casefold(): ["Double", None]}
        )
        supported = (
            isinstance(target, str)
            and _SIMPLE_FIELD.fullmatch(target) is not None
            and translated is not None
            and target.casefold() not in translated[1]
            and not extra_assignment_params
            and declared_matches_target
            and not params.get("estado")
            and params.get("modo") in {None, "agrega"}
        )
        if not supported:
            nodes.append(_pending_derive(assignment_id, {"assignments": [assignment]}, evidence))
            continue

        notes = [
            "Falta el esquema de entrada para confirmar que el campo destino no existe ya.",
            "La equivalencia de tipos y valores faltantes debe validarse en DataFlow.",
            "Funciones de texto limitadas a un campo y sin opciones; charset, colación "
            "y missing deben validarse.",
        ]
        if isinstance(expression, str) and re.match(r"(?i)INPUT\s*\(", expression.strip()):
            notes[2] = (
                "La conversión INPUT se limita a informat numérico w. con d=0; la notación "
                "científica y los valores missing/invalidos deben validarse en Qlik."
            )
        elif isinstance(expression, str) and _INTCK_FUNCTION.fullmatch(expression.strip()):
            notes = [
                "INTCK se limita al método discreto por omisión y a day/week/month/year; "
                "week fija domingo y los campos requieren seriales de fecha Qlik en días.",
                "Tipos de origen, timestamps/fracciones, missing/NULL y ejecución real en "
                "DataFlow requieren validación.",
            ]
        elif isinstance(expression, str) and _DATDIF_FUNCTION.fullmatch(expression.strip()):
            notes = [
                "DATDIF se limita a bases ACT/ACT, ACT/360 y ACT/365, que cuentan días "
                "calendario; la resta requiere valores de fecha/serial Qlik en unidades de días.",
                "Missing/NULL, tipos de origen y ejecución en Qlik DataFlow real requieren "
                "validación.",
            ]
        elif isinstance(expression, str) and _YRDIF_FUNCTION.fullmatch(expression.strip()):
            notes = [
                "YRDIF se limita a ACT/360 y ACT/365, que dividen los días calendario reales "
                "por el denominador fijo indicado; requiere seriales de fecha en días.",
                "Tipos de origen, missing/NULL y ejecución en Qlik DataFlow real requieren "
                "validación.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)COUNT\s*\(", expression.strip()):
            notes = [
                "COUNT se limita a literales ASCII y campo simple; SBCS, locale y charset deben "
                "confirmarse en los datos reales.",
                "SAS deja indefinido el resultado de subcadenas solapadas; Qlik puede resolver "
                "esos casos de otra forma.",
                "Missing/NULL y ejecución en Calculate fields requieren validación en Qlik real.",
            ]
            if re.search(r"(?i),\s*['\"]I['\"]\s*\)$", expression.strip()):
                notes[0] += " El modificador I se emite usando Upper para ambos argumentos."
        elif isinstance(expression, str) and _PUT_Z2.fullmatch(expression.strip()):
            notes = [
                "PUT con Z2. solo se traduce para un campo simple; Num devuelve un valor dual.",
                "Signo, redondeo/overflow, missing/NULL y texto final deben validarse frente "
                "al formato SAS Z2. en Qlik DataFlow.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)INTNX\s*\(", expression.strip()):
            notes = [
                "INTNX requiere fecha SAS numérica e incremento entero; el ajuste de serial "
                "SAS/Qlik se debe validar con el conector y Calculate fields reales.",
                "Las alineaciones de calendario mapeadas no cubren intervalos desplazados, "
                "múltiplos ni alineación MIDDLE.",
            ]
        elif isinstance(expression, str) and _MDY_FUNCTION.fullmatch(expression.strip()):
            notes = [
                "MDY se limita a campos simples de mes/día y año literal de cuatro cifras; "
                "los tipos enteros y rangos calendario deben validarse.",
                "Missing/NULL, fechas inválidas y ejecución de MakeDate en Qlik DataFlow "
                "requieren validación real.",
            ]
        elif isinstance(expression, str) and _DATE_COMPONENT_FUNCTION.fullmatch(expression.strip()):
            function = _DATE_COMPONENT_FUNCTION.fullmatch(expression.strip()).group(1).upper()
            notes = [
                f"{function} requiere que el campo sea una fecha SAS serial; el tipo, "
                "missing/NULL y ejecución en Qlik DataFlow deben validarse.",
            ]
            if function == "MONTH":
                notes.append(
                    "Qlik Month devuelve un valor dual; no se valida que su representación "
                    "textual coincida con el resultado numérico SAS."
                )
        elif isinstance(expression, str) and re.match(r"(?i)ROUND\s*\(", expression.strip()):
            notes = [
                "La precisión decimal y el tipo numérico deben validarse en DataFlow; Qlik y SAS "
                "documentan diferencias posibles por representación binaria y redondeo cercano "
                "a mitades.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)SUBSTR\s*\(", expression.strip()):
            notes = [
                "SUBSTR se limita a campos, posición y longitud enteros positivos; charset, "
                "tipo de entrada, trailing blanks y valores missing/NULL requieren validación "
                "con el conector y Calculate fields reales.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)SUBSTRN\s*\(", expression.strip()):
            notes = [
                "SUBSTRN se limita a campo simple, posición y longitud enteras positivas. "
                "SAS convierte argumentos numéricos usando BEST32.; se debe comprobar que "
                "Mid en Qlik produzca el mismo texto.",
                "SUBSTRN tiene limitación SBCS; charset multibyte y missing/NULL requieren "
                "validación con el conector y Calculate fields reales.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)TRANWRD\s*\(", expression.strip()):
            notes = [
                "TRANWRD se limita a un campo y literales ASCII no vacíos; el reemplazo vacío, "
                "los trailing blanks y los valores missing/NULL requieren validación en DataFlow.",
            ]
        elif isinstance(expression, str) and _NUMERIC_FUNCTION.fullmatch(expression.strip()):
            notes = [
                "Se limita a una función unaria sobre un campo simple; tipo numérico, valores "
                "missing/NULL, dominio de entrada, precisión y ejecución requieren validación "
                "en Qlik DataFlow."
            ]

        nodes.append(
            DataFlowNode(
                id=assignment_id,
                kind="Calculate fields",
                params={
                    "fields": [{"name": target, "expression": translated[0]}],
                    "source_assignment": deepcopy(assignment),
                },
                status="parcial",
                notes=notes,
                evidence=list(evidence),
            )
        )
    return nodes


def _pending_derive(node_id: str, params: dict[str, Any], evidence: list[Evidence]) -> DataFlowNode:
    node = _node(node_id, "derive", params, evidence)
    node.notes = ["No hay un conversor SAS a expresiones Qlik para esta asignación."]
    return node
