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