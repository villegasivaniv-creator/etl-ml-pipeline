from pathlib import Path

# Rutas del proyecto
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "taxis_raw.csv"
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "taxis_clean.parquet"

# Fuente pública del dataset (NYC Yellow Taxis - 6,433 registros)
DATASET_URL = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/taxis.csv"
DOWNLOAD_TIMEOUT = 20

# Esquema optimizado para lectura eficiente en memoria
RAW_DTYPES = {
    "passengers": "Int8",
    "distance": "float32",
    "fare": "float32",
    "tip": "float32",
    "tolls": "float32",
    "total": "float32",
    "color": "category",
    "payment": "category",
    "pickup_zone": "category",
    "dropoff_zone": "category",
    "pickup_borough": "category",
    "dropoff_borough": "category",
}

DATE_COLUMNS = ["pickup", "dropoff"]

# Columnas críticas que no admiten nulos para el modelado
CRITICAL_COLUMNS = ["pickup", "dropoff", "distance", "fare", "total"]
