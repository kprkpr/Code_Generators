# Generators

Aplicación de escritorio multiplataforma para generar códigos. Incluye un
sistema de páginas de generadores y, como primer generador, el calculador de
códigos para radios **Grundig**.

## Características de Grundig

- Catálogo de 52 modelos con buscador y filtros por rango (`0000-1999` /
  `0000-9999`), agrupados por familia, con su EEPROM, distribución de
  direcciones y avisos de ubicación alternativa.
- Campos de bytes con validación hexadecimal, direcciones según el layout del
  modelo, colores de estado (verde / amarillo / rojo) con icono y texto, y
  espejos de solo lectura.
- Operaciones completas: **Comprobar**, **Reparar dump** (desde los
  bytes 1/2 o desde SAFE + bytes 5/6), **Calcular bytes**, **Invertir
  bytes** (solo en modelos 93C46), **Code active?**, **Limpiar campos** y
  control de SAFE / `or:`.
- Resultado destacado con CODE, SAFE, timer y estado activo/inactivo, con
  botón para copiar el CODE.
- Panel de análisis que explica cada byte y muestra el cálculo paso a paso
  del CODE (A, B, C, D, XOR, módulo 8, BASE, EXTRA y TOTAL).
- Carga de volcados de EEPROM en binario (`.bin`), hexdump de texto o Intel
  HEX, con vista de bytes aplicados y exportación del volcado parcheado en
  binario o hexdump.
- Guía integrada con instrucciones, tablas XOR y módulo 8, tabla SAFE/timer,
  ejemplos resueltos y referencia de los 52 modelos.
- Interfaz bilingüe español/inglés con cambio en caliente y temas claro y
  oscuro. Se recuerdan idioma, tema, último modelo y geometría de la ventana.

## Requisitos

- Python 3.10 o superior
- PySide6 (`pip install -r requirements.txt`)

## Ejecutar

```bash
python3 main.py
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Los tests de interfaz usan el modo `offscreen` de Qt, por lo que no necesitan
pantalla.

## Estructura

```text
Code_Generators/
├── main.py
├── requirements.txt
├── app/
│   ├── main_window.py        # ventana principal, navegación, idioma y tema
│   ├── i18n.py               # traducciones con cambio en caliente
│   ├── theme.py              # paletas y hoja de estilos QSS
│   ├── locales/              # es.json, en.json
│   └── widgets/              # componentes reutilizables (ByteField, Card, Banner…)
├── generators/
│   ├── __init__.py           # registro de generadores
│   ├── base.py               # contrato GeneratorSpec
│   └── grundig/
│       ├── catalog.py        # 52 modelos y layouts de direcciones
│       ├── engine.py         # lógica de cálculo (sin dependencias de UI)
│       ├── service.py        # operaciones de alto nivel y análisis
│       ├── explanations.py   # notas por byte y pasos de cálculo
│       ├── dump.py           # lectura/escritura de volcados
│       ├── guide.py          # generación de la guía HTML
│       ├── page.py           # pantalla del generador Grundig
│       └── CREDITS.md        # créditos del generador
└── tests/
    ├── test_engine.py
    ├── test_golden_vectors.py + golden_vectors.json
    ├── test_service.py
    ├── test_dump.py
    ├── test_i18n.py
    └── test_ui.py
```

## Añadir un generador

1. Crea un paquete en `generators/<nombre>/` con su lógica (sin Qt), su capa
   de servicio y una página `QWidget` que reciba `(i18n, theme, settings)`.
2. Regístralo en `generators/__init__.py` devolviendo un `GeneratorSpec` con
   su `id`, claves de traducción y fábrica de página.
3. Añade las cadenas en `app/locales/es.json` y `app/locales/en.json`.

La barra lateral y el cambio de idioma/tema funcionan automáticamente para
cualquier generador registrado.

## Créditos

- **Grundig**: la inspiración para este generador está en el programa
  **GRUNDIG Serial Code Calculator** de **stef_no1**.
