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