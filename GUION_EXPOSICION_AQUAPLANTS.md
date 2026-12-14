# Guion de Exposición y Demostración en Vivo — AquaPlants (Evaluación 4)

**Tiempo máximo total:** `10:00 minutos`  
**Integrantes:** Fabian Vidal · Pablo Cabezas  
**Docente Evaluador:** Armin Vladimir Brun Ruth  
**Apoyo visual:** [PRESENTACION_AQUAPLANTS_ES4.pptx](PRESENTACION_AQUAPLANTS_ES4.pptx) + Plataforma en vivo (`https://fabianvidal.pythonanywhere.com/`)

---

## 0. Checklist Previo (15 Minutos Antes de Entrar a Clases)

1. **Verificar nube:** Abrir `https://fabianvidal.pythonanywhere.com/` y confirmar carga en HTTP `200`.
2. **Pestañas listas en el navegador:**
   - **Pestaña 1:** `https://fabianvidal.pythonanywhere.com/dashboard/login/` (para mostrar el Login limpio).
   - **Pestaña 2:** Consola Bash de PythonAnywhere (`~/AquaPlants`) con `workon aquaplants-venv` activado para mostrar `mantenimiento_sistema` en vivo.
   - *(Opcional en terminal del notebook)*: `python311\python.exe simulador_iot.py --url https://fabianvidal.pythonanywhere.com --anomalias 0.15` listo para lanzar si deseas telemetría en tiempo real durante la demo.
3. **Respaldo de red (Contingencia):** Tener el hotspot 4G/5G del teléfono listo por si la red del instituto bloquea tráfico, y el entorno portable local listo (`python311\python.exe manage.py runserver --insecure`) como Plan B.
4. **Diapositivas abiertas:** `PRESENTACION_AQUAPLANTS_ES4.pptx` en pantalla completa.

---

## 1. Guion Cronometrado Paso a Paso (0:00 – 10:00)

### Bloque 1 · Portada, Diagnóstico y Plan de Mejora (`0:00 – 1:15` | Diapositivas 1, 2 y 3)

- **Diapositiva 1 (Portada · 0:00 – 0:20):**
  > *"Buenos días profesor Armin y compañeros. Somos Fabian Vidal y Pablo Cabezas, estudiantes de Analista Programador, y presentamos el cierre final de **AquaPlants**, nuestra plataforma IoT de telemetría y gestión para cultivos hidropónicos verticales, actualmente desplegada en la nube en PythonAnywhere."*
- **Diapositiva 2 (Diagnóstico · 0:20 – 0:45):**
  > *"En nuestro diagnóstico inicial detectamos cuatro problemas críticos en cultivos hidropónicos: primero, variables como pH, caudal, temperatura o CO₂ pueden salirse de rango en pocas horas sin aviso; segundo, cuando una sonda física se desconecta manda valor cero, disparando falsas alarmas; tercero, faltaba separación estricta de permisos entre administradores, cultivadores y supervisores; y cuarto, no existía un informe ejecutivo consolidado ni un plan formal de mantención."*
- **Diapositiva 3 (Plan de Mejora y Propuesta de Valor · 0:45 – 1:15):**
  > *"Para resolverlo, AquaPlants estructura la operación en tres niveles —Invernaderos, Torres y Plantas—, evalúa reglas bipolares Rojas y Azules filtrando desconexiones reales (`estado_conexion = False`), impone aislamiento RBAC en web y API REST, e integra un módulo nativo de Informe de Gestión y soporte de mantención preventivo."*

---

### Bloque 2 · Diseño, Arquitectura y Normativas OWASP/Estándares (`1:15 – 2:20` | Diapositivas 4 y 5)

- **Diapositiva 4 (Arquitectura y Base de Datos · 1:15 – 1:45):**
  > *"A nivel de diseño, el proyecto separa responsabilidades en tres módulos: `AquaPlants` para configuración y seguridad global; `telemetria` para modelos en Tercera Forma Normal, API REST con Django REST Framework, reglas de alerta y comandos CLI; y `dashboard` para la interfaz web en Django y gráficos en tiempo real con Chart.js. Usamos claves `UUIDv4` en las entidades expuestas para mitigar enumeración IDOR e indexamos `(sensor, -timestamp)` para acelerar consultas sobre SQLite en la nube, conmutable a MariaDB mediante `.env`."*
- **Diapositiva 5 (Normativas, Estándares y Seguridad · 1:45 – 2:20):**
  > *"Cumplimos con normativas vigentes: en OWASP, implementamos aislamiento por torres asignadas (`encargados`) tanto en vistas web como en los ViewSets de `/api/`, política de contraseñas robustas de mínimo 12 caracteres con mayúscula, minúscula, número y símbolo, cierre automático de sesión tras 15 minutos de inactividad, cierre de sesión protegido por `POST` con CSRF, cabeceras `X-Frame-Options: DENY` y `nosniff`, y validación multicapa de rangos físicos. En web cumplimos accesibilidad WCAG base (`lang="es"`, enlace para saltar al contenido, foco visible y botones táctiles) y estilo PEP 8 sin infracciones."*

---

### Bloque 3 · Demostración Funcional en Vivo en la Nube (`2:20 – 7:15` | Diapositivas 6 y 7 como respaldo → **CAMBIAR AL NAVEGADOR**)

> **Objetivo obligatorio:** Demostrar **TODAS** las funcionalidades principales, operaciones **CRUD (Crear, Consultar, Actualizar, Eliminar)** sobre la base de datos en la nube y la generación del **Informe de Gestión** directo desde el software.

1. **Login e Inicio en el Monitor (`2:20 – 2:55`):**
   - Mostrar la pantalla de Login en `https://fabianvidal.pythonanywhere.com/dashboard/login/` destacando el panel informativo limpio sin credenciales expuestas.
   - Iniciar sesión como Administrador (`fbi` o `Armin`).
   - En el **Monitor General**: señalar los **KPIs globales** (invernaderos, torres, plantas, en riesgo, alertas), la agrupación por invernaderos (`InvernaderoAlfa` e `InvernaderoBeta`), los filtros (`Todas / En riesgo / Óptimas`) y el buscador.

2. **Operación CRUD Completa en la Nube (`2:55 – 5:10`):**
   - **C — Crear (`2:55 – 3:30`):**
     - Entrar a una torre (ej. `TorreA1-(Alfa)`) → pestaña lateral **Plantas** → clic en **+ Agregar planta**.
     - Crear una planta real de demostración: código `Demo-Eval4`, especie *Lechuga Costina / Romana*, etapa *Vegetativo*, posición `Nivel 4`.
     - Guardar y destacar que **calcula automáticamente los días previos estimados (`dias_previos`), el avance (`%`) y la fecha estimada de cosecha** en la nube.
   - **R — Consultar en Vivo, Simulador, Historial y Alertas (`3:30 – 4:25`):**
     - Ir a **Panel en vivo**: mostrar las tarjetas de sensores, la gráfica **Chart.js** que se actualiza automáticamente cada `5 s`, la hora de última comunicación y la tabla de lecturas (`OK` / `Fallo`). *(Si corres `simulador_iot.py`, mostrar cómo entra un `[201]` en vivo y actualiza la tarjeta).*
     - Mostrar rápidamente **Historial** (últimas 100 lecturas + filtro por tipo de sensor).
     - Ir arriba a **Alertas** (Centro de Alertas): destacar la agrupación por torre, el filtro lateral por torre y severidad (**Alertas Rojas** por exceso vs **Alertas Azules** por caída).
   - **U — Actualizar (`4:25 – 4:50`):**
     - En Alertas, hacer clic en **Marcar leída** o **Reabrir** en una alerta para mostrar actualización de estado.
     - Volver a la planta `Demo-Eval4` (clic en el ícono de lápiz **Editar**), cambiar su etapa a *Floración / Desarrollo* y guardar para evidenciar actualización en SQLite nube. *(También puedes mencionar Configuración de torre para activar/desactivar sensores sin perder historial).*
   - **D — Eliminar (`4:50 – 5:10`):**
     - En **Plantas**, presionar el ícono rojo **Eliminar** sobre `Demo-Eval4`, mostrar la pantalla de confirmación segura (`POST`) y confirmar la eliminación, dejando la base de datos limpia.

3. **Informe de Gestión Integrado — Requisito Obligatorio (`5:10 – 6:30`):**
   - Clic en **Informe** en la barra superior (`/dashboard/informe-gestion/`).
   - Explicar qué calcula en tiempo real:
     - **6 tarjetas KPI:** Torres/Invernaderos, **Cumplimiento en Rango (%)**, Telemetría/Disponibilidad de enlace IoT (`%`), Alertas del período, Tasa de resolución (`%`) y Cultivos activos.
     - **2 gráficos Chart.js:** estado de salud de torres y distribución de incidencias.
     - **Tablas:** rendimiento por torre, estado de cultivos y recomendaciones automáticas.
   - Cambiar el filtro de **Período** (ej. de *Últimos 7 días* a *Todo el histórico* o filtrar por *InvernaderoAlfa*) para mostrar cálculo dinámico.
   - Presionar **Exportar CSV** (mostrar descarga limpia compatible con Excel).
   - Presionar **Imprimir / PDF** para enseñar la vista gerencial limpia sobre fondo blanco generada directo por el software (`@media print`) y cancelar la ventana de impresión.

4. **RBAC y Diseño Responsive Móvil (`6:30 – 7:15`):**
   - Clic en **Usuarios** en la barra superior: mostrar los roles (`Administrador`, `Encargado de cultivo`, `Supervisor`, `Dispositivo IoT`) y cómo cada usuario tiene asignadas únicamente sus torres autorizadas.
   - Abrir brevemente DevTools (`Ctrl+Shift+M`) en modo teléfono (o mostrar Diapositiva 6) para evidenciar que barras, tarjetas, botones táctiles y tablas se adaptan sin desbordes horizontales.

---

### Bloque 4 · Resultados Cuantificables (`7:15 – 8:15` | Diapositiva 8 — **VOLVER AL PPTX**)

- **Diapositiva 8:**
  > *"En verificación de calidad sobre la versión final del repositorio ejecutamos 54 pruebas automatizadas abarcando modelos, RBAC web y API, contraseñas robustas y timeout de 15 minutos, reglas de alerta, simulador, Informe de Gestión y comando de mantenimiento: obtuvimos 54 de 54 aprobadas en 49.9 segundos, 0 errores de migración y 0 infracciones PEP 8 en nuestras 5,203 líneas Python. Medimos latencias reales en SQLite con 300 lecturas: el endpoint en vivo `/live/` responde en 9.94 milisegundos y el Informe de Gestión completo en 18.47 milisegundos."*

---

### Bloque 5 · Plan de Mantención Proactivo en Vivo (`8:15 – 9:30` | Diapositiva 9 + **Consola PythonAnywhere**)

- **Diapositiva 9:**
  > *"Nuestro Plan de Mantención cubre mantenimiento preventivo, correctivo, adaptativo y evolutivo, definiendo responsables, frecuencias, herramientas y SLAs desde 30 minutos para incidentes críticos P1 hasta ruta de escalabilidad hacia MariaDB/PostgreSQL, WebSockets con Django Channels y Broker MQTT."*
- **Demostración opcional en Consola Bash de PythonAnywhere (`25 seg`):**
  ```bash
  python manage.py mantenimiento_sistema --diagnostico
  python manage.py mantenimiento_sistema --respaldar-json ~/backups/respaldo_$(date +%Y%m%d_%H%M).json
  python manage.py mantenimiento_sistema --purgar-mediciones --dias 90
  ```
  > *"Como ve en pantalla, el comando `mantenimiento_sistema` audita la integridad de SQLite, genera respaldos JSON fechados para automatizar por tareas programadas o cron, y simula depuración de lecturas antiguas protegiendo siempre alertas y fallos de conexión."*

---

### Bloque 6 · Contingencia y Cierre (`9:30 – 10:00` | Diapositiva 10)

- **Diapositiva 10:**
  > *"Como plan de contingencia, operamos sobre HTTPS estándar en PythonAnywhere con respaldo de red móvil y entorno portable local idéntico. Con esto AquaPlants cumple con funcionalidad integral en la nube, estándares de seguridad y sostenibilidad a futuro. Quedamos atentos a sus preguntas."*

---

## 2. Respuestas Rápidas para Defensa Técnica (`4.1.3.8`)

- **¿Por qué 3 carpetas/apps (`AquaPlants`, `telemetria`, `dashboard`)?**  
  Para desacoplar configuración global (`AquaPlants`), dominio/API IoT/CLI (`telemetria`) y capa visual web (`dashboard`), permitiendo que nodos IoT ingieran datos sin depender de plantillas HTML.
- **¿Por qué `UUIDv4` en torres/sensores/mediciones?**  
  Para mitigar ataques IDOR (enumeración secuencial `/1/`, `/2/`) sin depender únicamente de ocultar enlaces, complementado en servidor por `@permission_required` y filtro `encargados`.
- **¿Qué pasa si se desconecta un sensor físico?**  
  Reporta `estado_conexion=False`; la medición se guarda para auditoría y cálculo de disponibilidad, pero se suprime la evaluación de `ReglaAlerta` para evitar falsas alarmas.
- **¿Cómo garantizan que un Supervisor no modifique datos por API o Postman?**  
  En web `@permission_required(..., raise_exception=True)` retorna HTTP `403`; en `/api/`, `DjangoModelPermissions` bloquea escritura (`POST/PUT/DELETE`) y `get_queryset()` filtra lectura a sus torres asignadas.
- **¿Cómo evitar que SQLite colapse al crecer?**  
  Índice compuesto `(sensor, -timestamp)`, `mantenimiento_sistema --purgar-mediciones` con respaldo JSON y conmutabilidad inmediata a MariaDB/MySQL cambiando `DB_ENGINE=mysql` en `.env`.
