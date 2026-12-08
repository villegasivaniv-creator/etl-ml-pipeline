import logging
import re

import pandas as pd

from src.config import CRITICAL_COLUMNS

logger = logging.getLogger(__name__)


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    # Estandariza todos los nombres de columnas a formato snake_case sin caracteres especiales.
    df = df.copy()
    normalized_cols = []

    for col in df.columns:
        clean = str(col).strip()
        clean = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", clean)
        clean = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", clean)
        clean = re.sub(r"[\s\-]+", "_", clean)
        clean = re.sub(r"[^a-zA-Z0-9_]", "", clean)
        clean = re.sub(r"_+", "_", clean).strip("_").lower()
        normalized_cols.append(clean)

    df.columns = normalized_cols
    logger.info("Nombres de columnas normalizados a snake_case (%d columnas).", len(df.columns))
    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    # Elimina registros duplicados exactos y registra la cantidad descartada.
    initial_rows = len(df)
    df_dedup = df.drop_duplicates().reset_index(drop=True)
    removed = initial_rows - len(df_dedup)
    logger.info("Deduplicación completada: %d filas duplicadas eliminadas.", removed)
    return df_dedup


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    # Aplica una estrategia justificada de tratamiento de nulos según tipo y criticidad.
    df = df.copy()
    initial_nulls = int(df.isna().sum().sum())

    # 1. Descartar filas con nulos en variables críticas del negocio/target
    critical_present = [c for c in CRITICAL_COLUMNS if c in df.columns]
    rows_before = len(df)
    df = df.dropna(subset=critical_present).reset_index(drop=True)
    dropped_critical = rows_before - len(df)

    # 2. Imputar columnas categóricas con 'unknown' para preservar viajes válidos sin sesgar categorías
    cat_cols = df.select_dtypes(include=["category", "object", "string"]).columns
    for col in cat_cols:
        if df[col].isna().any():
            if isinstance(df[col].dtype, pd.CategoricalDtype):
                if "unknown" not in df[col].cat.categories:
                    df[col] = df[col].cat.add_categories(["unknown"])
            df[col] = df[col].fillna("unknown")

    # 3. Imputar columnas numéricas no críticas con la mediana (robusta ante valores atípicos)
    num_cols = df.select_dtypes(include=["number"]).columns
    for col in num_cols:
        if df[col].isna().any():
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)

    final_nulls = int(df.isna().sum().sum())
    logger.info(
        "Tratamiento de nulos: %d nulos iniciales -> %d nulos finales | %d filas descartadas por campos críticos.",
        initial_nulls,
        final_nulls,
        dropped_critical,
    )
    return df


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    # Genera variables analíticas limpias y filtra anomalías operativas evidentes.
    df = df.copy()

    if {"pickup", "dropoff"}.issubset(df.columns):
        duration = (df["dropoff"] - df["pickup"]).dt.total_seconds() / 60.0
        df["trip_duration_min"] = duration.round(2).astype("float32")

    valid_mask = (df["fare"] >= 0) & (df["total"] >= 0)
    if "trip_duration_min" in df.columns:
        valid_mask &= df["trip_duration_min"] >= 0

    invalid_rows = int((~valid_mask).sum())
    df = df.loc[valid_mask].reset_index(drop=True)

    logger.info(
        "Transformación de negocio completada: %d registros inválidos filtrados | Total final: %d filas.",
        invalid_rows,
        len(df),
    )
    return df


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    # Orquesta de forma secuencial y modular todas las etapas de limpieza.
    df_clean = normalize_column_names(df)
    df_clean = remove_duplicates(df_clean)
    df_clean = handle_missing_values(df_clean)
    df_clean = add_derived_features(df_clean)
    return df_clean
