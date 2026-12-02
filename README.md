# BibliometR.LLM Studio

Generador local de scripts de R para clasificar, extraer, traducir, resumir y verificar textos con modelos de lenguaje que se ejecutan en su propio equipo mediante [Ollama](https://ollama.com). Sirve tanto para **bibliometría** (títulos y abstracts de Scopus, Web of Science o RIS) como para **negocios** (reseñas de clientes, tickets de soporte, facturas, encuestas). La aplicación es un único archivo HTML: usted configura el modelo, la tarea y el origen de los datos, y obtiene un script de R listo para ejecutar en RStudio.

**Versión web (GitHub Pages):** <https://majesus.github.io/ollama-studio/> (disponible si Pages está activo en *Settings → Pages*, rama `main`, carpeta raíz). También puede descargar `index.html` y abrirlo con un navegador actualizado.

> <sub>**Aviso de integridad académica.** BibliometR.LLM Studio genera código que asiste el trabajo del investigador; no sustituye su criterio ni asume autoría. Toda clasificación, extracción o resumen producidos por un modelo de lenguaje requiere verificación humana contra los textos originales, con una muestra independiente de la utilizada para ajustar las instrucciones. El uso de IA generativa debe declararse según exijan la institución y la revista. Los resultados de una prueba exploratoria no son confirmatorios, y el cribado en una revisión sistemática no puede delegarse en el modelo. Las exportaciones de bases de datos con licencia (Web of Science, Scopus) se rigen por sus términos. El [aviso completo](INTEGRIDAD_ACADEMICA.md) tiene en cuenta el Reglamento (UE) 2024/1689 (Ley de IA), el RGPD y las orientaciones de la Comisión Europea sobre integridad en la investigación, según su aplicación al uso concreto.</sub>

**La aplicación no ejecuta ningún modelo ni lee su corpus: solo genera texto y, opcionalmente, consulta a su Ollama local los modelos instalados.** No requiere instalación, servidor ni claves de API.

## Novedades de la versión 5: ejercicios con carpeta local

El botón **Ejercicios** de la cabecera abre una guía paso a paso para trabajar con un **asistente de carpeta**: un modelo que se ejecuta en su equipo lee los archivos de **una carpeta elegida por usted**, resume varios correos en un **CSV** y **propone cambios** en documentos, que solo se guardan si usted los confirma. Es la idea de los asistentes que trabajan sobre sus archivos (como Claude Cowork), pero con modelos locales.

- **Cuatro ejercicios:** 1) leer y preguntar (solo lectura, con una «prueba de invención»); 2) resumir 11 correos ficticios en `resumen_correos.csv` (resumen, categoría, urgencia y acción; remitente, fecha y asunto se copian de las cabeceras, no los decide el modelo); 3) modificar una nota con los cambios marcados y confirmación; 4) asistente libre con herramientas (listar, leer y escribir con permiso).
- **Compatible con Ollama, LM Studio, Msty y Jan** (y cualquier servidor con API compatible con OpenAI). Detecta el programa automáticamente, también Ollama en el puerto 11435.
- **Por qué un programa puente.** Una página web no puede leer ni guardar archivos de sus carpetas, y Ollama rechaza por defecto las peticiones de páginas de internet. `asistente_carpeta.py` es un único archivo de Python que solo usa la biblioteca estándar: no instala nada, escucha solo en `127.0.0.1` y no envía datos a internet. La alternativa (que la página abra la carpeta con la File System Access API) solo funciona en Chrome y Edge, obliga a configurar `OLLAMA_ORIGINS` y no permite garantizar copias ni registro, por lo que se descartó.
- **Seguridad impuesta por el programa:** una sola carpeta y solo sus archivos de primer nivel; rechazo de carpetas amplias (disco completo, carpeta personal, Escritorio, Documentos, Descargas, raíz de OneDrive, carpetas del sistema); nunca borra; copia en `_copias_seguridad` antes de sustituir; ninguna escritura sin confirmación; registro de cada acción en `_registro_asistente.txt`; token por sesión y comprobación de `Host` contra peticiones de otras webs.
- **Dónde están sus archivos:** el asistente muestra siempre la ruta completa de la carpeta de trabajo, con los botones **Abrir carpeta** (Explorador o Finder) y **Copiar ruta**. La carpeta de ejemplo `ejercicio_correos` se crea junto a `asistente_carpeta.py`.
- **Variante en R** del ejercicio 2 con `mall` y cinco preguntas nuevas en la FAQ.

### Cómo empezar los ejercicios

1. Tenga un modelo local funcionando (por ejemplo, `ollama pull qwen2.5:7b`).
2. Instale Python 3.8 o posterior (Microsoft Store o python.org) y compruébelo con `py --version` (Windows) o `python3 --version` (macOS y Linux).
3. Descargue `asistente_carpeta.py` desde la ventana **Ejercicios** o desde este repositorio, guárdelo en una carpeta nueva y ábralo con doble clic o con `py asistente_carpeta.py`.
4. En la página que se abre (`http://127.0.0.1:8765`), pulse **Buscar automáticamente**, **Probar conexión** y **Crear y usar la carpeta de ejemplo**. Con las dos luces en verde, haga los ejercicios.

## Novedades de la versión 4

- **Paso 01 reorganizado para empezar desde cero:** A) instalar Ollama (Windows, macOS y Linux), B) abrir una terminal y hacer una primera prueba con `ollama run`, C) detectar los modelos instalados, D) elegir modelo y E) comandos de terminal para el modelo elegido, con la explicación de `ollama pull`.
- **Catálogo de 109 tareas con prompts revisados** según un patrón común: qué es el texto, qué decisión se pide, qué significa cada etiqueta y qué hacer ante la duda. Se reescribieron 49 prompts, entre ellos los de polaridad de citas, y los de sí/no incorporan la regla «responder sí solo si el texto lo indica de forma explícita». La revisión es editorial: no se ha medido el acierto de los modelos con los nuevos textos.
- **Botón Slides con 30 diapositivas** («Analiza textos con IA local») con ejemplos de bibliometría y de negocios: instalación de Ollama y terminal, primera prueba, `mall` en tres líneas, `ellmer` y `tidyllm`, conexión de R con Ollama, y un bloque final sobre **fine-tuning ligero** con dos casos documentados (preprints, con sus límites) y escenarios ilustrativos que no son casos reales.
- **FAQ de 52 preguntas** en nueve bloques, con nuevas preguntas de instalación y de fine-tuning.

## Empezar

1. Abra la aplicación y siga el **Paso 01** (instalar Ollama, terminal y modelo). Si ya tiene Ollama, pase al apartado C.
2. Elija el motor de R (**mall**, **ellmer** o **tidyllm**), el modelo y sus parámetros. Si su modelo no figura en la lista, escriba su identificador tal como lo muestra `ollama list`.
3. Seleccione la tarea del catálogo (bibliometría o negocios) o redacte una personalizada, y ajuste categorías e instrucciones.
4. En **Origen de los datos**, elija el formato y el nombre del archivo (o la opción de demostración, con datos incluidos).
5. Copie o descargue el script y ejecútelo en RStudio con el archivo en el directorio de trabajo.
6. El script comienza con una **prueba** sobre unos pocos registros (`N_PRUEBA`). Revise esa salida y, cuando sea satisfactoria, establezca `N_PRUEBA <- NULL` y ejecute de nuevo.

## Formatos de entrada admitidos

El script reconoce el tipo de archivo por su firma y no por su extensión, y avisa si el formato elegido no corresponde.

| Origen | Opción | Archivo habitual |
|---|---|---|
| Scopus | `scopus` | CSV exportado con todos los campos |
| Web of Science | `wos` | Excel (`.xls`, `.xlsx`) o tabulado con cabeceras largas o etiquetas de campo |
| Web of Science | `wos_plano` | Texto plano con etiquetas (`FN`, `PT`, `AB`… `ER`, `EF`) |
| Otros | `ris` | RIS |
| Otros | `csv` | CSV propio con columnas de título y abstract |
| Demostración | `demo` | Seis registros incluidos en la aplicación |

**BibTeX no está soportado.** Los campos ausentes en la exportación (por ejemplo, palabras clave de autor, direcciones o financiación, según el formato y las opciones de exportación) quedan vacíos, y las tareas que dependen de ellos no producirán información.

## Requisitos

R con los paquetes del motor elegido (`mall`, `ellmer` o `tidyllm`), `ollamar`, `readr`, `readxl` y `tibble`, y Ollama en ejecución con el modelo descargado. El script comprueba la conexión con Ollama y la presencia del modelo antes de procesar. Las versiones de referencia figuran en la cabecera del script; los desarrollos principales se probaron con R 4.4.1 en Windows, **mall** 0.2.0 y **ollamar** 1.2.1; la versión 4 indica en la cabecera del script **ellmer** 0.5.0, **tidyllm** 0.7.1 y **ollamar** 1.2.2 como referencia.

## Detalles que conviene conocer

El motor **mall** devuelve `NA` cuando la respuesta del modelo no coincide con ninguna etiqueta; por ello, el script transmite al modelo etiquetas sin tildes y restituye después las visibles. El motor **ellmer** lista los modelos sin el sufijo `:latest`, que el script retira al abrir la conversación. Con temperatura 0 la variación se reduce, pero no se garantizan respuestas idénticas entre equipos o versiones. El script guarda una caché en `_mall_cache` y exporta `resultados_bibliometricos.csv`: ambos pueden contener derivados de su corpus y no deben subirse a un repositorio público.

## Alcance de las pruebas

**Versión 5 (ejercicios).** El asistente de carpeta se probó con Python 3.13 en Linux contra un servidor simulado que imita la API de Ollama y de LM Studio: detección automática, prueba de conexión, los cuatro ejercicios de principio a fin en Chromium, guardado con confirmación, copia de seguridad al sustituir, registro, reintento cuando la respuesta no tiene el formato pedido, llamadas a herramientas nativas y escritas como texto, y los mensajes de error (programa cerrado, modelo no instalado, modelo sin herramientas). También se comprobó que rechaza rutas con `..`, extensiones no permitidas, el disco raíz, la carpeta personal y peticiones sin token o con otro `Host`. El código es compatible con Python 3.7 o posterior según análisis estático. **No se ha probado con un modelo real** (Ollama, LM Studio, Msty o Jan), **ni en Windows o macOS**, ni el selector de carpetas gráfico, ni el script de R de la variante, por lo que la calidad de los resúmenes y la fiabilidad de las herramientas con modelos pequeños están por medir.


La versión 4 se probó en Chromium: las 30 diapositivas se muestran sin errores y cada una de las 109 tareas genera script con los tres motores. R y Ollama no se ejecutaron en esa revisión. Las pruebas anteriores, que siguen vigentes para las funciones de lectura de corpus, fueron:

Se comprobó que la aplicación genera scripts coherentes con los tres motores y que las funciones de lectura de corpus procesan correctamente un archivo real de Web of Science en Excel (1000 registros) y muestras sintéticas de los demás formatos, con R 4.3.3. Los flujos de **mall** (`llm_use`, `llm_classify`) no pudieron instalarse en el entorno de verificación; la persona autora comunicó que una versión anterior del script completó la prueba en su equipo, sin que se haya repetido con la versión actual. No se han probado con exportaciones reales de Scopus, de Web of Science en texto plano ni de RIS, ni se ha medido la calidad de ningún modelo. Las incidencias con otros formatos pueden comunicarse en la sección de issues del repositorio.

## Contenido del repositorio

`index.html` es la aplicación completa, `asistente_carpeta.py` el asistente de carpeta de los ejercicios (también descargable desde la aplicación), `INTEGRIDAD_ACADEMICA.md` el aviso extendido y este `README.md` la documentación. La aplicación solo realiza una consulta opcional a `http://127.0.0.1:11434/api/tags` (Ollama local) para listar los modelos instalados; no envía su corpus ni ningún otro dato a servidores externos. El asistente de carpeta solo se conecta al servidor de modelos local que usted indique. Revisión: 2 de diciembre de 2026 (versión 5).
