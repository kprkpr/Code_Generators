# AGENTS.md

Guía para agentes que continúen el proyecto **Generators**.

## Resumen

- Aplicación de escritorio multiplataforma en **Python + PySide6**.
- `main.py` arranca `QApplication`, carga `QSettings` (`language`, `theme`) y
  abre `MainWindow`.
- Cada generador vive en `generators/<id>/` y se registra en
  `generators/__init__.py` con un `GeneratorSpec` (`id`, `title_key`,
  `subtitle_key`, `page_factory`).
- Idioma por defecto: `es`. Tema por defecto: `light`. Ambos se persisten con
  `QSettings` y se pueden cambiar en caliente.
- El generador actual es **Grundig** (`generators/grundig/`).

## Comandos

```bash
python3 main.py
python3 -m unittest discover -s tests -v
```

Los tests de UI usan `QT_QPA_PLATFORM=offscreen` (ya se define en
`tests/test_ui.py`). No requieren pantalla real ni red.

## Arquitectura

- `app/main_window.py`: barra lateral con `NavButton` (título + subtítulo en
  el mismo bloque), `QStackedWidget` de páginas, selector de idioma ES/EN y
  botón de tema. Conecta `i18n.language_changed` y `theme.changed`.
- `app/i18n.py` + `app/locales/es.json`, `en.json`: claves planas con puntos,
  textos con `{placeholder}`. `tests/test_i18n.py` exige las mismas claves y
  los mismos placeholders en ambos idiomas.
- `app/theme.py`: paletas `dark` y `light` con las mismas claves; el QSS se
  genera con `QSS_TEMPLATE.format(**colors)`. Los widgets que necesitan color
  dinámico usan `theme.palette()` y se refrescan en `apply_theme()`.
- `app/widgets/components.py`: `Card`, `Banner`, `ByteField`, `NavButton`,
  `make_label`, `repolish`.

### Página de un generador

- Fábrica: `PageClass(i18n, theme, settings=None, parent=None)` devuelve un
  `QWidget`.
- Métodos habituales:
  - `retranslate()`: actualiza todos los textos visibles al cambiar idioma.
  - `apply_theme()`: recalcula estilos dinámicos y HTML al cambiar tema.
  - Conectarse a `i18n.language_changed` y `theme.changed` en el constructor.
- Guardar preferencias con `settings.setValue("<generador>/<clave>", valor)`
  y leerlas con `settings.value(...)` tolerando valores ausentes o inválidos.
- Los textos visibles deben existir en ES y EN; los nombres técnicos del
  dominio (CODE, SAFE, EEPROM, `or:`, nombres de modelo) no se traducen.

### Añadir un generador nuevo

1. Crear `generators/<id>/` con:
   - motor puro sin Qt,
   - catálogo/datos si aplica,
   - capa de servicio/analizadores,
   - `page.py` con la interfaz,
   - `CREDITS.md` si corresponde.
2. Registrarlo en `generators/__init__.py` con `GeneratorSpec`.
3. Añadir sus claves a `app/locales/es.json` y `app/locales/en.json`.
4. Añadir tests de lógica + un smoke test de UI (`tests/test_ui.py` o
   `tests/test_<id>_ui.py`).
5. Actualizar `README.md` y el diagrama de estructura.

## Generador Grundig

- `catalog.py`: 52 modelos (`MODELS`, `DEFAULT_MODEL = 27`), layouts `A..H`
  (`LAYOUTS`) con 8 direcciones `E1..E8`. `Model.uses_93c46` detecta modelos
  con EEPROM 93C46 (2, 17, 18, 39, 51, 52).
- `engine.py`: lógica pura. Campos 1..8 bytes, 9 CODE, 10 SAFE, 11 código
  objetivo (clave interna `favourite`), 12 timer/`or:`. `check(8)` =
  Comprobar, `check(16)` = Reparar dump, `check(32)` = paso de SAFE.
  `swap()` intercambia 1↔2, 3↔4, 5↔6 y actualiza espejos.
- `service.py`: `GrundigService` envuelve el motor, gestiona dumps y devuelve
  `Analysis` con notas y pasos de cálculo.
- `explanations.py`: notas por byte (`why.*`) y `calculate_steps()`; debe
  coincidir con `compute_code()`.
- `dump.py`: lectura de `.bin`, hexdump de texto e Intel HEX; escritura de
  binario/hexdump parcheando direcciones.
- `page.py`: selector de modelos (búsqueda + filtros por rango), campos,
  operaciones, resultado, banner, análisis y guía. `Invertir bytes` solo se
  muestra si `model.uses_93c46`. Al cambiar de modelo se conservan los bytes
  introducidos pero se limpian los resultados calculados.
- `guide.py`: guía HTML localizada con tablas XOR, módulo 8, SAFE, ejemplos y
  referencia de modelos.
- **No cambiar la lógica de cálculo sin actualizar/verificar
  `tests/golden_vectors.json`** (89 casos de referencia) y los tests del
  motor/servicio.

### Nombres de interfaz de Grundig (ES / EN)

- Comprobar / Check
- Reparar dump / Repair dump
- Calcular bytes / Calculate bytes
- Código objetivo / Target code
- Invertir bytes / Swap bytes (solo 93C46)
- Code active? / ¿Código activo? (se mantiene terminología del dominio)
- Limpiar campos / Clear fields

## Créditos

- Grundig está inspirado en **GRUNDIG Serial Code Calculator** de
  **stef_no1**. Mantener esta atribución en `README.md` y
  `generators/grundig/CREDITS.md`.
