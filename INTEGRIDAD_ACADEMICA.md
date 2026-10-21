# Integridad académica y uso responsable de IA en BibliometR.LLM Studio

Revisión: 21 de octubre de 2026.

## Responsabilidad, autoría y verificación

BibliometR.LLM Studio prepara scripts de R que procesan abstracts y otros campos bibliográficos con modelos de lenguaje ejecutados mediante Ollama. La aplicación no ejecuta ningún modelo ni lee el corpus: genera código. La autoría, las decisiones metodológicas y la responsabilidad sobre lo comunicado corresponden a las personas firmantes.

Compruebe lo que devuelve el modelo contra los textos originales. Una clasificación, una extracción o un resumen producidos por un modelo son datos derivados que pueden contener errores, omisiones y sesgos; no son observaciones. Valide con una muestra revisada por personas e independiente de los ejemplos con los que ajustó las instrucciones, y comunique cómo la seleccionó, su tamaño y las medidas de acuerdo o de error adecuadas a la tarea. El rendimiento depende del modelo, del idioma, de la tarea y de las instrucciones, y debe medirse en el corpus propio. Una respuesta fluida no demuestra que sea correcta, y los resultados de una prueba exploratoria no constituyen por sí mismos evidencia confirmatoria.

## Reproducibilidad y registro

Registre el nombre exacto del modelo y su identificador (el que muestra `ollama list`), las versiones de R y de los paquetes, la temperatura, el valor de top-p, la semilla, las instrucciones y las etiquetas, la fecha y el procedimiento de revisión. Conserve el script generado. Una temperatura de 0 reduce la variación, pero no garantiza respuestas idénticas entre equipos, versiones o configuraciones. Las versiones que figuran en la cabecera del script son de referencia y no garantizan su ejecución.

## Cribado y revisión sistemática

Las tareas de cribado (inclusión y exclusión, PICO, relevancia) son un apoyo: no sustituyen la decisión de las personas revisoras. Si las emplea en una revisión sistemática, describa en el método cómo se utilizaron y cómo se comprobaron los registros incluidos y excluidos, y no presente la salida del modelo como el cribado en sí.

## Corpus de demostración

Los seis registros de demostración sirven solo para comprobar la lectura, la conexión y el formato. No los cite ni los presente como evidencia empírica ni como prueba del rendimiento de un modelo. No invente datos, referencias ni comprobaciones.

## Confidencialidad, datos y licencias

Con un modelo que se ejecuta en su equipo mediante Ollama, los textos se procesan localmente y la aplicación no los transmite (solo consulta a Ollama local la lista de modelos instalados). Si configura un servidor remoto, un modelo en la nube o un servicio de terceros, los textos salen del equipo: compruebe antes la autorización, los términos del servicio y las políticas de su institución. No procese manuscritos inéditos, material de revisión por pares ni información confidencial sin autorización y garantías adecuadas.

Las tareas sobre autores, afiliaciones y financiación tratan nombres y datos profesionales de personas identificables. Si hay datos personales, evalúe la base jurídica, la minimización, la conservación y las transferencias conforme al RGPD y a las normas aplicables.

Respete los derechos sobre los textos y los términos de cada fuente. El acceso a una base de datos con licencia, como Web of Science o Scopus, no implica permiso para redistribuir sus registros ni enviarlos a terceros.

El script guarda una caché de respuestas en `_mall_cache` y, al procesar todo el corpus, exporta `resultados_bibliometricos.csv`. Ambos pueden contener fragmentos o derivados de su corpus: revíselos antes de compartirlos y no los añada a un repositorio público.

## Transparencia académica

Declare el uso de IA generativa cuando lo exijan la institución, la revista o el financiador, e identifique el alcance de la asistencia automatizada. Documente las verificaciones humanas realmente realizadas y las limitaciones de los resultados. No atribuya autoría a la aplicación ni a los modelos; no afirme haber revisado una salida si no lo ha hecho.

## Marco de referencia y aplicación al caso concreto

Este aviso toma como referencia los principios de fiabilidad, honradez, respeto y responsabilidad del Código Europeo de Conducta para la Integridad en la Investigación (ALLEA, 2023), las directrices de la Comisión Europea sobre IA generativa en investigación, el Reglamento (UE) 2024/1689 y el RGPD.

Las obligaciones legales dependen del sistema, la finalidad y el papel de quien lo proporciona o utiliza. Este documento no clasifica jurídicamente la aplicación ni certifica su conformidad. Una revisión humana no elimina los deberes de declaración académica establecidos por la institución o la revista. Antes de publicar o reutilizar resultados, compruebe las normas aplicables al uso concreto. Este aviso es orientativo y no constituye asesoramiento jurídico.

## Fuentes primarias

- [ALLEA: Código Europeo de Conducta para la Integridad en la Investigación, edición 2023](https://allea.org/code-of-conduct/).
- [Comisión Europea: actualización de las directrices sobre uso responsable de IA generativa en investigación](https://research-and-innovation.ec.europa.eu/news/all-research-and-innovation-news/updated-era-living-guidelines-responsible-use-generative-ai-research-2026-05-08_en).
- [Reglamento (UE) 2024/1689, Ley de IA](https://eur-lex.europa.eu/eli/reg/2024/1689/oj).
- [Reglamento (UE) 2016/679, RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj).
