"""Mapeos DataFlow básicos de nodos SAS y expresiones sencillas."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Column, Evidence
from sgm.qlik.dataflow.conditionals import (
    conditional_qlik_expression,
    text_assignment_fits,
)
from sgm.qlik.dataflow.dates import date_expression_kind
from sgm.qlik.dataflow.expressions import (
    _NUMERIC_FUNCTION,
    _PUT_Z2,
    _SIMPLE_FIELD,
    _qlik_expression,
    _qlik_text_literal,
)
from sgm.qlik.dataflow.models import DataFlowNode
from sgm.qlik.dataflow.substr_sas import substring_assignment
from sgm.qlik.expresiones import render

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
_IFN_IFC = re.compile(
    r"(?i)(?P<function>IFN|IFC)\s*\(\s*"
    r"(?P<condition>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<true>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
    r"(?P<false>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:\s*,\s*(?P<missing>[A-Za-z_][A-Za-z0-9_]*))?\s*\)"
)


def _node(node_id: str, kind: str, params: dict, evidence: list[Evidence]) -> DataFlowNode:
    if kind == "filter" and isinstance(params.get("expression"), str):
        from sgm.qlik.dataflow.filter_patterns import extended_filter_configuration

        expression = params["expression"]
        config = extended_filter_configuration(expression)
        if config is not None:
            params = {**params, "filter_config": config}
    component = _MAPPED_KINDS.get(kind)
    if kind == "filter":
        status = "parcial"
        notes = ["La equivalencia de la expresión SAS no está validada para Qlik DataFlow."]
        if params.get("filter_config"):
            notes.append(
                "LIKE y missing requieren validar blancos finales, codificación y representación "
                "de missing/NULL con el conector."
            )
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
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_schema: list[Column] | None = None,
    sql_projection: bool = False,
    sql_expressions: bool = False,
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
        conditional = assignment.get("conditional")
        if (
            sql_projection
            and assignment.get("origin") == "columna"
            and isinstance(target, str)
            and isinstance(expression, str)
            and _SIMPLE_FIELD.fullmatch(expression)
            and target.casefold() == expression.casefold()
            and set(assignment) <= {"target", "expression", "origin"}
        ):
            nodes.append(
                DataFlowNode(
                    assignment_id,
                    "Calculate fields",
                    {"fields": [{"name": target, "expression": f"[{expression}]"}]},
                    "parcial",
                    notes=["Proyección SQL de columna explícita."],
                    evidence=list(evidence),
                )
            )
            continue
        ifn_ifc = (
            _IFN_IFC.fullmatch(expression.strip())
            if isinstance(expression, str) and conditional is None
            else None
        )
        if ifn_ifc is not None:
            function, condition, when_true, when_false, when_missing = ifn_ifc.group(
                "function", "condition", "true", "false", "missing"
            )
            missing = when_missing or when_false
            translated = (
                f"If(IsNull([{condition}]), [{missing}], "
                f"If([{condition}], [{when_true}], [{when_false}]))",
                {condition.casefold(), when_true.casefold(), when_false.casefold()}
                | ({when_missing.casefold()} if when_missing else set()),
            )
        elif isinstance(expression, str) and "conditional" in assignment:
            translated = conditional_qlik_expression(expression, conditional)
        else:
            translated = (
                _qlik_expression(expression, input_schema) if isinstance(expression, str) else None
            )
            if (
                translated is None
                and isinstance(expression, str)
                and re.fullmatch(r"[A-Za-z0-9_\s()+*\-]+", expression)
                and re.search(r"[+*\-]", expression)
                and "(" in expression
                and "**" not in expression
                and not re.search(r"\d\s*\.\s*\d", expression)
                and not re.search(r"[A-Za-z_]\w*\s*\(", expression)
            ):
                shared = render(expression, contexto="dataflow", valor=True)
                if shared.texto is not None:
                    translated = shared.texto, {field.casefold() for field in shared.columnas}
            if (
                translated is None
                and sql_expressions
                and assignment.get("origin") == "expresion"
                and isinstance(expression, str)
                and re.match(r"(?i)\s*(?:CASE\s+WHEN\b|ROUND\s*\()", expression)
                and conditional is None
            ):
                shared = render(expression, contexto="dataflow", sql=True, valor=True)
                if shared.texto is not None and shared.estado == "soportado":
                    translated = shared.texto, {field.casefold() for field in shared.columnas}
            if (
                translated is None
                and sql_projection
                and isinstance(expression, str)
                and re.fullmatch(r"[A-Za-z0-9_\s()+*\-]+", expression)
                and "**" not in expression
                and not re.search(r"[A-Za-z_]\w*\s*\(|\d\s*\.\s*\d", expression)
            ):
                shared = render(expression, contexto="dataflow", sql=True, valor=True)
                if shared.texto is not None:
                    translated = shared.texto, {field.casefold() for field in shared.columnas}
        left = (
            re.fullmatch(r"(?i)LEFT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", expression.strip())
            if isinstance(expression, str) and conditional is None
            else None
        )
        trimn = (
            re.fullmatch(r"(?i)TRIMN\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", expression.strip())
            if isinstance(expression, str) and conditional is None
            else None
        )
        if left is not None:
            field = left.group(1)
            translated = (
                f"LTrim([{field}]) & Repeat(' ', Len([{field}]) - Len(LTrim([{field}])))",
                {field.casefold()},
            )
        elif trimn is not None:
            field = trimn.group(1)
            translated = f"RTrim([{field}])", {field.casefold()}
        declared = params.get("declared") or {}
        spec = declared.get(target.casefold()) if isinstance(declared, dict) and (
            isinstance(target, str)
        ) else None
        blank_character = (
            isinstance(expression, str) and expression.strip() in {"''", '\"\"'}
            and conditional is None and isinstance(spec, list) and len(spec) == 2
            and spec[0] == "String" and type(spec[1]) is int and 0 < spec[1] <= 32767
        )
        if blank_character:
            translated = "''", set()
        extra_assignment_params = set(assignment) - {
            "target",
            "expression",
            "origin",
            "conditional",
        }
        update = (
            isinstance(target, str)
            and isinstance(expression, str)
            and conditional is None
            and re.fullmatch(
                rf"(?i)\s*{re.escape(target)}\s*[+*/-]\s*[+-]?\d+(?:\.\d+)?\s*",
                expression,
            )
            and translated is not None
        )
        conditional_update = (
            isinstance(target, str)
            and _SIMPLE_FIELD.fullmatch(target)
            and isinstance(conditional, dict)
            and str(conditional.get("otherwise", "")).casefold() == target.casefold()
            and isinstance(expression, str)
            and re.fullmatch(r"[+-]?\d+", expression.strip())
            and translated is not None
        )
        # Una actualización condicional de carácter conserva el valor anterior.
        # Exige longitud declarada suficiente y la misma variable como alternativa.
        text_update = False
        if (
            isinstance(target, str) and isinstance(expression, str)
            and isinstance(conditional, dict) and set(conditional) == {"condition", "otherwise"}
            and str(conditional["otherwise"]).casefold() == target.casefold()
            and isinstance(spec, list) and len(spec) == 2 and spec[0] == "String"
            and type(spec[1]) is int and 0 < spec[1] <= 32767
        ):
            literal = _qlik_text_literal(expression) if expression not in {"''", '\"\"'} else "''"
            candidate = conditional_qlik_expression(expression, conditional, text_fallback=True)
            if literal is not None and len(literal[1:-1]) <= spec[1] and candidate is not None:
                translated = candidate
                text_update = True
        substring = substring_assignment(target, expression, params.get("declared"))
        if (
            substring
            and conditional is None
            and not extra_assignment_params
            and not params.get("estado")
        ):
            translated = substring, {target.casefold()}
            update = True
        if (
            (update or conditional_update or text_update)
            and not extra_assignment_params
            and not params.get("estado")
            and params.get("modo") in {None, "agrega"}
            and (
                substring or text_update
                or not params.get("declared")
                or target.casefold() not in params["declared"]
            )
        ):
            temporary = "SGM_UPDATE_" + re.sub(r"[^A-Za-z0-9_]", "_", assignment_id)
            nodes.extend(
                [
                    DataFlowNode(
                        assignment_id + ":calculate",
                        "Calculate fields",
                        {"fields": [{"name": temporary, "expression": translated[0]}]},
                        "parcial",
                        ["Validar tipo y ausencia de colisión del campo auxiliar."],
                        list(evidence),
                    ),
                    DataFlowNode(
                        assignment_id + ":remove",
                        "Remove fields",
                        {"names": [target]},
                        "parcial",
                        ["Retira la versión anterior del campo."],
                        list(evidence),
                    ),
                    DataFlowNode(
                        assignment_id,
                        "Calculate fields",
                        {"fields": [{"name": target, "expression": f"[{temporary}]"}]},
                        "parcial",
                        ["Restituye el nombre original del campo."],
                        list(evidence),
                    ),
                    DataFlowNode(
                        assignment_id + ":cleanup",
                        "Remove fields",
                        {"names": [temporary]},
                        "parcial",
                        ["Retira el campo auxiliar."],
                        list(evidence),
                    ),
                ]
            )
            continue
        declared = params.get("declared") or {}
        declared_matches_target = not declared or (
            isinstance(target, str) and declared == {target.casefold(): ["Double", None]}
        )
        if translated is not None:
            text_fit = text_assignment_fits(declared, target, expression, conditional)
            if blank_character or text_update:
                declared_matches_target = True
            elif text_fit is not None:
                declared_matches_target = text_fit
            elif (
                isinstance(target, str)
                and isinstance(expression, str)
                and "||" in expression
                and conditional is None
                and isinstance(declared, dict)
                and set(declared) == {target.casefold()}
            ):
                spec = declared[target.casefold()]
                if (
                    isinstance(spec, list)
                    and len(spec) == 2
                    and spec[0] == "String"
                    and type(spec[1]) is int
                    and 0 < spec[1] <= 32767
                ):
                    translated = f"Left({translated[0]}, {spec[1]})", translated[1]
                    declared_matches_target = True
        supported = (
            isinstance(target, str)
            and _SIMPLE_FIELD.fullmatch(target) is not None
            and translated is not None
            and (
                target.casefold() not in translated[1]
                or (
                    text_update or (
                    isinstance(conditional, dict)
                    and isinstance(conditional.get("otherwise"), str)
                    and conditional["otherwise"].casefold() == target.casefold()
                    and isinstance(expression, str)
                    and re.fullmatch(r"[+-]?\d+", expression.strip())
                    )
                )
            )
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
        elif isinstance(expression, str) and re.match(r"(?i)MOD\s*\(", expression.strip()):
            notes[2] = (
                "Fmod conserva el signo del dividendo, pero no replica el ajuste de precisión "
                "de MOD SAS; divisor cero y missing/NULL deben validarse en DataFlow."
            )
        elif isinstance(expression, str) and re.match(r"(?i)(N|NMISS)\s*\(", expression.strip()):
            notes[2] = (
                "N/NMISS requieren argumentos numéricos y las guardas asumen que missing SAS "
                "llega como NULL Qlik; tipo y missing especiales deben validarse en DataFlow."
            )
        elif isinstance(expression, str) and re.match(r"(?i)(MIN|MAX)\s*\(", expression.strip()):
            notes[2] = (
                "MIN/MAX ignoran missing salvo cuando todos faltan; las guardas asumen que SAS "
                "missing llega como Qlik NULL. Tipo numérico, missing especiales y NULL deben "
                "validarse en DataFlow."
            )
        elif isinstance(expression, str) and re.match(r"(?i)(SUM|MEAN)\s*\(", expression.strip()):
            notes[2] = (
                "SUM/MEAN se limitan a campos simples. RangeSum/RangeAvg trabajan por fila; "
                "se preserva missing total con Null(), pero el tipo numérico y la conversión "
                "de missing SAS a NULL Qlik deben validarse en el conector y en DataFlow real."
            )
        elif isinstance(expression, str) and re.match(r"(?i)LENGTHN?\s*\(", expression.strip()):
            notes[2] = (
                "LENGTH/LENGTHN requieren entrada de texto: SAS mide bytes y omite blancos "
                "finales; IsNull y RTrim ajustan blanco/missing, pero tipos, charset y NULL "
                "deben validarse en Qlik."
            )
        elif isinstance(expression, str) and re.match(r"(?i)PROPCASE\s*\(", expression.strip()):
            notes[2] = (
                "PROPCASE se limita a un campo simple y delimitadores por defecto. "
                "La semántica de delimitadores, locale, charset y missing debe validarse en Qlik."
            )
        elif left is not None:
            notes[2] = (
                "LEFT se limita a un campo simple; LTrim y Repeat reubican los blancos iniciales "
                "y preservan el largo medido por Len. Tipo, missing/NULL, conservación de espacios "
                "por el conector y ejecución en DataFlow deben validarse en Qlik real."
            )
        elif trimn is not None:
            notes[2] = (
                "TRIMN se limita a un campo simple y SAS devuelve largo cero para blanco/missing. "
                "RTrim quita blancos finales; la representación final como vacío o NULL, el largo "
                "fijo del destino y el conector requieren validación real."
            )
        elif isinstance(expression, str) and re.match(r"(?i)INT\s*\(", expression.strip()):
            notes[2] = (
                "INT se limita a un campo numérico simple; la expresión conserva truncamiento "
                "hacia cero y fuzz de 1E-12. Tipo, precisión, missing/NULL y ejecución requieren "
                "validación en Qlik DataFlow real."
            )
        elif isinstance(expression, str) and re.match(r"(?i)TRANSLATE\s*\(", expression.strip()):
            notes[2] = (
                "TRANSLATE se limita a campo simple y listas ASCII alfabéticas iguales, sin "
                "solapamiento ni duplicados en `from`. SAS restringe la función a SBCS; charset, "
                "tipo y missing/NULL requieren validación en Qlik real."
            )
        elif ifn_ifc is not None:
            notes = [
                f"{ifn_ifc.group('function').upper()} se limita a tres o cuatro campos simples; "
                "IsNull conserva la rama missing SAS si el conector entrega esos valores "
                "como NULL.",
                "La carga de missing numérico SAS, compatibilidad de tipos y, para IFC, longitud "
                "del texto resultante requieren validación en DataFlow real.",
            ]
        elif isinstance(conditional, dict) and any(
            re.search(r"(?i)\b(?:not\s+)?in\s*\(", str(branch.get("condition", "")))
            for branch in (
                conditional.get("branches", [])
                if isinstance(conditional.get("branches", []), list)
                else [conditional]
            )
            if isinstance(branch, dict)
        ):
            notes[2] = (
                "IN/NOT IN se limita a un campo y hasta cinco literales ASCII; Match sensible "
                "a mayúsculas y RTrim reflejan comparación SAS de texto. Representación de "
                "missing/NULL y ejecución en DataFlow requieren validación real."
            )
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "intck":
            notes = [
                "INTCK se limita al método discreto por omisión y a day/week/month/year; "
                "week fija domingo y los campos requieren seriales de fecha Qlik en días.",
                "Tipos de origen, timestamps/fracciones, missing/NULL y ejecución real en "
                "DataFlow requieren validación.",
            ]
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "datdif":
            notes = [
                "DATDIF se limita a bases ACT/ACT, ACT/360, ACT/365 y 30/360 con campos simples; "
                "las bases ACT cuentan días calendario y 30/360 aplica ajustes de fin de mes.",
                "Missing/NULL, tipos de origen y ejecución en Qlik DataFlow real requieren "
                "validación.",
            ]
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "yrdif":
            notes = [
                "YRDIF se limita a ACT/360, ACT/365 y 30/360 con campos simples; los dos primeros "
                "dividen días calendario reales y 30/360 aplica ajustes de fin de mes.",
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
        elif isinstance(expression, str) and re.match(r"(?i)FIND\s*\(", expression.strip()):
            notes = [
                "FIND se limita a campo simple, literal ASCII no vacío y modificador I o "
                "posición inicial entera positiva. SAS asigna nivel I18N 0 (SBCS); charset, "
                "tipo del campo y missing/NULL requieren validación real.",
            ]
        elif isinstance(expression, str) and re.match(r"(?i)COALESCEC\s*\(", expression.strip()):
            notes = [
                "COALESCEC se limita a dos o tres campos simples o un campo con literal ASCII "
                "no vacío; IsNull y Len(Trim(...)) identifican NULL, vacío y espacios.",
                "El tipo de texto y la longitud del campo resultante requieren validación; "
                "SAS asigna longitud 200 bytes al destino DATA step no declarado.",
                "Missing/NULL y ejecución de Calculate fields deben comprobarse en Qlik real.",
            ]
        elif isinstance(expression, str) and _PUT_Z2.fullmatch(expression.strip()):
            notes = [
                "PUT con Z2. solo se traduce para un campo simple; Num devuelve un valor dual.",
                "Signo, redondeo/overflow, missing/NULL y texto final deben validarse frente "
                "al formato SAS Z2. en Qlik DataFlow.",
            ]
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "intnx":
            notes = [
                "INTNX requiere fecha SAS numérica e incremento entero; el ajuste de serial "
                "SAS/Qlik se debe validar con el conector y Calculate fields reales.",
                "Las alineaciones de calendario mapeadas no cubren intervalos desplazados, "
                "múltiplos ni alineación MIDDLE.",
            ]
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "mdy":
            notes = [
                "MDY se limita a campos simples de mes/día y año literal de cuatro cifras; "
                "los tipos enteros y rangos calendario deben validarse.",
                "Missing/NULL, fechas inválidas y ejecución de MakeDate en Qlik DataFlow "
                "requieren validación real.",
            ]
        elif isinstance(expression, str) and date_expression_kind(expression.strip()) == "weekday":
            notes = [
                "WEEKDAY se limita a un campo que contiene seriales de fecha SAS; la expresión "
                "ajusta la época y fija domingo como día 0 en Qlik. El tipo, missing/NULL y "
                "ejecución en Qlik DataFlow requieren validación real.",
            ]
        elif (
            isinstance(expression, str)
            and date_expression_kind(expression.strip()) == "date_component"
        ):
            function = (
                re.match(r"(?i)(YEAR|MONTH|DAY|QTR)\s*\(", expression.strip()).group(1).upper()
            )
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
                "SUBSTR se limita a campo simple y posición entera positiva; longitud opcional "
                "o entera positiva explícita. SAS limita esta forma a SBCS. Charset, "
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
        elif isinstance(expression, str) and re.fullmatch(r"[+-]?\d+", expression.strip()):
            notes = [
                "Se limita a un entero literal; el tipo del campo calculado y la ejecución "
                "requieren validación en Qlik DataFlow real."
            ]
        if isinstance(conditional, dict) and translated is not None:
            notes = [
                "La condición se limita a un campo comparado con un entero y dos ramas enteras; "
                "missing/NULL y evaluación real requieren validación en Qlik DataFlow."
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
