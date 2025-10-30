from app.tasks.celery_app import celery_app
from app.core.storage import download_from_s3, upload_to_s3
from app.core.analysis import FlightDataAnalyzer
from app.core.cache import set_cache, get_cache
import pandas as pd
import json

@celery_app.task(bind=True)
def process_flight_data_task(self, file_id: str, s3_key: str):
    """
    Background task to process uploaded flight data.
    
    Steps:
    1. Download file from S3
    2. Parse CSV and validate
    3. Compute basic statistics
    4. Generate embeddings for RAG
    5. Cache results
    6. Update task status
    """
    try:
        # Update task state
        self.update_state(state='PROCESSING', meta={'step': 'downloading'})
        
        # Download file from S3
        file_content = download_from_s3(s3_key)
        
        # Parse CSV
        self.update_state(state='PROCESSING', meta={'step': 'parsing'})
        df = pd.read_csv(file_content)
        
        # Validate data
        if df.empty:
            raise ValueError("Empty dataset")
        
        # Initialize analyzer
        self.update_state(state='PROCESSING', meta={'step': 'analyzing'})
        analyzer = FlightDataAnalyzer(df)
        
        # Compute statistics
        stats = analyzer.compute_basic_statistics()
        
        # Cache results
        self.update_state(state='PROCESSING', meta={'step': 'caching'})
        cache_data = {
            'file_id': file_id,
            'row_count': len(df),
            'column_count': len(df.columns),
            'columns': df.columns.tolist(),
            'statistics': stats,
            'numeric_columns': analyzer.numeric_columns
        }
        set_cache(f"data:{file_id}:info", json.dumps(cache_data), ttl=3600)
        
        # Store processed data (could be Parquet for efficiency)
        processed_key = f"processed/{file_id}/data.parquet"
        df.to_parquet(f"/tmp/{file_id}.parquet")
        with open(f"/tmp/{file_id}.parquet", 'rb') as f:
            upload_to_s3(f, processed_key)
        
        return {
            'status': 'completed',
            'file_id': file_id,
            'row_count': len(df),
            'column_count': len(df.columns)
        }
    
    except Exception as e:
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise