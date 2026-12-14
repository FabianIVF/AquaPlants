# INFORME FINAL — EVALUACIÓN 4 (UNIDAD 4 SUMATIVA)
## Proyecto Integrado: AquaPlants — Plataforma IoT de Telemetría y Gestión de Cultivos Hidropónicos

---

## Portada

| Campo | Detalle |
| :--- | :--- |
| **Institución** | Instituto Profesional INACAP |
| **Carrera** | Analista Programador |
| **Evaluación** | Evaluación 4 — Unidad 4 (Sumativa): Entrega Final, Plan de Mantención, Presentación y Defensa |
| **Docente** | Armin Vladimir Brun Ruth |
| **Nombre del Proyecto** | **AquaPlants** — Plataforma IoT de Telemetría y Gestión de Cultivos Hidropónicos |
| **Integrantes del Grupo** | Fabian Vidal · Pablo Cabezas |
| **Repositorio Oficial** | https://github.com/FabianIVF/AquaPlants (`rama master`) |
| **Despliegue en la Nube** | https://fabianvidal.pythonanywhere.com/ |
| **Fecha de Entrega** | 14 de diciembre de 2026 |

---

## Índice

1. Introducción
2. Desarrollo de Indicadores de la Rúbrica de Evaluación
   - 2.1 (4.1.1.1) Documentación Final, Propuesta de Valor y Especificaciones Técnicas
   - 2.2 (4.1.2.2) Funcionalidad, Características, Operaciones CRUD en la Nube e Informe de Gestión
   - 2.3 (4.1.2.3) Adherencia a Normativas, Estándares Vigentes y Claridad de Demostración
   - 2.4 (4.1.4.4) Propuesta de Plan de Mantención Proactivo
   - 2.5 (4.1.3.5) Confección de la Presentación Final
   - 2.6 (4.1.3.6) Presentación de Resultados Cuantificables
   - 2.7 (4.1.3.7) Estrategia de Exposición Oral, Demo en 10 Minutos y Contingencia Técnica
   - 2.8 (4.1.3.8) Defensa Técnica del Trabajo y Estructura del Proyecto
3. Conclusiones
4. Bibliografía
5. Anexos (Reproducción Local / PythonAnywhere y Salida Verificada de Pruebas)

---

## 1. Introducción

La producción hidropónica y acuapónica vertical exige mantener variables ambientales y de solución nutritiva dentro de márgenes biológicos estrechos (temperatura del agua y del aire, humedad relativa, humedad de sustrato, acidez/pH, caudal de bombeo, nivel de estanque, concentración de dióxido de carbono CO₂ y fotoperiodo). Una falla de bombeo o un desajuste de pH no detectado a tiempo puede comprometer la viabilidad de decenas de plantas en pocas horas. Asimismo, en entornos productivos reales resulta indispensable delimitar responsabilidades operativas entre administradores de infraestructura, encargados de cultivo, supervisores de auditoría y nodos IoT en terreno.

**AquaPlants** responde a esta problemática mediante una solución web integral y una API REST desarrolladas en **Python 3.11**, **Django 5** y **Django REST Framework (DRF)**, con visualización en tiempo real sobre **Chart.js** y persistencia conmutable por entorno entre **SQLite3** (habilitada por defecto para portabilidad y despliegue en PythonAnywhere) y **MariaDB/MySQL** (entorno local). El sistema estructura la operación en tres niveles (**Invernaderos → Torres/Instalaciones → Plantas**), evalúa lecturas entrantes mediante reglas bipolares (**Alerta Roja** por exceso y **Alerta Azul** por caída), suprime falsas alarmas cuando una sonda reporta desconexión (`estado_conexion = False`), genera **Informes de Gestión** ejecutivos imprimibles y exportables directamente desde la plataforma, y aplica control de acceso estricto basado en roles (**RBAC**) con aislamiento por torres asignadas.

Este informe consolida tanto los fundamentos técnicos de las etapas previas (diseño relacional 3FN, optimización por índices, seguridad por capas y protocolo de pruebas) como los requisitos de cierre de la **Evaluación 4**: endurecimiento normativo OWASP/WCAG, soporte ejecutable y estrategia proactiva de **Plan de Mantención**, medición cuantitativa verificada sobre la versión final (**54 de 54 pruebas aprobadas**), diseño de la presentación y guía de exposición y defensa técnica.

---

## 2. Desarrollo de Indicadores de la Rúbrica de Evaluación

### 2.1 (4.1.1.1) Documentación Final, Propuesta de Valor y Especificaciones Técnicas

#### Propuesta de Valor e Impacto Significativo
- **Control integral multinivel sin puntos ciegos:** permite transicionar desde una vista consolidada por invernadero hasta el panel en vivo de cada torre y la ficha agronómica individual de cada planta (etapa fenológica, días acumulados, progreso de cosecha y fecha estimada).
- **Reducción de riesgo productivo y cero falsas alarmas por cableado:** las reglas bipolares alertan desviaciones críticas de forma inmediata, mientras que las lecturas con `estado_conexion = False` quedan registradas para auditoría de hardware sin disparar alarmas falsas (por ejemplo, pH `0.00`).
- **Toma de decisiones gerenciales desde el propio software:** el módulo **Informe de Gestión** transforma miles de lecturas en indicadores ejecutivos accionables (cumplimiento en rango `%`, disponibilidad de enlace IoT `%`, tasa de resolución de alertas y recomendaciones), exportables a PDF y CSV.
- **Seguridad por diseño y mínima superficie de exposición:** identidades no enumerables (`UUIDv4`), permisos RBAC verificados en servidor (web y API REST), aislamiento estricto por torres asignadas y protección CSRF/XSS/Clickjacking.
- **Portabilidad operativa y bajo costo:** opera en servidor compartido gratuito (PythonAnywhere con SQLite3) o en infraestructura local con MariaDB/MySQL mediante una única variable de entorno (`DB_ENGINE`).

#### Arquitectura Modular y Componentes Técnicos
El repositorio consta de **30 archivos Python** propios (`5,203` líneas de código, excluyendo migraciones) y **19 plantillas HTML** (`4,573` líneas) organizados en cuatro bloques desacoplados:

| Módulo / Componente | Responsabilidad Técnica | Artefactos Principales |
| :--- | :--- | :--- |
| **`AquaPlants/` (Núcleo y Configuración)** | Carga de entorno (`.env` con `python-dotenv`), `ALLOWED_HOSTS`, CORS/CSRF, cabeceras HTTP seguras, selección `DB_ENGINE`, `LOGGING` estructurado y logout protegido por `POST`. | `AquaPlants/settings.py`, `AquaPlants/urls.py` |
| **`telemetria/` (Dominio, API REST y CLI)** | Modelos UUIDv4 (`Invernadero`, `Instalacion`, `Planta`, `Sensor`, `Medicion`), reglas (`ReglaAlerta`, `AlertaGenerada`), ViewSets DRF aislados por rol/torre, comando `setup_roles` y comando `mantenimiento_sistema`. | `telemetria/models.py`, `telemetria/serializers.py`, `telemetria/views.py`, `telemetria/management/commands/*.py`, `telemetria/tests.py` |
| **`dashboard/` (Interfaz Web, Analítica y Reportes)** | Monitor por invernaderos, Panel en vivo (`Chart.js` cada 5 s), seguimiento agronómico de plantas, Centro de Alertas agrupado por torre, Historial (100 lecturas), CRUD Usuarios/Roles, middleware de expiración por inactividad (15 min), **Informe de Gestión** (HTML/PDF/CSV) y diseño responsive táctil para móviles. | `dashboard/views.py`, `dashboard/middleware.py`, `dashboard/analytics.py`, `dashboard/forms.py`, `dashboard/context_processors.py`, `dashboard/templates/dashboard/*.html` |
| **`simulador_iot.py` (`AquaBrain`)** | Cliente HTTP con autenticación Basic Auth (`iot_device`) que descubre dinámicamente invernaderos, torres activas (incluidas independientes), plantas activas y sensores vía API, enviando caminatas aleatorias, anomalías y fallos simulados de conexión. | `simulador_iot.py` |

#### Diseño Relacional, Normalización (3FN) y Optimización
- **Tercera Forma Normal (3FN):**
  - *1FN:* todos los atributos son atómicos; los sensores de cada torre o planta son filas independientes de `Sensor`, sin listas multivalor.
  - *2FN:* todas las entidades poseen clave primaria simple (`UUIDv4` en entidades principales; entero autoincremental interno en reglas/alertas), eliminando dependencias parciales.
  - *3FN:* los metadatos estáticos de variables (`unidad`, `min_val`, `max_val`, `hardware_default`) y especies (`dias_cosecha`) residen en los catálogos `SENSOR_CATALOGO` (12 variables) y `PLANTAS_CATALOGO` (15 especies) en `telemetria/models.py`, evitando redundancia transitiva en la tabla `Medicion`.
- **Optimización de Consultas:**
  - Índice compuesto `models.Index(fields=['sensor', '-timestamp'])` + `db_index=True` en `Medicion.timestamp`, acelerando la extracción de las últimas 20 lecturas por sensor en `/live/` y la consulta del estado más reciente en `/historial/`.
  - Uso sistemático de `select_related(...)`, `prefetch_related(...)` y agregaciones `Count(..., filter=Q(...))` en vistas, API REST e `Informe de Gestión` para eliminar el problema N+1.

- **Figura 1 (`capturas/01_login_aquaplants.png`):** Pantalla de autenticación en producción (`fabianvidal.pythonanywhere.com/dashboard/login/`), con diseño dividido, resumen informativo de la plataforma (telemetría continua, alertas e informes y acceso por roles) y formulario protegido con CSRF.
- **Figura 2 (`capturas/02_monitor_general_pc.png`):** Monitor general en producción mostrando `InvernaderoAlfa` e `InvernaderoBeta` con sus torres, estado agregado (`Crítico`/`Atención`), KPIs superiores y filtros rápidos.
- **Figura 3 (`capturas/09_vista_movil_responsive.png`):** Vista responsive real desde teléfono móvil (`357×760 px`), con barra superior de dos filas, KPIs en grilla de dos columnas y botones táctiles sin desborde horizontal.

---

### 2.2 (4.1.2.2) Funcionalidad, Características, Operaciones CRUD en la Nube e Informe de Gestión

La plataforma implementa de extremo a extremo todas las operaciones **CRUD (Crear, Consultar, Actualizar, Eliminar)** sobre base de datos en la nube (SQLite3 en PythonAnywhere), más la generación nativa de **Informes de Gestión**:

| Módulo Funcional | Operaciones CRUD / Capacidades Demostrables | Roles Autorizados |
| :--- | :--- | :--- |
| **Invernaderos** | **C:** Registrar nave/sector. **R:** Agrupación visual en Monitor. **U:** Editar nombre/sector/estado activo. **D:** Eliminar invernadero preservando sus torres como independientes (`SET_NULL`). | CRUD completo: `Administrador`. Lectura filtrada: `Encargado` y `Supervisor`. |
| **Instalaciones / Torres** | **C:** Crear torre con selección dinámica de sensores ambientales. **R:** Panel en vivo (tarjetas de sensores, gráfico `Chart.js`, tabla de lecturas, pestañas de Diagnóstico/Alertas/Reglas) e Historial (100 lecturas filtrables). **U:** Activar/desactivar sensores conservando historial. **D:** Baja en cascada controlada. | CRUD torres: `Administrador`. Lectura en vivo/historial: todos según torres asignadas. |
| **Plantas y Ciclo Agronómico** | **C:** Registrar planta con especie, etapa, fecha de siembra y sensores radiculares opcionales (descontando `dias_previos` en trasplantes avanzados). **R:** Diagnóstico por etapa fenológica, porcentaje de avance a cosecha y herencia de torre compartida si no usa sondas propias. **U/D:** Actualizar etapa/datos o eliminar planta. | CRUD plantas: `Administrador` y `Encargado de cultivo`. Lectura: `Supervisor`. |
| **Reglas y Centro de Alertas** | **C/U/D Reglas:** Definir límites mínimo (Alerta Azul) y máximo (Alerta Roja) con validación física. **R/U/D Alertas:** Auditoría agrupada por torre o cronológica, filtros por torre/estado/severidad/búsqueda, marcar individual o masivamente como leídas y eliminar registros. | Reglas y estado leída: `Administrador` y `Encargado`. Eliminar alertas: `Administrador`. |
| **Usuarios y Roles (RBAC)** | **C/R/U/D:** Crear cuentas, asignar rol (`Administrador`, `Encargado de cultivo`, `Supervisor`), definir estado activo y vincular exactamente qué torres puede ver u operar cada usuario. | Exclusivo `Administrador` / Superusuario (`_requiere_admin`). |
| **Informe de Gestión Integrado** | **Generación y Visualización Directa (`/dashboard/informe-gestion/`):** calcula KPIs de cumplimiento en rango, disponibilidad de enlace IoT, tasa de resolución de alertas y estado de cultivos; renderiza **2 gráficos Chart.js**, tablas por torre e invernadero, seguimiento de cosechas y recomendaciones; soporta filtros por período (`24h`, `7d`, `30d`, `todo`), invernadero o torre; **Imprimir / Guardar PDF** (`@media print` en formato gerencial claro) y **Exportar CSV UTF-8** (`/dashboard/informe-gestion/exportar-csv/`). | Todos los usuarios autenticados, filtrado estrictamente a sus torres autorizadas (HTTP `403` ante filtros ajenos). |
| **Ingesta IoT (`simulador_iot.py`)** | Sincronización automática de inventario vía API REST (`/api/invernaderos/`, `/api/instalaciones/`, `/api/plantas/`, `/api/sensores/`), envío autenticado de mediciones (`POST /api/mediciones/`), disparo de alertas en servidor y tolerancia ante desconexiones o eliminación en caliente (`HTTP 404` → re-sincronización). | Cuenta de servicio `iot_device` (`Dispositivo IoT`). |

#### Credenciales de Acceso para Evaluación Docente
Para facilitar la verificación directa de las operaciones CRUD, roles y generación del Informe de Gestión sobre el despliegue en la nube (`https://fabianvidal.pythonanywhere.com/`), se habilitó una cuenta exclusiva de evaluación (sin exponerla en la pantalla pública de login):

| Campo | Valor de Acceso |
| :--- | :--- |
| **URL de Acceso** | https://fabianvidal.pythonanywhere.com/dashboard/login/ |
| **Usuario** | `Armin` |
| **Contraseña** | `arminaqua` |
| **Rol Asignado** | `Administrador` (acceso total a Invernaderos, Torres, Plantas, Alertas, Informe de Gestión y Usuarios) |

*(Nota de seguridad: estas credenciales pertenecen al entorno de evaluación académica en curso y no se muestran en la interfaz pública; las nuevas cuentas creadas desde el panel exigen la política reforzada descrita en la sección 2.3).*

- **Figura 4 (`capturas/03_panel_en_vivo_torre.png`):** Panel en vivo de `TorreA1-(Alfa)` mostrando 4 tarjetas de sensores, gráfico en tiempo real de temperatura del agua y tabla de lecturas (`OK`/`Fallo`).
- **Figura 5 (`capturas/04_plantas_seguimiento.png`):** Control agronómico de plantas (`Lechuga-3` lista para cosechar al `100%`, `Lechuga-1` y `Lechuga-2` al `56%`) con recomendaciones automáticas por etapa.
- **Figura 6 (`capturas/05_centro_alertas_torres.png`):** Registro de alertas de `TorreA1-(Alfa)` evidenciando Alertas Rojas por exceso de caudal/CO₂ y Alerta Azul por caída de caudal.
- **Figura 7 (`capturas/06_informe_gestion_vista.png`):** Módulo **Informe de Gestión** generado directamente desde la plataforma en producción (`/dashboard/informe-gestion/`), con 6 KPIs ejecutivos, gráfico donut de salud de torres, gráfico de barras de incidencias y tabla por torre.
- **Figura 8 (`capturas/07_informe_gestion_pdf_csv.png`):** Vista previa de impresión / exportación a **PDF gerencial** directamente desde el software mediante hoja de estilo `@media print` (formato blanco limpio sin barras de navegación).
- **Figura 9 (`capturas/08_usuarios_y_roles_rbac.png`):** Módulo de Usuarios y Roles RBAC en producción con 7 cuentas activas (`Administrador`, `Superusuario`, `Dispositivo IoT`, `Encargado de cultivo` y `Supervisor`) y sus torres asignadas.
- **Figura 10 (`capturas/10_simulador_iot_consola.png`):** Consola ejecutando `simulador_iot.py` contra `https://fabianvidal.pythonanywhere.com` enviando lecturas `HTTP [201]`, disparando alertas rojas y reflejando fallos de enlace en el Panel en Vivo en tiempo real.

---

### 2.3 (4.1.2.3) Adherencia a Normativas, Estándares Vigentes y Claridad de Demostración

La solución aplica de forma verificable estándares vigentes de seguridad web, desarrollo Python/Django, diseño de bases de datos, API REST y accesibilidad:

| Normativa / Estándar | Criterio Aplicado en AquaPlants | Evidencia Verificable |
| :--- | :--- | :--- |
| **OWASP A01 — Broken Access Control / IDOR** | Identificadores `UUIDv4` en modelos expuestos (`Invernadero`, `Instalacion`, `Planta`, `Sensor`, `Medicion`); decoradores `@permission_required(..., raise_exception=True)`; verificación `_obtener_instalacion_autorizada()` en vistas web y en el Informe de Gestión; **aislamiento por `encargados` en los 5 ViewSets de `/api/`** (`_acceso_global_api()`). | `telemetria/models.py`, `telemetria/views.py`, `dashboard/views.py` |
| **OWASP A02 / A05 — Configuración Segura y Secretos** | Parametrización mediante `.env` (`python-dotenv`); lista blanca `ALLOWED_HOSTS` sin comodín `'*'`; `CORS_ALLOW_ALL_ORIGINS = False` con orígenes explícitos; aviso explícito de seguridad en `setup_roles` cuando `DEBUG=False` y falta `AQUA_IOT_PASSWORD`; almacenamiento de contraseñas con **PBKDF2-SHA256**. | `AquaPlants/settings.py`, `.env.example`, `setup_roles.py` |
| **OWASP — Autenticación, Contraseñas Robustas y Expiración por Inactividad** | **Política estricta en creación/cambio de clave (`UsuarioForm` + `AUTH_PASSWORD_VALIDATORS`):** mínimo **12 caracteres**, exigiendo mayúscula, minúscula, dígito numérico y símbolo especial, más validación contra contraseñas comunes o similares al usuario. **Cierre automático por inactividad de 15 minutos (`900 s`):** `SESSION_COOKIE_AGE = 900`, `SESSION_EXPIRE_AT_BROWSER_CLOSE = True` e `InactividadSesionMiddleware`, que desloguea automáticamente si transcurren 15 minutos sin actividad humana (el polling automático `/live/` no renueva la sesión). | `AquaPlants/settings.py`, `dashboard/forms.py`, `dashboard/middleware.py`, `login.html` |
| **OWASP — CSRF, Cabeceras HTTP y Cookies** | `CsrfViewMiddleware` activo; **cierre de sesión endurecido exclusivamente vía `POST` con `{% csrf_token %}`** (`cerrar_sesion()` bloquea cierre vía `GET`); `SECURE_CONTENT_TYPE_NOSNIFF = True`; `X_FRAME_OPTIONS = 'DENY'`; `SECURE_REFERRER_POLICY = 'same-origin'`; `SESSION_COOKIE_HTTPONLY = True`; `SameSite = 'Lax'`; soporte HTTPS por `.env` (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`). | `AquaPlants/settings.py`, `AquaPlants/urls.py`, `base.html` |
| **Validación Multicapa de Datos** | `MinValueValidator(Decimal('0.00'))` en BD; rechazo HTTP `400` en `MedicionSerializer` ante valores negativos o sensores/plantas/torres inactivas; validación física en `ReglaAlertaForm` (`pH 0–14`, porcentajes `0–100%`, fotoperiodo `0–24 h`, `mínimo < máximo`). | `telemetria/models.py`, `telemetria/serializers.py`, `dashboard/forms.py` |
| **Estándar Web, Regionalización y Accesibilidad (WCAG 2.1)** | `<html lang="es">`, `LANGUAGE_CODE = 'es-cl'`, zona horaria `America/Santiago`, enlace accesible *"Saltar al contenido principal"* (`visually-hidden-focusable`), atributos `aria-label`, `aria-current="page"`, foco visible (`:focus-visible`), `tabular-nums` en métricas y diseño responsive táctil (`>= 38–44 px` en móvil). | `AquaPlants/settings.py`, `base.html`, `dashboard/forms.py` |
| **Estándares de Ingeniería (PEP 8 / MVT / REST / Logging)** | Regla `.flake8` (`max-line-length = 120`, 0 infracciones de longitud en todo el proyecto); patrón MVT limpio; API REST semántica (`200`, `201`, `400`, `401/403`, `404`); `LOGGING` estructurado (`django.request`, `django.security`, `telemetria`, `dashboard`). | `.flake8`, `AquaPlants/settings.py`, `telemetria/`, `dashboard/` |

---

### 2.4 (4.1.4.4) Propuesta de Plan de Mantención Proactivo

Para garantizar la continuidad operativa, integridad de datos, seguridad y evolución controlada de **AquaPlants** en producción, se define un **Plan de Mantención Proactivo** estructurado en cuatro tipos de mantenimiento, con herramienta ejecutable propia (`python manage.py mantenimiento_sistema`), matriz de roles/recursos/frecuencias y hoja de ruta de escalabilidad.

#### Soporte Técnico Implementado en el Repositorio
El comando `telemetria/management/commands/mantenimiento_sistema.py` automatiza tres rutinas operativas listas para consola local, PythonAnywhere (Scheduled Tasks) o CI:
1. **`--diagnostico`:** ejecuta `PRAGMA integrity_check` en SQLite, verifica presencia de los 4 grupos RBAC, detecta sensores activos sin regla de alerta y contabiliza mediciones antiguas sobre el umbral configurable (`--dias`, por defecto 90).
2. **`--respaldar-json <ruta>`:** genera exportación portable UTF-8 (`dumpdata`) de `telemetria`, `auth.user` y `auth.group` para respaldo lógico independiente del motor de base de datos.
3. **`--purgar-mediciones --dias 90 [--confirmar]`:** simula (`dry-run` por defecto) y depura mediciones antiguas con conexión exitosa, **protegiendo automáticamente las mediciones vinculadas a alertas (`AlertaGenerada`) y los fallos de enlace (`estado_conexion=False`)** para conservar trazabilidad de auditoría.

#### Matriz Operativa de Mantención (Tipos, Frecuencias, Roles, Recursos y Herramientas)

| Tipo de Mantención | Actividades Concretas | Frecuencia | Rol Responsable | Herramientas y Recursos |
| :--- | :--- | :--- | :--- | :--- |
| **Preventiva** | • Ejecutar `mantenimiento_sistema --diagnostico`.<br>• Verificar espacio en disco y cuota de almacenamiento SQLite en PythonAnywhere.<br>• Revisar logs (`django.request` / `django.security`).<br>• Generar respaldo JSON + copia de `db.sqlite3`.<br>• Ejecutar `pip list --outdated` y revisar avisos CVE de Django/DRF. | Semanal (diagnóstico/respaldo)<br>Mensual (revisión paquetes) | Administrador de Sistema / Infraestructura | `mantenimiento_sistema`, `dumpdata`, Consola Bash PythonAnywhere, `pip`, GitHub |
| **Preventiva (Retención)** | • Simular y ejecutar purga de telemetría rutinaria mayor a 90 días (`--purgar-mediciones --dias 90 --confirmar`) conservando alertas y fallos.<br>• Ejecutar `VACUUM` en SQLite tras purgas grandes. | Trimestral | Administrador de BD / Backend | `mantenimiento_sistema`, SQLite CLI / MariaDB |
| **Correctiva** | • Reproducir incidente en entorno local con DB de pruebas.<br>• Diagnosticar con `LOGGING`, `manage.py check` y trazas.<br>• Aplicar corrección en rama/commit aislado, agregar prueba de regresión en `telemetria/tests.py`, ejecutar las 52+ pruebas y desplegar (`git pull` + `Reload` o `git revert` ante fallo). | Por evento (según SLA) | Desarrollador Backend / Frontend + QA | Git/GitHub, `manage.py test`, `LOGGING` Django, DevTools |
| **Adaptativa** | • Actualizar versiones menores de seguridad (`Django>=4.2,<6.0`, `djangorestframework`, `requests`).<br>• Ajustar variables `.env` (`ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `SECURE_SSL_REDIRECT`, rotación de `SECRET_KEY` y `AQUA_IOT_PASSWORD`).<br>• Adaptar catálogos (`SENSOR_CATALOGO`, `PLANTAS_CATALOGO`) ante nuevas sondas o especies. | Semestral o ante cambio de hardware/entorno | Desarrollador Full-Stack + Encargado Agronómico | `requirements.txt`, `.env`, `setup_roles`, `makemigrations` / `migrate` |
| **Evolutiva (Escalabilidad)** | • **Fase 1 (Mediano plazo):** migrar persistencia en la nube a **MariaDB/PostgreSQL** activando `DB_ENGINE=mysql` (sin reescribir ORM).<br>• **Fase 2:** reemplazar polling HTTP de 5 s en `/live/` por **WebSockets (`Django Channels`)** para reducir latencia y peticiones.<br>• **Fase 3:** incorporar **Broker MQTT (Mosquitto)** + worker de ingesta para soportar cientos de nodos ESP32 en campo con bajo consumo. | Anual / por crecimiento de torres (> 20 torres simultáneas) | Arquitecto de Software / Equipo Dev | Django Channels, Redis, Mosquitto MQTT, MariaDB/PostgreSQL |

#### Acuerdos de Nivel de Servicio (SLA) y Plan de Recuperación

| Severidad | Definición del Incidente | Tiempo Objetivo de Respuesta | Tiempo Objetivo de Resolución | Acción de Contingencia |
| :---: | :--- | :---: | :---: | :--- |
| **P1 — Crítica** | Caída total del servicio web, imposibilidad de login o pérdida de ingesta IoT en todas las torres. | $\le 30$ min | $\le 4$ horas | Rollback al último commit estable en Git (`git checkout`/`git revert`), restauración de último respaldo `db.sqlite3`/JSON y `Reload` en PythonAnywhere. |
| **P2 — Alta** | Fallo de disparo de alertas, error en cálculo del Informe de Gestión o fallo de acceso RBAC en un módulo. | $\le 2$ horas | $\le 24$ horas | Parche hotfix verificado con suite de pruebas, push a `master` y actualización en nube. |
| **P3 — Media / Baja** | Desajuste visual menor, mejora de filtro o actualización rutinaria de texto/catálogo. | $\le 24$ horas | Siguiente ventana semanal | Incorporación en backlog del siguiente sprint de mantenimiento preventivo. |

#### Definición de Recursos y Roles de Sostenibilidad
- **Administrador de Infraestructura / Operación:** gestión de cuenta PythonAnywhere, archivo `.env`, respaldos semanales, monitoreo de cuota y ejecución de `mantenimiento_sistema`.
- **Desarrollador Mantenedor (Backend/Frontend):** parches de seguridad Django/DRF, optimización de consultas/índices, actualización de `Chart.js`/`Bootstrap` y mantenimiento evolutivo.
- **Responsable de QA y Pruebas:** ejecución periódica de `python manage.py test telemetria -v 2`, validación de regresiones, revisión de estilo PEP 8 (`.flake8`) y auditoría de permisos RBAC.
- **Encargado de Cultivo / Operador Agronómico:** calibración periódica de sondas físicas (pH, caudal), ajuste de umbrales en `ReglaAlerta` y validación de recomendaciones por etapa fenológica.

---

### 2.5 (4.1.3.5) Confección de la Presentación Final

La presentación final está diseñada para ser expuesta en **máximo 10 minutos**, manteniendo coherencia visual con la interfaz botánica oscura/esmeralda de AquaPlants y conectando de forma explícita **Diagnóstico → Plan de Mejora → Diseño → Demostración en Vivo → Resultados → Mantención**:

| Diapositiva | Título | Contenido Clave y Apoyo Visual | Tiempo |
| :---: | :--- | :--- | :---: |
| **1** | **Portada** | Nombre del proyecto (**AquaPlants**), subtítulo técnico, integrantes (**Fabian Vidal · Pablo Cabezas**), carrera/asignatura y URL de producción (`fabianvidal.pythonanywhere.com`). | 0:20 |
| **2** | **Diagnóstico y Problemática** | Riesgos operativos en hidroponía vertical (desviaciones rápidas de pH/caudal/temperatura, falsas alarmas por desconexión, falta de control de acceso por rol y ausencia de reportes consolidados). | 0:50 |
| **3** | **Plan de Mejora y Propuesta de Valor** | Solución en 3 niveles (`Invernadero → Torre → Planta`), alertas bipolares inteligentes, RBAC estricto, Informe de Gestión integrado y Plan de Mantención proactivo. | 0:50 |
| **4** | **Diseño Técnico y Arquitectura** | Diagrama de arquitectura (`AquaBrain IoT → API REST DRF → Lógica RBAC/Alertas → Dashboard + SQLite/MariaDB`), normalización 3FN, UUIDv4, índice `(sensor, -timestamp)` y normas OWASP/WCAG. *(Apoyo: Capturas 01 y 08)*. | 1:15 |
| **5** | **Demostración en Vivo (Nube)** | Recorrido práctico en `https://fabianvidal.pythonanywhere.com/`: CRUD completo (crear/editar/consultar/eliminar) + simulador IoT activo + generación/visualización/exportación del **Informe de Gestión** + vista móvil. *(Apoyo: Capturas 02–07, 09–10 como respaldo)*. | 4:30 |
| **6** | **Resultados Cuantificables** | Tabla y gráficos comparativos reales: **52/52 pruebas OK (`46.714 s`)**, **0 errores de estilo/migración**, latencias medidas en SQLite (`9.94 ms` en `/live/`, `18.47 ms` en Informe de Gestión con 300 lecturas). | 1:00 |
| **7** | **Plan de Mantención y Escalabilidad** | Matriz de mantención (preventiva, correctiva, adaptativa, evolutiva), comando `mantenimiento_sistema`, SLAs (`P1–P3`) y ruta a MariaDB/WebSockets/MQTT. | 0:50 |
| **8** | **Cierre y Preguntas** | Conclusiones de impacto y disponibilidad para preguntas técnicas sobre arquitectura y decisiones de código. | 0:25 |

---

### 2.6 (4.1.3.6) Presentación de Resultados Cuantificables

Todos los resultados presentados corresponden a ejecuciones reales verificadas sobre la versión final del repositorio (**14 de diciembre de 2026**, SQLite3 en Python 3.11 / Django 5.2):

#### Resumen Cuantitativo de Calidad, Cobertura Funcional y Cumplimiento

| Indicador Medido | Resultado Obtenido | Criterio de Validación | Estado |
| :--- | :---: | :--- | :---: |
| **Suite de pruebas automatizadas (`telemetria/tests.py`)** | **54 / 54 OK (`100%`)** | 0 fallos, 0 errores (`Ran 54 tests in 49.933s`) | Cumplido |
| **Verificación de migraciones (`makemigrations --check`)** | **0 pendientes** | `No changes detected` sobre `0001`–`0007` | Cumplido |
| **Chequeo de integridad Django (`manage.py check`)** | **0 incidencias** | `System check identified no issues (0 silenced)` | Cumplido |
| **Verificación de longitud de línea PEP 8 (`.flake8 <= 120`)** | **0 infracciones** | `LINE_LEN_ISSUES: []` en 30 archivos `.py` (`5,203` líneas) | Cumplido |
| **Diagnóstico de BD (`mantenimiento_sistema --diagnostico`)** | **`integridad_bd: ok`** | `PRAGMA integrity_check` verificado en SQLite | Cumplido |
| **Tamaño funcional del sistema** | **30 módulos `.py` · 19 plantillas `.html`** | `5,203` líneas Python + `4,573` líneas HTML/CSS/JS | Verificado |

#### Desglose de la Suite de Pruebas por Categoría (54 Casos Automatizados)

| Categoría / Clase de Prueba | Casos | Alcance Validado | Resultado |
| :--- | :---: | :--- | :---: |
| `ModelosTelemetriaTestCase` | 3 | Integridad referencial en cascada, `MinValueValidator`, formato técnico sin emojis | 3 / 3 OK |
| `SeguridadYPermisosRBACTestCase` | 4 | Bloqueo `403` a Supervisor, acceso Admin, redirección anónima `302`, login CSRF | 4 / 4 OK |
| `APITelemetriaSeguridadTestCase` | 4 | Rechazo anónimo `401/403`, ingesta `iot_device` (`201`), rechazo sensor inactivo y negativo (`400`) | 4 / 4 OK |
| `ReglasDeAlertaTestCase` | 4 | Alerta Roja (> máx), Alerta Azul (< mín), rango óptimo sin alerta, supresión ante `estado_conexion=False` | 4 / 4 OK |
| `FormulariosDashboardTestCase` | 4 | Validación porcentajes `0–100%`, pH `0–14`, `mín < máx` y selección dinámica de sensores | 4 / 4 OK |
| `SeguridadPunto6TestCase` | 4 | `ALLOWED_HOSTS` sin `'*'`, CORS restrictivo, idempotencia de `setup_roles` y RBAC de 4 roles | 4 / 4 OK |
| `DashboardLiveTelemetriaTestCase` | 5 | SQLite por defecto, últimas 20 lecturas cronológicas en `/live/`, última com., filtro historial y carga de 300 lecturas (`< 2 s`) | 5 / 5 OK |
| `UsuariosYAsignacionTestCase` | 4 | Creación de usuarios, política de claves >= 12 caracteres con símbolos, timeout 15 min y aislamiento por torre | 4 / 4 OK |
| `PlantasYAnaliticaTestCase` | 6 | Sensores propios/heredados, ciclo/cosecha, descuento `dias_previos` en trasplante, orden por severidad, rangos por etapa | 6 / 6 OK |
| `AlertasCentroTestCase` | 3 | Filtros (`estado`, `severidad`, `q`), marcado de lectura y agrupación por torre | 3 / 3 OK |
| `InvernaderosMonitorTestCase` | 2 | Creación/agrupación de invernaderos en Monitor y bloqueo a Encargado | 2 / 2 OK |
| `SimuladorAdaptativoTestCase` | 3 | Rechazo de planta inactiva (`400`), filtrado dinámico en `simulador_iot.py` y re-sincronización ante `404` | 3 / 3 OK |
| `InformeGestionYSeguridadFinalTestCase` *(Nuevo ES4)* | 4 | Renderizado/RBAC del Informe de Gestión (`403` torre ajena), CSV UTF-8, aislamiento `/api/` y logout `POST` | 4 / 4 OK |
| `MantenimientoYValidacionIntegralTestCase` *(Nuevo ES4)* | 4 | Bloqueo total de Supervisor en edición/borrado + `404`, cabeceras HTTP, `mantenimiento_sistema` y rendimiento de informe | 4 / 4 OK |
| **Total Global** | **54** | **Cobertura integral de lógica, seguridad, API, sesiones, informes y mantención** | **54 / 54 OK** |

#### Métricas Reales de Rendimiento en SQLite3 (Carga Controlada de 300 Mediciones)

| Endpoint Evaluado | Operación Ejecutada | Tiempo Medido | Umbral Objetivo |
| :--- | :--- | :---: | :---: |
| `/dashboard/` (Monitor general) | Carga inicial con agrupación por invernadero y compilación de plantilla | **257.22 ms** | $< 2,000\text{ ms}$ |
| `/dashboard/instalacion/<id>/historial/` | Estados actuales por sensor + últimas 100 lecturas (`select_related`) | **26.76 ms** | $< 2,000\text{ ms}$ |
| `/dashboard/informe-gestion/?periodo=30d` | Agregación KPIs, tablas de torres/cultivos y series de gráficos (300 lect.) | **18.47 ms** | $< 1,500\text{ ms}$ |
| `/dashboard/instalacion/<id>/live/` | Consulta indexada `(sensor, -timestamp)` de últimas 20 lecturas + analítica | **9.94 ms** | $< 500\text{ ms}$ |
| `/dashboard/informe-gestion/exportar-csv/` | Generación y streaming de archivo CSV UTF-8 con BOM | **7.17 ms** | $< 1,000\text{ ms}$ |

---

### 2.7 (4.1.3.7) Estrategia de Exposición Oral, Demo en 10 Minutos y Contingencia Técnica

#### Guion Estructurado de Exposición Oral (10:00 Minutos Máximo)
1. **0:00 – 1:10 | Diagnóstico y Propuesta de Valor *(Pablo / Fabian)*:** presentar la problemática del cultivo hidropónico (variaciones críticas sin alerta y falta de trazabilidad por roles) y cómo AquaPlants la resuelve en tres niveles (`Invernadero → Torre → Planta`).
2. **1:10 – 2:30 | Arquitectura, Normativas y Estándares:** explicar brevemente el desacople entre `telemetria` (API REST + reglas), `dashboard` (MVT + Chart.js + Informe) y `AquaBrain` (`simulador_iot.py`), destacando UUIDv4, 3FN, RBAC en servidor y endurecimiento OWASP/CSRF.
3. **2:30 – 7:00 | Demostración Funcional en Vivo en PythonAnywhere (`fabianvidal.pythonanywhere.com`) — Bloque Obligatorio:**
   - **Login y Monitor (0:45):** ingresar con usuario Administrador, mostrar agrupación por invernaderos y vista rápida del diseño responsive.
   - **CRUD en la Nube (2:00):**
     - **Crear (C):** crear o añadir una planta de prueba (ej. `Demo-01` en una torre) o una nueva torre/regla en la nube.
     - **Consultar (R):** abrir el Panel en Vivo mientras corre `simulador_iot.py`, mostrando actualización automática cada 5 s y Centro de Alertas.
     - **Actualizar (U):** editar la etapa de la planta o marcar alertas como leídas / ajustar regla.
     - **Eliminar (D):** eliminar el registro de prueba creado para demostrar persistencia y limpieza en la nube.
   - **Informe de Gestión Directo desde el Software (1:15):** abrir pestaña **Informe** (`/dashboard/informe-gestion/`), filtrar por período/invernadero, explicar KPIs y gráficos Chart.js, presionar **Exportar CSV** y mostrar **Imprimir / PDF** (resaltando la hoja gerencial).
   - **Control de Roles (0:30):** mostrar brevemente Usuarios y Roles o sesión de Supervisor (solo lectura).
4. **7:00 – 8:30 | Resultados Cuantificables:** exponer las **54/54 pruebas OK**, latencias reales bajo 30 ms en endpoints críticos y cero observaciones de configuración/estilo.
5. **8:30 – 9:40 | Plan de Mantención Proactivo:** mostrar el comando `mantenimiento_sistema`, la matriz preventiva/correctiva/adaptativa/evolutiva, SLAs y ruta de escalabilidad.
6. **9:40 – 10:00 | Cierre:** resumen de impacto y apertura a preguntas del evaluador.

#### Protocolo Obligatorio de Condiciones Técnicas y Plan de Contingencia
Dado que el funcionamiento del software en clases es requisito habilitante para evaluar el informe:
1. **Verificación previa (1 hora antes):** confirmar en `https://fabianvidal.pythonanywhere.com/` estado HTTP 200, saldo de vigencia de la app en la pestaña **Web** de PythonAnywhere (botón *Run until 3 months from today* activo) y comprobar acceso de escritura CRUD.
2. **Conectividad y restricciones de firewall institucional:** la web corre sobre puerto estándar **HTTPS (443)** evitando bloqueos de puertos no convencionales (como 3306 o 8000 en la nube). En caso de restricciones de la red del instituto sobre PythonAnywhere o GitHub, se dispondrá de **hotspot móvil 4G/5G** listo para conmutación inmediata.
3. **Plan de contingencia técnica (Plan B):** contar en el notebook con el entorno portable incluido en el repositorio (`python311\python.exe manage.py runserver --insecure` + `db.sqlite3` precargada con datos realistas y `simulador_iot.py` local) para ejecutar exactamente las mismas operaciones CRUD e Informe de Gestión sin pérdida de continuidad si ocurriera una caída externa de internet.

---

### 2.8 (4.1.3.8) Defensa Técnica del Trabajo y Estructura del Proyecto

Banco de preguntas críticas y respuestas fundamentadas en la implementación real del código:

1. **¿Por qué separaron el proyecto en `AquaPlants/`, `telemetria/` y `dashboard/` en vez de una sola app?**  
   *Respuesta:* Responde al principio de separación de responsabilidades. `AquaPlants/` concentra configuración, seguridad global y enrutamiento raíz; `telemetria/` encapsula el modelo de dominio, validaciones de integridad, reglas de alerta, API REST para nodos IoT y comandos CLI (`setup_roles`, `mantenimiento_sistema`); `dashboard/` implementa exclusivamente la capa web MVT, analítica agronómica (`analytics.py`), formularios e Informe de Gestión. Esto permite que un dispositivo IoT consuma `/api/` sin acoplarse a plantillas ni vistas HTML.
2. **¿Por qué usar `UUIDv4` como clave primaria en las entidades principales y enteros en reglas/alertas?**  
   *Respuesta:* `Invernadero`, `Instalacion`, `Planta`, `Sensor` y `Medicion` se exponen en URLs y endpoints REST (`/dashboard/instalacion/<uuid>/`, `/api/sensores/<uuid>/`). El `UUIDv4` neutraliza la enumeración horizontal (IDOR) e impide inferir volumen de clientes o tasa de muestreo. Las reglas y alertas internas mantienen clave entera por simplicidad de indexación interna, pero todas sus vistas están protegidas además por `@permission_required` y `_obtener_instalacion_autorizada()`.
3. **¿Cómo aseguran en servidor que un Supervisor o Encargado no altere datos ni vea torres ajenas?**  
   *Respuesta:* Ocultar botones en HTML es solo cortesía visual. En el backend web cada vista de escritura exige `@permission_required(..., raise_exception=True)` y todas las vistas filtran por `_instalaciones_autorizadas(request.user)` / `_obtener_instalacion_autorizada()`. En la API REST (`/api/`), además de `IsAuthenticated` y `DjangoModelPermissions`, `get_queryset()` aplica `_acceso_global_api()` restringiendo a usuarios humanos no administradores exclusivamente a sus torres vinculadas por `encargados`.
4. **¿Qué ocurre si un sensor físico sufre un corte de cable o caída de comunicación?**  
   *Respuesta:* El nodo envía `estado_conexion = False` y valor `0.00`. En `MedicionViewSet.perform_create()`, la lectura se persiste para registrar la falla en el historial y en la métrica de disponibilidad del Informe de Gestión, pero se omite la evaluación de `ReglaAlerta`, evitando falsas alarmas críticas (verificado por `test_fallo_conexion_no_genera_alerta_falsa`).
5. **¿Por qué seleccionaron SQLite3 por defecto si también soportan MariaDB/MySQL?**  
   *Respuesta:* Para garantizar portabilidad total y despliegue en la capa gratuita de PythonAnywhere sin depender de servidores de base de datos externos, manteniendo la conmutabilidad inmediata mediante `DB_ENGINE=mysql` en `.env` para laboratorios locales o crecimiento futuro. El índice compuesto `(sensor, -timestamp)` permite responder consultas en vivo e historial en menos de `30 ms` sobre SQLite con 300+ registros.
6. **¿Por qué eligieron `logout` exclusivo por `POST` y qué cabeceras OWASP implementaron?**  
   *Respuesta:* El logout por `GET` permite cierres de sesión involuntarios mediante enlaces o imágenes maliciosas (CSRF). En `AquaPlants/urls.py` y `base.html` se exige `POST` con `{% csrf_token %}`. Adicionalmente, `settings.py` impone `X_FRAME_OPTIONS='DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, `SECURE_REFERRER_POLICY='same-origin'`, `SESSION_COOKIE_HTTPONLY=True`, `SameSite='Lax'` y flags HTTPS configurables por `.env`.
7. **¿Cómo calculan las recomendaciones agronómicas y la fecha de cosecha cuando se trasplanta una planta ya iniciada?**  
   *Respuesta:* `dashboard/analytics.py` adapta los rangos ideales según la etapa fenológica (`RANGOS_POR_ETAPA`) y restringe humedad en ventana pre-cosecha (`<= 7 días`). Cuando se registra una planta trasplantada en una etapa avanzada, `PlantaForm.save()` calcula `dias_previos` proporcional al ciclo de la especie (`PLANTAS_CATALOGO`), sumándolo a los días reales en torre para estimar la fecha de cosecha sin esperar el ciclo desde cero.
8. **¿Cómo evitan que la tabla `Medicion` crezca indefinidamente en PythonAnywhere sin perder auditoría?**  
   *Respuesta:* A través del comando `mantenimiento_sistema --purgar-mediciones --dias 90 --confirmar`, que aplica retención controlada eliminando mediciones antiguas normales mientras conserva intactas aquellas asociadas a `AlertaGenerada` o fallos de conexión, complementado con respaldos JSON (`--respaldar-json`) y la ruta evolutiva hacia MariaDB/PostgreSQL.
9. **¿Por qué usar HTTP polling cada 5 segundos y API REST en vez de WebSockets y MQTT desde el día 1?**  
   *Respuesta:* La capa gratuita WSGI de PythonAnywhere no soporta procesos daemon ASGI permanentes ni brokers MQTT dedicados. Usar REST HTTP + polling cada 5 s garantizó operación 100% estable en la nube con latencias medidas de `9.94 ms`, dejando documentada la migración hacia `Django Channels` y `Mosquitto` dentro del Plan de Mantención Evolutiva cuando escale la infraestructura.

---

## 3. Conclusiones

**AquaPlants** cumple de manera integral con los requisitos funcionales, no funcionales, normativos, de mantención y de exposición establecidos para la **Evaluación 4**. La solución no solo monitorea y alerta en tiempo real el comportamiento de invernaderos, torres y plantas individuales tanto en escritorio como en dispositivos móviles, sino que incorpora la **generación y visualización directa de Informes de Gestión** (con KPIs agronómicos, gráficos Chart.js, vista imprimible en PDF y exportación CSV UTF-8) operando sobre base de datos en la nube en PythonAnywhere.

En el plano técnico y normativo, el endurecimiento aplicado en esta etapa cerró brechas clave mediante aislamiento por torres asignadas en toda la API REST, política de contraseñas robustas (>= 12 caracteres con mayúscula, minúscula, número y símbolo), expiración automática de sesión a los 15 minutos de inactividad, cierre de sesión protegido contra CSRF, cabeceras HTTP seguras, regionalización en español, logging estructurado y mejoras de accesibilidad web. Asimismo, el **Plan de Mantención Proactivo** queda respaldado no solo documentalmente en matrices, roles, frecuencias y SLAs, sino mediante la herramienta ejecutable `mantenimiento_sistema` verificada automáticamente. La ejecución completa sobre la versión final arrojó **54 de 54 pruebas aprobadas (`49.933 s`)**, **0 errores de configuración o migración** y tiempos de respuesta por debajo de **27 ms** en los endpoints críticos de consulta y reporte, consolidando un producto listo para operar, mantenerse y defenderse con solvencia técnica.

---

## 4. Bibliografía

- Django Software Foundation. (2025). *Django 5.2 Documentation: Security, Deployment Checklist, Authentication, Logging and Custom Management Commands*. https://docs.djangoproject.com/
- Encode OSS Ltd. (2025). *Django REST Framework Documentation: ViewSets, Permissions and Serializers*. https://www.django-rest-framework.org/
- OWASP Foundation. (2021–2025). *OWASP Top 10 Web Application Security Risks & Cross-Site Request Forgery (CSRF) Prevention Cheat Sheet*. https://owasp.org/
- W3C Web Accessibility Initiative (WAI). (2023). *Web Content Accessibility Guidelines (WCAG) 2.1*. https://www.w3.org/TR/WCAG21/
- Python Software Foundation. *PEP 8 — Style Guide for Python Code*. https://peps.python.org/pep-0008/
- Chart.js Contributors. *Chart.js v4 Documentation*. https://www.chartjs.org/docs/latest/
- Bootstrap Team. *Bootstrap 5.3 Documentation*. https://getbootstrap.com/docs/5.3/

---

## 5. Anexos

### Anexo A. Comandos de Reproducción Local y Sincronización en PythonAnywhere

**Ejecución Local (Entorno Portable `python311/`):**
```cmd
git clone https://github.com/FabianIVF/AquaPlants.git
cd AquaPlants
python311\python.exe manage.py migrate
python311\python.exe manage.py setup_roles
python311\python.exe manage.py test telemetria -v 2
python311\python.exe manage.py runserver --insecure
```

**Sincronización en PythonAnywhere (`~/AquaPlants`):**
```bash
cd ~/AquaPlants
workon aquaplants-venv
git pull origin master
python manage.py migrate
python manage.py setup_roles
python manage.py collectstatic --noinput
python manage.py mantenimiento_sistema --diagnostico
# Luego presionar botón verde "Reload" en la pestaña Web.
```

### Anexo B. Salida Verificada de la Suite de Pruebas (`54/54 OK`)

Ejecución real sobre SQLite3 en Python 3.11 / Django 5.2.17 posterior al último cambio técnico:
```text
Found 54 test(s).
...
Ran 54 tests in 49.933s

OK
System check identified no issues (0 silenced).
LINE_LEN_ISSUES: []
```
*(Incluye cobertura de modelos, RBAC web, API REST aislada, política de contraseñas >= 12 caracteres, timeout de 15 min por inactividad, reglas Roja/Azul, supresión de fallos de conexión, formularios, plantas/etapas, centro de alertas, invernaderos, simulador adaptativo, Informe de Gestión HTML/CSV, logout CSRF, cabeceras HTTP y comando `mantenimiento_sistema`).*

### Anexo C. Catálogo de Evidencia Gráfica Incluida

| Figura | Archivo en `capturas/` | Evidencia Demostrada |
| :---: | :--- | :--- |
| Fig. 1 | `01_login_aquaplants.png` | Pantalla de acceso en producción con protección CSRF |
| Fig. 2 | `02_monitor_general_pc.png` | Monitor general con invernaderos, torres y KPIs |
| Fig. 3 | `09_vista_movil_responsive.png` | Navegación responsive y táctil en teléfono real |
| Fig. 4 | `03_panel_en_vivo_torre.png` | Panel en vivo con tarjetas de sensores, Chart.js y lecturas |
| Fig. 5 | `04_plantas_seguimiento.png` | Seguimiento agronómico por etapa y estimación de cosecha |
| Fig. 6 | `05_centro_alertas_torres.png` | Centro de Alertas agrupado con Alertas Rojas y Azules |
| Fig. 7 | `06_informe_gestion_vista.png` | Informe de Gestión generado directamente desde el software |
| Fig. 8 | `07_informe_gestion_pdf_csv.png` | Exportación/impresión a PDF gerencial desde el navegador |
| Fig. 9 | `08_usuarios_y_roles_rbac.png` | Control de usuarios RBAC y asignación granular de torres |
| Fig. 10 | `10_simulador_iot_consola.png` | Simulador `simulador_iot.py` enviando lecturas en vivo a la nube |
