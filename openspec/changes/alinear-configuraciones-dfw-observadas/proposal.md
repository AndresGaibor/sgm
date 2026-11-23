# Alinear configuraciones con exportaciones DataFlow observadas

El emisor local configurará los procesadores actuales usando las formas encontradas en los `.dfw` compartidos por el usuario. También mapeará `DROP` explícito sin esquema a `Remove fields`, con estado parcial hasta confirmar que los campos existan en la entrada. Esto evita que la validación del emulador, que solo comprueba una parte de las propiedades internas, sea la única señal de compatibilidad.

Los candidatos siguen parciales; el formato continúa `LOCAL_ONLY`, y no se reutilizan IDs, conexiones, datos ni recursos de los archivos originales.
