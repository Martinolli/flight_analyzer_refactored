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