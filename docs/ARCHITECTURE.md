# PC Catalog Agent — Documentación Técnica

## 1. Introducción

**PC Catalog Agent** es un sistema de recomendación de componentes para PC cuya principal innovación es **garantizar que nunca se recomienden componentes inventados**. Utiliza un catálogo local de componentes reales como única fuente de verdad, eliminando por completo las alucinaciones típicas de los modelos de lenguaje (LLM) al recomendar hardware.

El proyecto ofrece dos estrategias de selección complementarias:
- **Determinista** — selección basada en puntuaciones y restricciones, sin LLM.
- **Híbrida** — el LLM revisa y optimiza una selección determinista, pero siempre validando contra el catálogo.

Además del CLI, el sistema expone una interfaz web Django donde los usuarios pueden especificar sus necesidades mediante un formulario y obtener una build recomendada con resumen generado por LLM.

---

## 2. Arquitectura General

```mermaid
graph TB
    subgraph "Monorepo (uv workspace)"
        PC_CORE["packages/pc-core"]
        PC_WEB["apps/pc-web"]
    end

    subgraph PC_CORE ["pc-core"]
        DOMAIN["domain/\nmodels.py\ncatalog.py\nparser.py"]
        TOOLS["tools/\ncatalog_tools.py"]
        SERVICES["services/\nrecommender.py\nagent_service.py\nrenderer.py"]
        APP["app.py\n(composition root)"]
    end

    subgraph PC_WEB ["pc-web (Django)"]
        VIEWS["builder/views.py"]
        FORMS["builder/forms.py"]
        TEMPLATES["builder/templates/"]
        STATIC["builder/static/"]
    end

    PC_WEB -->|"depende de"| PC_CORE
    APP --> DOMAIN
    APP --> SERVICES
    SERVICES --> DOMAIN
    SERVICES --> TOOLS
    TOOLS --> DOMAIN

    VIEWS --> SERVICES
    VIEWS --> FORMS
    VIEWS --> TEMPLATES
    VIEWS --> STATIC
```

### Dependencias entre paquetes

```mermaid
graph LR
    subgraph "pc-web"
        DJANGO[Django 5.1+]
    end
    subgraph "pc-core"
        LCORE[langchain-core]
        LANG[langchain]
        LOLLAMA[langchain-ollama]
        DOTENV[python-dotenv]
    end
    subgraph "Externos"
        OLLAMA[Ollama / llama3.1:8b]
        LSMITH[LangSmith]
    end

    DJANGO --> LCORE
    DJANGO --> LANG
    DJANGO --> LOLLAMA
    LOLLAMA --> OLLAMA
    LANG --> LSMITH
```

---

## 3. Estructura del Proyecto

```
pc/                                              # Raíz del workspace (uv)
├── pyproject.toml                               # Workspace root
├── README.md
├── .env                                         # LangSmith tracing
├── .python-version                              # Python 3.12
├── uv.lock
│
├── packages/
│   └── pc-core/                                 # Librería central
│       ├── pyproject.toml
│       └── src/pc_core/
│           ├── __init__.py
│           ├── app.py                           # Composition root / entry point
│           ├── config.py                        # Configuración por defecto
│           ├── domain/
│           │   ├── __init__.py
│           │   ├── models.py                    # UserRequest (dataclass)
│           │   ├── catalog.py                   # CATALOG (36 componentes), categorías, prioridades
│           │   └── parser.py                    # parse_user_information() (regex)
│           ├── services/
│           │   ├── __init__.py
│           │   ├── recommender.py               # select_build() — núcleo determinista
│           │   ├── agent_service.py             # run_build_agent(), refine_build(), generate_build_summary()
│           │   └── renderer.py                  # render_recommendation() — salida CLI
│           └── tools/
│               ├── __init__.py
│               └── catalog_tools.py             # @tool search_catalog, get_available_components
│
└── apps/
    └── pc-web/                                  # Aplicación web Django
        ├── pyproject.toml
        ├── manage.py
        └── pc_web/
            ├── __init__.py
            ├── settings.py                      # Config Django
            ├── urls.py                          # URLconf raíz
            ├── wsgi.py
            ├── asgi.py
            └── builder/
                ├── __init__.py
                ├── views.py                     # build_view() — GET/POST
                ├── forms.py                     # PCBuildForm
                ├── urls.py                      # Ruta "" -> build_view
                ├── static/
                │   └── builder/
                │       ├── css/style.css        # Tema oscuro
                │       ├── css/loading.css      # Overlay + skeleton shimmer
                │       └── js/loading.js        # Envío AJAX con animación
                └── templates/
                    └── builder/
                        ├── base.html            # Layout Bootstrap 5 dark
                        ├── build_form.html      # Formulario de entrada
                        └── build_result.html    # Resultados con tabla + resumen
```

---

## 4. Capa de Dominio (`pc_core/domain/`)

Contiene las reglas de negocio puras, sin dependencias externas ni de presentación.

### 4.1 `models.py` — `UserRequest`

Dataclass `UserRequest` que encapsula los requisitos del usuario:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `budget` | `float \| None` | Presupuesto máximo en USD |
| `region` | `str` | Código de región (`"US"`) |
| `prefer_nvidia_gpu` | `bool` | Preferencia por GPU NVIDIA |
| `prefer_amd_gpu` | `bool` | Preferencia por GPU AMD |
| `disallow_amd_cpu` | `bool` | Excluir CPUs AMD |
| `disallow_intel_cpu` | `bool` | Excluir CPUs Intel |
| `primary_use` | `str \| None` | Uso principal: `"gaming"`, `"workstation"` |
| `min_ram_gb` | `int \| None` | RAM mínima en GB |
| `min_storage_gb` | `int \| None` | Almacenamiento mínimo en GB |
| `raw` | `str` | Texto original del usuario |

### 4.2 `catalog.py` — Catálogo de componentes

Catálogo estático en memoria con **36 componentes** distribuidos en 8 categorías:

| Categoría | Cantidad | Marcas |
|-----------|----------|--------|
| `cpu` | 6 | Intel, AMD |
| `gpu` | 6 | NVIDIA, AMD |
| `motherboard` | 6 | Gigabyte, MSI, ASUS, ASRock |
| `ram` | 4 | Corsair, G.Skill, Kingston |
| `storage` | 5 | Samsung, Crucial, WD |
| `psu` | 5 | Thermaltake, EVGA, Seasonic, Corsair, be quiet! |
| `case` | 5 | Cooler Master, Corsair, Fractal, NZXT, Lian Li |
| `cooling` | 6 | Cooler Master, Arctic, Noctua, Corsair |

Cada componente es un diccionario con campos como:
- `name`, `category`, `brand`, `sku`, `price_usd`, `stock`, `region`
- Campos específicos: `socket`, `cores`, `threads`, `vram_gb`, `capacity_gb`, `wattage`, `form_factor`
- Puntuaciones: `gaming_score`, `workstation_score`, `general_score`

Constantes adicionales:
- `REQUIRED_CATEGORIES`: `["gpu", "cpu", "motherboard", "ram", "storage", "psu", "case", "cooling"]`
- `CATEGORY_PRIORITY`: orden de selección (GPU primero, luego CPU, etc.)

### 4.3 `parser.py` — `parse_user_information()`

Parser basado en **expresiones regulares** que convierte texto libre en un `UserRequest`:

```
"Budget: $1500, prefiero NVIDIA, no AMD CPUs, para gaming"
  ─► UserRequest(budget=1500, prefer_nvidia=True, disallow_amd_cpu=True, primary_use="gaming")
```

Reglas de extracción:
- **Budget**: regex `Budget:?\s*\$?(\d+)` — captura el presupuesto
- **GPU**: palabras clave `nvidia` / `amd` + `gpu|graphics|video`
- **CPU**: `(?:no|evitar|excluir).*amd.*(?:cpu|processor)` y variantes
- **RAM/Storage**: `(\d+)\s*(?:gb|gigas)\s*(?:ram|memory|storage|ssd|hd)`
- **Uso**: detección de `gaming|juegos|jugar` vs `workstation|trabajo|edición|video|3d`

Si no existe la variable de entorno `USER_INFORMATION`, usa el valor predeterminado de `config.py`.

---

## 5. Herramientas (`pc_core/tools/`)

Funciones decoradas con `@tool` de LangChain para ser usadas tanto por el agente LLM como por el recomendador determinista.

### `get_available_components(category, region, max_price, limit)`

- Filtra `CATALOG` por `category`, `region` y `stock > 0`
- Aplica `max_price` si se especifica
- Ordena por puntuación descendente según el uso (`gaming_score`, `workstation_score`, o `general_score`)
- Retorna los `limit` mejores resultados

### `search_catalog(query, region, limit)`

- Búsqueda textual (case-insensitive) sobre `name`, `brand`, `category`, `sku`
- Filtra por `stock > 0` y `region`
- Retorna resultados ordenados por nombre

Ambas herramientas garantizan que **solo se devuelven componentes que existen físicamente en el catálogo**.

---

## 6. Servicios (`pc_core/services/`)

Capa de orquestación que consume `domain` y `tools`.

### 6.1 `recommender.py` — `select_build()` (Núcleo determinista)

```mermaid
flowchart TD
    A[Inicio: select_build request] --> B[Iterar REQUIRED_CATEGORIES]
    B --> C[get_available_components por categoría]
    C --> D{Aplicar restricciones:\nCPU brand, GPU pref,\nmin RAM/storage}
    D --> E{¿Categoría con\n0 componentes\ntras filtros?}
    E -->|Sí| F[Registrar en missing_categories]
    F --> B
    E -->|No| G[Seleccionar componente:\n1. Ordenar por score descendente\n2. Elegir primero que quepa en presupuesto\n3. Si ninguno cabe, elegir más barato]
    G --> B
    B --> H{¿Todas las categorías\nprocesadas?}
    H -->|No| C
    H -->|Sí| I[Paso de optimización:\npor cada categoría en priority order,\nintentar upgrade si hay presupuesto restante]
    I --> J[Retornar BuildResult]
```

Algoritmo detallado:

1. Para cada categoría en `REQUIRED_CATEGORIES`, obtiene los componentes disponibles vía `get_available_components`.
2. Aplica restricciones del `UserRequest`:
   - `disallow_amd_cpu` / `disallow_intel_cpu` — filtra CPUs por marca
   - `prefer_nvidia_gpu` / `prefer_amd_gpu` — filtra GPUs por marca (si hay preferencia, descarta la otra marca)
   - `min_ram_gb` — descarga módulos de RAM con capacidad < mínima
   - `min_storage_gb` — descarga unidades con capacidad < mínima
3. Si alguna categoría queda con 0 componentes, se marca como `missing_categories` y se salta.
4. **Selección por categoría** (en orden `CATEGORY_PRIORITY`):
   - Ordena candidatos por score descendente (según `primary_use`)
   - Si hay presupuesto: elige el primero donde `projected_total + min_remaining_cost <= budget`
   - Si no hay presupuesto o ninguno cabe: elige el más barato
5. **Optimización de presupuesto**: recorre las categorías en orden de prioridad y, si queda presupuesto, intenta actualizar a un componente de mayor score.

Retorna `BuildResult`:
```python
@dataclass
class BuildResult:
    selected: dict[str, dict]       # categoría -> componente
    missing_categories: list[str]   # categorías sin componentes disponibles
    total_price: float              # suma de precios
```

### 6.2 `agent_service.py` — Servicios con LLM

Tres funciones que utilizan `ChatOllama` (modelo `llama3.1:8b`, temperatura 0):

#### `run_build_agent(request, region)`

```mermaid
flowchart TD
    A[run_build_agent] --> B[Construir prompt con\nrequisitos + catálogo formateado]
    B --> C[ChatOllama.invoke con\nwith_structured_output BuildSelection]
    C --> D[Extraer SKUs del resultado LLM]
    D --> E[Validar cada SKU:\n¿existe en CATALOG\ncon stock > 0 y categoría correcta?]
    E -->|SKU válido| F[Agregar a selected]
    E -->|SKU inválido| G[Registrar en missing]
    F --> H{¿Todos los SKUs\nválidos?}
    G --> H
    H --> I[Retornar BuildResult]
```

#### `refine_build(candidate, request)` — Estrategia híbrida

Toma un `BuildResult` existente (del determinista) y pide al LLM que lo revise y optimice:

1. Construye prompt con la build propuesta + el catálogo completo.
2. El LLM propone sustituciones para cada categoría.
3. Valida todos los SKUs contra `CATALOG` y el presupuesto.
4. Si la respuesta es inválida, **retorna el candidato original** (sin cambios).

Esta es la estrategia usada por defecto en la web cuando el usuario especifica un `primary_use`.

#### `generate_build_summary(result, request)` — Resumen en español

Genera un análisis de **3 a 5 líneas en español** con:
- Justificación de la selección
- Puntos fuertes y débiles
- Temperatura 0.3 para algo de creatividad

### 6.3 `renderer.py` — `render_recommendation()`

Convierte un `BuildResult` en texto plano para la CLI:

```
========================================
 Build Recommendation
========================================

GPU:  NVIDIA GeForce RTX 4070 (RTX4070-X3) - $599.99
CPU:  AMD Ryzen 7 7800X3D (7800X3D) - $449.99
...
----------------------------------------
Total: $1,449.92

⚠  Warning: Over budget by $50.00
✓  All components exist in catalog — no hallucinations.
```

---

## 7. Aplicación Web (`pc-web`)

### 7.1 Django App `builder`

```mermaid
flowchart TD
    subgraph "Navegador"
        FORM["GET /\n→ formulario.html"]
        POST["POST /\n→ AJAX con loading"]
    end

    subgraph "Django (pc-web)"
        URLS["urls.py → builder/urls.py"]
        VIEW["builder/views.py\nbuild_view()"]
        FORMS["builder/forms.py\nPCBuildForm"]
        TEMPL["builder/templates/\nbuild_form.html\nbuild_result.html"]
    end

    subgraph "Core (pc-core)"
        REC["recommender.select_build()"]
        AGENT["agent_service.refine_build()"]
        SUMMARY["agent_service.generate_build_summary()"]
    end

    FORM --> URLS --> VIEW
    POST --> URLS --> VIEW
    VIEW --> FORMS
    VIEW --> REC
    REC --> AGENT
    AGENT --> SUMMARY
    VIEW --> TEMPL
```

#### `PCBuildForm` (`forms.py`)

Formulario Django con los siguientes campos:

| Campo | Tipo | Opciones / Descripción |
|-------|------|-----------------------|
| `budget` | `DecimalField` | Presupuesto máximo ($) |
| `region` | `ChoiceField` | `US` o `EU` |
| `primary_use` | `ChoiceField` | `gaming`, `workstation`, o `(ninguno)` |
| `prefer_nvidia_gpu` | `BooleanField` | Checkbox |
| `disallow_amd_cpu` | `BooleanField` | Checkbox |
| `min_ram_gb` | `IntegerField` | Mínimo de RAM en GB |
| `min_storage_gb` | `IntegerField` | Mínimo de almacenamiento en GB |

#### `build_view()` (`views.py`)

- **GET**: Renderiza `build_form.html` con el formulario vacío.
- **POST**: Valida el formulario, construye un `UserRequest`, ejecuta:
  1. `select_build()` → `BuildResult`
  2. (si `primary_use` está definido) `refine_build()` → `BuildResult` mejorado
  3. `generate_build_summary()` → texto en español
- Renderiza `build_result.html` con la tabla de componentes, alertas de presupuesto y resumen.

#### Templates

| Template | Descripción |
|----------|-------------|
| `base.html` | Layout base con Bootstrap 5.3 dark, Google Fonts (Share Tech Mono) |
| `build_form.html` | Formulario con campos, loading overlay, envío AJAX |
| `build_result.html` | Tabla responsiva con componentes (nombre, SKU, precio, stock), alertas, resumen LLM, botón "Nueva build" |

#### Static Assets

- `css/style.css` — Tema oscuro personalizado
- `css/loading.css` — Overlay de carga con skeleton shimmer animation
- `js/loading.js` — Intercepta el submit del formulario, muestra loading overlay, oculta al recibir respuesta

### 7.2 Configuración Django (`settings.py`)

```python
INSTALLED_APPS = ["builder"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", ...}]
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "builder" / "static"]
DEBUG = True
SECRET_KEY = "django-insecure-..."  # Solo desarrollo
```

---

## 8. Flujos de Ejecución Completos

### 8.1 Flujo CLI

```mermaid
sequenceDiagram
    participant U as Usuario
    participant CLI as pc-agent (main.py)
    participant PARSER as domain/parser.py
    participant REC as services/recommender.py
    participant TOOL as tools/catalog_tools.py
    participant CAT as domain/catalog.py
    participant REND as services/renderer.py

    U->>CLI: uv run pc-agent
    CLI->>CLI: load_dotenv()
    CLI->>CLI: os.getenv("USER_INFORMATION")
    CLI->>PARSER: parse_user_information(raw, region)
    PARSER-->>CLI: UserRequest
    CLI->>REC: select_build(request)
    loop Por cada categoría
        REC->>TOOL: get_available_components(category, region, ...)
        TOOL->>CAT: filtrar CATALOG
        CAT-->>TOOL: componentes filtrados
        TOOL-->>REC: list[dict]
        REC->>REC: aplicar restricciones + seleccionar
    end
    REC->>REC: optimizar presupuesto
    REC-->>CLI: BuildResult
    CLI->>REND: render_recommendation(request, result)
    REND-->>CLI: str formateado
    CLI-->>U: texto con build + total + garantía
```

### 8.2 Flujo Web (GET)

```mermaid
sequenceDiagram
    participant B as Navegador
    participant DJ as Django (urls/views)
    participant F as forms.py
    participant T1 as build_form.html

    B->>DJ: GET /
    DJ->>F: PCBuildForm()
    F-->>DJ: form vacío
    DJ->>T1: render(form)
    T1-->>B: HTML con formulario
```

### 8.3 Flujo Web (POST)

```mermaid
sequenceDiagram
    participant B as Navegador
    participant JS as loading.js
    participant DJ as Django (build_view)
    participant F as forms.py
    participant REC as recommender.py
    participant AG as agent_service.py
    participant T2 as build_result.html

    B->>JS: submit formulario
    JS->>JS: mostrar loading overlay
    JS->>DJ: POST / (AJAX)
    DJ->>F: PCBuildForm(data)
    F-->>DJ: form.cleaned_data
    DJ->>DJ: _build_user_request()
    DJ->>REC: select_build(request)
    REC-->>DJ: BuildResult
    alt primary_use definido
        DJ->>AG: refine_build(result, request)
        AG-->>DJ: BuildResult mejorado
    end
    DJ->>AG: generate_build_summary(result, request)
    AG-->>DJ: texto resumen (español)
    DJ->>T2: render(build_items, summary, ...)
    T2-->>JS: HTML
    JS->>JS: ocultar loading
    JS->>B: mostrar resultado
```

---

## 9. Estrategias de Selección

| Aspecto | Determinista (`select_build`) | LLM Agent (`run_build_agent`) | Híbrida (refine_build) |
|---------|------------------------------|-------------------------------|------------------------|
| **LLM necesario** | No | Sí (Ollama) | Sí (solo para refinar) |
| **Velocidad** | Instantáneo | ~5-15s | ~10-20s |
| **Garantía anti-hallucinación** | Total | Validación post-hoc | Total (fallback al original) |
| **Uso principal** | CLI + base de la web | Experimental | Web (por defecto con uso definido) |
| **Optimización** | Score + presupuesto | Contexto semántico del LLM | Score + presupuesto + revisión LLM |
| **Resumen** | Texto plano estructurado | No genera | Generado por `generate_build_summary()` |

---

## 10. Anti-Hallucination Guarantee

El sistema garantiza que ningún componente inventado es recomendado mediante tres mecanismos:

1. **Vía determinista**: `select_build()` solo selecciona desde pools generados por `get_available_components()`, que filtra exclusivamente sobre `CATALOG`. No hay intervención del LLM.

2. **Vía LLM agent**: `run_build_agent()` valida cada SKU devuelto por el LLM contra `CATALOG`. Si un SKU no existe, no tiene `stock > 0`, o pertenece a una categoría incorrecta, se marca como `missing`. El LLM solo propone; el código decide qué es válido.

3. **Vía híbrida**: `refine_build()` parte de una build determinista válida. Si el LLM devuelve cambios inválidos, se descartan y se retorna la build original.

4. **Salida**: `render_recommendation()` y los templates web muestran explícitamente los SKUs y precios de los componentes seleccionados, nunca texto libre generado por el LLM.

---

## 11. Stack Tecnológico

| Tecnología | Versión | Uso |
|------------|---------|-----|
| **Python** | 3.12 | Runtime |
| **uv** | — | Gestor de monorepo, dependencias y lock |
| **Hatchling** | — | Build backend para paquetes |
| **Django** | >=5.1, <5.3 | Framework web |
| **LangChain Core** | >=0.3 | Decorador `@tool` |
| **LangChain** | >=0.3 | Infraestructura LLM |
| **LangChain Ollama** | >=0.3 | Integración con Ollama (`ChatOllama`) |
| **Ollama** | — | Servicio local de LLM (`llama3.1:8b`) |
| **python-dotenv** | >=1.2 | Carga de variables de entorno |
| **LangSmith** | — | Trazabilidad y monitoreo de llamadas LLM |
| **Bootstrap** | 5.3 (CDN) | UI responsiva dark theme |
| **Google Fonts** | Share Tech Mono | Tipografía loading overlay |

---

## 12. Configuración

### Variables de entorno

| Variable | Fuente | Default | Descripción |
|----------|--------|---------|-------------|
| `USER_INFORMATION` | `.env` o entorno | Texto detallado (~$1500, gaming+edición) | Requisitos del usuario en texto libre (CLI) |
| `LANGCHAIN_TRACING` | `.env` | `true` | Habilita trazabilidad LangSmith |
| `LANGSMITH_ENDPOINT` | `.env` | `https://eu.api.smith.langchain.com` | Endpoint de LangSmith |
| `LANGSMITH_API_KEY` | `.env` | — | API key de LangSmith |
| `LANGSMITH_PROJECT` | `.env` | `pc-builder` | Nombre del proyecto en LangSmith |

### Config Django (`settings.py`)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| `SECRET_KEY` | Hardcoded (dev) | Solo para desarrollo |
| `DEBUG` | `True` | Solo para desarrollo |
| `INSTALLED_APPS` | `["builder"]` | Única app |
| `ROOT_URLCONF` | `pc_web.urls` | — |
| `TEMPLATES` | Django templates + context processors | — |
| `STATIC_URL` | `"static/"` | — |
| `STATICFILES_DIRS` | `[BASE_DIR / "builder" / "static"]` | Archivos estáticos del builder |

---

## 13. Limitaciones Actuales

- **Validación de compatibilidad básica**: no hay verificación de socket/chipset entre CPU y motherboard, ni cálculo de potencia PSU, ni compatibilidad de tamaño GPU/gabinete.
- **Catálogo en memoria**: los 36 componentes están definidos en un archivo Python (`catalog.py`), no en una base de datos o API externa.
- **Parser de texto simple**: las expresiones regulares cubren patrones comunes pero no todo el espectro de posible input del usuario.
- **Región única**: solo hay datos poblados para `US`; la opción `EU` existe en el formulario web pero no tiene componentes en el catálogo.
- **Sin tests unitarios**: no hay cobertura de pruebas automatizadas.
- **Sin API HTTP**: solo CLI y web Django; no hay endpoint REST/GraphQL.
- **Sin autenticación**: la web Django no tiene login ni sesiones de usuario.
- **Dependencia de Ollama local**: los servicios LLM requieren Ollama ejecutándose localmente con el modelo `llama3.1:8b`.

---

## 14. Guía de Extensión

### Agregar un nuevo componente al catálogo

Editar `packages/pc-core/src/pc_core/domain/catalog.py` y agregar un diccionario con los campos obligatorios: `name`, `category`, `brand`, `sku`, `price_usd`, `stock`, `region`, más los campos específicos de la categoría.

### Agregar una nueva categoría

1. Agregar componentes de la nueva categoría a `CATALOG`.
2. Incluir la categoría en `REQUIRED_CATEGORIES`.
3. Agregar la posición en `CATEGORY_PRIORITY`.
4. (Opcional) Agregar campo en `PCBuildForm` si debe ser configurable por el usuario.

### Cambiar la estrategia de selección

Modificar `select_build()` en `packages/pc-core/src/pc_core/services/recommender.py`:
- Cambiar el orden de `CATEGORY_PRIORITY`
- Modificar la función de puntuación
- Alterar la lógica de optimización de presupuesto

### Migrar el catálogo a una base de datos

1. Crear un repositorio en `packages/pc-core/src/pc_core/adapters/catalog_repository.py` con interfaz similar a `get_available_components`.
2. Reemplazar el acceso directo a `CATALOG` en `catalog_tools.py` por el repositorio.
3. Mantener la interfaz de `tools` y `services` sin cambios.

---

## 15. Comandos de Ejecución

```bash
# CLI (recomendador determinista)
uv run pc-agent

# Servidor web Django (desarrollo)
uv run --directory apps/pc-web python manage.py runserver

# Sincronizar dependencias
uv sync

# Agregar dependencia a un paquete
uv add --package pc-core <dependency>
uv add --package pc-web <dependency>
```
