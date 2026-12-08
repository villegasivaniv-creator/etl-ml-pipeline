# Pipeline Modular de Ingesta, Limpieza y Carga (ETL) para Machine Learning

## Objetivo Operativo
Automatizar la ingesta, limpieza y serialización eficiente de registros de viajes urbanos (NYC Yellow Taxis) hacia formato Apache Parquet para **entrenar modelos supervisados que estimen tarifa total y propina esperada en la planificación operativa de flotas**.

## Hipótesis Analíticas (Enfoque Neutro)
- **H1:** Los viajes abonados con tarjeta de crédito presentan una distribución de propinas (`tip`) diferente a la de los viajes abonados en efectivo.
- **H2:** La distancia recorrida (`distance`) y la duración del viaje (`trip_duration_min`) se asocian con variaciones significativas en la tarifa total (`total`) según el distrito de origen (`pickup_borough`).

---

## Arquitectura y Modularización del Repositorio

El proyecto separa estrictamente la orquestación de la lógica de negocio para evitar scripts monolíticos y facilitar pruebas unitarias y mantenimiento:

```text
etl-ml-pipeline/
├── data/
│   ├── raw/                 # Almacena el CSV crudo localmente (ignorado en Git)
│   └── processed/           # Almacena el Parquet procesado localmente (ignorado en Git)
├── src/
│   ├── __init__.py          # Inicialización del paquete modular
│   ├── config.py            # Rutas, parámetros, fuente de datos y diccionario de dtypes
│   ├── extract.py           # Descarga automática y lectura con optimización de RAM
│   ├── transform.py         # Normalización, deduplicación, nulos y variables derivadas
│   └── load.py              # Validación y persistencia columnar en Apache Parquet
├── .gitignore               # Excluye datasets pesados, artefactos, .venv y cachés
├── main.py                  # Orquestador del flujo completo (E -> T -> L)
├── README.md                # Documentación técnica y guía de reproducibilidad
└── requirements.txt         # Dependencias del proyecto
```

---

## Etapas del Pipeline ETL

### 1. Extracción y Optimización de Memoria (`src/extract.py`)
- Verifica la existencia del archivo crudo en `data/raw/taxis_raw.csv`; si no existe, lo descarga automáticamente desde la fuente pública (`mwaskom/seaborn-data`).
- Aplica tipado explícito durante la lectura (`Int8`, `float32`, `category` y `datetime64[ns]`) en lugar de los tipos por defecto (`int64`, `float64`, `object`), reduciendo drásticamente el consumo de memoria RAM y registrando el ahorro porcentual en consola.

### 2. Limpieza y Transformación (`src/transform.py`)
La lógica está encapsulada en funciones independientes orquestadas por `clean_dataset()`:
- **`normalize_column_names()`:** Estandariza nombres a `snake_case`, elimina espacios y caracteres especiales.
- **`remove_duplicates()`:** Detecta y elimina filas duplicadas exactas reportando el conteo exacto.
- **`handle_missing_values()`:**
  - *Campos críticos (`pickup`, `dropoff`, `distance`, `fare`, `total`):* Se eliminan registros incompletos porque invalidan el cálculo de tarifa y el entrenamiento supervisado.
  - *Variables categóricas (`payment`, `pickup_zone`, `dropoff_zone`, `pickup_borough`, `dropoff_borough`):* Se imputan como `"unknown"` para conservar registros con métricas financieras válidas sin introducir sesgo artificial hacia la categoría mayoritaria.
  - *Variables numéricas no críticas:* Se imputan con la mediana por ser robusta frente a valores atípicos.
- **`add_derived_features()`:** Calcula `trip_duration_min` en `float32` y filtra registros físicamente inválidos (tarifas o duraciones negativas).

### 3. Carga en Formato Parquet (`src/load.py`)
Exporta el dataset limpio a `data/processed/taxis_clean.parquet` utilizando `pyarrow` con compresión `snappy` y reporta la reducción de peso en disco frente al CSV original.

---

## Justificación Técnica: ¿Por qué Apache Parquet para Machine Learning?

| Dimensión | CSV (Texto Plano) | Apache Parquet (Columnar) | Impacto en Machine Learning |
| :--- | :--- | :--- | :--- |
| **Almacenamiento** | Orientado a filas, sin compresión nativa. | Orientado a columnas con compresión `snappy`. | Reduce el espacio en disco entre un 60 % y 80 % en datasets tabulares. |
| **Preservación de Esquema** | Pierde tipos de datos; Pandas debe re-inferir `object`/`float64` en cada lectura. | Guarda metadatos de esquema (`float32`, `category`, `datetime`). | Mantiene el ahorro de RAM de forma persistente entre etapas de entrenamiento. |
| **Velocidad de Lectura (I/O)** | Obliga a parsear todas las columnas y filas de texto. | Soporta *column pruning* y *predicate pushdown* (lee solo las features requeridas). | Acelera iteraciones de entrenamiento, validación cruzada y carga en Dask/Spark. |

---

## Diccionario de Datos de Salida (`taxis_clean.parquet`)

### 1. Features de Entrada
| Columna | Tipo Parquet | Descripción |
| :--- | :--- | :--- |
| `pickup` / `dropoff` | `datetime64[ns]` | Fechas y horas exactas de inicio y fin del viaje. |
| `passengers` | `Int8` | Cantidad de pasajeros transportados. |
| `distance` | `float32` | Distancia del recorrido en millas. |
| `color` | `category` | Tipo de licencia del taxi (`yellow` / `green`). |
| `payment` | `category` | Medio de pago (`credit card`, `cash`, `unknown`). |
| `pickup_borough` / `dropoff_borough` | `category` | Distrito de origen y destino (nulos imputados como `unknown`). |
| `pickup_zone` / `dropoff_zone` | `category` | Zona específica de origen y destino. |

### 2. Variables Derivadas
| Columna | Tipo Parquet | Descripción |
| :--- | :--- | :--- |
| `trip_duration_min` | `float32` | Duración neta del viaje en minutos (`dropoff - pickup`). |

### 3. Variables Financieras / Target Potencial
| Columna | Tipo Parquet | Descripción |
| :--- | :--- | :--- |
| `fare` | `float32` | Tarifa base regulada del trayecto (USD). |
| `tolls` | `float32` | Peajes acumulados durante el viaje (USD). |
| `tip` | `float32` | Propina registrada (USD) — *variable objetivo candidata*. |
| `total` | `float32` | Monto total cobrado al pasajero (USD) — *variable objetivo candidata*. |

---

## Instalación y Ejecución

1. Clonar el repositorio:
```bash
git clone https://github.com/villegasivaniv-creator/etl-ml-pipeline.git
cd etl-ml-pipeline
```

2. Crear y activar el entorno virtual:
```bash
py -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate
```

3. Instalar dependencias:
```bash
python -m pip install -r requirements.txt
```

4. Ejecutar el pipeline completo:
```bash
python main.py
```

Al finalizar, el archivo procesado quedará disponible en `data/processed/taxis_clean.parquet` (excluido del control de versiones mediante `.gitignore` junto con el CSV crudo para mantener el repositorio liviano).

---

## Resultados Reales de Ejecución (Benchmark)

| Métrica | Antes (Por Defecto / CSV) | Después (Optimizado / Parquet) | Impacto |
| :--- | :---: | :---: | :---: |
| **Consumo de RAM** | 1.349,3 KB | 311,1 KB | **-76,9 %** |
| **Peso en disco** | 849,0 KB | 203,5 KB | **-76,0 %** |
| **Valores nulos** | 186 celdas | 0 celdas | **-100 %** |
| **Dimensiones finales** | 6.433 x 14 | 6.433 x 15 | +1 feature derivada |
