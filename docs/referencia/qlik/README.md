# Referencia Qlik Cloud

Fuentes oficiales de Qlik Cloud Help para el migrador. El catálogo vive en
`tools/referencia/qlik_fuentes.py`; el descargador sanea el HTML y conserva la URL y la fecha en cada
página local.

```text
uv run python tools/referencia/qlik_descargar.py
uv run python tools/referencia/qlik_descargar.py --slug script-syntax
```

La descarga no usa tenant, API privada ni automatización de interfaz. Si una página cambia de ruta, el
comando informa el fallo y la entrada permanece en `INDEX.md` para corregir la fuente explícitamente.
