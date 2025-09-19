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

export interface AssumeRoleRequest {
  role_arn: string;
  session_name?: string;
  external_id?: string;
  duration_seconds?: number;
}

export interface AssumeRoleResponse {
  success: boolean;
  message: string;
  access_key_id?: string;
  expires_at?: string;
  account_id?: string;
  role_name?: string;
}

export interface CurrentCredentials {
  valid: boolean;
  credential_type?: string;
  account_id?: string;
  user_arn?: string;
  role_name?: string;
  region?: string;
  access_key_preview?: string;
  has_session_token?: boolean;
  env_account_id?: string;
  error?: string;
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

// AWS Authentication endpoints
export const assumeRole = async (request: AssumeRoleRequest): Promise<AssumeRoleResponse> => {
  const response = await apiClient.post('/aws/assume-role', request);
  return response.data;
};

export const getCurrentCredentials = async (): Promise<CurrentCredentials> => {
  const response = await apiClient.get('/aws/current-credentials');
  return response.data;
};

export const clearCredentials = async () => {
  const response = await apiClient.post('/aws/clear-credentials');
  return response.data;
};

export default apiClient;
