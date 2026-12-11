import axios from 'axios';

const API_BASE = '/api';

export const api = {
  // General & Setup
  getOverview: () => axios.get(`${API_BASE}/overview`),
  uploadDataset: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return axios.post(`${API_BASE}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  loadDemo: () => axios.post(`${API_BASE}/load-demo`),
  updateLearningMode: (taskType, targetColumn) =>
    axios.post(`${API_BASE}/learning-mode`, {
      task_type: taskType,
      target_column: targetColumn
    }),

  // Statistics & Distributions
  getStatistics: () => axios.get(`${API_BASE}/statistics`),
  getDistribution: (column, bins = 15) =>
    axios.get(`${API_BASE}/distribution/${encodeURIComponent(column)}?bins=${bins}`),
  getSampleRows: (n = 12) => axios.get(`${API_BASE}/sample-rows?n=${n}`),

  // Missing Values
  detectMissing: () => axios.get(`${API_BASE}/missing/detect`),
  previewMissing: (feature, method, customValue = null, kNeighbors = 5) =>
    axios.post(`${API_BASE}/missing/preview`, {
      feature,
      method,
      custom_value: customValue,
      k_neighbors: kNeighbors
    }),
  applyMissing: (feature, method, customValue = null, kNeighbors = 5) =>
    axios.post(`${API_BASE}/missing/apply`, {
      feature,
      method,
      custom_value: customValue,
      k_neighbors: kNeighbors
    }),

  // Duplicates
  detectDuplicates: (subsetColumns = null) =>
    axios.post(`${API_BASE}/duplicates/detect`, { subset_columns: subsetColumns }),
  previewDuplicates: (subsetColumns = null, strategy = 'first') =>
    axios.post(`${API_BASE}/duplicates/preview`, {
      subset_columns: subsetColumns,
      strategy
    }),
  applyDuplicates: (subsetColumns = null, strategy = 'first') =>
    axios.post(`${API_BASE}/duplicates/apply`, {
      subset_columns: subsetColumns,
      strategy
    }),
  previewDuplicateColumns: (columns) =>
    axios.post(`${API_BASE}/duplicates/columns/preview`, { columns }),
  applyDuplicateColumns: (columns) =>
    axios.post(`${API_BASE}/duplicates/columns/apply`, { columns }),

  // Outliers
  detectOutliers: (feature, method = 'iqr', iqrMultiplier = 1.5, zThreshold = 3.0) =>
    axios.post(`${API_BASE}/outliers/detect`, {
      feature,
      method,
      iqr_multiplier: iqrMultiplier,
      z_threshold: zThreshold
    }),
  previewOutliers: (feature, treatment, method = 'iqr', iqrMultiplier = 1.5, zThreshold = 3.0) =>
    axios.post(`${API_BASE}/outliers/preview`, {
      feature,
      treatment,
      method,
      iqr_multiplier: iqrMultiplier,
      z_threshold: zThreshold
    }),
  applyOutliers: (feature, treatment, method = 'iqr', iqrMultiplier = 1.5, zThreshold = 3.0) =>
    axios.post(`${API_BASE}/outliers/apply`, {
      feature,
      treatment,
      method,
      iqr_multiplier: iqrMultiplier,
      z_threshold: zThreshold
    }),

  // Correlation
  getCorrelationMatrix: (method = 'pearson') =>
    axios.get(`${API_BASE}/correlation/matrix?method=${method}`),
  getCorrelationScatter: (featureX, featureY) =>
    axios.get(
      `${API_BASE}/correlation/scatter?feature_x=${encodeURIComponent(featureX)}&feature_y=${encodeURIComponent(featureY)}`
    ),

  // Categorical Encoding
  getEncodingFeatures: () => axios.get(`${API_BASE}/encoding/features`),
  previewEncoding: (feature, method, dropFirst = false) =>
    axios.post(`${API_BASE}/encoding/preview`, {
      feature,
      method,
      drop_first: dropFirst
    }),
  applyEncoding: (feature, method, dropFirst = false) =>
    axios.post(`${API_BASE}/encoding/apply`, {
      feature,
      method,
      drop_first: dropFirst
    }),

  // Feature Scaling (Mise à l'échelle)
  getScalingAnalysis: () => axios.get(`${API_BASE}/scaling/analysis`),
  previewScaling: (column, method = 'STANDARD') =>
    axios.post(`${API_BASE}/scaling/preview`, { column, method }),
  applyScaling: (column, method = 'STANDARD') =>
    axios.post(`${API_BASE}/scaling/apply`, { column, method }),

  // Feature Engineering (Ingénierie de caractéristiques)
  getFeatureEngineeringSuggestions: () => axios.get(`${API_BASE}/feature-engineering/suggestions`),
  previewFeatureEngineering: (operation, columns, params = {}) =>
    axios.post(`${API_BASE}/feature-engineering/preview`, { operation, columns, params }),
  applyFeatureEngineering: (operation, columns, params = {}) =>
    axios.post(`${API_BASE}/feature-engineering/apply`, { operation, columns, params }),

  // Class Imbalance / SMOTE
  getImbalanceAnalysis: () => axios.get(`${API_BASE}/imbalance/analyze`),
  previewImbalance: (method = 'SMOTE', samplingStrategy = 'auto', kNeighbors = 5) =>
    axios.post(`${API_BASE}/imbalance/preview`, {
      method,
      sampling_strategy: samplingStrategy,
      k_neighbors: kNeighbors,
    }),
  applyImbalance: (method = 'SMOTE', samplingStrategy = 'auto', kNeighbors = 5) =>
    axios.post(`${API_BASE}/imbalance/apply`, {
      method,
      sampling_strategy: samplingStrategy,
      k_neighbors: kNeighbors,
    }),

  // Cross-Validation Benchmark (Read-Only)
  runCrossValidation: (config) => axios.post(`${API_BASE}/validation/run`, config),

  // History & Undo / Redo / Reset
  getHistory: () => axios.get(`${API_BASE}/history`),
  undo: () => axios.post(`${API_BASE}/history/undo`),
  redo: () => axios.post(`${API_BASE}/history/redo`),
  reset: () => axios.post(`${API_BASE}/history/reset`),

  // Exports
  exportCsvUrl: () => `${API_BASE}/export/csv`,
  exportExcelUrl: () => `${API_BASE}/export/excel`,
  exportPdfUrl: () => `${API_BASE}/export/pdf`,

  // Semantic Type Detection & Override
  getSemanticTypes: () => axios.get(`${API_BASE}/column-types/semantic`),
  overrideSemanticTypes: (overrides) =>
    axios.post(`${API_BASE}/column-types/override`, { overrides }),
};
