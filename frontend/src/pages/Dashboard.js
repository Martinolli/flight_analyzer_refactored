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