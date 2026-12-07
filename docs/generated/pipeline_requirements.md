# Pipeline requirements

Requirements of the MBSE DevOps pipeline itself, generated from
`pipeline_requirements/*.yaml` by `mbse generate pipeline-reqs`. Do not edit by hand.
`mbse validate pipeline` cross-checks every requirement against the ADRs in
`docs/decisions.md` in both directions.

## Compliance

| Compliance | Requirements |
| --- | --- |
| Met | 22 |
| Partial | 3 |
| Not met | 1 |
| Not demonstrated | 3 |
| **Total** | 29 |

## Requirements

| ID | Requirement | Module | Verification | ADR | Compliance | Pending change |
| --- | --- | --- | --- | --- | --- | --- |
| RF-01 | Cuando cambie un requisito, el pipeline deberá marcar la ejecución como fallida si el requisito no es conforme al esquema de requisitos. | VAL | T: Un requisito sin método de verificación hace fallar la ejecución; completo, la supera. | ADR-005 | Met |  |
| RF-02 | Cuando cambie un requisito que incumpla una regla de redacción, el pipeline deberá marcar la ejecución como fallida. | VAL | T: Un requisito con dos «shall» hace fallar la ejecución. | ADR-005 | Met |  |
| RF-03 | Cuando cambie el modelo del sistema, el pipeline deberá marcar la ejecución como fallida si el modelo no es válido. | VAL | T: Un bloque que satisface un requisito inexistente hace fallar la validación. | ADR-005 | Met |  |
| RF-04 | En cada ejecución, el pipeline deberá obtener la traza completa de cada requisito aprobado. | TRZ | T: Para REQ-003 se obtienen su bloque del modelo, su módulo de código y al menos una prueba. | ADR-015 | Met |  |
| RF-05 | Si un requisito aprobado tiene la traza incompleta, entonces el pipeline deberá notificar el identificador del requisito y el enlace que falta. | TRZ | T: Al quitar la etiqueta de prueba de un requisito, se notifica ese requisito como «sin prueba». | ADR-015 | Met |  |
| RF-06 | Al final de cada ejecución, independientemente del resultado de la ejecución, el pipeline deberá generar la matriz de trazabilidad de requisitos. | TRZ | T: Tras una ejecución fallida también existe la matriz, con una fila por requisito. | ADR-015 | Partial | La matriz se genera al publicar la web y las versiones, pero no en el CI. Añadir «mbse trace rtm» al job de informe del CI, que se ejecuta siempre. |
| RF-07 | Cuando cambie un artefacto bajo control de configuración, el pipeline deberá ejecutar todas las pruebas automatizadas. | VER | D: Un push que modifica cualquier artefacto bajo control de configuración lanza las pruebas en GitHub Actions. | ADR-022 | Partial | El CI no se lanza si solo cambian scripts/, pyproject.toml, conftest.py o el Makefile. Ampliar los filtros de ruta (ADR-022). |
| RF-08 | En cada ejecución de las pruebas, el pipeline deberá registrar el resultado de cada prueba junto al requisito que verifica. | VER | T: Tras ejecutar las pruebas, el registro de REQ-003 lista sus pruebas con resultado y duración. | ADR-015 | Met |  |
| RF-09 | Si menos del 90 % de los requisitos aprobados tiene al menos una prueba superada, entonces el pipeline deberá marcar la ejecución como fallida. | VER | T: Con 12 de 13 requisitos cubiertos (92 %) la comprobación pasa; con 11 de 13 (85 %) falla. | ADR-016 | Met |  |
| RF-10 | Cuando se proponga un cambio, el pipeline deberá identificar los artefactos afectados por el cambio propuesto. | IMP | T: Al cambiar REQ-003, el informe incluye su bloque, su código y sus pruebas. | ADR-001, ADR-017 | Met |  |
| RF-11 | Cuando se analice un cambio propuesto, el pipeline deberá asignar al cambio propuesto un nivel de riesgo alto, medio o bajo. | IMP | T: Un cambio que afecta a un requisito de seguridad obtiene riesgo alto; un cambio de un fichero sin requisitos críticos, bajo. | ADR-017 | Met |  |
| RF-12 | Cuando cambie una propuesta de cambio, el pipeline deberá publicar el análisis de impacto en esa propuesta de cambio. | IMP | D: Al abrir un pull request aparece un comentario con el análisis de impacto. | ADR-017 | Not demonstrated | Abrir un pull request de prueba y guardar una captura del comentario de impacto. |
| RF-13 | Cuando se incorpore un commit a la rama principal, el pipeline deberá guardar una instantánea del hilo digital asociada a ese commit. | HD | D: Tras un push a main existe una instantánea identificada por ese commit. | ADR-001, ADR-013, ADR-014 | Met |  |
| RF-14 | A petición del usuario, el pipeline deberá mostrar los artefactos ascendentes y descendentes de un artefacto en el hilo digital. | HD | T: La consulta descendente de REQ-003 devuelve su bloque, su código y sus pruebas. | ADR-001 | Met |  |
| RF-15 | Cuando se incorpore un commit a la rama principal, el pipeline deberá publicar la documentación del sistema regenerada a partir de los artefactos fuente. | DOC | D: Tras un push a main la web refleja ese commit; la construcción falla si hay enlaces rotos. | ADR-007, ADR-009 | Met |  |
| RF-16 | Cuando cambie un artefacto bajo control de configuración, el pipeline deberá analizar el repositorio en busca de riesgos de seguridad. | SEG | T: Un fichero con una clave de AWS de prueba genera un hallazgo de secreto. | ADR-006, ADR-010, ADR-018, ADR-022 | Partial | En push a main el análisis no se lanza si solo cambian scripts/, tests/, pyproject.toml o conftest.py. Ampliar los filtros de ruta (ADR-022). |
| RF-17 | Si el análisis de seguridad detecta un riesgo bloqueante, entonces el pipeline deberá marcar la ejecución como fallida. | SEG | T: Con un secreto en el repositorio la comprobación termina con error; sin riesgos bloqueantes, termina bien. | ADR-018 | Met |  |
| RF-18 | Cuando se cree una etiqueta de versión, el pipeline deberá congelar una línea base de los artefactos bajo control de configuración. | CFG | T: Congelar dos veces sin cambios produce ficheros idénticos; cambiar un requisito cambia su huella. | ADR-002 | Met |  |
| RF-19 | A petición del usuario, el pipeline deberá informar de las diferencias entre dos líneas base. | CFG | T: Entre las versiones v1.0.0 y v1.1.0 de la demo, el informe muestra REQ-003 como modificado. | ADR-002 | Met |  |
| RF-20 | Cuando se incorpore un commit validado a la rama principal, el pipeline deberá desplegar el sistema en el entorno de staging. | CFG | D: Un commit cuyo CI falla no se despliega; un commit con el CI en verde sí. | ADR-013, ADR-019, ADR-020 | Not met | El workflow Deploy Staging despliega en cada push a main sin esperar al CI. Lanzarlo solo cuando el CI termine en verde (ADR-020). |
| RF-21 | Cuando se despliegue el sistema en staging, el pipeline deberá ejecutar las pruebas de humo sobre el despliegue. | CFG | D: Tras cada despliegue en staging se ejecutan las pruebas de humo y su resultado queda en el registro del workflow. | ADR-019 | Met |  |
| RF-22 | Si la ejecución del pipeline sobre una propuesta de cambio falla, entonces el pipeline deberá impedir la incorporación de esa propuesta de cambio a la rama principal. | CFG | D: Un pull request con el CI en rojo no se puede fusionar. | ADR-021 | Not demonstrated | Activar en GitHub la protección de la rama main exigiendo CI y Security, y demostrarlo con un pull request en rojo. |
| RF-23 | Cuando el pipeline detecte el incumplimiento de una regla de redacción, el pipeline deberá indicar el requisito afectado y la regla incumplida. | VAL | T: Un requisito con un término ambiguo produce un aviso que cita su fichero y la regla RQ-003. | ADR-005 | Met |  |
| RF-24 | Si una prueba de humo falla, entonces el pipeline deberá marcar el despliegue como fallido. | CFG | D: Con una prueba de humo fallida, el job de despliegue termina con error. | ADR-019 | Met |  |
| RF-25 | Cuando el pipeline identifique un artefacto afectado, el pipeline deberá asignar al artefacto afectado una de estas acciones: volver a probar, revisar o informar. | IMP | T: Al cambiar REQ-003, sus pruebas quedan marcadas para volver a probar. | ADR-017 | Met |  |
| RNF-01 | El pipeline deberá generar los mismos artefactos versionados, byte a byte, cuando se ejecute dos veces con las mismas entradas. | TRV | T: Dos ejecuciones seguidas de la generación, del hilo digital y de la línea base producen ficheros idénticos. | ADR-002, ADR-003 | Met |  |
| RNF-02 | El pipeline deberá completar el ciclo completo del sistema en una máquina nueva mediante un único comando. | TRV | D: En una máquina nueva, make all termina sin errores y la API supera las pruebas de humo. | ADR-008, ADR-019 | Not demonstrated | Ejecutar make all con Docker funcionando y guardar la salida como evidencia. |
| RNF-03 | Si una comprobación no puede ejecutarse, entonces el pipeline deberá informar de esa comprobación como no ejecutada. | TRV | T: Sin un escáner instalado, el informe lo marca como unavailable y no como passed. | ADR-004, ADR-010 | Met |  |
| RNF-04 | Una vez instaladas las dependencias, el pipeline deberá ejecutar las funciones locales sin conexión de red. | TRV | D: Sin red, esas funciones terminan con éxito sobre el repositorio local. | ADR-001, ADR-004, ADR-012 | Met |  |

## ADR cross-reference

| ADR | Decision | Related requirements |
| --- | --- | --- |
| ADR-001 | Digital thread store | RF-10, RF-13, RF-14, RNF-04 |
| ADR-002 | Deterministic output | RF-18, RF-19, RNF-01 |
| ADR-003 | No timestamps in generated files | RNF-01 |
| ADR-004 | Tooling fallbacks | RNF-03, RNF-04 |
| ADR-005 | Phase 1: repo-local pre-commit hooks instead of remote hook repos | RF-01, RF-02, RF-03, RF-23 |
| ADR-006 | Phase 1: Gitleaks only when the binary is present | RF-16 |
| ADR-007 | Phase 1: Markdown linting via markdownlint-cli (npm) | RF-15 |
| ADR-008 | Phase 1: Python 3.11+ compatibility despite the development machine | RNF-02 |
| ADR-009 | Phase 5: Graphviz for diagram rendering when PlantUML is absent | RF-15 |
| ADR-010 | Phase 7: Security scanners degrade to Python fallbacks locally | RF-16, RNF-03 |
| ADR-011 | Phase 11: Changelog without git-cliff | — |
| ADR-012 | Phase 13: DORA metrics from local git history | RNF-04 |
| ADR-013 | Phase 12/13: Deployment metadata from environment variables | RF-13, RF-20 |
| ADR-014 | Neo4j export (optional, not implemented) | RF-13 |
| ADR-015 | Traceability through tags in the model, the code, and the tests | RF-04, RF-05, RF-06, RF-08 |
| ADR-016 | 90% requirements coverage threshold | RF-09 |
| ADR-017 | Risk criteria for impact analysis | RF-10, RF-11, RF-12, RF-25 |
| ADR-018 | Security gate blocking policy | RF-16, RF-17 |
| ADR-019 | Staging deployment with one immutable Docker image per commit | RF-20, RF-21, RF-24, RNF-02 |
| ADR-020 | Deploy to staging only after a green CI run | RF-20 |
| ADR-021 | Protect the main branch | RF-22 |
| ADR-022 | Pipeline triggers cover every configuration item | RF-07, RF-16 |
