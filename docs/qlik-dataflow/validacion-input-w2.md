# Batería para validar `INPUT w.d` en Qlik DataFlow

**Estado:** preparada para ejecutar por el responsable del validador con acceso al tenant. No ejecutada en Qlik.

## Preguntas que debe resolver

1. ¿`Num#('1E3', '0.00E+0', '.', ',')` devuelve el valor numérico `1000` en una expresión de `Calculate fields`?
2. ¿La misma máscara conserva valores con punto decimal y parsea números ordinarios sin punto?
3. ¿Qué devuelve para `.` y `abc`: NULL/missing o error de validación/ejecución?
4. ¿El resultado observado corresponde al valor numérico del campo, aunque la interfaz lo presente con otra máscara?

El emulador local `dataflow-local` no contesta estas preguntas: su evaluador de `calculate-fields` tiene una lista cerrada de funciones y rechaza `Num#`. Su modo local tampoco prueba la semántica del motor Qlik. No se debe marcar esta batería como validada por ejecutar `dfemu validate` o DuckDB.

## Expresión de prueba

Como campo calculado de `Calculate fields`, probar primero exactamente:

```qlik
Num#('1E3', '0.00E+0', '.', ',')
```

Después, con una columna de entrada `raw`, probar por fila:

```qlik
Num#([raw], '0.00E+0', '.', ',')
```

Registrar el valor numérico y cualquier error por fila. No cambiar la máscara ni los separadores entre ejecuciones; si el procesador exige otra sintaxis, registrar la expresión exacta aceptada y el mensaje del validador.

## Datos y oráculo SAS

Aplicar `INPUT(raw, 8.2)` salvo donde se indica otro ancho. El esperado es el valor de SAS documentado o deducido de `w.d`; la columna Qlik queda vacía para completarla tras la ejecución.

| ID | `raw` | Ancho | Decimales SAS | Esperado SAS | Propósito |
|---|---:|---:|---:|---:|---|
| `w2-01` | `1E3` | 8 | 2 | 1000 | Notación científica con la máscara probada |
| `w2-02` | `2300` | 8 | 2 | 23 | Escala implícita sin punto |
| `w2-03` | `-2300` | 8 | 2 | -23 | Signo y escala implícita |
| `w2-04` | `0023` | 8 | 2 | 0.23 | Ceros iniciales y escala |
| `w2-05` | `23.0` | 8 | 2 | 23 | `d` se ignora con punto |
| `w2-06` | `23.` | 8 | 2 | 23 | Punto final |
| `w2-07` | `123.456` | 8 | 2 | 123.456 | Más precisión que `d` |
| `w2-08` | ` 2300` | 8 | 2 | 23 | Blanco inicial |
| `w2-09` | `23    ` | 8 | 2 | 0.23 | Blancos finales; preservar el campo tal como llega |
| `w2-10` | `.` | 8 | 2 | missing | Missing numérico SAS |
| `w2-11` | `abc` | 8 | 2 | missing | Texto inválido con `?` en el patrón SAS |

Los casos `w2-01` a `w2-07`, `w2-10` y `w2-11` reutilizan formas ya presentes en `tests/corpus/semantica/vectores.yaml` y la auditoría del Hito 330. Los espacios deben conservarse al cargar los datos de prueba para que `w2-08`/`w2-09` sean significativos.

## Resultado que necesitamos del validador

Devolver una fila por ID con: valor numérico observado, NULL/missing, error (si lo hay), validez estructural de `Calculate fields`, y la expresión exacta usada. Adjuntar el CSV exportado o la salida legible del validador. Solo si `w2-01` y los casos con/sin punto coinciden con SAS se evaluará una regla acotada para `INPUT w.2`; missing, inválidos y espacios también deben quedar caracterizados antes de cambiar los cuatro pendientes del catálogo.

## Referencias

- SAS `w.d`: [LEFORINFORREF, informat `w.d`](https://support.sas.com/documentation/cdl/en/leforinforref/64790/HTML/default/n14sqpf1cubqknn1vmkzkp1oph87.htm).
- Qlik [`Num#`](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/InterpretationFunctions/num_hash.htm).
- Qlik [Data Flow `Calculate fields`](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-calculate-fields.htm).
- Evaluador local de [`dataflow-local/emulator/runner.py`](https://github.com/AndresGaibor/dataflow-local/blob/main/emulator/runner.py), función `qexpr` (revisado en `b14adaa2554db684503fd78b3271f6b0b4143da2`).
