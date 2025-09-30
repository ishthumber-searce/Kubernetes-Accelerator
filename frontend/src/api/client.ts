import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_URL || "http://localhost:8000/api";

console.log('🔧 API Client Configuration:', { 
  baseURL: API_BASE_URL, 
  env: process.env.REACT_APP_API_URL 
});

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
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

// Helm interfaces
export interface HelmApp {
  name: string;
  values_file: string;
  image_repository: string;
  port: number;
  autoscaling_enabled: boolean;
}

export interface HelmDeploymentResult {
  app_name: string;
  status: "success" | "failed";
  release_info?: any;
  error?: string;
}

export interface HelmRelease {
  name: string;
  namespace: string;
  revision: string;
  updated: string;
  status: string;
  chart: string;
  app_version: string;
}

export interface HelmValuesResponse {
  message: string;
  excel_file_used: string;
  generated_files: Array<{
    app_name: string;
    values_file: string;
    ecr_repository: string;
  }>;
  total_apps: number;
  values_directory: string;
}

export interface KubernetesContext {
  context: string | null;
  cluster: string | null;
  namespace: string | null;
  user: string | null;
  connected: boolean;
  error?: string;
}

// File upload
export const uploadExcel = async (file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await apiClient.post("/upload-excel", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return response.data;
};

// Get configuration preview
export const getConfigPreview = async () => {
  const response = await apiClient.get("/config-preview");
  return response.data;
};

// Generate Dockerfiles
export const generateDockerfiles = async () => {
  const response = await apiClient.post("/generate-dockerfiles");
  return response.data;
};

// Get apps list
export const getApps = async (): Promise<AppsListResponse> => {
  const response = await apiClient.get("/apps");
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
  const response = await apiClient.post("/build-all");
  return response.data;
};

// Get Dockerfile content
export const getDockerfile = async (appName: string): Promise<string> => {
  const response = await apiClient.get(`/dockerfile/${appName}`, {
    responseType: "text",
  });
  return response.data;
};

// Get app files
export const getAppFiles = async (appName: string) => {
  const response = await apiClient.get(`/files/${appName}`);
  return response.data;
};

// Get Pushed apps
export const getPushedApps = async () => {
  const response = await apiClient.get("/pushed-apps-from-excel");
  return response.data;
};

// AWS Authentication endpoints
export const assumeRole = async (request: AssumeRoleRequest): Promise<AssumeRoleResponse> => {
  const response = await apiClient.post("/aws/assume-role", request);
  return response.data;
};

export const getCurrentCredentials = async (): Promise<CurrentCredentials> => {
  const response = await apiClient.get("/aws/current-credentials");
  return response.data;
};

export const clearCredentials = async () => {
  const response = await apiClient.post("/aws/clear-credentials");
  return response.data;
};

// Helm endpoints
export const generateHelmValues = async (forceRegenerate: boolean = false): Promise<HelmValuesResponse> => {
  const response = await apiClient.post("/helm/generate-values", {
    force_regenerate: forceRegenerate,
  });
  return response.data;
};

export const getHelmApps = async (): Promise<{ apps: HelmApp[]; total_apps: number }> => {
  const response = await apiClient.get("/helm/apps");
  return response.data;
};

export const deployHelmApp = async (
  appName: string,
  options?: {
    namespace?: string;
    wait?: boolean;
    timeout?: string;
  }
) => {
  const response = await apiClient.post(`/helm/deploy/${appName}`, {
    app_name: appName,
    namespace: options?.namespace || "default",
    wait: options?.wait ?? true,
    timeout: options?.timeout || "300s",
  });
  return response.data;
};

export const deployAllHelmApps = async () => {
  const response = await apiClient.post("/helm/deploy-all");
  return response.data;
};

export const getHelmReleases = async (): Promise<{ releases: HelmRelease[]; total_releases: number }> => {
  const response = await apiClient.get("/helm/releases");
  return response.data;
};

export const getHelmAppStatus = async (appName: string) => {
  const response = await apiClient.get(`/helm/status/${appName}`);
  return response.data;
};

export const uninstallHelmApp = async (appName: string) => {
  const response = await apiClient.delete(`/helm/uninstall/${appName}`);
  return response.data;
};

export const upgradeHelmApp = async (appName: string) => {
  const response = await apiClient.post(`/helm/upgrade/${appName}`);
  return response.data;
};

export const getHelmAppValues = async (appName: string) => {
  const response = await apiClient.get(`/helm/values/${appName}`);
  return response.data;
};

export const updateHelmAppValues = async (appName: string, values: any) => {
  const response = await apiClient.put(`/helm/values/${appName}`, values);
  return response.data;
};

export const helmHealthCheck = async () => {
  const response = await apiClient.get("/helm/health");
  return response.data;
};

export const getKubernetesContext = async () => {
  const response = await apiClient.get("/helm/kube-context");
  return response.data;
};

export const generateHelmCharts = async (forceRegenerate: boolean = false): Promise<any> => {
  const response = await apiClient.post("/helm/generate-charts", { force_regenerate: forceRegenerate });
  return response.data;
};

export const deleteHelmValues = async (appName: string): Promise<any> => {
  const response = await apiClient.delete(`/helm/values/${appName}`);
  return response.data;
};

export const runCompleteHelmPipeline = async () => {
  const response = await apiClient.post("/helm/complete-pipeline");
  return response.data;
};

// Save Helm configuration
export const saveHelmConfiguration = async (appName: string, config: any) => {
  const response = await apiClient.post(`/helm/save-config/${appName}`, config);
  return response.data;
};

// Save and deploy Helm configuration
export const saveAndDeployHelmConfiguration = async (appName: string, config: any) => {
  const response = await apiClient.post(`/helm/save-and-deploy/${appName}`, config);
  return response.data;
};

// EKS endpoints
export interface EKSHealthResponse {
  status: string;
  checks: {
    terraform_available: boolean;
    aws_cli_available: boolean;
    kubectl_available: boolean;
    aws_credentials_configured: boolean;
  };
  recommendations: Array<{
    component: string;
    issue: string;
    action: string;
    command: string;
  }>;
}

export interface EKSValidationResponse {
  valid: boolean;
  warnings: string[];
  errors: string[];
  estimated_cost?: string;
}

export interface EKSCluster {
  cluster_name: string;
  status: string;
  endpoint?: string;
  version?: string;
  created_at?: string;
}

export interface EKSClustersResponse {
  clusters: EKSCluster[];
  total_clusters: number;
}

export const eksHealthCheck = async (): Promise<EKSHealthResponse> => {
  console.log('🚀 Making EKS health check request to:', apiClient.defaults.baseURL + '/eks/health');
  const response = await apiClient.get("/eks/health");
  console.log('📡 EKS Health response received:', response.data);
  return response.data;
};

export const validateEKSConfig = async (config: any): Promise<EKSValidationResponse> => {
  const response = await apiClient.post("/eks/validate-config", config);
  return response.data;
};

export const getEKSClusters = async (): Promise<EKSClustersResponse> => {
  const response = await apiClient.get("/eks/clusters");
  return response.data;
};

export const getEKSClusterStatus = async (clusterName: string) => {
  const response = await apiClient.get(`/eks/clusters/${clusterName}/status`);
  return response.data;
};

export const buildAndDeployToEKS = async (request: {
  apps_to_build: string[];
  eks_config: any;
  force_recreate_cluster: boolean;
}) => {
  const response = await apiClient.post("/eks/build-and-deploy", request);
  return response.data;
};

export const deleteEKSCluster = async (clusterName: string) => {
  console.log(`🗑️ Calling API to delete EKS cluster: ${clusterName}`);
  const response = await apiClient.delete(`/eks/cluster/${clusterName}`);
  console.log(`✅ Delete cluster API response:`, response.data);
  return response.data;
};

export default apiClient;
