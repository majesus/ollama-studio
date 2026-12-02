# Ollama-Studio

Herramienta de **IA local** para docencia, investigación y negocios. Reúne dos piezas que funcionan con modelos de lenguaje ejecutados en su propio equipo (con [Ollama](https://ollama.com), LM Studio, Msty o Jan), sin claves de API ni envío de datos a internet:

1. **Generador de scripts de R** (un único archivo HTML): usted configura el modelo, la tarea y el origen de los datos, y obtiene un script listo para ejecutar en RStudio que clasifica, extrae, traduce, resume o verifica textos (abstracts, reseñas, tickets, encuestas, facturas…).
2. **Asistente de carpeta** (`asistente_carpeta.py`, un único archivo de Python): un modelo local lee los archivos de **una carpeta elegida por usted**, responde preguntas, resume varios documentos en un CSV, propone cambios en textos (que solo se guardan si usted los confirma) y aplica una **biblioteca de 17 casos** o sus propias instrucciones y *skills*. Está pensado para personas sin conocimientos técnicos.

**Versión web (GitHub Pages):** <https://majesus.github.io/ollama-studio/>. También puede descargar `index.html` y abrirlo con un navegador actualizado.

> **Uso responsable de la IA.** Ollama-Studio asiste el trabajo; no sustituye el criterio profesional ni asume autoría ni responsabilidad sobre los resultados. Verifique todo resultado contra las fuentes originales (con una muestra independiente de la usada para ajustar las instrucciones), declare el uso de IA cuando lo exijan la institución, la revista, el centro o el cliente, evite tratar datos personales sin base jurídica, contraste citas y cifras con la fuente primaria y tenga presente que los modelos locales, más pequeños que los de la nube, se equivocan e inventan con más frecuencia. No delegue en el modelo el cribado de una revisión sistemática, la calificación del alumnado ni decisiones sobre personas. Lea el [aviso completo de integridad, privacidad y uso responsable](INTEGRIDAD_ACADEMICA.md), que se apoya en el Reglamento (UE) 2024/1689, el RGPD y las orientaciones de la Comisión Europea, según su aplicación al uso concreto.

**La página web no ejecuta ningún modelo ni lee sus datos: solo genera texto y, opcionalmente, consulta a su Ollama local los modelos instalados.** El asistente de carpeta escucha solo en `127.0.0.1` y no envía datos a internet.

## Qué incluye

- **Botón Ejercicios:** guía paso a paso para trabajar con el asistente de carpeta, con descarga del programa, comprobación de versión y huella.
- **Catálogo de 109 tareas** con prompts revisados (qué es el texto, qué decisión se pide, qué significa cada etiqueta, qué hacer ante la duda), para investigación (clasificación de abstracts, citas, métodos…) y para negocios (reseñas, soporte, encuestas, facturas…). La revisión es editorial: no se ha medido el acierto de los modelos con estos textos.
- **Tres motores de R:** `mall`, `ellmer` y `tidyllm`, con `ollamar` para conectar con Ollama.
- **Botón Slides:** 30 diapositivas («Analiza textos con IA local»): instalación de Ollama, primera prueba, `mall` en tres líneas, `ellmer` y `tidyllm`, conexión de R con Ollama y fine-tuning ligero con casos documentados y escenarios ilustrativos.
- **FAQ** con preguntas de instalación, uso, seguridad y fine-tuning.
- **Guía de modelos** para elegir según la tarea y los recursos del equipo.

## Asistente de carpeta

Cuatro ejercicios iniciales: 1) leer y preguntar (solo lectura, con una «prueba de invención»); 2) resumir 11 correos ficticios en `resumen_correos.csv` (resumen, categoría, urgencia y acción; remitente, fecha y asunto se copian de las cabeceras, no los decide el modelo); 3) modificar una nota con los cambios marcados y confirmación; 4) asistente libre con herramientas (listar, leer y escribir con permiso).

- **Biblioteca de 17 casos** por temática (marketing y consumidor, atención al cliente, finanzas, recursos humanos, investigación, docencia, legal, operaciones y comunicación). Cada caso trae objetivo, prompt editable, formato de salida (CSV, informe o archivo corregido) y **su propio dataset de ejemplo ficticio** (etiqueta «Dataset incluido · probar ya»); todos pueden usarse también con datos propios, y la pantalla indica el formato esperado. Los casos están en [`casos_ejercicios.json`](casos_ejercicios.json), un archivo de texto editable: si se coloca junto a `asistente_carpeta.py`, sus casos añaden o sustituyen a los incluidos (por `id`).
- **Mi tarea:** instrucciones propias, columnas de salida definidas por el usuario, tres carpetas con funciones distintas (**entrada**, **contexto** y **salida**) y configuración guardada para reutilizarla (`mis_tareas.json`).
- **Facturas y KPI (Finanzas):** el modelo extrae los datos de 28 facturas ficticias con cuatro incidencias deliberadas (duplicada, IVA del 10 %, total que no cuadra y total ilegible); el **programa** calcula con aritmética exacta la facturación total, media, mediana, extremos, totales por mes y por cliente, IVA y la variación entre los dos últimos meses; el modelo solo redacta el resumen a partir de cifras ya calculadas, y el programa avisa de toda cifra del texto que no figure en la tabla. En el ejercicio 4 dispone de la herramienta `calcular_kpi_facturas`.
- **Skills e instrucciones en archivo:** se puede cargar un `.md`, un `SKILL.md` o un `.zip` de skill con `references` y `assets` (`skills_ejemplo/` incluye `lectura-kpi-ventas`). El programa **copia el contenido en las instrucciones** del modelo (máximo 12.000 caracteres) y no ejecuta ningún script. Un modelo local sigue bien instrucciones cortas; con varias condiciones puede omitir alguna.
- **Ajustes del modelo:** temperatura, top-p, longitud, semilla, top-k, penalización de repetición y ventana de contexto, con deslizadores y valores recomendados por caso. Los cuatro primeros los admiten todos los programas; los demás dependen del programa.
- **Respuestas formateadas y chat de continuación (1.4):** visor Markdown ligero y seguro (tablas, listas, encabezados, negritas y código; el HTML del modelo se escapa), con conmutador «Ver formateado / Ver texto» y botón copiar. Bajo **cada resultado** (ejercicios 1, 2 y 3, y todos los casos y tareas) aparece el panel **«Conversar sobre este resultado»**, con historial visible y campo de texto. El modelo recuerda la instrucción, los datos ya procesados y su respuesta, de modo que pedir un cambio, una aclaración o otro formato **no vuelve a leer ni a procesar los archivos**. En los resultados en tabla (correos, CSV de un caso), si pide un cambio el modelo propone la tabla corregida y el asistente muestra la lista de cambios (fila · columna: antes → después) **antes de aplicarla**; solo se modifican las columnas editables y guardar sigue pidiendo confirmación. Para repetir el trabajo completo existe el botón «Volver a procesar todos los archivos», con confirmación. Un medidor muestra la memoria de la conversación: al llenarse aparece el aviso y los botones «Resumir y continuar» y «Empezar de nuevo». **Límites con modelos pequeños:** tienen ventana de contexto corta y pueden olvidar el principio o no respetar el formato de tabla (en ese caso el asistente rechaza la propuesta); el chat solo ve el resultado, no los archivos originales, de modo que para una duda sobre el texto íntegro de un archivo debe usarse el ejercicio 1.
- **Usabilidad:** aviso de conexión que recuerda la prueba aunque se recargue la página y dice exactamente qué falta (elegir modelo, probar el modelo concreto, o el fallo con su causa), un solo selector de carpeta con explorador dentro de la página, ventanas que se cierran con un clic fuera o con Escape, y versión, fecha y huella visibles con botón «Buscar versión nueva». Si el puerto 8765 está ocupado por otro asistente abierto (por ejemplo, una versión antigua), el programa ya no comparte el puerto: usa el siguiente, lo avisa en la ventana negra y la página advierte si su versión difiere de la del programa.
- **Qué datos usa cada pantalla, siempre a la vista:** la barra superior («Datos en uso») indica la carpeta y si son «datos de ejemplo» o «mi carpeta de trabajo», y cada ejercicio y cada caso muestra un selector con dos opciones: **Datos de ejemplo** y **Mi carpeta de trabajo** (la que se elige con «Cambiar»). Al abrir un caso de la biblioteca se usan **siempre sus datos de ejemplo**, sea cual sea la carpeta de trabajo; solo se usa la propia si la persona la selecciona, y si esa carpeta no contiene lo que el caso necesita (por ejemplo, un CSV de reseñas) el asistente lo dice y ofrece volver a los datos de ejemplo. «Mi tarea» parte de la carpeta de trabajo.
- **Pasos claros en cada pantalla:** 1 · Carpeta, 2 · Archivos, 3 · Instrucción, 4 · Resultado, con el paso actual marcado. Cada lista de archivos tiene casillas, «Marcar todos / Desmarcar» y filtro por tipo (.txt, .eml, .csv…); si la carpeta está vacía o no contiene lo que el ejercicio necesita (por ejemplo, correos), lo dice con estas palabras y ofrece «Elegir otra carpeta» y «Usar los correos de ejemplo». Los archivos internos del asistente (`_registro_asistente.txt`, su configuración) no se ofrecen como material.
- **Compatibilidad:** Ollama, LM Studio, Msty y Jan (y cualquier servidor con API compatible con OpenAI); detecta el programa automáticamente.

### Seguridad

El asistente solo trabaja con las carpetas elegidas (primer nivel); rechaza carpetas amplias o del sistema (disco completo, carpeta personal, Escritorio, Documentos, Descargas, raíz de OneDrive), rutas con `..`, rutas absolutas, enlaces simbólicos o físicos hacia fuera y nombres reservados de Windows; **nunca borra**; solo guarda texto, con confirmación, copia previa en `_copias_seguridad` y límite de tamaño; registra cada acción en `_registro_asistente.txt`; solo habla con programas de `127.0.0.1`; usa un token por sesión y comprueba `Host` contra peticiones de otras webs; y trata los archivos como datos (mitigación contra instrucciones escondidas). La pestaña *Seguridad y límites* explica lo que **no** puede garantizar (errores del modelo, inyección de instrucciones, aislamiento del sistema operativo, cumplimiento del RGPD) y ejecuta una autoprueba en el equipo.

**Por qué un programa puente.** Una página web no puede leer ni guardar archivos de sus carpetas, y Ollama rechaza por defecto las peticiones de páginas de internet. `asistente_carpeta.py` solo usa la biblioteca estándar de Python: no instala nada. La alternativa (File System Access API) solo funciona en Chrome y Edge, obliga a configurar `OLLAMA_ORIGINS` y no permite garantizar copias ni registro, por lo que se descartó.

### Cómo empezar los ejercicios

1. Tenga un modelo local funcionando (por ejemplo, `ollama pull qwen2.5:7b`).
2. Instale Python 3.8 o posterior (Microsoft Store o python.org) y compruébelo con `py --version` (Windows) o `python3 --version` (macOS y Linux).
3. Descargue `asistente_carpeta.py` desde la ventana **Ejercicios** o desde este repositorio, guárdelo en una carpeta nueva y ábralo con doble clic o con `py asistente_carpeta.py`.
4. En la página que se abre (`http://127.0.0.1:8765`), pulse **Detectar servidores locales** y **Probar conexión**. Los ejercicios 1 a 4 usan por defecto la carpeta de ejemplo `ejercicio_correos`, que se crea junto a `asistente_carpeta.py`; si prefiere sus archivos, pulse **Elegir carpeta…**.

## Generador de scripts de R

1. Abra la aplicación y siga el **Paso 01** (instalar Ollama, terminal y modelo). Si ya tiene Ollama, pase al apartado C.
2. Elija el motor de R (**mall**, **ellmer** o **tidyllm**), el modelo y sus parámetros. Si su modelo no figura en la lista, escriba su identificador tal como lo muestra `ollama list`.
3. Seleccione la tarea del catálogo o redacte una personalizada, y ajuste categorías e instrucciones.
4. En **Origen de los datos**, elija el formato y el nombre del archivo (o la opción de demostración, con datos incluidos).
5. Copie o descargue el script y ejecútelo en RStudio con el archivo en el directorio de trabajo.
6. El script comienza con una **prueba** sobre unos pocos registros (`N_PRUEBA`). Revise esa salida y, cuando sea satisfactoria, establezca `N_PRUEBA <- NULL` y ejecute de nuevo.

### Formatos de entrada admitidos

El script reconoce el tipo de archivo por su firma y no por su extensión, y avisa si el formato elegido no corresponde.

| Origen | Opción | Archivo habitual |
|---|---|---|
| Scopus | `scopus` | CSV exportado con todos los campos |
| Web of Science | `wos` | Excel (`.xls`, `.xlsx`) o tabulado con cabeceras largas o etiquetas de campo |
| Web of Science | `wos_plano` | Texto plano con etiquetas (`FN`, `PT`, `AB`… `ER`, `EF`) |
| Otros | `ris` | RIS |
| Cualquiera | `csv` | CSV propio con una columna de texto (reseñas, tickets, encuestas, abstracts…) |
| Demostración | `demo` | Seis registros incluidos en la aplicación |

**BibTeX no está soportado.** Los campos ausentes en la exportación quedan vacíos, y las tareas que dependen de ellos no producirán información.

### Requisitos

R con los paquetes del motor elegido (`mall`, `ellmer` o `tidyllm`), `ollamar`, `readr`, `readxl` y `tibble`, y Ollama en ejecución con el modelo descargado. El script comprueba la conexión con Ollama y la presencia del modelo antes de procesar. Las versiones de referencia figuran en la cabecera del script (**mall** 0.2.0, **ellmer** 0.5.0, **tidyllm** 0.7.1, **ollamar** 1.2.2).

### Detalles que conviene conocer

El motor **mall** devuelve `NA` cuando la respuesta del modelo no coincide con ninguna etiqueta; por ello, el script transmite al modelo etiquetas sin tildes y restituye después las visibles. El motor **ellmer** lista los modelos sin el sufijo `:latest`, que el script retira al abrir la conversación. Con temperatura 0 la variación se reduce, pero no se garantizan respuestas idénticas entre equipos o versiones. El script guarda una caché en `_mall_cache` y exporta `resultados.csv` (o `resultados_negocio.csv` en las tareas de negocio): pueden contener derivados de sus datos y no deben subirse a un repositorio público.

## Alcance de las pruebas

**Asistente 1.4.** Pruebas automáticas con Python 3.13 en Linux y un servidor de modelo simulado: 81 comprobaciones de seguridad sobre el código real (rutas fuera de la carpeta, enlaces, carpetas prohibidas, nombres reservados, tipos de archivo, límites de tamaño, bloqueo de servidores remotos, clave de sesión, `Host`); 72 comprobaciones de los KPI **contra un cálculo independiente en céntimos enteros**, de la lectura de importes, de la verificación de cifras, de la carga de `.md` y ZIP (incluidos ZIP con rutas peligrosas o descompresión excesiva), de los 17 casos y de las tareas guardadas; 45 de extremo a extremo en Chromium (biblioteca, facturas, reseñas, skill, contexto, carpeta de salida, ajustes, autoprueba, pantalla estrecha); 30 de usabilidad (aviso de conexión, selector de carpeta, cierre de ventanas, datos por caso); 20 del visor Markdown y del refinado (incluido el escape del HTML del modelo); 8 de la conexión (se conserva tras recargar la página, se invalida al cambiar de modelo y el aviso dice exactamente qué falta); 21 de flujo completo con una carpeta propia de correos `.txt` y `.eml` elegida desde «Mi tarea», desde la cabecera y desde el propio ejercicio, con carpeta vacía, carpeta sin correos, filtro por tipo y los casos de la biblioteca; y 30 del chat de continuación (una pregunta = una llamada al modelo sin releer archivos, propuesta de tabla con aplicar y descartar, rechazo de tablas con otras columnas, medidor, «Resumir y continuar», informes, ejercicio 3 y confirmación antes de reprocesar); y 22 de regresión del origen de los datos (los 17 casos con la carpeta de trabajo apuntando a correos, un caso de reseñas con la carpeta de trabajo apuntando a correos, vuelta a los correos de ejemplo y carpeta propia sin el tipo de archivo esperado). Los cuatro ejercicios iniciales se probaron de principio a fin, con guardado con confirmación, copia de seguridad, registro, reintento ante respuestas con formato incorrecto, herramientas nativas y escritas como texto, y mensajes de error.

**Lo que no se ha probado:** el servidor simulado **no** mide la calidad de un modelo real. No se ha probado con modelos reales (Ollama, LM Studio, Msty o Jan), ni en Windows o macOS, ni que un modelo real ignore las órdenes escondidas en un archivo (el asistente solo lo mitiga), ni la extracción de facturas o el seguimiento de una skill por modelos reales, ni el script de R de la variante del ejercicio 2. El generador de scripts se probó en Chromium (30 diapositivas sin errores; las 109 tareas generan script con los tres motores) y sus funciones de lectura con un archivo real de Web of Science en Excel (1000 registros) y muestras sintéticas de los demás formatos, con R 4.3.3; no se han probado con exportaciones reales de Scopus, de Web of Science en texto plano ni de RIS, y R y Ollama no se ejecutaron en la última revisión. Las incidencias pueden comunicarse en la sección de *issues* del repositorio.

## Contenido del repositorio

`index.html` es la aplicación completa, `asistente_carpeta.py` el asistente de carpeta (también descargable desde la aplicación), `version.json` la versión publicada (para «Buscar versión nueva»), `casos_ejercicios.json` la biblioteca de casos editable, `skills_ejemplo/` una skill de ejemplo (`lectura-kpi-ventas`), `INTEGRIDAD_ACADEMICA.md` el aviso extendido y este `README.md` la documentación. La página solo realiza una consulta opcional a `http://127.0.0.1:11434/api/tags` (Ollama local) para listar los modelos instalados; el asistente solo se conecta al servidor de modelos local que usted indique. Revisión: 2 de diciembre de 2026 (asistente 1.4).
