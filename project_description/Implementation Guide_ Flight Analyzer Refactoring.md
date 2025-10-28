# Implementation Guide: Flight Analyzer Refactoring

**Author**: Manus AI  
**Date**: October 28, 2025  
**Version**: 1.0

---

## Table of Contents

1. [Backend Implementation](#1-backend-implementation)
2. [Frontend Implementation](#2-frontend-implementation)
3. [Migration Strategy](#3-migration-strategy)
4. [Testing Strategy](#4-testing-strategy)
5. [Deployment Guide](#5-deployment-guide)
6. [Performance Optimization](#6-performance-optimization)

---

## 1. Backend Implementation

### 1.1 FastAPI Application Structure

#### Main Application Entry Point

**File**: `backend/app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import data, charts, assistant
from app.core.config import settings

app = FastAPI(
    title="Flight Data Analyzer API",
    version="2.0.0",
    docs_url="/api/docs"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(data.router, prefix="/api/v1/data", tags=["data"])
app.include_router(charts.router, prefix="/api/v1/charts", tags=["charts"])
app.include_router(assistant.router, prefix="/api/v1/assistant", tags=["assistant"])

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

#### Configuration Management

**File**: `backend/app/core/config.py`

```python
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Flight Data Analyzer"
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    
    # S3/MinIO
    S3_ENDPOINT: str = "http://localhost:9000"
    S3_ACCESS_KEY: str
    S3_SECRET_KEY: str
    S3_BUCKET: str = "flight-data"
    
    # ChromaDB
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8000
    
    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4.1"
    
    # Performance
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024  # 500MB
    CACHE_TTL: int = 3600  # 1 hour
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 1.2 Data Processing API

**File**: `backend/app/api/v1/data.py`

```python
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from app.models.data import DataUploadResponse, DataInfoResponse
from app.tasks.process_data import process_flight_data_task
from app.core.storage import upload_to_s3
import uuid

router = APIRouter()

@router.post("/upload", response_model=DataUploadResponse)
async def upload_flight_data(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload a flight data CSV file for processing.
    Returns a task ID that can be used to check processing status.
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    # Generate unique file ID
    file_id = str(uuid.uuid4())
    
    # Upload to S3
    s3_key = f"uploads/{file_id}/{file.filename}"
    await upload_to_s3(file.file, s3_key)
    
    # Trigger background processing task
    task = process_flight_data_task.delay(file_id, s3_key)
    
    return DataUploadResponse(
        file_id=file_id,
        task_id=task.id,
        status="processing",
        message="File uploaded successfully. Processing started."
    )

@router.get("/{file_id}", response_model=DataInfoResponse)
async def get_data_info(file_id: str):
    """
    Retrieve information about a processed flight data file.
    """
    # Implementation to fetch from cache/database
    pass

@router.get("/{file_id}/columns")
async def get_data_columns(file_id: str):
    """
    Get list of available columns in the dataset.
    """
    pass

@router.post("/{file_id}/filter")
async def filter_data(file_id: str, filter_params: dict):
    """
    Apply filters to the dataset and return filtered results.
    """
    pass
```

### 1.3 Core Services

#### Data Processing Service

**File**: `backend/app/core/analysis.py`

```python
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from scipy import stats
from sklearn.preprocessing import StandardScaler

class FlightDataAnalyzer:
    """
    Core service for flight data analysis.
    Decoupled from any UI framework.
    """
    
    def __init__(self, dataframe: pd.DataFrame):
        self.df = dataframe
        self.numeric_columns = self._identify_numeric_columns()
    
    def _identify_numeric_columns(self) -> List[str]:
        """Identify numeric columns in the dataset."""
        return [col for col in self.df.columns 
                if pd.api.types.is_numeric_dtype(self.df[col])]
    
    def compute_basic_statistics(
        self, 
        columns: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, float]]:
        """
        Compute basic statistics for specified columns.
        
        Args:
            columns: List of column names. If None, uses all numeric columns.
            
        Returns:
            Dictionary mapping column names to their statistics.
        """
        if columns is None:
            columns = self.numeric_columns
        
        results = {}
        for col in columns:
            if col not in self.df.columns:
                continue
            
            data = self.df[col].dropna()
            results[col] = {
                'count': len(data),
                'mean': float(data.mean()),
                'std': float(data.std()),
                'min': float(data.min()),
                'max': float(data.max()),
                'median': float(data.median()),
                'q25': float(data.quantile(0.25)),
                'q75': float(data.quantile(0.75))
            }
        
        return results
    
    def detect_outliers(
        self, 
        columns: List[str], 
        method: str = 'iqr',
        threshold: float = 1.5
    ) -> Dict[str, Dict]:
        """
        Detect outliers in specified columns.
        
        Args:
            columns: List of column names to analyze
            method: 'iqr', 'zscore', or 'modified_zscore'
            threshold: Threshold for outlier detection
            
        Returns:
            Dictionary with outlier information for each column
        """
        results = {}
        
        for col in columns:
            if col not in self.numeric_columns:
                continue
            
            data = self.df[col].dropna()
            
            if method == 'iqr':
                q1 = data.quantile(0.25)
                q3 = data.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - threshold * iqr
                upper_bound = q3 + threshold * iqr
                outliers = (data < lower_bound) | (data > upper_bound)
            
            elif method == 'zscore':
                z_scores = np.abs(stats.zscore(data))
                outliers = z_scores > threshold
            
            elif method == 'modified_zscore':
                median = np.median(data)
                mad = np.median(np.abs(data - median))
                modified_z_scores = 0.6745 * (data - median) / mad
                outliers = np.abs(modified_z_scores) > threshold
            
            results[col] = {
                'outlier_count': int(outliers.sum()),
                'outlier_percentage': float(outliers.sum() / len(data) * 100),
                'outlier_indices': outliers[outliers].index.tolist()[:100]  # Limit to first 100
            }
        
        return results
    
    def compute_correlation_matrix(
        self, 
        columns: Optional[List[str]] = None,
        method: str = 'pearson'
    ) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Compute correlation matrix and identify strongest correlations.
        
        Args:
            columns: List of columns to include
            method: 'pearson', 'spearman', or 'kendall'
            
        Returns:
            Tuple of (correlation matrix, list of strongest correlations)
        """
        if columns is None:
            columns = self.numeric_columns
        
        # Compute correlation matrix
        corr_matrix = self.df[columns].corr(method=method)
        
        # Extract strongest correlations
        correlations = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                correlations.append({
                    'param1': corr_matrix.columns[i],
                    'param2': corr_matrix.columns[j],
                    'correlation': float(corr_matrix.iloc[i, j])
                })
        
        # Sort by absolute correlation value
        correlations.sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return corr_matrix, correlations
    
    def analyze_trends(
        self, 
        time_column: str,
        value_columns: List[str],
        time_window: Optional[Tuple[float, float]] = None
    ) -> Dict[str, Dict]:
        """
        Analyze trends in specified columns over time.
        
        Args:
            time_column: Name of the time column
            value_columns: List of value columns to analyze
            time_window: Optional (start, end) tuple to filter data
            
        Returns:
            Dictionary with trend information for each column
        """
        df = self.df.copy()
        
        # Apply time window filter if specified
        if time_window:
            start, end = time_window
            df = df[(df[time_column] >= start) & (df[time_column] <= end)]
        
        results = {}
        
        for col in value_columns:
            if col not in self.numeric_columns:
                continue
            
            x = df[time_column].values
            y = df[col].values
            
            # Remove NaN values
            mask = ~np.isnan(y)
            x = x[mask]
            y = y[mask]
            
            if len(x) < 2:
                continue
            
            # Linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            
            # Determine trend direction
            if abs(slope) < std_err:
                direction = 'stable'
            elif slope > 0:
                direction = 'increasing'
            else:
                direction = 'decreasing'
            
            results[col] = {
                'slope': float(slope),
                'intercept': float(intercept),
                'r_squared': float(r_value ** 2),
                'p_value': float(p_value),
                'direction': direction,
                'std_error': float(std_err)
            }
        
        return results
```

### 1.4 Celery Task Queue

**File**: `backend/app/tasks/celery_app.py`

```python
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "flight_analyzer",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100
)
```

**File**: `backend/app/tasks/process_data.py`

```python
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
```

### 1.5 Caching Layer

**File**: `backend/app/core/cache.py`

```python
import redis
from app.core.config import settings
from typing import Optional
import json

# Redis client
redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True
)

def get_cache(key: str) -> Optional[str]:
    """Retrieve value from cache."""
    return redis_client.get(key)

def set_cache(key: str, value: str, ttl: int = None):
    """Store value in cache with optional TTL."""
    if ttl:
        redis_client.setex(key, ttl, value)
    else:
        redis_client.set(key, value)

def delete_cache(key: str):
    """Delete key from cache."""
    redis_client.delete(key)

def cache_statistics(file_id: str, stats: dict, ttl: int = 3600):
    """Cache statistical analysis results."""
    key = f"stats:{file_id}"
    set_cache(key, json.dumps(stats), ttl)

def get_cached_statistics(file_id: str) -> Optional[dict]:
    """Retrieve cached statistics."""
    key = f"stats:{file_id}"
    cached = get_cache(key)
    return json.loads(cached) if cached else None
```

---

## 2. Frontend Implementation

### 2.1 React Application Structure

#### Main App Component

**File**: `frontend/src/App.js`

```javascript
import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import store from './state/store';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Assistant from './pages/Assistant';
import './App.css';

function App() {
  return (
    <Provider store={store}>
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/assistant" element={<Assistant />} />
          </Routes>
        </Layout>
      </Router>
    </Provider>
  );
}

export default App;
```

### 2.2 API Service Layer

**File**: `frontend/src/services/api.js`

```javascript
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Data API
export const dataAPI = {
  uploadFile: async (file, onProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await apiClient.post('/data/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        if (onProgress) onProgress(percentCompleted);
      },
    });
    
    return response.data;
  },
  
  getDataInfo: async (fileId) => {
    const response = await apiClient.get(`/data/${fileId}`);
    return response.data;
  },
  
  getColumns: async (fileId) => {
    const response = await apiClient.get(`/data/${fileId}/columns`);
    return response.data;
  },
  
  filterData: async (fileId, filters) => {
    const response = await apiClient.post(`/data/${fileId}/filter`, filters);
    return response.data;
  },
};

// Charts API
export const chartsAPI = {
  createChart: async (fileId, chartConfig) => {
    const response = await apiClient.post('/charts/', {
      file_id: fileId,
      ...chartConfig,
    });
    return response.data;
  },
  
  getChart: async (chartId) => {
    const response = await apiClient.get(`/charts/${chartId}`);
    return response.data;
  },
  
  exportChart: async (chartId, format) => {
    const response = await apiClient.get(`/charts/${chartId}/export`, {
      params: { format },
      responseType: 'blob',
    });
    return response.data;
  },
};

// Assistant API
export const assistantAPI = {
  sendQuery: async (query, fileId, conversationId) => {
    const response = await apiClient.post('/assistant/query', {
      query,
      file_id: fileId,
      conversation_id: conversationId,
    });
    return response.data;
  },
  
  getConversation: async (conversationId) => {
    const response = await apiClient.get(`/assistant/conversation/${conversationId}`);
    return response.data;
  },
};

export default apiClient;
```

### 2.3 State Management with Redux

**File**: `frontend/src/state/store.js`

```javascript
import { configureStore } from '@reduxjs/toolkit';
import dataReducer from './slices/dataSlice';
import chartsReducer from './slices/chartsSlice';
import assistantReducer from './slices/assistantSlice';

export const store = configureStore({
  reducer: {
    data: dataReducer,
    charts: chartsReducer,
    assistant: assistantReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // Ignore these action types
        ignoredActions: ['data/uploadFile/pending'],
      },
    }),
});

export default store;
```

**File**: `frontend/src/state/slices/dataSlice.js`

```javascript
import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { dataAPI } from '../../services/api';

// Async thunks
export const uploadFile = createAsyncThunk(
  'data/uploadFile',
  async ({ file, onProgress }, { rejectWithValue }) => {
    try {
      const response = await dataAPI.uploadFile(file, onProgress);
      return response;
    } catch (error) {
      return rejectWithValue(error.response.data);
    }
  }
);

export const fetchDataInfo = createAsyncThunk(
  'data/fetchDataInfo',
  async (fileId, { rejectWithValue }) => {
    try {
      const response = await dataAPI.getDataInfo(fileId);
      return response;
    } catch (error) {
      return rejectWithValue(error.response.data);
    }
  }
);

// Slice
const dataSlice = createSlice({
  name: 'data',
  initialState: {
    currentFileId: null,
    fileInfo: null,
    columns: [],
    uploadProgress: 0,
    loading: false,
    error: null,
  },
  reducers: {
    clearData: (state) => {
      state.currentFileId = null;
      state.fileInfo = null;
      state.columns = [];
      state.uploadProgress = 0;
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(uploadFile.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(uploadFile.fulfilled, (state, action) => {
        state.loading = false;
        state.currentFileId = action.payload.file_id;
      })
      .addCase(uploadFile.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(fetchDataInfo.fulfilled, (state, action) => {
        state.fileInfo = action.payload;
        state.columns = action.payload.columns;
      });
  },
});

export const { clearData } = dataSlice.actions;
export default dataSlice.reducer;
```

### 2.4 Dashboard Component

**File**: `frontend/src/pages/Dashboard.js`

```javascript
import React, { useState, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { uploadFile, fetchDataInfo } from '../state/slices/dataSlice';
import FileUpload from '../components/FileUpload';
import ChartGrid from '../components/ChartGrid';
import StatisticsPanel from '../components/StatisticsPanel';
import './Dashboard.css';

function Dashboard() {
  const dispatch = useDispatch();
  const { currentFileId, fileInfo, loading } = useSelector((state) => state.data);
  
  const handleFileUpload = async (file) => {
    const result = await dispatch(uploadFile({ file }));
    if (result.payload && result.payload.file_id) {
      // Poll for processing completion
      pollDataInfo(result.payload.file_id);
    }
  };
  
  const pollDataInfo = (fileId) => {
    const interval = setInterval(async () => {
      const result = await dispatch(fetchDataInfo(fileId));
      if (result.payload && result.payload.status === 'ready') {
        clearInterval(interval);
      }
    }, 2000);
  };
  
  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Flight Data Analyzer</h1>
      </header>
      
      {!currentFileId ? (
        <div className="upload-section">
          <FileUpload onUpload={handleFileUpload} loading={loading} />
        </div>
      ) : (
        <div className="analysis-section">
          <StatisticsPanel fileInfo={fileInfo} />
          <ChartGrid fileId={currentFileId} />
        </div>
      )}
    </div>
  );
}

export default Dashboard;
```

---

## 3. Migration Strategy

### 3.1 Parallel Development Approach

To minimize disruption, we recommend running the old and new systems in parallel during the transition period:

1. **Phase 1 (Weeks 1-3)**: Develop backend API while keeping Streamlit app running
2. **Phase 2 (Weeks 4-7)**: Develop frontend while backend is tested
3. **Phase 3 (Week 8)**: Run both systems in parallel for user testing
4. **Phase 4 (Week 9)**: Gradual migration of users to new system
5. **Phase 5 (Week 10)**: Decommission Streamlit app

### 3.2 Data Migration

The existing ChromaDB database and knowledge base PDFs can be migrated directly:

```bash
# Copy ChromaDB data
cp -r .ragdb_backup /new_backend/data/chromadb/

# Copy knowledge base
cp -r docs/knowledge_base /new_backend/data/knowledge_base/
```

### 3.3 Feature Parity Checklist

Before decommissioning the old system, ensure feature parity:

- [ ] CSV file upload and processing
- [ ] Time-series chart creation
- [ ] Statistical analysis (correlation, outliers, trends)
- [ ] Frequency domain analysis (FFT, PSD)
- [ ] Multi-parameter visualization
- [ ] Dashboard layouts
- [ ] Export functionality (PNG, HTML, PDF, ZIP)
- [ ] RAG knowledge assistant
- [ ] Natural language querying
- [ ] Report generation

---

## 4. Testing Strategy

### 4.1 Backend Testing

**Unit Tests**: Test individual functions and services

```python
# backend/tests/test_analysis.py
import pytest
import pandas as pd
from app.core.analysis import FlightDataAnalyzer

def test_compute_basic_statistics():
    df = pd.DataFrame({
        'altitude': [1000, 1100, 1200, 1300],
        'airspeed': [120, 125, 130, 135]
    })
    
    analyzer = FlightDataAnalyzer(df)
    stats = analyzer.compute_basic_statistics(['altitude'])
    
    assert 'altitude' in stats
    assert stats['altitude']['mean'] == 1150.0
    assert stats['altitude']['min'] == 1000.0
    assert stats['altitude']['max'] == 1300.0
```

**Integration Tests**: Test API endpoints

```python
# backend/tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_upload_file():
    with open('test_data.csv', 'rb') as f:
        response = client.post(
            "/api/v1/data/upload",
            files={"file": ("test_data.csv", f, "text/csv")}
        )
    
    assert response.status_code == 200
    assert "file_id" in response.json()
```

### 4.2 Frontend Testing

**Component Tests**: Test individual React components

```javascript
// frontend/src/components/__tests__/FileUpload.test.js
import { render, screen, fireEvent } from '@testing-library/react';
import FileUpload from '../FileUpload';

test('renders file upload component', () => {
  render(<FileUpload onUpload={jest.fn()} />);
  const uploadButton = screen.getByText(/upload/i);
  expect(uploadButton).toBeInTheDocument();
});
```

**End-to-End Tests**: Test complete user workflows

```javascript
// frontend/cypress/e2e/upload_and_analyze.cy.js
describe('Upload and Analyze Workflow', () => {
  it('should upload file and display charts', () => {
    cy.visit('/');
    cy.get('input[type="file"]').selectFile('test_data.csv');
    cy.contains('Upload').click();
    cy.contains('Processing', { timeout: 10000 }).should('be.visible');
    cy.contains('Analysis Complete', { timeout: 60000 }).should('be.visible');
    cy.get('.chart-container').should('have.length.greaterThan', 0);
  });
});
```

---

## 5. Deployment Guide

### 5.1 Docker Compose Setup

**File**: `docker-compose.yml`

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis
      - CHROMA_HOST=chromadb
      - S3_ENDPOINT=http://minio:9000
    depends_on:
      - redis
      - chromadb
      - minio
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  celery_worker:
    build: ./backend
    command: celery -A app.tasks.celery_app worker --loglevel=info
    environment:
      - REDIS_HOST=redis
      - S3_ENDPOINT=http://minio:9000
    depends_on:
      - redis
      - minio
    volumes:
      - ./backend:/app

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - REACT_APP_API_URL=http://localhost:8000/api/v1
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm start

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8001:8000"
    volumes:
      - chroma_data:/chroma/chroma

  minio:
    image: minio/minio:latest
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    command: server /data --console-address ":9001"
    volumes:
      - minio_data:/data

volumes:
  redis_data:
  chroma_data:
  minio_data:
```

### 5.2 Production Deployment

For production deployment on cloud platforms:

**AWS Deployment**:

- Backend: AWS ECS/Fargate or EC2 with Auto Scaling
- Frontend: S3 + CloudFront CDN
- Redis: AWS ElastiCache
- Storage: S3
- Vector DB: Self-hosted ChromaDB or managed Pinecone

**GCP Deployment**:

- Backend: Cloud Run or GKE
- Frontend: Firebase Hosting or Cloud Storage + CDN
- Redis: Cloud Memorystore
- Storage: Cloud Storage
- Vector DB: Self-hosted or Vertex AI Vector Search

---

## 6. Performance Optimization

### 6.1 Backend Optimizations

**Caching Strategy**:

```python
# Implement multi-level caching
# L1: In-memory (LRU cache)
# L2: Redis (distributed)
# L3: S3 (persistent)

from functools import lru_cache

@lru_cache(maxsize=100)
def get_column_statistics(file_id: str, column: str):
    # Check Redis
    cached = get_cache(f"stats:{file_id}:{column}")
    if cached:
        return json.loads(cached)
    
    # Compute and cache
    stats = compute_statistics(file_id, column)
    set_cache(f"stats:{file_id}:{column}", json.dumps(stats), ttl=3600)
    return stats
```

**Database Query Optimization**:

```python
# Use connection pooling
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=0
)
```

### 6.2 Frontend Optimizations

**Code Splitting**:

```javascript
// Lazy load heavy components
import React, { lazy, Suspense } from 'react';

const ChartGrid = lazy(() => import('./components/ChartGrid'));
const Assistant = lazy(() => import('./pages/Assistant'));

function App() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <ChartGrid />
    </Suspense>
  );
}
```

**Data Virtualization**:

```javascript
// Use react-window for large lists
import { FixedSizeList } from 'react-window';

function DataTable({ data }) {
  const Row = ({ index, style }) => (
    <div style={style}>{data[index]}</div>
  );
  
  return (
    <FixedSizeList
      height={600}
      itemCount={data.length}
      itemSize={35}
      width="100%"
    >
      {Row}
    </FixedSizeList>
  );
}
```

---

## Conclusion

This implementation guide provides a comprehensive roadmap for refactoring the Flight Data Analyzer application. By following these guidelines and best practices, you will create a scalable, performant, and maintainable system that addresses all the limitations of the current Streamlit-based architecture.

The key to success is maintaining a clear separation of concerns, implementing proper caching and optimization strategies, and thoroughly testing each component before integration. The phased approach allows for incremental progress while minimizing risk and disruption to existing users.
