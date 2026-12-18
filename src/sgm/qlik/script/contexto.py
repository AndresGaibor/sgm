"""Estado compartido mientras se emite un plan: tablas, campos, consumos y pendientes."""

from __future__ import annotations

from collections import defaultdict

from sgm.ir.models import Evidence, Operator, Plan
from sgm.qlik.expresiones import render
from sgm.qlik.expresiones.render import Traduccion
from sgm.qlik.script.modelo import Programa, Sentencia
from sgm.qlik.script.nombres import Grafias, tabla_de_dataset

_NUMERICOS = {"Integer", "Long", "Double", "BigDecimal", "Short", "Float", "Byte"}


class Contexto:
    def __init__(self, plan: Plan, programa: Programa, fuente: str | None = None) -> None:
        self.plan, self.programa = plan, programa
        self.lineas_sas = fuente.splitlines() if fuente else []
        self.grafias = Grafias()
        self.tabla_de: dict[str, str] = {}  # id de operador -> tabla de salida
        self.salidas: dict[tuple[str, str], str] = {}  # (id, dataset) -> tabla, si hay varias
        self.campos: dict[str, list[str] | None] = {}
        self.cualificados: dict[str, dict[tuple[str, str], str]] = {}
        self.fuentes: dict[str, str] = {}  # dataset externo ya cargado -> tabla
        self.finales: set[str] = set()  # tablas ya guardadas con STORE o reemplazadas
        self.vacias: set[str] = set()  # salidas declaradas y creadas vacías (sin grafía)
        self.fallidos: set[str] = set()  # operadores que quedaron pendientes
        self._pendientes_tabla: dict[str, str] = {}
        self.emitidos: set[str] = set()
        self._temporales = 0
        self.preds: dict[str, list[tuple[str, str]]] = defaultdict(list)
        self.succs: dict[str, list[str]] = defaultdict(list)
        for edge in plan.graph.edges():
            self.preds[edge.dst].append((edge.src, edge.dataset))
            self.succs[edge.src].append(edge.dst)
        self.usos_restantes: dict[str, int] = {}
        # Consumidores que no son operadores: cada `VarDesdeDatos` lee su tabla con `Peek`.
        self.usos_extra: dict[str, int] = defaultdict(int)
        self.usos_fuente: dict[str, int] = defaultdict(int)  # dataset externo -> consumidores
        for op in plan.graph.operators():
            if op.kind == "read" and not self.preds[op.id] and op.params.get("dataset"):
                self.usos_fuente[str(op.params["dataset"]).casefold()] += max(
                    1, len(self.succs[op.id])
                )
            elif not self.preds[op.id] and op.params.get("inputs") and op.kind != "read":
                self.usos_fuente[str(op.params["inputs"][0]).casefold()] += 1

    # --- tablas -----------------------------------------------------------------------
    def temporal(self) -> str:
        self._temporales += 1
        return f"_t{self._temporales}"

    def tabla_salida(self, op: Operator) -> str:
        """Nombre de la tabla que crea `op`: el dataset que escribe, o un temporal."""
        salidas = [s for s in op.params.get("outputs", []) if isinstance(s, str)]
        return self.grafias(tabla_de_dataset(salidas[0])) if salidas else self.temporal()

    def entradas(self, op: Operator) -> list[str]:
        """Tablas de los productores de `op`, en el orden de sus aristas."""
        tablas = []
        aristas = self.preds[op.id]
        if any(d == "(interno)" for _, d in aristas):  # las demás las añadió la pasada 1
            aristas = [(s, d) for s, d in aristas if d == "(interno)"]
        for src, dataset in aristas:
            if (src, dataset) in self.salidas:
                tablas.append(self.salidas[(src, dataset)])
            elif src in self.tabla_de:
                tablas.append(self.tabla_de[src])
            elif src in self.fallidos:
                tablas.append(self.tabla_pendiente(src))
        return tablas

    def tabla_pendiente(self, op_id: str) -> str:
        """Nombre de la tabla que un paso pendiente debía crear; ninguna sentencia la crea."""
        nombre = self._pendientes_tabla.setdefault(op_id, f"_pendiente_{op_id}")
        self.programa.tablas_pendientes.add(nombre)
        self.campos.setdefault(nombre, None)
        return nombre

    def entrada_o_fuente(self, op: Operator, previas: list | None = None) -> str | None:
        """Tabla de entrada de `op`; si el lowering no la conectó (un PROC que lee un dataset
        externo), se carga como fuente con una lectura sintética."""
        entradas = self.entradas(op)
        if entradas:
            return entradas[0]
        nombres = [n for n in (op.params.get("inputs") or []) if isinstance(n, str)]
        if not nombres:
            return None
        from sgm.ir.models import Operator as Op
        from sgm.qlik.script.datos_lectura import leer

        sintetica = Op(id=f"{op.id}.fuente", kind="read", params={"dataset": nombres[0]},
                       evidence=list(op.evidence))
        self.succs[sintetica.id] = [op.id]
        sentencias = leer(sintetica, self)
        if previas is not None:
            previas.extend(sentencias)
        elif sentencias:
            return None
        tabla = self.tabla_de.get(sintetica.id)
        if tabla is not None:
            self.preds[op.id] = [(sintetica.id, "(interno)")]  # los demás lectores ya la ven
        return tabla

    def enlazar(self, op: Operator, tabla: str) -> None:
        """`op` no crea tabla: sus consumidores leen la misma que su productor."""
        self.tabla_de[op.id] = tabla
        self.usos_restantes[tabla] = (
            self.usos_restantes.get(tabla, 1)
            + max(0, len(self.succs[op.id]) - 1) + self.usos_extra[op.id]
        )

    def consumir(self, tabla: str) -> list[Sentencia]:
        """Cuenta un uso de `tabla`; en el último uso la libera con `DROP TABLE`."""
        restantes = self.usos_restantes.get(tabla)
        if restantes is None:
            return []
        self.usos_restantes[tabla] = restantes - 1
        if restantes - 1 <= 0 and tabla not in self.finales:
            return [Sentencia(f"DROP TABLE [{tabla}];")]
        return []

    def registrar(self, op: Operator, tabla: str, campos: list[str] | None) -> None:
        if campos is None and op.schema and all(c.name != "*" for c in op.schema):
            campos = [self.grafias(c.name) for c in op.schema]  # esquema de la pasada 9
        self.tabla_de[op.id] = tabla
        self.campos[tabla] = campos
        self.usos_restantes[tabla] = max(1, len(self.succs[op.id])) + self.usos_extra[op.id]

    # --- esquema y tipos --------------------------------------------------------------
    def tipos(self, op: Operator) -> dict[str, str]:
        tipos: dict[str, str] = {}
        for src, _ in self.preds[op.id]:
            if src not in self.plan.graph:
                continue
            for columna in self.plan.graph.operator(src).schema or []:
                if columna.type in _NUMERICOS:
                    tipos[columna.name] = "num"
                elif columna.type == "String":
                    tipos[columna.name] = "char"
        return tipos

    # --- expresiones ------------------------------------------------------------------
    def campo(self, tabla: str | None, nombre: str, entrada: str | None) -> str:
        """Nombre Qlik de `tabla.nombre` en la tabla de entrada (renombres de un join)."""
        if tabla and entrada:
            mapa = self.cualificados.get(entrada, {})
            hallado = mapa.get((tabla.casefold(), nombre.casefold()))
            if hallado:
                return hallado
        return self.grafias(nombre)

    def traducir(self, op: Operator, texto: str, entrada: str | None,
                 *, valor: bool = False) -> Traduccion:
        return render(
            texto,
            "script",
            self.tipos(op),
            columna=lambda tabla, nombre: self.campo(tabla, nombre, entrada),
            formatos={f.nombre: f for f in self.plan.formatos},
            sql=(op.origin or "").startswith("proc_sql"),
            valor=valor,
        )

    def evidencia(self, op: Operator) -> Evidence | None:
        return op.evidence[0] if op.evidence else None

    def pendiente(
        self, op: Operator, codigo: str, motivo: str, sas: str | None = None
    ) -> Sentencia:
        ev = self.evidencia(op)
        self.fallidos.add(op.id)
        return Sentencia(
            f"// Pendiente: {codigo} — {motivo}",
            ev,
            "pendiente",
            codigo,
            motivo,
            sas or str(op.params.get("statement") or "") or self.sas_de(ev) or None,
        )

    def sas_de(self, ev: Evidence | None) -> str | None:
        """Texto SAS original de las líneas de `ev`, si se conoce el programa."""
        if ev is None or not self.lineas_sas:
            return None
        trozo = self.lineas_sas[max(ev.line_start - 1, 0) : ev.line_end]
        return "\n".join(trozo) or None
