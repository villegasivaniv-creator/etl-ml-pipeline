import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def load_to_parquet(
    df: pd.DataFrame,
    output_path: Path,
    raw_source_path: Path | None = None,
) -> Path:
    # Persiste el DataFrame procesado en formato Apache Parquet (compresión Snappy).
    if df.empty:
        raise ValueError("El DataFrame procesado está vacío; se cancela la exportación a Parquet.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(
        output_path,
        engine="pyarrow",
        compression="snappy",
        index=False,
    )

    parquet_kb = output_path.stat().st_size / 1024
    logger.info("Carga completada: archivo Parquet guardado en %s (%.1f KB).", output_path, parquet_kb)

    if raw_source_path and raw_source_path.exists():
        raw_kb = raw_source_path.stat().st_size / 1024
        compression_pct = ((raw_kb - parquet_kb) / raw_kb) * 100
        logger.info(
            "Eficiencia en disco: CSV crudo (%.1f KB) -> Parquet (%.1f KB) | Reducción: %.1f%%.",
            raw_kb,
            parquet_kb,
            compression_pct,
        )

    return output_path
