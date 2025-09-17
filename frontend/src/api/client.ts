import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface AppInfo {
  name: string;
  path: string;
  dockerfile_exists: boolean;
}

export interface ConfigData {
  [key: string]: any;
}

export interface UploadResponse {
  message: string;
  filename: string;
  total_apps: number;
  config_preview: ConfigData[];
}

export interface BuildResponse {
  message: string;
  image_uri: string;
  app_name: string;
}

export interface AppsListResponse {
  apps: AppInfo[];
  total_apps: number;
}

// File upload
export const uploadExcel = async (file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await apiClient.post('/upload-excel', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  
  return response.data;
};

// Get configuration preview
export const getConfigPreview = async () => {
  const response = await apiClient.get('/config-preview');
  return response.data;
};

// Generate Dockerfiles
export const generateDockerfiles = async () => {
  const response = await apiClient.post('/generate-dockerfiles');
  return response.data;
};

// Get apps list
export const getApps = async (): Promise<AppsListResponse> => {
  const response = await apiClient.get('/apps');
  return response.data;
};

// Build specific app
export const buildApp = async (appName: string): Promise<BuildResponse> => {
  const response = await apiClient.post(`/build/${appName}`);
  return response.data;
};

// Push specific app
export const pushApp = async (appName: string): Promise<BuildResponse> => {
  const response = await apiClient.post(`/push/${appName}`);
  return response.data;
};

// Build all apps
export const buildAllApps = async () => {
  const response = await apiClient.post('/build-all');
  return response.data;
};

// Get Dockerfile content
export const getDockerfile = async (appName: string): Promise<string> => {
  const response = await apiClient.get(`/dockerfile/${appName}`, {
    responseType: 'text',
  });
  return response.data;
};

// Get app files
export const getAppFiles = async (appName: string) => {
  const response = await apiClient.get(`/files/${appName}`);
  return response.data;
};

export default apiClient;
