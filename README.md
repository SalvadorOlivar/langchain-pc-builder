# PC Catalog Agent

Agente para recomendación de PCs basado en catálogo real.

Objetivo principal:
- recomendar componentes **solo** si existen en el catálogo,
- evitar alucinaciones (no inventar productos),
- mantener una arquitectura simple, modular y extensible.

## Características

- Selección determinística de componentes (sin depender del LLM para decidir piezas).
- Filtros de disponibilidad: solo `stock > 0`.
- Salida con datos de negocio: `SKU`, `price_usd`, `stock`, `region`.
- Restricciones de usuario soportadas:
  - preferencia por GPU NVIDIA,
  - exclusión de CPU AMD.
- Presupuesto considerado durante la selección.
- Código desacoplado por capas (`domain`, `services`, `tools`, `api`).

---

## Estructura del proyecto

```text
pc/
├─ main.py
├─ pyproject.toml
├─ README.md
└─ pc_agent/
   ├─ __init__.py
   ├─ app.py
   ├─ config.py
   ├─ api/
   │  ├─ __init__.py
   │  └─ cli.py
   ├─ domain/
   │  ├─ __init__.py
   │  ├─ catalog.py
   │  ├─ models.py
   │  └─ parser.py
   ├─ services/
   │  ├─ __init__.py
   │  ├─ recommender.py
   │  └─ renderer.py
   └─ tools/
      ├─ __init__.py
      └─ catalog_tools.py
```

---

## Arquitectura por capas

### 1) `domain/` (reglas de negocio puras)

- `catalog.py`
  - Define el catálogo local (`CATALOG`), categorías requeridas y prioridad de selección.
  - Es la fuente de verdad para disponibilidad de componentes.
- `models.py`
  - Modelos de datos del dominio (`UserRequest`).
- `parser.py`
  - Convierte texto libre del usuario en una estructura de dominio.
  - Extrae presupuesto y restricciones principales.

Regla: `domain` no depende de CLI ni de presentación.

### 2) `tools/` (interfaces tipo LangChain Tool)

- `catalog_tools.py`
  - `search_catalog(...)`: búsqueda textual en catálogo.
  - `get_available_components(...)`: componentes por categoría/región/precio.
  - Ambas tools filtran por stock y región.

Relación: las tools leen del catálogo de `domain`.

### 3) `services/` (orquestación de negocio)

- `recommender.py`
  - Núcleo de selección de build.
  - Aplica restricciones de usuario y presupuesto.
  - Devuelve `BuildResult` con piezas seleccionadas, categorías faltantes y total.
- `renderer.py`
  - Convierte el resultado del recomendador en salida legible para CLI.
  - Incluye alertas de presupuesto y garantía anti-alucinación.

Relación: `services` consume `domain` + `tools`, pero no depende de `api`.

### 4) `api/` (entrypoints)

- `api/cli.py`
  - Entrada CLI ejecutable como módulo (`python -m pc_agent.api.cli`).

### 5) `app.py` (composition root)

- Carga configuración y variables de entorno.
- Construye flujo end-to-end:
  1. parsear input de usuario,
  2. seleccionar build,
  3. renderizar respuesta.

### 6) `main.py` (wrapper mínimo)

- Punto de entrada simple para compatibilidad.
- Delega en `pc_agent.app.main`.

---

## Flujo de ejecución

1. `main.py` llama `pc_agent.app.main()`.
2. `app.run()` obtiene `USER_INFORMATION` (o usa valor por defecto).
3. `domain.parser.parse_user_information()` crea `UserRequest`.
4. `services.recommender.select_build()`:
   - pide pools de componentes por categoría,
   - aplica restricciones (NVIDIA / no AMD),
   - selecciona componentes priorizando rendimiento bajo restricción de presupuesto.
5. `services.renderer.render_recommendation()` genera salida final.

Resultado:
- La respuesta final siempre usa SKUs existentes del catálogo.

---

## Garantía anti-alucinación

El diseño actual evita recomendar componentes inventados porque:
- la selección se hace de forma determinística sobre `CATALOG`,
- cada categoría toma items existentes y en stock,
- la salida se genera desde la selección final (no desde texto libre del modelo).

---

## Configuración

Variables relevantes:
- `USER_INFORMATION`: texto con los requisitos del usuario.

Ejemplo:

```env
USER_INFORMATION=Budget: $1500
```

Notas:
- Si `USER_INFORMATION` no existe, se usa el ejemplo por defecto de `config.py`.

---

## Ejecución

### Opción 1: entrypoint principal

```bash
uv run python main.py
```

### Opción 2: módulo CLI

```bash
uv run python -m pc_agent.api.cli
```

### Script de proyecto (`pyproject.toml`)

Existe el script:

```toml
[project.scripts]
pc-agent = "pc_agent.api.cli:main"
```

Para usarlo normalmente primero instala/sincroniza el proyecto:

```bash
uv sync
# o
uv pip install -e .
```

Luego:

```bash
uv run pc-agent
```

---

## Desarrollo y extensión

### Agregar nuevos componentes

Editar `pc_agent/domain/catalog.py`:
- añadir item con al menos:
  - `name`,
  - `category`,
  - `brand`,
  - `sku`,
  - `price_usd`,
  - `stock`,
  - `region`.

### Cambiar reglas de selección

Editar `pc_agent/services/recommender.py`:
- estrategia de prioridad por categoría,
- optimización por presupuesto,
- nuevas restricciones de negocio.

### Cambiar formato de salida

Editar `pc_agent/services/renderer.py`.

### Integrar catálogo real (DB/API)

Estrategia recomendada:
- crear un repositorio en `adapters/` (por ejemplo `catalog_repository.py`),
- reemplazar acceso directo a `CATALOG` por ese repositorio,
- mantener la interfaz de `tools` y `services` estable.

---

## Dependencias principales

- `langchain-core`: definición de tools.
- `langchain` / `langchain-ollama`: disponibles para integrar capa agente/LLM.
- `python-dotenv`: carga de variables de entorno.

---

## Limitaciones actuales

- Compatibilidad es básica por categoría/restricción (no valida socket/chipset en profundidad).
- Catálogo en memoria (archivo Python), no persistente.
- Parser de texto simple (regex); no cubre todos los formatos posibles.

---

## Próximos pasos sugeridos

- Añadir tests unitarios de `parser`, `recommender` y `tools`.
- Incorporar validaciones de compatibilidad reales (socket, potencia PSU, tamaño gabinete/GPU).
- Migrar catálogo a base de datos/API.
- Exponer endpoint HTTP (FastAPI) además de CLI.
