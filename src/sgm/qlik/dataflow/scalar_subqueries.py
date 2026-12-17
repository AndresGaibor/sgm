"""Subconsultas escalares de agregación sobre tablas internas identificadas."""

import re

from sgm.qlik.dataflow.models import DataFlowNode

_SUB = re.compile(
    r"(?i)\(\s*SELECT\s+(COUNT|SUM|AVG|MIN|MAX)\s*\(\s*(\*|[A-Za-z_]\w*)"
    r"\s*\)\s+FROM\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?)\s*\)"
)
_COUNT = re.compile(r"(?i)COUNT\s*\(\s*\*\s*\)")


def scalar_subqueries(graph, operator):
    """Resuelve conteos escalares y sumas o restas de conteos."""
    params = operator.params
    items = params.get("aggregations")
    if params.get("group_by") != [] or params.get("pendiente") or not isinstance(items, list):
        return None
    if not any(isinstance(x, dict) and _SUB.search(str(x.get("expression", ""))) for x in items):
        return None
    parents = graph.predecessors(operator.id)
    if len(parents) != 1:
        return None
    sources = [parents[0]]
    writers = {}
    for node in graph.operators():
        if node.kind == "write" and isinstance(node.params.get("dataset"), str):
            writers.setdefault(node.params["dataset"].casefold(), []).extend(
                graph.predecessors(node.id)
            )
    measures = [(parents[0], "Count(1)")]
    fields = []
    for item in items:
        if not isinstance(item, dict):
            return None
        expression, alias = item.get("expression"), item.get("alias")
        if not isinstance(expression, str) or not isinstance(alias, str) or not re.fullmatch(
            r"[A-Za-z_]\w*", alias
        ):
            return None

        def substitute(match):
            function, field, dataset = match.groups()
            function = function.upper()
            if (field == "*") != (function == "COUNT"):
                raise ValueError
            candidates = writers.get(dataset.casefold(), [])
            if len(candidates) != 1:
                raise ValueError
            source = candidates[0]
            visited, pending = set(), [source]
            while pending:
                current = pending.pop()
                if current == operator.id:
                    raise ValueError
                if current not in visited:
                    visited.add(current)
                    pending.extend(graph.predecessors(current))
            value = "Count(1)" if field == "*" else f"{function.title()}([{field}])"
            measure = (source, value)
            if measure not in measures:
                measures.append(measure)
            return f"@{measures.index(measure)}@"

        try:
            expression = _SUB.sub(substitute, expression)
        except ValueError:
            return None
        expression = _COUNT.sub("@0@", expression)
        if not re.fullmatch(r"(?:\s|[+\-()]|@\d+@)+", expression):
            return None
        expression = re.sub(r"@(\d+)@", lambda m: f"[SGM_COUNT_{m[1]}]", expression)
        fields.append((alias, expression))
    order = params.get("output_order")
    if not isinstance(order, list) or [str(x).casefold() for x in order] != [
        alias.casefold() for alias, _ in fields
    ] or len({a.casefold() for a, _ in fields}) != len(fields):
        return None
    dest = f"LOCAL_ONLY_{operator.id}"
    sources = list(dict.fromkeys(source for source, _ in measures))
    lines = []
    for index, (source, measure) in enumerate(measures):
        lines.append(
            f"[SGM_SCALAR_{operator.id}_{index}]: NoConcatenate LOAD "
            f"{measure} as [SGM_COUNT_{index}] Resident [LOCAL_ONLY_{source}];"
        )
    first = f"SGM_SCALAR_{operator.id}_0"
    for index in range(1, len(measures)):
        lines.append(
            f"Join ([{first}]) LOAD * Resident [SGM_SCALAR_{operator.id}_{index}];"
        )
        lines.append(f"Drop Table [SGM_SCALAR_{operator.id}_{index}];")
    projections = ", ".join(f"{expr} as [{alias}]" for alias, expr in fields)
    lines.append(f"[{dest}]: NoConcatenate LOAD {projections} Resident [{first}];")
    lines.append(f"Drop Table [{first}];")
    return DataFlowNode(
        operator.id, "Script", {"script": "\n".join(lines), "input_order": sources},
        "parcial", ["Validar conteos sobre tablas vacias y nombres Resident en Qlik."],
        list(operator.evidence),
    )
