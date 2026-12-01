# Design

## Decisiones

1. Aceptar dos o tres nombres de campo simples ASCII; crear condiciones anidadas `If(IsNull(x) or Len(Trim(x)) = 0, siguiente, x)`.
2. Anidar desde el último campo y usar `''` como resultado cuando todos están missing, para no devolver un NULL Qlik donde SAS devuelve longitud cero.
3. Probar espacios y NULL con oráculos SAS del corpus; no recortar el campo elegido.
4. Mantener estado parcial: la IR no demuestra el tipo de todos los campos en programas arbitrarios, y SAS puede asignar 200 bytes al destino DATA step no declarado; la longitud de salida Qlik debe comprobarse en ejecución.
5. No se añaden dependencias ni se modifica el adaptador `.dfw` o el backend Talend.

## Evidencia

- SAS LEFUNCTIONSREF, `COALESCEC Function`, índice p. 561 y texto pp. 561–562: acepta argumentos de caracteres en orden, considera missing longitud cero o todos los caracteres en blanco, y devuelve longitud cero si todos son missing; en DATA step un destino no declarado recibe longitud 200 bytes.
- Qlik `Calculate fields` acepta expresiones de Qlik Script. Su lista de funciones permitidas incluye `If`, `IsNull`, `Len` y `Trim`; `Trim` solo se usa dentro de la condición y no sobre el valor devuelto.

## Ingeniería

Se añade un patrón pequeño en el conversor de expresiones existente y una nota específica de límites en el nodo. Se descartan `Alt` porque documenta elección por representación numérica y no coincide con texto; también se descarta aceptar argumentos compuestos, por falta de un parser de expresiones completo. Frontera Talend: no se modifica `src/sgm/backend_talend/` ni se reutilizan Jobs Talend.

## Pruebas

Las pruebas unitarias cubren 2/3 campos, selección en orden, salida sin recorte y formas no soportadas. El corpus L4 valida diferencialmente los dos casos ya existentes. `uv run python tools/ci.py` comprueba regresiones de suite, cruces, oráculo y tablero.
