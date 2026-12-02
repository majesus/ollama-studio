# Integridad, uso responsable de la IA y protección de datos en Ollama-Studio

**Ollama-Studio** es una herramienta de IA local para docencia, investigación y negocios. Genera scripts de R y ofrece un asistente de carpeta que ejecutan modelos de lenguaje en el propio equipo de la persona usuaria. Asiste el trabajo; no lo sustituye ni asume autoría, decisión ni responsabilidad alguna sobre sus resultados.

Este aviso se aplica a cualquier uso: clasificar o resumir textos de investigación, corregir o comentar trabajos del alumnado, procesar reseñas, correos o facturas de una organización, o elaborar informes. Las personas usuarias, y no la herramienta, responden del uso que hacen de ella.

## 1. Uso responsable

Utilice la herramienta para tareas en las que pueda revisar el resultado y asumir su responsabilidad. No la emplee como única base de decisiones con efectos jurídicos o significativos sobre personas (evaluación o calificación, selección de personal, concesión de servicios, sanciones). Una respuesta fluida y bien formateada no es una respuesta correcta.

## 2. Verificación de resultados

Todo resultado generado por un modelo de lenguaje (etiqueta, extracción, resumen, traducción, cifra, borrador) es una **propuesta** que debe verificarse con las fuentes originales antes de usarla, citarla o difundirla.

- Compruebe una muestra suficiente y **distinta de la utilizada para ajustar las instrucciones**; ajustar el prompt sobre los mismos casos con que se evalúa produce una estimación optimista.
- Revise con especial cuidado nombres, fechas, importes, referencias y cualquier afirmación que parezca precisa: los modelos generan texto verosímil aunque sea falso (**alucinación**).
- Los resultados de una prueba exploratoria no son confirmatorios.
- Los cálculos deben hacerse con código o con herramientas de cálculo, no con el modelo; cuando la aplicación calcula cifras, lo hace el programa, y el modelo solo redacta a partir de ellas.

## 3. Declaración del uso de IA

Declare el uso de IA generativa cuando lo exijan la institución, la revista, el centro docente, el financiador o el cliente. Indique el alcance de la asistencia (qué tareas, con qué modelo y versión, con qué instrucciones) y las verificaciones humanas realmente efectuadas. No atribuya autoría a la herramienta ni a los modelos, y no afirme haber revisado una salida que no ha revisado. En docencia, informe al alumnado de cuándo y cómo se utiliza la IA en la corrección o en el material, y conforme a la normativa del centro.

## 4. Privacidad y protección de datos personales

La aplicación web no ejecuta modelos ni lee sus datos: solo genera texto. El asistente de carpeta funciona en `127.0.0.1`, solo lee la carpeta que usted elige, no envía datos a internet y guarda en `_registro_asistente.txt` cada acción realizada. Esto reduce la exposición, pero no elimina sus obligaciones.

- Evite tratar datos personales (alumnado, pacientes, clientes, empleados) salvo que exista una base jurídica y una finalidad legítima conforme al **RGPD**; aplique minimización y, cuando sea posible, seudonimice o anonimice antes de procesar.
- Los archivos de la carpeta pueden contener datos personales y se envían al servidor de modelos que usted indique. Utilice únicamente servidores locales de confianza; el asistente rechaza direcciones remotas.
- El script de R crea una caché (`_mall_cache`) y archivos de resultados que pueden contener derivados de sus datos. No los suba a repositorios públicos ni los comparta sin base jurídica.
- No introduzca información confidencial, sujeta a secreto profesional o a acuerdos de confidencialidad, sin autorización.
- Si utiliza un modelo alojado por terceros desde su programa (por ejemplo, un servicio remoto configurado en LM Studio o Msty), los datos abandonan su equipo: la protección local deja de aplicarse.

## 5. Citas y evidencias

- Los modelos pueden inventar referencias, citas textuales, DOI y datos. Compruebe cada cita en la fuente primaria antes de incluirla.
- Pida al modelo que indique el archivo y el fragmento en que se basa, y verifíquelo; la ausencia de fuente indicada es una señal de alarma.
- Conserve las instrucciones, la versión del modelo y los resultados originales para poder documentar y reproducir el análisis.
- Respete los derechos de autor y las licencias de los textos que procesa. Las exportaciones de bases de datos con licencia (Web of Science, Scopus) se rigen por sus términos de uso.

## 6. Límites de los modelos locales

Los modelos que se ejecutan en un equipo personal son, por lo general, **más pequeños** que los servicios en la nube. En consecuencia, suelen cometer más errores, seguir peor instrucciones largas o con varias condiciones, perder detalles en documentos extensos, calcular mal y mantener menos coherencia entre ejecuciones. Con temperatura 0 la variación se reduce, pero no se garantizan respuestas idénticas entre equipos o versiones.

Los archivos procesados pueden contener instrucciones escondidas dirigidas al modelo (**inyección de instrucciones**). El asistente trata los archivos como datos y lo mitiga, pero no puede garantizarlo. Nunca ejecuta código del modelo, nunca borra, copia antes de sustituir y solo guarda con su confirmación; aun así, usted debe revisar cada cambio propuesto.

## 7. Reproducibilidad y registro

Anote el modelo y su versión, el motor de R (`mall`, `ellmer` o `tidyllm`), los parámetros (temperatura, semilla), las instrucciones y la fecha. Guarde el registro del asistente y los resultados intermedios. Un resultado que no pueda reconstruirse difícilmente puede defenderse ante una revisión o una auditoría.

## 8. Usos que requieren cautela adicional

- **Investigación y revisiones sistemáticas.** El cribado de estudios, la extracción de datos y la valoración del riesgo de sesgo no pueden delegarse en el modelo: úselo, como mucho, como segunda opinión y mida su concordancia con revisores humanos. Declare la herramienta y los límites en la sección de métodos.
- **Docencia.** No califique ni evalúe al alumnado exclusivamente con un modelo. La corrección automática de textos propone cambios que el docente debe revisar. Tenga en cuenta que los detectores de texto generado por IA no son fiables y que no deben utilizarse como prueba única.
- **Negocios.** No tome decisiones sobre empleo, crédito, precios individualizados o servicios a personas sin supervisión humana efectiva. Las cifras de facturas, ventas o KPI deben conciliarse con los registros contables.
- **Contenido jurídico, médico o financiero.** El resultado no constituye asesoramiento profesional.

## 9. Marco de referencia y aplicación al caso concreto

Este aviso toma como referencia los principios de fiabilidad, honradez, respeto y responsabilidad del Código Europeo de Conducta para la Integridad en la Investigación (ALLEA, 2023), las directrices de la Comisión Europea sobre uso responsable de la IA generativa en investigación, el Reglamento (UE) 2024/1689 (Ley de IA) y el Reglamento (UE) 2016/679 (RGPD).

Las obligaciones legales dependen del sistema, la finalidad y el papel de quien lo proporciona o utiliza. Este documento no clasifica jurídicamente la aplicación, no certifica su conformidad ni constituye asesoramiento jurídico. Una revisión humana no elimina los deberes de declaración establecidos por la institución, la revista o el cliente. Antes de publicar, calificar, contratar o reutilizar resultados, compruebe las normas aplicables a su caso concreto.

## Fuentes primarias

- [ALLEA: Código Europeo de Conducta para la Integridad en la Investigación, edición 2023](https://allea.org/code-of-conduct/).
- [Comisión Europea: actualización de las directrices sobre uso responsable de IA generativa en investigación](https://research-and-innovation.ec.europa.eu/news/all-research-and-innovation-news/updated-era-living-guidelines-responsible-use-generative-ai-research-2026-05-08_en).
- [Reglamento (UE) 2024/1689, Ley de IA](https://eur-lex.europa.eu/eli/reg/2024/1689/oj).
- [Reglamento (UE) 2016/679, RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj).
