# BibliometR.LLM Studio

Generador local de scripts de R para clasificar, extraer, traducir, resumir y verificar datos en los títulos y abstracts de un corpus bibliográfico con modelos de lenguaje que se ejecutan en su equipo mediante [Ollama](https://ollama.com). La aplicación es un único archivo HTML: usted configura el modelo, la tarea y el origen de los datos, y obtiene un script de R listo para ejecutar en RStudio.

> <sub>**Aviso de integridad académica.** BibliometR.LLM Studio genera código que asiste el trabajo del investigador; no sustituye su criterio ni asume autoría. Toda clasificación, extracción o resumen producidos por un modelo de lenguaje requiere verificación humana contra los textos originales, con una muestra independiente de la utilizada para ajustar las instrucciones. El uso de IA generativa debe declararse según exijan la institución y la revista. Los resultados de una prueba exploratoria no son confirmatorios, y el cribado en una revisión sistemática no puede delegarse en el modelo. Las exportaciones de bases de datos con licencia (Web of Science, Scopus) se rigen por sus términos. El [aviso completo](INTEGRIDAD_ACADEMICA.md) tiene en cuenta el Reglamento (UE) 2024/1689 (Ley de IA), el RGPD y las orientaciones de la Comisión Europea sobre integridad en la investigación, según su aplicación al uso concreto.</sub>

**La aplicación no ejecuta ningún modelo ni lee su corpus: solo genera texto y, opcionalmente, consulta a su Ollama local los modelos instalados.** No requiere instalación, servidor ni claves de API. Descargue `index.html` y ábralo con un navegador actualizado.

## Empezar

1. Abra **`index.html`** en el navegador.
2. Elija el motor de R (**mall**, **ellmer** o **tidyllm**), el modelo y sus parámetros. Si su modelo no figura en la lista, escriba su identificador en la caja de modelo personalizado, tal como lo muestra `ollama list`.
3. Seleccione la tarea (clasificación, extracción, sentimiento, traducción, resumen, verificación o una tarea personalizada) y redacte categorías e instrucciones.
4. En **Origen de los datos**, elija el formato de su exportación y el nombre del archivo.
5. Copie o descargue el script y ejecútelo en RStudio con el archivo en el directorio de trabajo.
6. El script comienza con una **prueba** sobre unos pocos registros (`N_PRUEBA`). Revise esa salida y, cuando sea satisfactoria, establezca `N_PRUEBA <- NULL` y ejecute de nuevo para procesar el corpus completo.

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

R con los paquetes del motor elegido (`mall`, `ellmer` o `tidyllm`), `ollamar`, `readr`, `readxl` y `tibble`, y Ollama en ejecución con el modelo descargado. El script comprueba la conexión con Ollama y la presencia del modelo antes de procesar. Las versiones de referencia figuran en la cabecera del script; los desarrollos principales se probaron con R 4.4.1 en Windows, **mall** 0.2.0, **ellmer** 0.4.2 y **ollamar** 1.2.1.

## Detalles que conviene conocer

El motor **mall** devuelve `NA` cuando la respuesta del modelo no coincide con ninguna etiqueta; por ello, el script transmite al modelo etiquetas sin tildes y restituye después las visibles. El motor **ellmer** lista los modelos sin el sufijo `:latest`, que el script retira al abrir la conversación. Con temperatura 0 la variación se reduce, pero no se garantizan respuestas idénticas entre equipos o versiones. El script guarda una caché en `_mall_cache` y exporta `resultados_bibliometricos.csv`: ambos pueden contener derivados de su corpus y no deben subirse a un repositorio público.

## Alcance de las pruebas

Se comprobó que la aplicación genera scripts coherentes con los tres motores y que las funciones de lectura de corpus procesan correctamente un archivo real de Web of Science en Excel (1000 registros) y muestras sintéticas de los demás formatos, con R 4.3.3. Los flujos de **mall** (`llm_use`, `llm_classify`) no pudieron instalarse en el entorno de verificación; la persona autora comunicó que una versión anterior del script completó la prueba en su equipo, sin que se haya repetido con la versión actual. No se han probado con exportaciones reales de Scopus, de Web of Science en texto plano ni de RIS, ni se ha medido la calidad de ningún modelo. Las incidencias con otros formatos pueden comunicarse en la sección de issues del repositorio.

## Contenido del repositorio

`index.html` es la aplicación completa, `INTEGRIDAD_ACADEMICA.md` el aviso extendido y este `README.md` la documentación. La aplicación solo realiza una consulta opcional a `http://127.0.0.1:11434/api/tags` (Ollama local) para listar los modelos instalados; no envía su corpus ni ningún otro dato a servidores externos. Revisión: 21 de octubre de 2026.
