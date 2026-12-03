##Material de referencia

Este repositorio incluye una carpeta reference/ con material de consulta que debe usarse como fuente de verdad antes de generar o modificar código:
* reference/programs/: programas modelo que representan el estándar de codificación esperado (nombres de párrafos, nejo de errores, estructura). 

reference/copybooks/: copybooks compartidos entre múltiples programas. Antes de crear un copybook nuevo, verificar si ya existe uno equivalente acá para evitar duplicación.

* reference/test-data/: casos de prueba con datos de entrada (input/) y salida esperada (expected/). Usarlos para validar que un cambio propuesto no rompe el comportamiento esperado, y para entender el formato real de los registros cuando no esté claro en el copybook.

* reference/business-docs/: documentación de las reglas de negocio que el código implementa. Consultar antes de modificar lógica de cálculo, validaciones o condiciones 88 que representen reglas de negocio, para asegurar que el cambio siga siendo consistente con la regla documentada.

Si una tarea involucra lógica de negocio y no hay documentación correspondiente en reference/business-docs/, señalarlo explícitamente en vez de asumir la regla a partir del código.

El material dispuesto en activities/ es conjunto de actividades a resolver. En muchos casos, la actividad implica revisar el proyecto actual y algunos objetos especificos, para entender el contexto y poder generar la solución correcta es importante utilizar los documentos expuestos en /reference.