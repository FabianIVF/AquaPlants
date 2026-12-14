# INFORME FINAL — EVALUACIÓN 4 (UNIDAD 4 SUMATIVA)
## Proyecto Integrado: AquaPlants — Plataforma IoT de Telemetría y Gestión de Cultivos Hidropónicos

---

## Portada

| Campo | Detalle |
| :--- | :--- |
| **Institución** | Instituto Profesional INACAP |
| **Carrera** | Ingeniería en Informática |
| **Evaluación** | Evaluación 4 — Unidad 4 (Sumativa): Entrega Final, Plan de Mantención y Defensa |
| **Nombre del Proyecto** | **AquaPlants** — Plataforma IoT de Telemetría y Gestión de Cultivos Hidropónicos |
| **Integrantes del Grupo** | Fabian Vidal · Pablo Cabezas |
| **Repositorio Oficial** | https://github.com/FabianIVF/AquaPlants (`rama master`) |
| **Despliegue en la Nube** | https://fabianvidal.pythonanywhere.com/ |
| **Fecha de Entrega** | 14 de diciembre de 2026 |

---

## Índice

1. [Introducción](#1-introducción)
2. [Desarrollo de Indicadores de la Rúbrica de Evaluación](#2-desarrollo-de-indicadores-de-la-rúbrica-de-evaluación)
   - [2.1 (4.1.1.1) Documentación Final, Propuesta de Valor y Especificaciones Técnicas](#21-4111-documentación-final-propuesta-de-valor-y-especificaciones-técnicas)
   - [2.2 (4.1.2.2) Funcionalidad, Características, Operaciones CRUD en la Nube e Informe de Gestión](#22-4122-funcionalidad-características-operaciones-crud-en-la-nube-e-informe-de-gestión)
   - [2.3 (4.1.2.3) Adherencia a Normativas, Estándares Vigentes y Claridad de Demostración](#23-4123-adherencia-a-normativas-estándares-vigentes-y-claridad-de-demostración)
   - [2.4 (4.1.4.4) Propuesta de Plan de Mantención Proactivo](#24-4144-propuesta-de-plan-de-mantención-proactivo)
   - [2.5 (4.1.3.5) Confección de la Presentación Final](#25-4135-confección-de-la-presentación-final)
   - [2.6 (4.1.3.6) Presentación de Resultados Cuantificables](#26-4136-presentación-de-resultados-cuantificables)
   - [2.7 (4.1.3.7) Estrategia de Exposición Oral y Condiciones Técnicas](#27-4137-estrategia-de-exposición-oral-y-condiciones-técnicas)
   - [2.8 (4.1.3.8) Defensa Técnica del Trabajo y Estructura del Proyecto](#28-4138-defensa-técnica-del-trabajo-y-estructura-del-proyecto)
3. [Conclusiones](#3-conclusiones)
4. [Bibliografía](#4-bibliografía)
5. [Anexos](#5-anexos)

---

## 1. Introducción

La agricultura urbana y los cultivos hidropónicos verticales requieren mantener variables físicas y químicas dentro de márgenes estrechos (temperatura de la solución nutritiva, temperatura ambiental, humedad relativa, acidez o pH, caudal de bombeo, nivel del estanque, concentración de $\text{CO}_2$ y fotoperiodo). Cuando una bomba falla o el pH deriva fuera de rango sin detección temprana, un lote completo puede deteriorarse en horas. A ello se suma la necesidad operativa de separar responsabilidades entre administradores, encargados de cultivo, supervisores y nodos de telemetría.

**AquaPlants** resuelve esta necesidad mediante una plataforma web y API REST desarrollada en **Python**, **Django 5** y **Django REST Framework (DRF)**, con visualización en tiempo real sobre **Chart.js** y persistencia conmutable entre **SQLite3** (habilitada por defecto para portabilidad y despliegue en PythonAnywhere) y **MariaDB/MySQL** (entorno local). El sistema organiza la operación en tres niveles jerárquicos (**Invernaderos → Torres/Instalaciones → Plantas**), supervisa lecturas continuas mediante reglas bipolares de alerta (**Alerta Roja** por exceso y **Alerta Azul** por caída), suprime falsas alarmas ante desconexiones físicas (`estado_conexion = False`) y aplica control de acceso estricto basado en roles (RBAC) con aislamiento por instalaciones asignadas.

El presente documento consolida la evolución completa del proyecto desde su diseño e implementación base hasta su versión final de cierre, incorporando las mejoras normativas y de seguridad, la generación integrada de **Informes de Gestión**, el **Plan de Mantención** a mediano y largo plazo, la validación cuantitativa de pruebas y rendimiento, y la guía de exposición y defensa técnica.

---

## 2. Desarrollo de Indicadores de la Rúbrica de Evaluación

### 2.1 (4.1.1.1) Documentación Final, Propuesta de Valor y Especificaciones Técnicas

#### Propuesta de Valor e Impacto Operativo
- **Visibilidad unificada en tres niveles:** permite pasar en segundos desde el estado agregado de cada invernadero hasta el detalle de una torre vertical y el ciclo fenológico de cada planta individual (germinación, vegetativo, floración y cosecha).
- **Prevención de pérdidas y falsas alarmas:** las reglas bipolares detectan desviaciones críticas antes de dañar el cultivo, mientras que el filtrado de lecturas con `estado_conexion = False` evita falsas alertas de pH `0.00` o temperatura nula cuando se desconecta una sonda.
- **Trazabilidad y control operativo sin fricción:** cada usuario accede únicamente a las torres asignadas y con los permisos mínimos requeridos por su rol, tanto en la interfaz web como en la API REST.
- **Portabilidad y bajo costo de despliegue:** la arquitectura conmutable por variable de entorno (`DB_ENGINE`) permite operar sin infraestructura de servidor adicional en PythonAnywhere (`sqlite`) o escalar a `mysql`/MariaDB local sin reescribir código.

#### Arquitectura Lógica y Módulos del Sistema

| Componente | Responsabilidad Técnica | Archivos Clave |
| :--- | :--- | :--- |
| **Configuración y Seguridad Global (`AquaPlants/`)** | Variables de entorno (`python-dotenv`), `ALLOWED_HOSTS`, CORS/CSRF, cabeceras HTTP seguras, `LOGGING`, selección `DB_ENGINE` y cierre de sesión protegido contra CSRF. | `AquaPlants/settings.py`, `AquaPlants/urls.py` |
| **Dominio e Ingesta IoT (`telemetria/`)** | Modelos UUIDv4 (`Invernadero`, `Instalacion`, `Planta`, `Sensor`, `Medicion`), catálogo de 12 tipos de sensor y 15 especies de plantas, `ReglaAlerta`, `AlertaGenerada`, API REST con ViewSets protegidos y comando idempotente `setup_roles`. | `telemetria/models.py`, `telemetria/serializers.py`, `telemetria/views.py`, `telemetria/management/commands/setup_roles.py` |
| **Interfaz Web y Analítica (`dashboard/`)** | Monitor general por invernaderos, panel en vivo (`/live/` con últimas 20 mediciones), seguimiento agronómico de plantas, centro de alertas agrupado por torre, historial (últimas 100 lecturas), gestión de usuarios/roles y módulo de Informe de Gestión *(Fase 1.2)*. | `dashboard/views.py`, `dashboard/analytics.py`, `dashboard/forms.py`, `dashboard/context_processors.py`, `dashboard/templates/dashboard/*.html` |
| **Simulador de Telemetría (`simulador_iot.py`)** | Cliente HTTP autenticado (`AquaBrain`) que descubre dinámicamente invernaderos, torres activas (incluidas independientes) y plantas activas vía `/api/`, emitiendo caminatas aleatorias, anomalías y desconexiones simuladas. | `simulador_iot.py` |

#### Estructura y Optimización de la Base de Datos
- **Normalización hasta 3FN:** los metadatos descriptivos de sensores y especies (`SENSOR_CATALOGO`, `PLANTAS_CATALOGO`) no se duplican en cada medición ni planta; `Medicion` almacena únicamente `id`, `sensor`, `valor`, `timestamp` y `estado_conexion`.
- **Identificadores UUIDv4:** `Invernadero`, `Instalacion`, `Planta`, `Sensor` y `Medicion` utilizan `models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)` para prevenir ataques de enumeración secuencial (IDOR).
- **Índice compuesto de alto impacto:** `Medicion.Meta.indexes = [models.Index(fields=['sensor', '-timestamp'])]` optimiza la consulta más frecuente del sistema (últimas 20 lecturas por sensor en el panel en vivo y últimos estados en historial).
- **Prevención de consultas N+1:** uso de `select_related(...)` y `prefetch_related(...)` en vistas web, API REST y procesadores de contexto.

> **[ESPACIO PARA CAPTURA 1 — Vista General PC y Móvil]:** *Monitor general mostrando invernaderos agrupados, KPIs globales y diseño responsive en teléfono.*

---

### 2.2 (4.1.2.2) Funcionalidad, Características, Operaciones CRUD en la Nube e Informe de Gestión

#### Cobertura Completa de Operaciones CRUD y Flujos Operativos
1. **Invernaderos (`Invernadero`):** creación, consulta agrupada en Monitor, edición de sector/estado operativo y eliminación segura (`SET_NULL` conserva las torres como independientes).
2. **Instalaciones / Torres (`Instalacion`):** creación con selección dinámica de sensores ambientales (`Sensor`), consulta en vivo cada 5 segundos con Chart.js, actualización de sensores activos (desactivación lógica sin perder histórico) y eliminación en cascada controlada.
3. **Plantas (`Planta`):** registro por torre con cálculo automático de etapa, días acumulados (descontando `dias_previos` en trasplantes avanzados), fecha estimada de cosecha, sensores propios opcionales o herencia de torre compartida, edición y eliminación.
4. **Reglas y Centro de Alertas (`ReglaAlerta` / `AlertaGenerada`):** configuración de límites mínimos y máximos validados por dominio físico/químico, auditoría agrupada por torre con filtros por estado/severidad/búsqueda, marcado individual/masivo como leída y eliminación.
5. **Usuarios y Roles (`User` + `Group`):** administración exclusiva para `Administrador`, asignación de rol (`Administrador`, `Encargado de cultivo`, `Supervisor`) y vinculación granular de torres autorizadas (`instalaciones_asignadas`).
6. **Informe de Gestión Integrado (`/dashboard/informe-gestion/`):** módulo ejecutivo nativo dentro del dashboard que calcula en tiempo real KPIs de cumplimiento agronómico (`% en rango`), disponibilidad de enlace IoT (`estado_conexion`), conteo de alertas Rojas/Azules y tasa de resolución, gráficos con **Chart.js** (distribución de salud de torres e incidencias del período), tablas por torre/invernadero y por planta, recomendaciones operativas, filtros por período (`24h`, `7d`, `30d`, `todo`), invernadero o torre, **vista de impresión/PDF** (`@media print`) y **descarga CSV UTF-8** (`/dashboard/informe-gestion/exportar-csv/`), todo bajo estricto aislamiento RBAC por instalaciones asignadas.

> **[ESPACIO PARA CAPTURA 2 — Flujo CRUD e Informe de Gestión en la Nube]:** *Panel en vivo de torre, Centro de Alertas agrupado por torre y Vista de Informe de Gestión generado directamente desde la plataforma (con KPIs, gráficos Chart.js y botones de PDF/CSV).*

---

### 2.3 (4.1.2.3) Adherencia a Normativas, Estándares Vigentes y Claridad de Demostración

Durante la fase final de endurecimiento técnico (**Fase 1.1**) se auditaron y aplicaron controles concretos alineados a estándares de la industria y seguridad web:

| Estándar / Normativa | Control Implementado en AquaPlants | Evidencia en Código |
| :--- | :--- | :--- |
| **OWASP Top 10 — A01 (Broken Access Control / IDOR)** | Claves UUIDv4 no predecibles, `@permission_required(..., raise_exception=True)` en vistas de escritura web, `_obtener_instalacion_autorizada()` por `encargados`, y **aislamiento por `encargados` en todos los ViewSets de la API REST** mediante `_acceso_global_api()` (restringiendo a `Encargado de cultivo` y `Supervisor` solo a sus torres asignadas mientras `Administrador` y `Dispositivo IoT` mantienen alcance operativo). | `telemetria/models.py`, `dashboard/views.py`, `telemetria/views.py` |
| **OWASP Top 10 — A02 / A05 (Configuración y Secretos)** | Gestión por `.env` (`python-dotenv`), `ALLOWED_HOSTS` sin comodín `'*'`, `CORS_ALLOW_ALL_ORIGINS = False` con orígenes explícitos, `SECRET_KEY` desacoplada de entorno con advertencia controlada en producción fuera de tests, y aviso explícito en `setup_roles` si `AQUA_IOT_PASSWORD` no se configura en `.env` con `DEBUG=False`. | `AquaPlants/settings.py`, `.env.example`, `setup_roles.py` |
| **OWASP — Protección HTTP, Cookies y CSRF** | `CsrfViewMiddleware` activo, cierre de sesión (`cerrar_sesion`) endurecido para ejecutar `logout()` exclusivamente vía `POST` con token CSRF (`base.html`), `SECURE_CONTENT_TYPE_NOSNIFF = True`, `X_FRAME_OPTIONS = 'DENY'`, `SECURE_REFERRER_POLICY = 'same-origin'`, `SESSION_COOKIE_HTTPONLY = True`, `SameSite='Lax'`, más flags HTTPS configurables (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`). | `AquaPlants/settings.py`, `AquaPlants/urls.py`, `dashboard/templates/dashboard/base.html` |
| **Validación de Entrada e Integridad** | `MinValueValidator(Decimal('0.00'))` en modelo, validaciones de rango físico-químico en `ReglaAlertaForm` (pH `0–14`, porcentajes `0–100%`, fotoperiodo `0–24 h`, mínimo < máximo) y bloqueo de sensores/plantas/torres inactivas en `MedicionSerializer`. | `telemetria/models.py`, `telemetria/serializers.py`, `dashboard/forms.py` |
| **Estándares Web, Idioma y Accesibilidad (WCAG 2.1 base)** | `<html lang="es">`, configuración regional `LANGUAGE_CODE = 'es-cl'` y zona horaria `America/Santiago`, enlace accesible *"Saltar al contenido principal"* (`visually-hidden-focusable`), atributos `aria-label`, `aria-current="page"`, foco visible (`:focus-visible`), tipografía legible e inputs uniformes sin estilos heredados inconsistentes. | `AquaPlants/settings.py`, `dashboard/templates/dashboard/base.html`, `dashboard/forms.py` |
| **Estándares de Código y Arquitectura (PEP 8 / MVT / REST)** | Reglas de estilo definidas en `.flake8` (máx. 120 caracteres), separación modular en `AquaPlants/`, `telemetria/` y `dashboard/`, API REST con verbos HTTP semánticos (`201`, `400`, `401/403`) y logging estructurado (`LOGGING`). | `.flake8`, `AquaPlants/settings.py`, `telemetria/`, `dashboard/` |

---

### 2.4 (4.1.4.4) Propuesta de Plan de Mantención Proactivo

`[PENDIENTE BLOQUE 2 y soporte técnico de FASE 1.2 — Aquí se documentarán en detalle:]`
- Comando técnico de diagnóstico, verificación de integridad y depuración controlada en Django *(Fase 1.2)*.
- Estrategia integral de mantenimiento preventivo, correctivo, adaptativo y evolutivo.
- Matriz de **roles, recursos, frecuencias y herramientas**.
- Niveles de severidad (SLA), política de respaldos y recuperación ante fallos.
- Hoja de ruta de escalabilidad (retención histórica, PostgreSQL/MariaDB, WebSockets / Django Channels, Broker MQTT).

---

### 2.5 (4.1.3.5) Confección de la Presentación Final

`[PENDIENTE BLOQUE 3 — Estructura lámina por lámina conectando Diagnóstico → Plan de Mejora → Diseño → Resultados + guía de apoyo visual.]`

---

### 2.6 (4.1.3.6) Presentación de Resultados Cuantificables

`[PENDIENTE FASE 1.3 — Ejecución final tras cierre de código:]`
- Conteo exacto y resultado de la suite automatizada en `telemetria/tests.py`.
- Medición real de cobertura de código y cumplimiento de estilo PEP 8.
- Tiempos de respuesta medidos en SQLite bajo carga y matriz cuantificada de cumplimiento RF / RNF.
- Tablas y visualizaciones listas para informe y presentación.

---

### 2.7 (4.1.3.7) Estrategia de Exposición Oral y Condiciones Técnicas

`[PENDIENTE BLOQUE 3 — Guion cronometrado de 10 minutos máximo (distribuido entre presentación, CRUD en la nube e Informe de Gestión en vivo) + Checklist de contingencia de conectividad y pruebas previas.]`

---

### 2.8 (4.1.3.8) Defensa Técnica del Trabajo y Estructura del Proyecto

`[PENDIENTE BLOQUE 3 — Banco ampliado de preguntas críticas del evaluador y respuestas técnicas fundamentadas en decisiones de arquitectura, BD, seguridad, RBAC, IoT y plan de mantención.]`

---

## 3. Conclusiones

`[PENDIENTE CIERRE — Se redactará con las cifras reales verificadas al finalizar las Fases 1.2, 1.3, Bloque 2 y Bloque 3.]`

---

## 4. Bibliografía

- Django Software Foundation. (2025). *Django Documentation (5.x): Security, Authentication, Logging and Deployment Checklist*. https://docs.djangoproject.com/
- Encode OSS Ltd. (2025). *Django REST Framework: Permissions, Serializers and ViewSets*. https://www.django-rest-framework.org/
- OWASP Foundation. (2021–2025). *OWASP Top 10 Web Application Security Risks & Cross-Site Request Forgery (CSRF) Prevention Cheat Sheet*. https://owasp.org/
- W3C Web Accessibility Initiative (WAI). (2023). *Web Content Accessibility Guidelines (WCAG) 2.1*. https://www.w3.org/TR/WCAG21/
- Python Software Foundation. *PEP 8 — Style Guide for Python Code*. https://peps.python.org/pep-0008/
- Chart.js Contributors. *Chart.js Documentation*. https://www.chartjs.org/docs/latest/

---

## 5. Anexos

- **Anexo A:** Guía de reproducción local y sincronización en PythonAnywhere (`git pull`, `migrate`, `setup_roles`, `collectstatic`). *(Se completará en Fase 1.3)*.
- **Anexo B:** Salida verificada de ejecución de pruebas automatizadas. *(Se completará en Fase 1.3)*.
- **Anexo C:** Checklist de capturas de pantalla sugeridas para el informe final y la presentación. *(Se actualizará progresivamente)*.
