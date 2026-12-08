import logging
import sys

from src.config import PROCESSED_DATA_PATH, RAW_DATA_PATH
from src.extract import extract_data
from src.load import load_to_parquet
from src.transform import clean_dataset

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("etl_pipeline")


def run_pipeline() -> None:
    # Punto de entrada principal: ejecuta el flujo completo Extract -> Transform -> Load.
    logger.info("=== Iniciando Pipeline ETL de Ingesta y Limpieza ===")

    try:
        # 1. Extracción con optimización de memoria
        raw_df = extract_data(RAW_DATA_PATH)

        # 2. Transformación modular (normalización, deduplicación y nulos)
        clean_df = clean_dataset(raw_df)

        # 3. Carga en formato columnar Parquet
        output_file = load_to_parquet(
            df=clean_df,
            output_path=PROCESSED_DATA_PATH,
            raw_source_path=RAW_DATA_PATH,
        )

        logger.info("=== Pipeline finalizado con éxito | Salida: %s ===", output_file)

    except Exception as err:
        logger.critical("Fallo crítico durante la ejecución del pipeline: %s", err)
        sys.exit(1)


if __name__ == "__main__":
    run_pipeline()
