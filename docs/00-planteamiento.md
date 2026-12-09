# digital-thread-validator

Títulos candidatos: 1) digital-thread-validator 2) mbse-devops-pipeline 3) requirements-impact-pipeline

> Pipeline DevOps/DevSecOps para ingeniería de sistemas basada en modelos (MBSE)
> que valida, prueba y traza cada cambio en requisitos y modelos, y calcula
> automáticamente su impacto mediante un digital thread.

**Grupo:** Proyecto 8 Pipeline DevOps para Ingeniería de Sistemas ·
**Integrantes:** David Mancebo, Alberto Núñez, Salvador Ayala, Isabel Villoria , Jennifer Romero, Laura Galindo ·
**Asignatura:** Digitalización de Ingeniería de Sistemas Complejos · Máster en Ciencia y Tecnología Informática, UC3M · Curso 2026-2027 ·
**Documentación publicada:** https://100495917.github.io/digital-thread-validator/

## Resumen

En la práctica de la ingeniería de sistemas, un cambio en un requisito o en el
modelo obliga a averiguar a mano qué bloques, código, pruebas e informes quedan
afectados; esto es lento, propenso a errores y suele descubrirse tarde. La causa
es que los artefactos viven desconectados, sin trazas explícitas, versionadas y
verificables automáticamente. Este proyecto trata los requisitos y modelos como
código: los versiona en Git y ejecuta en cada cambio un pipeline CI/CD que los
valida, genera artefactos, ejecuta pruebas y análisis de seguridad, y actualiza
un digital thread (grafo de trazabilidad) del que se obtiene el análisis de
impacto. Se evalúa sobre un caso de estudio, un termostato inteligente, con
cambios de requisitos y fallos sembrados.

## Introducción

La ingeniería de sistemas complejos se apoya cada vez más en modelos y procesos digitales (ÁREA: MBSE y Digital Engineering). Sin embargo, cuando cambia un requisito o un elemento del modelo, no se sabe de forma inmediata qué bloques, código, pruebas e informes quedan afectados, y las inconsistencias se descubren tarde (SÍNTOMA). Esto ocurre porque las trazas entre artefactos se mantienen a mano o no existen, no están versionadas y nadie las comprueba automáticamente (CAUSA). Nuestro objetivo es desarrollar un pipeline DevOps/DevSecOps para MBSE que valide, pruebe y registre en un digital thread cada cambio para identificar automáticamente su impacto (OBJETIVO). Partimos de la hipótesis de que, si los artefactos se versionan como código y el pipeline construye el digital thread en cada cambio, en nuestro caso de estudio se detectarán todos los defectos sembrados, se identificarán todos los artefactos afectados y se ejecutarán menos pruebas que en la suite completa (HIPÓTESIS). Resolverlo importa porque analizar a mano el impacto de un cambio es costoso, sobre todo en sistemas complejos [1] (IMPORTANCIA DE RESOLVER EL PROBLEMA). De no hacerlo, aumentan el retrabajo, las regresiones no detectadas y las evidencias de verificación desactualizadas (CONSECUENCIAS DE NO RESOLVER EL PROBLEMA). Resolverlo aporta identificación automática del impacto, pruebas selectivas, informes actualizados y trazabilidad auditable (BENEFICIOS DE RESOLVER EL PROBLEMA). Existen enfoques de análisis de impacto en SysML [1], [2], marcos de digital thread [3], DevOps basado en modelos [4], gestión de requisitos como texto versionado [5] y validación de modelos SysML v2 [6], pero ninguno cubre la cadena completa (TRABAJOS EXISTENTES: ver "Estado de la cuestión"). Proponemos requisitos y modelo en YAML, un grafo versionado y una CLI orquestada por GitHub Actions (SOLUCIÓN PROPUESTA). La hipótesis se contrasta sobre un termostato inteligente, con defectos sembrados, artefactos afectados frente a una lista manual y pruebas ejecutadas frente a la suite completa (PARÁMETROS PARA CORROBORAR LA HIPÓTESIS).


## Planteamiento

| Campo | Contenido |
|---|---|
| **Área** | Ingeniería de sistemas basada en modelos (MBSE), Digital Engineering, DevSecOps |
| **Tema** | Pipeline CI/CD con digital thread y análisis de impacto automático para artefactos de ingeniería de sistemas |
| **Síntoma** | Ante un cambio de requisito o de modelo, no se sabe de forma inmediata y fiable qué artefactos hay que revisar, rehacer o volver a probar; las inconsistencias aparecen tarde |
| **Causa** | Las trazas entre requisitos, modelo, código, pruebas y resultados se mantienen a mano (o no existen), no están versionadas y no se comprueban automáticamente |
| **Interés** | Reducir el coste y el riesgo de los cambios, y disponer de evidencia de verificación actualizada en todo momento |
| **Consecuencias de no resolverlo** | Retrabajo, regresiones no detectadas, evidencias de certificación desactualizadas. |
| **Beneficios de resolverlo** | Impacto de un cambio identificado automáticamente, pruebas selectivas, informes siempre actualizados y trazabilidad auditable |
| **Trabajos existentes** | El análisis de impacto de cambios en SysML [1], [2] estima el efecto de un cambio de requisito, pero solo sobre requisitos y diseño, sin llegar a código, pruebas ni resultados. Los marcos de digital thread [3] se centran en la interoperabilidad de datos, no en validar y probar cada cambio. El DevOps basado en modelos [4] es una visión sin implementación evaluada, y herramientas como Doorstop [5] versionan requisitos sin digital thread ni análisis de impacto. La validación de modelos SysML v2 [6] no los traza con código y pruebas. Detalle en la sección "Estado de la cuestión". |
| **Solución propuesta** | Requisitos y modelo en YAML con esquemas JSON, etiquetas `@implements` y `@pytest.mark.req`, un grafo NetworkX versionado y una CLI (`mbse`) orquestada por GitHub Actions |

## Hipótesis

> **Si** los requisitos, el modelo, el código y las pruebas se versionan como
> código y un pipeline CI/CD construye en cada cambio un digital thread con
> análisis de impacto, **entonces**, en el caso de estudio del termostato, el
> pipeline detecta todos los defectos sembrados y el análisis de impacto de un
> cambio de requisito identifica todos los artefactos realmente afectados
> (exhaustividad del 100 %) y ejecuta un subconjunto de las pruebas , teniendo
> en cuenta sólo las relevantes al cambio.

## Objetivo general

Desarrollar un pipeline DevOps/DevSecOps para MBSE que valide, pruebe y registre
en un digital thread cada cambio en requisitos y modelos para identificar
automáticamente su impacto y atacar así la falta de trazabilidad verificable
entre artefactos.

## Objetivos específicos

| ID | Objetivo específico | Resultado en el repositorio | Criterio de aceptación | Traza a |
|---|---|---|---|---|
| OE1 | Analizar el estado de la cuestión sobre digital thread, trazabilidad y análisis de impacto en MBSE | `docs/00-planteamiento.md` | ≥ 6 trabajos (≥ 3 artículos, ≥ 1 herramienta), ≥ 2 bases consultadas, DOI/URL verificados, tabla comparativa | Causa |
| OE2 | Diseñar la arquitectura del pipeline y el modelo de datos del digital thread | `docs/decisions.md` (ADRs), `docs/pipeline.md` | Esquemas JSON validan el caso de estudio; grafo con los tipos de nodo y arista documentados | Causa |
| OE3 | Implementar la validación, trazabilidad, análisis de impacto y pruebas selectivas | `pipeline/mbse/`, `.github/workflows/` | `make all` pasa sobre el termostato; los casos negativos de `docs/demo.md` son detectados | Hipótesis |
| OE4 | Evaluar la hipótesis con el caso de estudio | `docs/demo.md` | Escenarios de cambio medidos | Hipótesis, parámetros |

## Validación de la hipótesis

Para validar la hipótesis se ha desarrollado un pequeño proyecto de prueba con requisitos, modelos, código y pruebas para probar el funcionamiento del pipeline. El proceso de validación se describe en la demo del proyecto.

**Caso de estudio:** Smart Thermostat Controller (13 requisitos, modelo YAML,
código FastAPI, pruebas). **Procedimiento:** cambio de requisitos para detectar inconsistencias y artefactos afectados. **Resultados:** generación de informe de impacto de cambios, alteración del grafo del digital thread del proyecto y ejecución de los casos de prueba afectados.

## Estado de la cuestión

**Bases consultadas:** IEEE Xplore, ScienceDirect, Biblioteca UC3M

| Trabajo | Enfoque | Estándares | Limitación respecto a este proyecto | Referencia |
|---|---|---|---|---|
| Nejati et al. (2016) | Impacto automático de cambios de requisitos en el diseño | SysML | Cubre requisitos y diseño; no llega a código, pruebas ni resultados | [1] |
| Goknil et al. (2014) | Semántica formal de relaciones para reducir falsos positivos | Metamodelo de requisitos, SysML | Solo requisitos; sin integración continua | [2] |
| Bone et al. (2018) | Marco semántico de interoperabilidad entre artefactos | Web Semántica, SysML | Centrado en integración de datos; sin pipeline ni ejecución de pruebas | [3] |
| Combemale y Wimmer (2020) | Visión de DevOps basado en modelos | MDE | Visión y hoja de ruta; sin implementación evaluada de la cadena completa | [4] |
| Browning y Adams (2014), Doorstop | Requisitos en YAML bajo control de versiones | YAML, Git | Sin digital thread, análisis de impacto ni seguridad en el pipeline | [5] |
| Cibrián et al. (2025) | Validación semántica de modelos SysML v2 | SysML v2, JSON | Valida modelos, pero no los traza con código y pruebas | [6] |

Entre los trabajos revisados, ninguno combina en un único flujo CI/CD la validación,
las pruebas, la seguridad, el digital thread y el análisis de impacto con selección
de pruebas, que es lo que propone este proyecto.

## Estándares implicados

| Estándar | Uso en el proyecto |
|---|---|
| JSON Schema | Validación de requisitos y modelo |
| OpenAPI | Interfaz REST del sistema de ejemplo (REQ-009, REQ-010) |
| SARIF | Resultados de seguridad en GitHub code scanning |
| CycloneDX | SBOM |
| Conventional Commits | Mensajes de commit trazables a requisitos |
| GraphML / DOT | Exportación del digital thread |
| SysML v2 / ReqIF | No se usan: el modelo es YAML propio; se plantea como trabajo futuro la exportación a estos estándares |

## Declaración de uso de IA

Se ha hecho uso de modelos de IA como ChatGPT, Claude y Deepseek para la validación de ideas, resumen de bibliografía, generación de código y redacción de documentación descriptiva del proyecto.

## Referencias
[1] S. Nejati, M. Sabetzadeh, C. Arora, L. C. Briand, and F. Mandoux, "Automated change impact analysis between SysML models of requirements and design," in *Proc. 24th ACM SIGSOFT Int. Symp. Foundations of Software Engineering (FSE)*, Seattle, WA, USA, 2016, pp. 242–253, doi: 10.1145/2950290.2950293.

[2] A. Goknil, I. Kurtev, K. van den Berg, and W. Spijkerman, "Change impact analysis for requirements: A metamodeling approach," *Inf. Softw. Technol.*, vol. 56, no. 8, pp. 950–972, Aug. 2014, doi: 10.1016/j.infsof.2014.03.002.

[3] M. Bone, M. Blackburn, B. Kruse, J. Dzielski, T. Hagedorn, and I. Grosse, "Toward an interoperability and integration framework to enable digital thread," *Systems*, vol. 6, no. 4, Art. no. 46, Dec. 2018, doi: 10.3390/systems6040046.

[4] B. Combemale and M. Wimmer, "Towards a model-based DevOps for cyber-physical systems," in *Software Engineering Aspects of Continuous Development and New Paradigms of Software Production and Deployment* (LNCS, vol. 12055). Cham, Switzerland: Springer, 2020, pp. 84–94, doi: 10.1007/978-3-030-39306-9_6.

[5] J. Browning and R. Adams, "Doorstop: Text-based requirements management using version control," *J. Softw. Eng. Appl.*, vol. 7, pp. 187–194, 2014, doi: 10.4236/jsea.2014.73020.

[6] E. Cibrián, J. Olivert-Iserte, C. Díez-Fenoy, R. Mendieta, J. Llorens, and J. M. Álvarez-Rodríguez, "Ensuring semantic consistency in SysML v2 models through metamodel-driven validation," *IEEE Access*, vol. 13, pp. 121444–121457, 2025, doi: 10.1109/ACCESS.2025.3587786.


