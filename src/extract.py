import logging
from pathlib import Path

import pandas as pd
import requests

from src.config import DATASET_URL, DATE_COLUMNS, DOWNLOAD_TIMEOUT, RAW_DTYPES

logger = logging.getLogger(__name__)


def ensure_dataset_available(raw_path: Path, url: str = DATASET_URL) -> Path:
    # Verifica si el CSV existe localmente; si no, lo descarga de la fuente pública.
    if raw_path.exists():
        logger.info("Dataset local encontrado en: %s", raw_path)
        return raw_path

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info("Dataset local no encontrado. Descargando desde fuente pública...")

    try:
        response = requests.get(url, timeout=DOWNLOAD_TIMEOUT)
        response.raise_for_status()
        raw_path.write_bytes(response.content)
        size_kb = raw_path.stat().st_size / 1024
        logger.info("Descarga completada: %s (%.1f KB).", raw_path.name, size_kb)
    except requests.exceptions.RequestException as err:
        logger.error("No se pudo descargar el dataset desde %s: %s", url, err)
        raise

    return raw_path


def extract_data(raw_path: Path) -> pd.DataFrame:
    # Lee el dataset CSV aplicando tipos de datos optimizados y reporta el ahorro de RAM.
    ensure_dataset_available(raw_path)

    # Medición base (lectura sin optimización de tipos) para auditoría de eficiencia
    baseline_df = pd.read_csv(raw_path)
    baseline_mem_kb = baseline_df.memory_usage(deep=True).sum() / 1024
    del baseline_df

    # Lectura optimizada con dtypes estrictos y parseo nativo de fechas
    df = pd.read_csv(
        raw_path,
        dtype=RAW_DTYPES,
        parse_dates=DATE_COLUMNS,
    )
    optimized_mem_kb = df.memory_usage(deep=True).sum() / 1024
    reduction_pct = ((baseline_mem_kb - optimized_mem_kb) / baseline_mem_kb) * 100

    logger.info(
        "Extracción completada: %d filas x %d columnas.",
        df.shape[0],
        df.shape[1],
    )
    logger.info(
        "Optimización de memoria: %.1f KB (por defecto) -> %.1f KB (optimizado) | Ahorro: %.1f%%.",
        baseline_mem_kb,
        optimized_mem_kb,
        reduction_pct,
    )
    return df
