"""Informes del script Qlik: pendientes, configuración, decisiones y archivos de entorno."""

from __future__ import annotations

from collections import Counter

from sgm.qlik.script.modelo import Programa, Sentencia

ENTORNOS = ("DEV", "QA", "PROD")


def _linea_sas(s: Sentencia) -> str:
    ev = s.evidencia
    if ev is None:
        return "—"
    return f"{ev.line_start}" if ev.line_end == ev.line_start else f"{ev.line_start}-{ev.line_end}"


def _celda(texto: str | None) -> str:
    return (texto or "").replace("|", "\\|").replace("\n", " ")


def resumen(programa: Programa) -> Counter[str]:
    return Counter(s.estado for s in programa.sentencias() if s.texto.strip())


def pendientes_md(programa: Programa) -> str:
    cuenta = resumen(programa)
    pendientes = [s for s in programa.sentencias() if s.estado == "pendiente"]
    parciales = [s for s in programa.sentencias() if s.estado == "parcial"]
    lineas = [
        f"# Pendientes de migración a Qlik Script — {programa.nombre}",
        "",
        "| Estado | Sentencias |",
        "|---|---:|",
        *[f"| {e} | {cuenta.get(e, 0)} |" for e in ("soportado", "parcial", "reemplazado",
                                                    "pendiente")],
        "",
        "## Pendientes",
        "",
    ]
    if pendientes:
        lineas += ["| Código | Línea SAS | Motivo |", "|---|---|---|"]
        lineas += [f"| `{s.codigo}` | {_linea_sas(s)} | {_celda(s.motivo)} |" for s in pendientes]
    else:
        lineas.append("Ninguno.")
    lineas += ["", "## Validación estática", ""]
    lineas += [f"- {v}" for v in programa.validacion] or ["Sin hallazgos de bloques."]
    lineas += ["", "## Traducciones parciales", ""]
    if parciales:
        lineas += ["| Código | Línea SAS | Motivo |", "|---|---|---|"]
        lineas += [f"| `{s.codigo}` | {_linea_sas(s)} | {_celda(s.motivo)} |" for s in parciales]
    else:
        lineas.append("Ninguna.")
    return "\n".join(lineas) + "\n"


def configuracion_md(programa: Programa) -> str:
    notas = list(dict.fromkeys(s.config for s in programa.sentencias() if s.config))
    lineas = [f"# Configuración pendiente (Qlik Script) — {programa.nombre}", "",
              "Qlik Cloud no recibe nada de este migrador: no hay conexión a ningún tenant. Lo que "
              "sigue lo configura una persona.", "", "## Conexiones", ""]
    lineas += ([f"- `{k}`: {v}. Valor de `lib://` de la conexión de datos de Qlik."
                for k, v in sorted(programa.conexiones.items())] or ["Ninguna."])
    lineas += ["", "## Rutas", ""]
    lineas += ([f"- `{k}`: {v}." for k, v in sorted(programa.rutas.items())] or ["Ninguna."])
    lineas += ["", "## Requisitos de la conexión y del espacio", ""]
    lineas += [f"- {n}." for n in notas] or ["Ninguno."]
    externos = [s for s in programa.sentencias()
                if s.codigo in {"P-MACRO-EXTERNA", "P-INCLUDE-EXTERNO"}]
    lineas += ["", "## Biblioteca de macros del cliente", ""]
    if externos:
        lineas.append("El programa usa macros o archivos `%include` que no están en el proyecto. "
                      "Aporte los `.sas` en una carpeta y vuelva a migrar con `--externos`:")
        lineas += [f"- línea {_linea_sas(s)}: {_celda(s.config or s.motivo)}" for s in externos]
    else:
        lineas.append("Ninguna.")
    lineas += ["", "## Entornos", "",
               "Publique el archivo del entorno que corresponda como `entorno.qvs` en el espacio "
               "`sgm_config` (`comun/entorno.DEV.qvs`, `QA` o `PROD`): el script lo incluye con "
               "`$(Must_Include=lib://sgm_config/entorno.qvs)`."]
    return "\n".join(lineas) + "\n"


def decisiones_md(programa: Programa) -> str:
    fijas = [
        "Qlik Script es un destino de elección del usuario (11-dic-2026); el SQL de Impala viaja "
        "intacto al motor y se traduce la orquestación (variables, bucles, condiciones).",
        "`SET ErrorMode = 1;` al inicio: el script falla rápido, como SAS con `errorabend`.",
        "Cada tabla de WORK se libera con `DROP TABLE` tras su último uso y las de salida se "
        "guardan con `STORE` (QVD, CSV): el script no deja modelo de datos.",
    ]
    todas = [*fijas, *dict.fromkeys(programa.decisiones)]
    return (f"# Decisiones tomadas (Qlik Script) — {programa.nombre}\n\n"
            + "\n".join(f"- {d}" for d in todas) + "\n")


def entorno_qvs(programa: Programa, entorno: str) -> str:
    lineas = [f"// Entorno {entorno} del script {programa.nombre}.",
              "// Complete cada valor; el script lo incluye con Must_Include.", ""]
    for nombre, descripcion in sorted(programa.conexiones.items()):
        lineas += [f"// {descripcion}", f"SET {nombre} = '';"]
    for nombre, descripcion in sorted(programa.rutas.items()):
        lineas += [f"// {descripcion}", f"SET {nombre} = '';"]
    return "\n".join(lineas) + "\n"
