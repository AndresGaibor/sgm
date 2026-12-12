"""Control dinámico (`plan.control`) traducido a un Job padre de Talend.

Solo se emite el Job cuando el árbol tiene decisiones dinámicas (`Si`, `Abortar` o variables
calculadas). Si algún nodo no tiene equivalente en Talend, no se emite el Job parcial: cada nodo
no soportado queda como `PendienteMigracion` con su código.
"""

from __future__ import annotationsfrom dataclasses import dataclass, fieldfrom sgm.control.modelo import (    Abortar,    AsignarVar,    Bloque,    ComandoSistema,    Configuracion,    EjecucionDinamica,    Incluir,    Llamar,    Nodo,    Notificar,    PasoDatos,    Pendiente,    Repetir,    RepetirMientras,    Si,    SqlMotor,    Transferir,    VarDesdeDatos,)from sgm.migrar.esquemas import PendienteMigracionfrom sgm.talend_item.conexiones import al_terminar_componente, sifrom sgm.talend_item.desde_control_expr import (    NO_SOPORTADO_EXPR,    _condicion_java,    _NoSoportado,    _texto_java,    _usa_variable,)from sgm.talend_item.jobs_diseno import PASO_X, java, run_jobfrom sgm.talend_item.modelo import Conexion, Jobfrom sgm.talend_item.modelo import Nodo as NodoTalendfrom sgm.talend_item.plantillas import nodo_desde_plantillaPASO_SIN_JOB = "P-CONTROL-PASO-SIN-JOB"
SIN_PROYECTO = "P-CONTROL-PROYECTO"
INALCANZABLE = "P-CONTROL-INALCANZABLE"
ESTILO_RUN_IF = 6
ESTILO_COMPONENT_OK = 3


@dataclass(frozen=True)
class ResultadoControl:
    job: Job | None
    pendientes: list[PendienteMigracion] = field(default_factory=list)


@dataclass
class _Constructor:
    """Acumula nodos y conexiones del Job de control; mantiene los nombres únicos por componente."""

    proyecto: str
    ruta_java: str | None
    mapa_jobs: dict[str, str]
    nodos: list[NodoTalend] = field(default_factory=list)
    conexiones: list[Conexion] = field(default_factory=list)
    _contador: dict[str, int] = field(default_factory=dict)
    _conexiones_n: dict[str, int] = field(default_factory=dict)

    def _unico(self, componente: str) -> str:
        self._contador[componente] = self._contador.get(componente, 0) + 1
        return f"{componente}_{self._contador[componente]}"

    def _posicion(self) -> int:
        return len(self.nodos) * PASO_X

    def _enlazar(self, origen: str, destino: str, condicion: str | None) -> Conexion:
        clave = "run_if" if condicion else "component_ok"
        self._conexiones_n[clave] = self._conexiones_n.get(clave, 0) + 1
        n = self._conexiones_n[clave]
        if condicion:
            return si(origen, destino, condicion, n)
        return al_terminar_componente(origen, destino, n)

    def conectar_entrada(self, estado: list[tuple[str, str | None]], destino: str) -> None:
        """Enlaza `destino` desde cada salida pendiente, con su guardia (`estado` no vacío)."""
        if not estado:
            raise _NoSoportado(
                INALCANZABLE, "bloque inalcanzable tras una salida incondicional", None
            )
        for origen, guardia in estado:
            self.conexiones.append(self._enlazar(origen, destino, guardia))

    def nodo_java(self, codigo: str) -> str:
        unico = self._unico("tJava")
        self.nodos.append(
            nodo_desde_plantilla(
                "tJava", unico, self._posicion(), 0, {"CODE": codigo}, ruta_java=self.ruta_java
            )
        )
        return unico

    def nodo_die(self, motivo: str) -> str:
        unico = self._unico("tDie")
        self.nodos.append(
            nodo_desde_plantilla(
                "tDie",
                unico,
                self._posicion(),
                0,
                {"MESSAGE": java(motivo), "EXIT_JVM": "true"},
                ruta_java=self.ruta_java,
            )
        )
        return unico

    def nodo_run_job(self, hijo: str) -> str:
        unico = self._unico("tRunJob")
        self.nodos.append(
            run_job(unico, hijo, self.proyecto, None, self._posicion(), 0, self.ruta_java)
        )
        return unico


def _combinar(guardia: str | None, extra: str) -> str:
    return extra if guardia is None else f"({guardia}) && ({extra})"


def _generar(
    bloque: Bloque, estado: list[tuple[str, str | None]], c: _Constructor
) -> list[tuple[str, str | None]]:
    """Emite los nodos de `bloque` enlazados desde `estado`; devuelve las salidas pendientes."""
    for nodo in bloque.cuerpo:
        estado = _nodo(nodo, estado, c)
    return estado


_RECHAZOS: dict[type, tuple[str, str]] = {
    SqlMotor: (
        "P-CONTROL-SQL",
        "SQL de motor del control: el Job de datos ya lo ejecuta y no hay exclusión",
    ),
    Repetir: ("P-CONTROL-REPETIR", "bucle sin componente tLoop en las plantillas"),
    RepetirMientras: ("P-CONTROL-REPETIR", "bucle sin componente tLoop en las plantillas"),
    VarDesdeDatos: ("P-CONTROL-VARDATOS", "variable desde datos sin tJavaRow equivalente"),
    ComandoSistema: ("P-CONTROL-SISTEMA", "comando del sistema sin tSystem en las plantillas"),
    Notificar: ("P-CONTROL-NOTIFICAR", "notificación sin tSendMail en las plantillas"),
    EjecucionDinamica: ("P-CONTROL-EJECUCION-DINAMICA", "CALL EXECUTE no traducido"),
}


def _nodo(
    nodo: Nodo, estado: list[tuple[str, str | None]], c: _Constructor
) -> list[tuple[str, str | None]]:
    evid = nodo.evidence
    if isinstance(nodo, AsignarVar):
        unico = c.nodo_java(f'globalMap.put("{nodo.nombre}", {_texto_java(nodo.valor)});')
        c.conectar_entrada(estado, unico)
        return [(unico, None)]
    if isinstance(nodo, Si):
        condicion = _condicion_java(nodo.cond)
        salida_entonces = _ramas(nodo, estado, c, condicion, nodo.entonces, invertida=False)
        if nodo.sino is None:
            salida_sino = [(o, _combinar(g, f"!({condicion})")) for o, g in estado]
        else:
            salida_sino = _ramas(nodo, estado, c, condicion, nodo.sino, invertida=True)
        return salida_entonces + salida_sino
    if isinstance(nodo, Abortar):
        motivo = nodo.motivo if nodo.codigo is None else f"{nodo.motivo} (código {nodo.codigo})"
        unico = c.nodo_die(motivo)
        c.conectar_entrada(estado, unico)
        return []
    if isinstance(nodo, PasoDatos):
        hijos = {c.mapa_jobs.get(op) for op in nodo.operadores}
        if len(hijos) != 1 or None in hijos:
            raise _NoSoportado(
                PASO_SIN_JOB,
                "los operadores del tramo no están en un único Job de datos",
                evid.line_start,
            )
        if not c.proyecto:
            raise _NoSoportado(SIN_PROYECTO, "falta el nombre del proyecto Talend", evid.line_start)
        (hijo,) = hijos
        unico = c.nodo_run_job(hijo)
        c.conectar_entrada(estado, unico)
        return [(unico, None)]
    if isinstance(nodo, (Configuracion, Transferir)):
        return estado
    if isinstance(nodo, Incluir) and nodo.resuelto:
        return estado
    if isinstance(nodo, Pendiente):
        raise _NoSoportado(nodo.codigo, nodo.motivo, evid.line_start)
    for tipo, (codigo, motivo) in _RECHAZOS.items():
        if isinstance(nodo, tipo):
            raise _NoSoportado(codigo, motivo, evid.line_start)
    if isinstance(nodo, Llamar):
        raise _NoSoportado(
            "P-CONTROL-LLAMADA", f"llamada a rutina no definida: {nodo.rutina}", evid.line_start
        )
    if isinstance(nodo, Incluir):
        raise _NoSoportado("P-CONTROL-INCLUDE", f"include externo: {nodo.archivo}", evid.line_start)
    raise _NoSoportado(
        NO_SOPORTADO_EXPR, f"nodo no soportado: {type(nodo).__name__}", evid.line_start
    )


def _ramas(
    nodo: Si,
    estado: list[tuple[str, str | None]],
    c: _Constructor,
    condicion: str,
    rama: Bloque,
    invertida: bool,
) -> list[tuple[str, str | None]]:
    guardia = f"!({condicion})" if invertida else condicion
    entrada = [(o, _combinar(g, guardia)) for o, g in estado]
    return _generar(rama, entrada, c)


def control_a_job(
    control: Bloque | None,
    nombre: str,
    mapa_jobs: dict[str, str],
    proyecto: str,
    ruta_java: str | None,
) -> ResultadoControl:
    """Job padre de `control`, o `None` si no hace falta o si algún nodo no se puede emitir."""
    if control is None or not _tiene_dinamico(control):
        return ResultadoControl(job=None)
    c = _Constructor(proyecto=proyecto, ruta_java=ruta_java, mapa_jobs=mapa_jobs)
    inicio = c.nodo_java(f"// Control dinámico de {nombre}")
    try:
        _generar(control, [(inicio, None)], c)
    except _NoSoportado as error:
        pendiente = PendienteMigracion(error.codigo, error.motivo, error.linea)
        return ResultadoControl(job=None, pendientes=[pendiente])
    return ResultadoControl(job=Job(nombre, nodos=c.nodos, conexiones=c.conexiones))


def _tiene_dinamico(bloque: Bloque) -> bool:
    for nodo in bloque.cuerpo:
        if isinstance(nodo, (Si, Abortar)):
            return True
        if isinstance(nodo, AsignarVar) and _usa_variable(nodo.valor):
            return True
    return False


