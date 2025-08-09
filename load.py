import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
import os
import logging
import time
from dotenv import load_dotenv

load_dotenv()  # Charge les variables d'environnement du fichier .env

logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WeatherLoader:
    def __init__(self):
        # Récupérer les variables individuelles
        host = os.getenv('DB_HOST')
        port = os.getenv('DB_PORT')
        db_name = os.getenv('DB_NAME')
        user = os.getenv('DB_USER')
        password = os.getenv('DB_PASSWORD')

        if not all([host, port, db_name, user, password]):
            raise ValueError("Une ou plusieurs variables d'environnement DB_* sont manquantes.")

        # Construire la chaîne de connexion SQLAlchemy PostgreSQL
        self.db_url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db_name}"

        self.engine = None
        self._connect_with_retry()
    
    def _connect_with_retry(self, max_retries=30):
        for attempt in range(max_retries):
            try:
                self.engine = create_engine(self.db_url)
                with self.engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                    logger.info(" Connexion PostgreSQL réussie")
                    return
            except Exception as e:
                logger.warning(f"Tentative {attempt + 1}/{max_retries} - PostgreSQL pas prêt: {e}")
                time.sleep(2)
        raise Exception(" Impossible de se connecter à PostgreSQL")
    
    def load_to_database(self, df: pd.DataFrame) -> bool:
        if df.empty:
            logger.warning("  Aucune donnée à charger")
            return False
        
        logger.info(f"Chargement de {len(df)} enregistrements...")
        
        try:
            timestamp_cols = ['extracted_at', 'processed_at', 'sunrise', 'sunset']
            for col in timestamp_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
            
            df.to_sql('weather_data', self.engine, if_exists='append', index=False, method='multi')
            
            logger.info(f"Chargement réussi: {len(df)} enregistrements")
            return True
        except Exception as e:
            logger.error(f" Erreur chargement: {e}")
            return False
    
    def get_connection_status(self) -> dict:
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT 
                        COUNT(*) as total_records,
                        COUNT(DISTINCT city) as unique_cities,
                        MAX(created_at) as last_insert
                    FROM weather_data
                """))
                row = result.fetchone()
                return {
                    'status': 'connected',
                    'total_records': row[0],
                    'unique_cities': row[1],
                    'last_insert': row[2]
                }
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

if __name__ == "__main__":
    loader = WeatherLoader()
    status = loader.get_connection_status()
    logger.info(f"Status DB: {status}")
