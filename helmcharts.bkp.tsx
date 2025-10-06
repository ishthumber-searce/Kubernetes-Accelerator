import React, { useState, useEffect } from "react";
import {
  generateHelmValues,
  generateHelmCharts,
  getHelmApps,
  deployHelmApp,
  deployAllHelmApps,
  getHelmReleases,
  getHelmAppValues,
  uninstallHelmApp,
  helmHealthCheck,
  getPushedApps,
  saveHelmConfiguration,
  saveAndDeployHelmConfiguration,
  getKubernetesContext,
  deleteHelmValues,
  HelmApp,
  HelmRelease,
  KubernetesContext,
} from "../api/client";

interface HelmChartsProps {
  // onSuccess?: (message: string) => void;
  // onError?: (error: string) => void;
  configData: any[] | null;
}

interface AlertState {
  type: "success" | "error" | null;
  message: string;
}

interface HelmFormData {
  replicas: number;
  image_tag: string;
  resources_cpu_request: string;
  resources_cpu_limit: string;
  resources_memory_request: string;
  resources_memory_limit: string;
  hpa_enabled: boolean;
  hpa_min_replicas: number;
  hpa_max_replicas: number;
  hpa_target_cpu: number;
  service_type: string;
  ingress_enabled: boolean;
  ingress_host: string;
  env_vars: { [key: string]: string };
}

const HelmCharts: React.FC<HelmChartsProps> = ({ configData }) => {
  const [helmApps, setHelmApps] = useState<HelmApp[]>([]);
  const [helmReleases, setHelmReleases] = useState<HelmRelease[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isDeploying, setIsDeploying] = useState(false);
  const [deployingApp, setDeployingApp] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedCards, setExpandedCards] = useState<Set<string>>(new Set());
  const [formData, setFormData] = useState<{ [appName: string]: HelmFormData }>({});
  const [selectedResources, setSelectedResources] = useState<{ [appName: string]: string[] }>({});
  const [helmValues, setHelmValues] = useState<any>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [alert, setAlert] = useState<AlertState>({ type: null, message: "" });
  const [kubeContext, setKubeContext] = useState<KubernetesContext | null>(null);
  const [uninstallingApp, setUninstallingApp] = useState<string | null>(null);
  const [deletingApp, setDeletingApp] = useState<string | null>(null);

  const [pushedApps, setPushedApps] = useState<HelmApp[]>([]);

  // Alert helper functions
  const showSuccessAlert = (message: string) => {
    setAlert({ type: "success", message });
    // Auto dismiss after 5 seconds
    setTimeout(() => {
      setAlert({ type: null, message: "" });
    }, 5000);
  };

  const showErrorAlert = (message: string) => {
    setAlert({ type: "error", message });
    // Auto dismiss after 7 seconds (longer for errors)
    setTimeout(() => {
      setAlert({ type: null, message: "" });
    }, 7000);
  };

  const dismissAlert = () => {
    setAlert({ type: null, message: "" });
  };
  useEffect(() => {
    const initializeComponent = async () => {
      setLoading(true);
      setError(null);
      try {
        await Promise.all([
          loadHelmAppsInitial(),
          checkHealthInitial(),
          loadHelmReleases(),
          loadKubernetesContextInitial(),
          // getAllPushedAppsFromExcel(),
        ]);
      } catch (err: any) {
        const message = `Failed to initialize: ${err.message}`;
        setError(message);
        showErrorAlert(message);
      } finally {
        setLoading(false);
      }
    };

    initializeComponent();
  }, []);

  // Initial load functions (without success alerts)
  const loadHelmAppsInitial = async () => {
    try {
      const response = await getHelmApps();
      setHelmApps(response.apps);
    } catch (error: any) {
      console.error("Error loading Helm apps:", error);
      const message = `Failed to load Helm apps: ${error.response?.data?.detail || error.message}`;
      setError(message);
      throw error;
    }
  };

  const checkHealthInitial = async () => {
    try {
      const health = await helmHealthCheck();
      setHealthStatus(health);
      if (health.status !== "healthy") {
        showErrorAlert(`Helm service status: ${health.status}`);
      }
    } catch (error: any) {
      console.error("Error checking Helm health:", error);
      showErrorAlert(`Failed to check Helm health: ${error.message}`);
      throw error;
    }
  };

  // Initial load function for Kubernetes context (without success alerts)
  const loadKubernetesContextInitial = async () => {
    try {
      const context = await getKubernetesContext();
      setKubeContext(context);
      if (!context.connected && context.error) {
        showErrorAlert(`Kubernetes connection error: ${context.error}`);
      }
    } catch (error: any) {
      console.error("Error loading Kubernetes context:", error);
      setKubeContext({
        context: null,
        cluster: null,
        namespace: null,
        user: null,
        connected: false,
        error: error.message,
      });
    }
  };

  const loadHelmApps = async () => {
    try {
      const response = await getHelmApps();
      setHelmApps(response.apps);
      if (response.apps.length > 0) {
        showSuccessAlert(`Successfully loaded ${response.apps.length} Helm applications`);
      }
    } catch (error: any) {
      console.error("Error loading Helm apps:", error);
      const message = `Failed to load Helm apps: ${error.response?.data?.detail || error.message}`;
      setError(message);
      showErrorAlert(message);
    }
  };

  const handleHelmAppValue = async (appName: string) => {
    ///helm/values/${appName} ==> {"app_name":"backend","values":{"autoscaling":{"enabled":true,"maxReplicas":10,"minReplicas":1,"targetCPUUtilizationPercentage":80},"env":[{"name":"VAR_1","value":"f"},{"name":"VAR_2","value":"s"}],"image":{"pullPolicy":"Always","repository":"088585194665.dkr.ecr.ap-south-1.amazonaws.com/backend","tag":"latest"},"imagePullSecrets":[{"name":"ecr-registry-secret"}],"ingress":{"annotations":{},"className":"","enabled":false,"hosts":[],"tls":[]},"replicaCount":1,"resources":{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"200m","memory":"128Mi"}},"service":{"enabled":true,"port":80,"targetPort":8080,"type":"ClusterIP"}}}
    try {
      const response = await getHelmAppValues(appName);
      console.log("Helm App Values for", appName, response);
      setHelmValues(response);
      showSuccessAlert(`Successfully retrieved values for ${appName}`);
    } catch (error: any) {
      console.error("Error getting Helm app values:", error);
      const message = `Failed to get Helm app values: ${error.response?.data?.detail || error.message}`;
      setError(message);
      showErrorAlert(message);
    }
  };

  const loadHelmReleases = async () => {
    try {
      const response = await getHelmReleases();
      setHelmReleases(response.releases);
    } catch (error: any) {
      console.error("Error loading Helm releases:", error);
    }
  };

  const loadKubernetesContext = async () => {
    try {
      const context = await getKubernetesContext();
      setKubeContext(context);
      if (context.connected) {
        showSuccessAlert(`Connected to Kubernetes context: ${context.context}`);
      } else {
        showErrorAlert(`Failed to connect to Kubernetes: ${context.error || "Unknown error"}`);
      }
    } catch (error: any) {
      console.error("Error loading Kubernetes context:", error);
      showErrorAlert(`Failed to load Kubernetes context: ${error.message}`);
      setKubeContext({
        context: null,
        cluster: null,
        namespace: null,
        user: null,
        connected: false,
        error: error.message,
      });
    }
  };

  const handleUninstallHelmApp = async (appName: string) => {
    setUninstallingApp(appName);
    try {
      await uninstallHelmApp(appName);
      showSuccessAlert(`${appName} uninstalled successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to uninstall ${appName}`;
      showErrorAlert(message);
    } finally {
      setUninstallingApp(null);
    }
  };

  const handleDeleteHelmValues = async (appName: string) => {
    // if (
    //   !confirm(
    //     `Are you sure you want to delete the Helm values and chart files for ${appName}? This action cannot be undone.`
    //   )
    // ) {
    //   return;
    // }

    setDeletingApp(appName);
    try {
      await deleteHelmValues(appName);
      showSuccessAlert(`Helm files for ${appName} deleted successfully`);
      await loadHelmApps(); // Refresh the apps list
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to delete ${appName} files`;
      showErrorAlert(message);
    } finally {
      setDeletingApp(null);
    }
  };

  const handleGenerateValues = async (forceRegenerate: boolean = false) => {
    setIsGenerating(true);
    try {
      await generateHelmValues(forceRegenerate);
      showSuccessAlert("Helm values generated successfully");
      await loadHelmApps();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to generate Helm values";
      showErrorAlert(message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleGenerateCharts = async (forceRegenerate: boolean = false) => {
    setIsGenerating(true);
    try {
      const result = await generateHelmCharts(forceRegenerate);
      showSuccessAlert(`Generated ${result.generated_charts?.length || 0} Helm charts successfully`);
      await loadHelmApps();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to generate Helm charts";
      showErrorAlert(message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDeployAll = async () => {
    setIsDeploying(true);
    try {
      const result = await deployAllHelmApps();
      showSuccessAlert(`Deployed ${result.successful_deployments}/${result.total_apps} applications successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to deploy applications";
      showErrorAlert(message);
    } finally {
      setIsDeploying(false);
    }
  };

  const handleDeployApp = async (appName: string) => {
    setDeployingApp(appName);
    try {
      await deployHelmApp(appName);
      showSuccessAlert(`${appName} deployed successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to deploy ${appName}`;
      showErrorAlert(message);
    } finally {
      setDeployingApp(null);
    }
  };

  const initializeFormData = (app: HelmApp): HelmFormData => ({
    replicas: 1,
    image_tag: "latest",
    resources_cpu_request: "100m",
    resources_cpu_limit: "500m",
    resources_memory_request: "128Mi",
    resources_memory_limit: "512Mi",
    hpa_enabled: false,
    hpa_min_replicas: 1,
    hpa_max_replicas: 10,
    hpa_target_cpu: 80,
    service_type: "ClusterIP",
    ingress_enabled: false,
    ingress_host: `${app.name}.example.com`,
    env_vars: {},
  });

  const handleToggleExpand = (appName: string) => {
    const newExpandedCards = new Set(expandedCards);
    if (newExpandedCards.has(appName)) {
      newExpandedCards.delete(appName);
    } else {
      newExpandedCards.add(appName);

      // Initialize selected resources with default values
      let defaultResources = ["Deployment", "Service"];
      if (!selectedResources[appName]) {
        setSelectedResources((prev) => ({
          ...prev,
          [appName]: defaultResources,
        }));
      } else {
        defaultResources = selectedResources[appName];
      }

      // Initialize form data if not exists
      if (!formData[appName]) {
        const app = helmApps.find((a) => a.name === appName);
        if (app) {
          const initialFormData = initializeFormData(app);
          // Sync form data with selected resources
          const syncedFormData = {
            ...initialFormData,
            hpa_enabled: defaultResources.includes("HorizontalPodAutoscaler"),
            ingress_enabled: defaultResources.includes("Ingress"),
          };

          setFormData((prev) => ({
            ...prev,
            [appName]: syncedFormData,
          }));
        }
      }

      console.log("Setting default selected resources for", appName);
    }
    setExpandedCards(newExpandedCards);
  };

  const handleFormChange = (appName: string, field: keyof HelmFormData, value: any) => {
    setFormData((prev) => ({
      ...prev,
      [appName]: {
        ...prev[appName],
        [field]: value,
      },
    }));
  };

  const handleEnvVarChange = (appName: string, key: string, value: string) => {
    setFormData((prev) => ({
      ...prev,
      [appName]: {
        ...prev[appName],
        env_vars: {
          ...prev[appName]?.env_vars,
          [key]: value,
        },
      },
    }));
  };

  const handleDeleteEnvVar = (appName: string, keyToDelete: string) => {
    setFormData((prev) => {
      const newEnvVars = { ...prev[appName]?.env_vars };
      delete newEnvVars[keyToDelete];
      return {
        ...prev,
        [appName]: {
          ...prev[appName],
          env_vars: newEnvVars,
        },
      };
    });
  };

  const handleSaveConfiguration = async (appName: string) => {
    try {
      setIsSaving(true);
      const config = formData[appName];
      const configToSend = {
        ...config,
        selected_resources: selectedResources[appName] || [],
      };
      console.log("Saving configuration for", appName, configToSend);
      await saveHelmConfiguration(appName, configToSend);
      showSuccessAlert(`Configuration saved for ${appName}`);
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to save configuration";
      showErrorAlert(message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleSaveAndDeployConfiguration = async (appName: string) => {
    try {
      setDeployingApp(appName);
      const config = formData[appName];
      const configToSend = {
        ...config,
        selected_resources: selectedResources[appName] || [],
      };
      console.log("Saving and deploying configuration for", appName, configToSend);
      await saveAndDeployHelmConfiguration(appName, configToSend);
      showSuccessAlert(`Configuration saved and ${appName} deployed successfully`);
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to save and deploy";
      showErrorAlert(message);
    } finally {
      setDeployingApp(null);
    }
  };

  const handleResourceToggle = (appName: string, resource: string) => {
    setSelectedResources((prev) => {
      const currentResources = prev[appName] || [];
      const isSelected = currentResources.includes(resource);

      let updatedResources;
      if (isSelected) {
        updatedResources = currentResources.filter((r) => r !== resource);
      } else {
        updatedResources = [...currentResources, resource];
      }

      // Update form data based on resource selection
      setFormData((prevForm) => {
        const updatedForm = { ...prevForm };
        if (!updatedForm[appName]) {
          updatedForm[appName] = initializeFormData(helmApps.find((app) => app.name === appName)!);
        }

        // Update corresponding form fields based on resource selection
        if (resource === "HorizontalPodAutoscaler") {
          updatedForm[appName] = {
            ...updatedForm[appName],
            hpa_enabled: !isSelected,
          };
        }

        if (resource === "Ingress") {
          updatedForm[appName] = {
            ...updatedForm[appName],
            ingress_enabled: !isSelected,
          };
        }

        return updatedForm;
      });

      return {
        ...prev,
        [appName]: updatedResources,
      };
    });
  };

  const resourcesCheckboxOptions = [
    "Deployment",
    "Service",
    "ConfigMap",
    "Secret",
    "Ingress",
    "HorizontalPodAutoscaler",
  ];

  // const getAllPushedAppsFromExcel = async () => {
  //   // getPushedApps() returns a promise, so we need to handle it asynchronously
  //   try {
  //     const pushedApps = await getPushedApps();
  //     setPushedApps(pushedApps);
  //     console.log("Pushed Apps from Excel:", pushedApps);
  //     return pushedApps;
  //   } catch (error: any) {
  //     console.error("Error fetching pushed apps from Excel:", error);
  //     showErrorAlert(`Failed to fetch pushed apps: ${error.message}`);
  //     setError(error.message);
  //     throw error;
  //   }
  // };

  const renderAlert = () => {
    if (!alert.type) return null;

    const isSuccess = alert.type === "success";
    const bgColor = isSuccess ? "bg-green-50" : "bg-red-50";
    const borderColor = isSuccess ? "border-green-200" : "border-red-200";
    const textColor = isSuccess ? "text-green-800" : "text-red-800";
    const iconColor = isSuccess ? "text-green-400" : "text-red-400";

    return (
      <div className={`${bgColor} ${borderColor} border rounded-lg p-4 mb-6`}>
        <div className="flex">
          <div className="flex-shrink-0">
            {isSuccess ? (
              <svg className={`h-5 w-5 ${iconColor}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            ) : (
              <svg className={`h-5 w-5 ${iconColor}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            )}
          </div>
          <div className="ml-3 flex-1">
            <h3 className={`text-sm font-medium ${textColor}`}>{isSuccess ? "Success" : "Error"}</h3>
            <p className={`text-sm ${textColor} mt-1`}>{alert.message}</p>
          </div>
          <div className="ml-auto pl-3">
            <div className="-mx-1.5 -my-1.5">
              <button
                onClick={dismissAlert}
                className={`inline-flex rounded-md p-1.5 ${textColor} hover:${bgColor} focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-${
                  isSuccess ? "green" : "red"
                }-50 focus:ring-${isSuccess ? "green" : "red"}-600`}
              >
                <span className="sr-only">Dismiss</span>
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  // const renderPushedApps = () => {
  //   return (
  //     <>
  //       <div className="flex flex-col bg-neutral-50 border border-neutral-200 p-3 mb-4 rounded-lg shadow-sm">
  //         <div className="flex justify-between items-center mb-4">
  //           <h2 className="text-2xl font-semibold">Pushed Apps from Excel</h2>
  //         </div>
  //       </div>

  //       <div className="grid gap-4">
  //         <button
  //           onClick={getAllPushedAppsFromExcel}
  //           className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors duration-200"
  //         >
  //           Refresh Pushed Apps
  //         </button>

  //         <pre className="p-4 bg-gray-50 border border-gray-200 rounded-lg overflow-x-auto">
  //           {JSON.stringify(pushedApps, null, 2)}
  //         </pre>
  //       </div>
  //     </>
  //   );
  // };

  const renderHelmReleases = () => {
    if (loading) {
      return <div className="text-center py-8">Loading Helm releases...</div>;
    }

    return (
      <div className="flex flex-col bg-neutral-50 border border-neutral-200 p-3 mb-4 rounded-lg shadow-sm">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-2xl font-semibold">Helm Releases</h2>
          <button
            onClick={loadHelmReleases}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors duration-200"
          >
            <svg className="w-4 h-4 inline mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
              />
            </svg>
            Refresh
          </button>
        </div>
        {helmReleases.length === 0 ? (
          <div className="text-center py-8 text-gray-500 mb-4 bg-teal-50 rounded-xl border border-teal-200">
            No Helm releases found.
          </div>
        ) : (
          <div className="flex flex-col w-full overflow-x-auto p-3 mb-4 bg-teal-50 rounded-xl border border-teal-200">
            {helmReleases.map((release) => (
              <div key={release.name} className="p-4 rounded-lg border border-gray-200 bg-white min-w-[250px]">
                <div className="flex items-center justify-between gap-10">
                  <div className="w-full">
                    <h3 className="font-semibold text-lg">{release.name}</h3>
                    <hr className="my-2" />
                    <p className="text-sm text-gray-600">Namespace: {release.namespace}</p>
                    <p className="text-sm text-gray-600">Status: {release.status}</p>
                    <p className="text-sm text-gray-600">Chart: {release.chart}</p>
                    <p className="text-sm text-gray-600">App Version: {release.app_version}</p>
                  </div>
                  <div>
                    <button
                      className="px-4 py-2 bg-red-600 text-white rounded text-sm hover:bg-red-700 disabled:bg-gray-400"
                      onClick={() => handleUninstallHelmApp(release.name)}
                      disabled={uninstallingApp === release.name}
                    >
                      {uninstallingApp === release.name ? "Uninstalling..." : "Uninstall"}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  const renderAppsTab = () => (
    <div className="space-y-6">
      {/* Action Buttons */}
      <div className="flex flex-wrap gap-3">
        <button
          onClick={() => handleGenerateValues(false)}
          disabled={isGenerating}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-400"
        >
          {/* {isGenerating ? "Generating..." : "Generate Helm Values"} */}
          Excel to Helm Values
          {/* Changed text to "Show only Values" to avoid confusion */}
        </button>

        <button
          onClick={() => handleGenerateCharts(false)}
          disabled={isGenerating}
          className="px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 disabled:bg-gray-400"
        >
          {isGenerating ? "Creating..." : "Generate Helm Charts"}
        </button>
      </div>

      {/* Header with Apps count and Refresh button */}
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-semibold">Helm Applications {helmApps.length > 0 && `(${helmApps.length})`}</h3>
        <button
          onClick={loadHelmApps}
          className="px-3 py-1 bg-gray-600 text-white rounded text-sm hover:bg-gray-700 transition-colors duration-200 flex items-center gap-1"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          Refresh
        </button>
      </div>

      {/* Apps List */}
      <div className="grid gap-4">
        {helmApps.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            No Helm applications found. Generate values from your Excel file first.
          </div>
        ) : (
          helmApps.map((app) => (
            <div
              key={app.name}
              className={`p-4 rounded-lg border border-gray-200 ${
                expandedCards.has(app.name) ? "bg-slate-100" : "bg-white"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <h3 className="font-semibold text-lg">{app.name}</h3>
                  <p className="text-sm text-gray-600">Port: {app.port}</p>
                  <p className="text-xs text-gray-500 truncate max-w-md" title={app.image_repository}>
                    Image: {app.image_repository}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleHelmAppValue(app.name)}
                    className="px-3 py-1 bg-green-600 text-white rounded text-sm hover:bg-green-700 disabled:bg-gray-400"
                  >
                    {helmValues && helmValues.app_name === app.name ? "Refresh Values" : "View Values"}
                  </button>

                  <button
                    onClick={() => handleToggleExpand(app.name)}
                    className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700"
                  >
                    {expandedCards.has(app.name) ? "Collapse" : "Configure"}
                  </button>

                  <button
                    onClick={() => handleDeleteHelmValues(app.name)}
                    disabled={deletingApp === app.name}
                    className="px-3 py-1 bg-red-600 text-white rounded text-sm hover:bg-red-700 disabled:bg-gray-400 transition-colors duration-200"
                    title="Delete Helm values and chart files"
                  >
                    {deletingApp === app.name ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>

              {helmValues && helmValues.app_name === app.name && (
                <div className="mt-4 p-4 bg-gray-50 border border-gray-200 rounded">
                  <div className="flex justify-between items-center mb-2">
                    <h4 className="font-semibold text-md text-gray-800 mb-2">Current Helm Values</h4>
                    {/* Close button */}
                    <button
                      onClick={() => setHelmValues(null)}
                      className="text-gray-400 hover:text-gray-600 focus:outline-none bg-slate-300 p-2 rounded-lg"
                      title="Close"
                    >
                      <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  </div>
                  <pre className="max-h-72 overflow-auto text-xs text-gray-700">
                    {JSON.stringify(helmValues.values, null, 2)}
                  </pre>
                </div>
              )}

              {/* Expanded Configuration Form */}
              {expandedCards.has(app.name) && (
                <div className="mt-4 pt-4 border-t border-gray-200 space-y-4">
                  <button
                    className="px-4 py-2 bg-gray-200 text-gray-800 rounded-md hover:bg-gray-300"
                    onClick={() => handleSaveConfiguration(app.name)}
                    disabled={isSaving || deployingApp === app.name}
                  >
                    {isSaving ? "Saving..." : "Save Configuration"}
                  </button>
                  <div className="bg-green-50 p-4 rounded-md border border-green-200">
                    <h3 className="font-semibold text-lg">What all Kubernetes resources will be created?</h3>
                    <p className="text-sm text-gray-600">
                      This section outlines the Kubernetes resources that will be provisioned for the selected Helm
                      application.
                    </p>
                    {/* Debug info - remove in production
                    <div className="mt-2 p-2 bg-blue-50 rounded text-xs text-blue-800">
                      <strong>Form State:</strong> HPA Enabled: {String(formData[app.name]?.hpa_enabled)}, Ingress
                      Enabled: {String(formData[app.name]?.ingress_enabled)}
                    </div> */}

                    {/* Checkboxes to select/deselect resources to be created. */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 mt-2">
                      {resourcesCheckboxOptions.map((resource) => (
                        <div key={resource} className="flex items-center space-x-3">
                          <input
                            type="checkbox"
                            id={`resource-${resource}-${app.name}`}
                            checked={selectedResources[app.name]?.includes(resource) || false}
                            onChange={() => handleResourceToggle(app.name, resource)}
                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                          />
                          <label htmlFor={`resource-${resource}-${app.name}`} className="font-medium text-gray-800">
                            {resource}
                          </label>
                        </div>
                      ))}
                    </div>
                  </div>

                  <h4 className="font-semibold text-md text-gray-800 mb-3">Helm Configuration</h4>

                  {/* Basic Configuration */}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Replicas</label>
                      <input
                        type="number"
                        min="1"
                        value={formData[app.name]?.replicas || 1}
                        onChange={(e) => handleFormChange(app.name, "replicas", parseInt(e.target.value))}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Image Tag</label>
                      <input
                        type="text"
                        value={formData[app.name]?.image_tag || "latest"}
                        onChange={(e) => handleFormChange(app.name, "image_tag", e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Service Type</label>
                      <select
                        value={formData[app.name]?.service_type || "ClusterIP"}
                        onChange={(e) => handleFormChange(app.name, "service_type", e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      >
                        <option value="ClusterIP">ClusterIP</option>
                        <option value="NodePort">NodePort</option>
                        <option value="LoadBalancer">LoadBalancer</option>
                      </select>
                    </div>
                  </div>

                  {/* Resource Configuration */}
                  <div className="space-y-3">
                    <h5 className="font-medium text-gray-800">Resource Limits</h5>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">CPU Request</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_cpu_request || "100m"}
                          onChange={(e) => handleFormChange(app.name, "resources_cpu_request", e.target.value)}
                          placeholder="e.g., 100m"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">CPU Limit</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_cpu_limit || "500m"}
                          onChange={(e) => handleFormChange(app.name, "resources_cpu_limit", e.target.value)}
                          placeholder="e.g., 500m"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Memory Request</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_memory_request || "128Mi"}
                          onChange={(e) => handleFormChange(app.name, "resources_memory_request", e.target.value)}
                          placeholder="e.g., 128Mi"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Memory Limit</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_memory_limit || "512Mi"}
                          onChange={(e) => handleFormChange(app.name, "resources_memory_limit", e.target.value)}
                          placeholder="e.g., 512Mi"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Horizontal Auto-scaling Configuration */}
                  <div className="space-y-3">
                    {selectedResources[app.name].includes("HorizontalPodAutoscaler") && (
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Min Replicas</label>
                          <input
                            type="number"
                            min="1"
                            value={formData[app.name]?.hpa_min_replicas || 1}
                            onChange={(e) => handleFormChange(app.name, "hpa_min_replicas", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>

                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Max Replicas</label>
                          <input
                            type="number"
                            min="1"
                            value={formData[app.name]?.hpa_max_replicas || 10}
                            onChange={(e) => handleFormChange(app.name, "hpa_max_replicas", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>

                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Target CPU (%)</label>
                          <input
                            type="number"
                            min="1"
                            max="100"
                            value={formData[app.name]?.hpa_target_cpu || 80}
                            onChange={(e) => handleFormChange(app.name, "hpa_target_cpu", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Ingress Configuration */}
                  <div className="space-y-3">
                    {selectedResources[app.name].includes("Ingress") && (
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Ingress Host</label>
                        <input
                          type="text"
                          value={formData[app.name]?.ingress_host || `${app.name}.example.com`}
                          onChange={(e) => handleFormChange(app.name, "ingress_host", e.target.value)}
                          placeholder="e.g., myapp.example.com"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    )}
                  </div>

                  {/* Environment Variables */}
                  {selectedResources[app.name].includes("ConfigMap") && (
                    <div className="space-y-3">
                      <h5 className="font-medium text-gray-800">Environment Variables</h5>
                      <div className="space-y-2">
                        {Object.entries(formData[app.name]?.env_vars || {}).map(([key, value], index) => (
                          <div key={index} className="flex gap-2 items-center">
                            <div className="flex-1 grid grid-cols-2 gap-2">
                              <input
                                type="text"
                                placeholder="Variable name"
                                value={key}
                                onChange={(e) => {
                                  const newEnvVars = { ...formData[app.name]?.env_vars };
                                  delete newEnvVars[key];
                                  newEnvVars[e.target.value] = value;
                                  handleFormChange(app.name, "env_vars", newEnvVars);
                                }}
                                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                              />
                              <input
                                type="text"
                                placeholder="Variable value"
                                value={value}
                                onChange={(e) => handleEnvVarChange(app.name, key, e.target.value)}
                                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                              />
                            </div>
                            <div className="flex-none">
                              <button
                                onClick={() => handleDeleteEnvVar(app.name, key)}
                                className="px-2 py-1 bg-red-500 text-white rounded text-sm hover:bg-red-600 transition-colors duration-200"
                                title="Delete environment variable"
                              >
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                                  />
                                </svg>
                              </button>
                            </div>
                          </div>
                        ))}
                        <button
                          onClick={() =>
                            handleEnvVarChange(
                              app.name,
                              `VAR_${Object.keys(formData[app.name]?.env_vars || {}).length + 1}`,
                              ""
                            )
                          }
                          className="px-3 py-1 bg-gray-500 text-white rounded text-sm hover:bg-gray-600"
                        >
                          Add Environment Variable
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
                    <button
                      onClick={() => handleToggleExpand(app.name)}
                      className="px-4 py-2 bg-gray-500 text-white rounded-md hover:bg-gray-600"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => handleSaveAndDeployConfiguration(app.name)}
                      className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                      disabled={deployingApp === app.name}
                    >
                      {deployingApp === app.name ? "Deploying..." : "Deploy Application"}
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );

  if (loading) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="flex items-center justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          <span className="ml-3 text-gray-600">Loading Helm charts...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Error Loading Helm Charts</h3>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-semibold">Helm Charts</h2>
        <div className="flex items-center gap-3">
          {/* Kubernetes Context Chip */}
          {kubeContext && (
            <div
              className={`px-3 py-1 rounded-full text-sm flex items-center gap-2 ${
                kubeContext.connected
                  ? "bg-blue-100 text-blue-800 border border-blue-200"
                  : "bg-red-100 text-red-800 border border-red-200"
              }`}
              title={
                kubeContext.connected
                  ? `Cluster: ${kubeContext.cluster}\nNamespace: ${kubeContext.namespace}\nUser: ${kubeContext.user}`
                  : `Error: ${kubeContext.error || "Not connected"}`
              }
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01"
                />
              </svg>
              <span className="font-medium">
                {kubeContext.connected ? kubeContext.context || "Connected" : "Disconnected"}
              </span>
              <button
                onClick={loadKubernetesContext}
                className="ml-1 hover:bg-opacity-20 hover:bg-gray-500 rounded p-0.5"
                title="Refresh Kubernetes context"
              >
                <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                  />
                </svg>
              </button>
            </div>
          )}

          {/* Health Status */}
          {healthStatus && (
            <div
              className={`px-3 py-1 rounded-full text-sm ${
                healthStatus.status === "healthy" ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
              }`}
            >
              {healthStatus.status === "healthy" ? "✅ Healthy" : "❌ Unhealthy"}
            </div>
          )}
        </div>
      </div>

      {/* Alert Display */}
      {renderAlert()}
      {renderHelmReleases()}
      {renderAppsTab()}
    </div>
  );
};

export default HelmCharts;



/////////////////////////////////////////////////
// Date 3rd Oct, 2025
/////////////////////////////////////////////////



import React, { useState, useEffect } from "react";
import {
  generateHelmValues,
  generateHelmCharts,
  getHelmApps,
  deployHelmApp,
  deployAllHelmApps,
  getHelmReleases,
  getHelmAppValues,
  uninstallHelmApp,
  helmHealthCheck,
  getPushedApps,
  saveHelmConfiguration,
  saveAndDeployHelmConfiguration,
  getKubernetesContext,
  deleteHelmValues,
  HelmApp,
  HelmRelease,
  KubernetesContext,
} from "../api/client";
import { HardDrive, RotateCw } from "lucide-react";

interface HelmChartsProps {
  // onSuccess?: (message: string) => void;
  // onError?: (error: string) => void;
  configData: any[] | null;
}

interface AlertState {
  type: "success" | "error" | null;
  message: string;
}

interface HelmFormData {
  replicas: number;
  image_tag: string;
  resources_cpu_request: string;
  resources_cpu_limit: string;
  resources_memory_request: string;
  resources_memory_limit: string;
  hpa_enabled: boolean;
  hpa_min_replicas: number;
  hpa_max_replicas: number;
  hpa_target_cpu: number;
  service_type: string;
  ingress_enabled: boolean;
  ingress_host: string;
  env_vars: { [key: string]: string };
}

const HelmCharts: React.FC<HelmChartsProps> = ({ configData }) => {
  const [helmApps, setHelmApps] = useState<HelmApp[]>([]);
  const [helmReleases, setHelmReleases] = useState<HelmRelease[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isDeploying, setIsDeploying] = useState(false);
  const [deployingApp, setDeployingApp] = useState<string | null>(null);
  const [healthStatus, setHealthStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedCards, setExpandedCards] = useState<Set<string>>(new Set());
  const [formData, setFormData] = useState<{ [appName: string]: HelmFormData }>({});
  const [selectedResources, setSelectedResources] = useState<{ [appName: string]: string[] }>({});
  const [helmValues, setHelmValues] = useState<any>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [alert, setAlert] = useState<AlertState>({ type: null, message: "" });
  const [kubeContext, setKubeContext] = useState<KubernetesContext | null>(null);
  const [uninstallingApp, setUninstallingApp] = useState<string | null>(null);
  const [deletingApp, setDeletingApp] = useState<string | null>(null);

  const [pushedApps, setPushedApps] = useState<HelmApp[]>([]);

  // Alert helper functions
  const showSuccessAlert = (message: string) => {
    setAlert({ type: "success", message });
    // Auto dismiss after 5 seconds
    setTimeout(() => {
      setAlert({ type: null, message: "" });
    }, 5000);
  };

  const showErrorAlert = (message: string) => {
    setAlert({ type: "error", message });
    // Auto dismiss after 7 seconds (longer for errors)
    setTimeout(() => {
      setAlert({ type: null, message: "" });
    }, 7000);
  };

  const dismissAlert = () => {
    setAlert({ type: null, message: "" });
  };
  useEffect(() => {
    const initializeComponent = async () => {
      setLoading(true);
      setError(null);
      try {
        await Promise.all([
          loadHelmAppsInitial(),
          checkHealthInitial(),
          loadHelmReleases(),
          loadKubernetesContextInitial(),
          // getAllPushedAppsFromExcel(),
        ]);
      } catch (err: any) {
        const message = `Failed to initialize: ${err.message}`;
        setError(message);
        showErrorAlert(message);
      } finally {
        setLoading(false);
      }
    };

    initializeComponent();
  }, []);

  // Initial load functions (without success alerts)
  const loadHelmAppsInitial = async () => {
    try {
      const response = await getHelmApps();
      setHelmApps(response.apps);
    } catch (error: any) {
      console.error("Error loading Helm apps:", error);
      const message = `Failed to load Helm apps: ${error.response?.data?.detail || error.message}`;
      setError(message);
      throw error;
    }
  };

  const checkHealthInitial = async () => {
    try {
      const health = await helmHealthCheck();
      setHealthStatus(health);
      if (health.status !== "healthy") {
        showErrorAlert(`Helm service status: ${health.status}`);
      }
    } catch (error: any) {
      console.error("Error checking Helm health:", error);
      showErrorAlert(`Failed to check Helm health: ${error.message}`);
      throw error;
    }
  };

  // Initial load function for Kubernetes context (without success alerts)
  const loadKubernetesContextInitial = async () => {
    try {
      const context = await getKubernetesContext();
      setKubeContext(context);
      if (!context.connected && context.error) {
        showErrorAlert(`Kubernetes connection error: ${context.error}`);
      }
    } catch (error: any) {
      console.error("Error loading Kubernetes context:", error);
      setKubeContext({
        context: null,
        cluster: null,
        namespace: null,
        user: null,
        connected: false,
        error: error.message,
      });
    }
  };

  const loadHelmApps = async () => {
    try {
      const response = await getHelmApps();
      setHelmApps(response.apps);
      if (response.apps.length > 0) {
        showSuccessAlert(`Successfully loaded ${response.apps.length} Helm applications`);
      }
    } catch (error: any) {
      console.error("Error loading Helm apps:", error);
      const message = `Failed to load Helm apps: ${error.response?.data?.detail || error.message}`;
      setError(message);
      showErrorAlert(message);
    }
  };

  const handleHelmAppValue = async (appName: string) => {
    ///helm/values/${appName} ==> {"app_name":"backend","values":{"autoscaling":{"enabled":true,"maxReplicas":10,"minReplicas":1,"targetCPUUtilizationPercentage":80},"env":[{"name":"VAR_1","value":"f"},{"name":"VAR_2","value":"s"}],"image":{"pullPolicy":"Always","repository":"088585194665.dkr.ecr.ap-south-1.amazonaws.com/backend","tag":"latest"},"imagePullSecrets":[{"name":"ecr-registry-secret"}],"ingress":{"annotations":{},"className":"","enabled":false,"hosts":[],"tls":[]},"replicaCount":1,"resources":{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"200m","memory":"128Mi"}},"service":{"enabled":true,"port":80,"targetPort":8080,"type":"ClusterIP"}}}
    try {
      const response = await getHelmAppValues(appName);
      console.log("Helm App Values for", appName, response);
      setHelmValues(response);
      showSuccessAlert(`Successfully retrieved values for ${appName}`);
    } catch (error: any) {
      console.error("Error getting Helm app values:", error);
      const message = `Failed to get Helm app values: ${error.response?.data?.detail || error.message}`;
      setError(message);
      showErrorAlert(message);
    }
  };

  const loadHelmReleases = async () => {
    try {
      const response = await getHelmReleases();
      setHelmReleases(response.releases);
    } catch (error: any) {
      console.error("Error loading Helm releases:", error);
    }
  };

  const loadKubernetesContext = async () => {
    try {
      const context = await getKubernetesContext();
      setKubeContext(context);
      if (context.connected) {
        showSuccessAlert(`Connected to Kubernetes context: ${context.context}`);
      } else {
        showErrorAlert(`Failed to connect to Kubernetes: ${context.error || "Unknown error"}`);
      }
    } catch (error: any) {
      console.error("Error loading Kubernetes context:", error);
      showErrorAlert(`Failed to load Kubernetes context: ${error.message}`);
      setKubeContext({
        context: null,
        cluster: null,
        namespace: null,
        user: null,
        connected: false,
        error: error.message,
      });
    }
  };

  const handleUninstallHelmApp = async (appName: string) => {
    setUninstallingApp(appName);
    try {
      await uninstallHelmApp(appName);
      showSuccessAlert(`${appName} uninstalled successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to uninstall ${appName}`;
      showErrorAlert(message);
    } finally {
      setUninstallingApp(null);
    }
  };

  const handleDeleteHelmValues = async (appName: string) => {
    // if (
    //   !confirm(
    //     `Are you sure you want to delete the Helm values and chart files for ${appName}? This action cannot be undone.`
    //   )
    // ) {
    //   return;
    // }

    setDeletingApp(appName);
    try {
      await deleteHelmValues(appName);
      showSuccessAlert(`Helm files for ${appName} deleted successfully`);
      await loadHelmApps(); // Refresh the apps list
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to delete ${appName} files`;
      showErrorAlert(message);
    } finally {
      setDeletingApp(null);
    }
  };

  const handleGenerateValues = async (forceRegenerate: boolean = false) => {
    setIsGenerating(true);
    try {
      await generateHelmValues(forceRegenerate);
      showSuccessAlert("Helm values generated successfully");
      await loadHelmApps();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to generate Helm values";
      showErrorAlert(message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleGenerateCharts = async (forceRegenerate: boolean = false) => {
    setIsGenerating(true);
    try {
      const result = await generateHelmCharts(forceRegenerate);
      showSuccessAlert(`Generated ${result.generated_charts?.length || 0} Helm charts successfully`);
      await loadHelmApps();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to generate Helm charts";
      showErrorAlert(message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDeployAll = async () => {
    setIsDeploying(true);
    try {
      const result = await deployAllHelmApps();
      showSuccessAlert(`Deployed ${result.successful_deployments}/${result.total_apps} applications successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to deploy applications";
      showErrorAlert(message);
    } finally {
      setIsDeploying(false);
    }
  };

  const handleDeployApp = async (appName: string) => {
    setDeployingApp(appName);
    try {
      await deployHelmApp(appName);
      showSuccessAlert(`${appName} deployed successfully`);
      await loadHelmReleases();
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || `Failed to deploy ${appName}`;
      showErrorAlert(message);
    } finally {
      setDeployingApp(null);
    }
  };

  const initializeFormData = (app: HelmApp): HelmFormData => ({
    replicas: 1,
    image_tag: "latest",
    resources_cpu_request: "100m",
    resources_cpu_limit: "500m",
    resources_memory_request: "128Mi",
    resources_memory_limit: "512Mi",
    hpa_enabled: false,
    hpa_min_replicas: 1,
    hpa_max_replicas: 10,
    hpa_target_cpu: 80,
    service_type: "ClusterIP",
    ingress_enabled: false,
    ingress_host: `${app.name}.example.com`,
    env_vars: {},
  });

  const handleToggleExpand = (appName: string) => {
    const newExpandedCards = new Set(expandedCards);
    if (newExpandedCards.has(appName)) {
      newExpandedCards.delete(appName);
    } else {
      newExpandedCards.add(appName);

      // Initialize selected resources with default values
      let defaultResources = ["Deployment", "Service"];
      if (!selectedResources[appName]) {
        setSelectedResources((prev) => ({
          ...prev,
          [appName]: defaultResources,
        }));
      } else {
        defaultResources = selectedResources[appName];
      }

      // Initialize form data if not exists
      if (!formData[appName]) {
        const app = helmApps.find((a) => a.name === appName);
        if (app) {
          const initialFormData = initializeFormData(app);
          // Sync form data with selected resources
          const syncedFormData = {
            ...initialFormData,
            hpa_enabled: defaultResources.includes("HorizontalPodAutoscaler"),
            ingress_enabled: defaultResources.includes("Ingress"),
          };

          setFormData((prev) => ({
            ...prev,
            [appName]: syncedFormData,
          }));
        }
      }

      console.log("Setting default selected resources for", appName);
    }
    setExpandedCards(newExpandedCards);
  };

  const handleFormChange = (appName: string, field: keyof HelmFormData, value: any) => {
    setFormData((prev) => ({
      ...prev,
      [appName]: {
        ...prev[appName],
        [field]: value,
      },
    }));
  };

  const handleEnvVarChange = (appName: string, key: string, value: string) => {
    setFormData((prev) => ({
      ...prev,
      [appName]: {
        ...prev[appName],
        env_vars: {
          ...prev[appName]?.env_vars,
          [key]: value,
        },
      },
    }));
  };

  const handleDeleteEnvVar = (appName: string, keyToDelete: string) => {
    setFormData((prev) => {
      const newEnvVars = { ...prev[appName]?.env_vars };
      delete newEnvVars[keyToDelete];
      return {
        ...prev,
        [appName]: {
          ...prev[appName],
          env_vars: newEnvVars,
        },
      };
    });
  };

  const handleSaveConfiguration = async (appName: string) => {
    try {
      setIsSaving(true);
      const config = formData[appName];
      const configToSend = {
        ...config,
        selected_resources: selectedResources[appName] || [],
      };
      console.log("Saving configuration for", appName, configToSend);
      await saveHelmConfiguration(appName, configToSend);
      showSuccessAlert(`Configuration saved for ${appName}`);
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to save configuration";
      showErrorAlert(message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleSaveAndDeployConfiguration = async (appName: string) => {
    try {
      setDeployingApp(appName);
      const config = formData[appName];
      const configToSend = {
        ...config,
        selected_resources: selectedResources[appName] || [],
      };
      console.log("Saving and deploying configuration for", appName, configToSend);
      await saveAndDeployHelmConfiguration(appName, configToSend);
      showSuccessAlert(`Configuration saved and ${appName} deployed successfully`);
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Failed to save and deploy";
      showErrorAlert(message);
    } finally {
      setDeployingApp(null);
    }
  };

  const handleResourceToggle = (appName: string, resource: string) => {
    setSelectedResources((prev) => {
      const currentResources = prev[appName] || [];
      const isSelected = currentResources.includes(resource);

      let updatedResources;
      if (isSelected) {
        updatedResources = currentResources.filter((r) => r !== resource);
      } else {
        updatedResources = [...currentResources, resource];
      }

      // Update form data based on resource selection
      setFormData((prevForm) => {
        const updatedForm = { ...prevForm };
        if (!updatedForm[appName]) {
          updatedForm[appName] = initializeFormData(helmApps.find((app) => app.name === appName)!);
        }

        // Update corresponding form fields based on resource selection
        if (resource === "HorizontalPodAutoscaler") {
          updatedForm[appName] = {
            ...updatedForm[appName],
            hpa_enabled: !isSelected,
          };
        }

        if (resource === "Ingress") {
          updatedForm[appName] = {
            ...updatedForm[appName],
            ingress_enabled: !isSelected,
          };
        }

        return updatedForm;
      });

      return {
        ...prev,
        [appName]: updatedResources,
      };
    });
  };

  const resourcesCheckboxOptions = [
    "Deployment",
    "Service",
    "ConfigMap",
    "Secret",
    "Ingress",
    "HorizontalPodAutoscaler",
  ];

  // const getAllPushedAppsFromExcel = async () => {
  //   // getPushedApps() returns a promise, so we need to handle it asynchronously
  //   try {
  //     const pushedApps = await getPushedApps();
  //     setPushedApps(pushedApps);
  //     console.log("Pushed Apps from Excel:", pushedApps);
  //     return pushedApps;
  //   } catch (error: any) {
  //     console.error("Error fetching pushed apps from Excel:", error);
  //     showErrorAlert(`Failed to fetch pushed apps: ${error.message}`);
  //     setError(error.message);
  //     throw error;
  //   }
  // };

  const renderAlert = () => {
    if (!alert.type) return null;

    const isSuccess = alert.type === "success";
    const bgColor = isSuccess ? "bg-green-50" : "bg-red-50";
    const borderColor = isSuccess ? "border-green-200" : "border-red-200";
    const textColor = isSuccess ? "text-green-800" : "text-red-800";
    const iconColor = isSuccess ? "text-green-400" : "text-red-400";

    return (
      <div className={`${bgColor} ${borderColor} border rounded-lg p-4 mb-6`}>
        <div className="flex">
          <div className="flex-shrink-0">
            {isSuccess ? (
              <svg className={`h-5 w-5 ${iconColor}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            ) : (
              <svg className={`h-5 w-5 ${iconColor}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            )}
          </div>
          <div className="ml-3 flex-1">
            <h3 className={`text-sm font-medium ${textColor}`}>{isSuccess ? "Success" : "Error"}</h3>
            <p className={`text-sm ${textColor} mt-1`}>{alert.message}</p>
          </div>
          <div className="ml-auto pl-3">
            <div className="-mx-1.5 -my-1.5">
              <button
                onClick={dismissAlert}
                className={`inline-flex rounded-md p-1.5 ${textColor} hover:${bgColor} focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-${
                  isSuccess ? "green" : "red"
                }-50 focus:ring-${isSuccess ? "green" : "red"}-600`}
              >
                <span className="sr-only">Dismiss</span>
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  // const renderPushedApps = () => {
  //   return (
  //     <>
  //       <div className="flex flex-col bg-neutral-50 border border-neutral-200 p-3 mb-4 rounded-lg shadow-sm">
  //         <div className="flex justify-between items-center mb-4">
  //           <h2 className="text-2xl font-semibold">Pushed Apps from Excel</h2>
  //         </div>
  //       </div>

  //       <div className="grid gap-4">
  //         <button
  //           onClick={getAllPushedAppsFromExcel}
  //           className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors duration-200"
  //         >
  //           Refresh Pushed Apps
  //         </button>

  //         <pre className="p-4 bg-gray-50 border border-gray-200 rounded-lg overflow-x-auto">
  //           {JSON.stringify(pushedApps, null, 2)}
  //         </pre>
  //       </div>
  //     </>
  //   );
  // };

  const renderHelmReleases = () => {
    if (loading) {
      return <div className="text-center py-8">Loading Helm releases...</div>;
    }

    return (
      <div className="flex flex-col bg-neutral-50 border border-neutral-200 p-3 mb-4 rounded-lg shadow-sm">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-2xl font-semibold">Helm Releases</h2>
          <button
            onClick={loadHelmReleases}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors duration-200"
          >
            <p className="flex items-center">
              <RotateCw className="w-4 h-4 mr-2" />
              <span>Refresh</span>
            </p>
          </button>
        </div>
        {helmReleases.length === 0 ? (
          <div className="text-center py-8 text-gray-500 mb-4 bg-teal-50 rounded-xl border border-teal-200">
            No Helm releases found.
          </div>
        ) : (
          <div className="flex flex-col w-full overflow-x-auto p-3 mb-4 bg-teal-50 rounded-xl border border-teal-200">
            {helmReleases.map((release) => (
              <div key={release.name} className="p-4 rounded-lg border border-gray-200 bg-white min-w-[250px]">
                <div className="flex items-center justify-between gap-10">
                  <div className="w-full">
                    <h3 className="font-semibold text-lg">{release.name}</h3>
                    <hr className="my-2" />
                    <p className="text-sm text-gray-600">Namespace: {release.namespace}</p>
                    <p className="text-sm text-gray-600">Status: {release.status}</p>
                    <p className="text-sm text-gray-600">Chart: {release.chart}</p>
                    <p className="text-sm text-gray-600">App Version: {release.app_version}</p>
                  </div>
                  <div>
                    <button
                      className="px-4 py-2 bg-red-600 text-white rounded text-sm hover:bg-red-700 disabled:bg-gray-400"
                      onClick={() => handleUninstallHelmApp(release.name)}
                      disabled={uninstallingApp === release.name}
                    >
                      {uninstallingApp === release.name ? "Uninstalling..." : "Uninstall"}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  const renderAppsTab = () => (
    <div className="space-y-6">
      {/* Action Buttons */}
      <div className="flex flex-wrap gap-3">
        <button
          onClick={() => handleGenerateValues(false)}
          disabled={isGenerating}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-400"
        >
          {/* {isGenerating ? "Generating..." : "Generate Helm Values"} */}
          Excel to Helm Values
          {/* Changed text to "Show only Values" to avoid confusion */}
        </button>

        <button
          onClick={() => handleGenerateValues(true)}
          disabled={isGenerating}
          className="px-4 py-2 bg-yellow-600 text-white rounded-md hover:bg-yellow-700 disabled:bg-gray-400"
        >
          Force Regenerate Values
        </button>

        <button
          onClick={() => handleGenerateCharts(false)}
          disabled={isGenerating}
          className="px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 disabled:bg-gray-400"
        >
          {isGenerating ? "Creating..." : "Generate Helm Charts"}
        </button>

        <button
          onClick={() => handleGenerateCharts(true)}
          disabled={isGenerating}
          className="px-4 py-2 bg-pink-600 text-white rounded-md hover:bg-pink-700 disabled:bg-gray-400"
        >
          Force Regenerate Charts
        </button>

        <button
          onClick={handleDeployAll}
          disabled={isDeploying || helmApps.length === 0}
          className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:bg-gray-400"
        >
          {isDeploying ? "Deploying All..." : `Deploy All (${helmApps.length})`}
        </button>
      </div>

      {/* Header with Apps count and Refresh button */}
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-semibold">Helm Applications {helmApps.length > 0 && `(${helmApps.length})`}</h3>
        <button
          onClick={loadHelmApps}
          className="px-3 py-1 bg-gray-600 text-white rounded text-sm hover:bg-gray-700 transition-colors duration-200 flex items-center gap-1"
        >
          <p className="flex items-center">
            <RotateCw className="w-4 h-4 mr-2" />
            <span>Refresh</span>
          </p>
        </button>
      </div>

      {/* Apps List */}
      <div className="grid gap-4">
        {helmApps.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            No Helm applications found. Generate values from your Excel file first.
          </div>
        ) : (
          helmApps.map((app) => (
            <div
              key={app.name}
              className={`p-4 rounded-lg border border-gray-200 ${
                expandedCards.has(app.name) ? "bg-slate-100" : "bg-white"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <h3 className="font-semibold text-lg">{app.name}</h3>
                  <p className="text-sm text-gray-600">Port: {app.port}</p>
                  <p className="text-xs text-gray-500 truncate max-w-md" title={app.image_repository}>
                    Image: {app.image_repository}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleHelmAppValue(app.name)}
                    className="px-3 py-1 bg-green-600 text-white rounded text-sm hover:bg-green-700 disabled:bg-gray-400"
                  >
                    {helmValues && helmValues.app_name === app.name ? "Refresh Values" : "View Values"}
                  </button>

                  <button
                    onClick={() => handleToggleExpand(app.name)}
                    className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700"
                  >
                    {expandedCards.has(app.name) ? "Collapse" : "Configure"}
                  </button>

                  <button
                    onClick={() => handleDeleteHelmValues(app.name)}
                    disabled={deletingApp === app.name}
                    className="px-3 py-1 bg-red-600 text-white rounded text-sm hover:bg-red-700 disabled:bg-gray-400 transition-colors duration-200"
                    title="Delete Helm values and chart files"
                  >
                    {deletingApp === app.name ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>

              {helmValues && helmValues.app_name === app.name && (
                <div className="mt-4 p-4 bg-gray-50 border border-gray-200 rounded">
                  <div className="flex justify-between items-center mb-2">
                    <h4 className="font-semibold text-md text-gray-800 mb-2">Current Helm Values</h4>
                    {/* Close button */}
                    <button
                      onClick={() => setHelmValues(null)}
                      className="text-gray-400 hover:text-gray-600 focus:outline-none bg-slate-300 p-2 rounded-lg"
                      title="Close"
                    >
                      <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  </div>
                  <pre className="max-h-72 overflow-auto text-xs text-gray-700">
                    {JSON.stringify(helmValues.values, null, 2)}
                  </pre>
                </div>
              )}

              {/* Expanded Configuration Form */}
              {expandedCards.has(app.name) && (
                <div className="mt-4 pt-4 border-t border-gray-200 space-y-4">
                  <button
                    className="px-4 py-2 bg-gray-200 text-gray-800 rounded-md hover:bg-gray-300"
                    onClick={() => handleSaveConfiguration(app.name)}
                    disabled={isSaving || deployingApp === app.name}
                  >
                    {isSaving ? "Saving..." : "Save Configuration"}
                  </button>
                  <div className="bg-green-50 p-4 rounded-md border border-green-200">
                    <h3 className="font-semibold text-lg">What all Kubernetes resources will be created?</h3>
                    <p className="text-sm text-gray-600">
                      This section outlines the Kubernetes resources that will be provisioned for the selected Helm
                      application.
                    </p>
                    {/* Debug info - remove in production
                    <div className="mt-2 p-2 bg-blue-50 rounded text-xs text-blue-800">
                      <strong>Form State:</strong> HPA Enabled: {String(formData[app.name]?.hpa_enabled)}, Ingress
                      Enabled: {String(formData[app.name]?.ingress_enabled)}
                    </div> */}

                    {/* Checkboxes to select/deselect resources to be created. */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 mt-2">
                      {resourcesCheckboxOptions.map((resource) => (
                        <div key={resource} className="flex items-center space-x-3">
                          <input
                            type="checkbox"
                            id={`resource-${resource}-${app.name}`}
                            checked={selectedResources[app.name]?.includes(resource) || false}
                            onChange={() => handleResourceToggle(app.name, resource)}
                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                          />
                          <label htmlFor={`resource-${resource}-${app.name}`} className="font-medium text-gray-800">
                            {resource}
                          </label>
                        </div>
                      ))}
                    </div>
                  </div>

                  <h4 className="font-semibold text-md text-gray-800 mb-3">Helm Configuration</h4>

                  {/* Basic Configuration */}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Replicas</label>
                      <input
                        type="number"
                        min="1"
                        value={formData[app.name]?.replicas || 1}
                        onChange={(e) => handleFormChange(app.name, "replicas", parseInt(e.target.value))}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Image Tag</label>
                      <input
                        type="text"
                        value={formData[app.name]?.image_tag || "latest"}
                        onChange={(e) => handleFormChange(app.name, "image_tag", e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Service Type</label>
                      <select
                        value={formData[app.name]?.service_type || "ClusterIP"}
                        onChange={(e) => handleFormChange(app.name, "service_type", e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      >
                        <option value="ClusterIP">ClusterIP</option>
                        <option value="NodePort">NodePort</option>
                        <option value="LoadBalancer">LoadBalancer</option>
                      </select>
                    </div>
                  </div>

                  {/* Resource Configuration */}
                  <div className="space-y-3">
                    <h5 className="font-medium text-gray-800">Resource Limits</h5>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">CPU Request</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_cpu_request || "100m"}
                          onChange={(e) => handleFormChange(app.name, "resources_cpu_request", e.target.value)}
                          placeholder="e.g., 100m"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">CPU Limit</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_cpu_limit || "500m"}
                          onChange={(e) => handleFormChange(app.name, "resources_cpu_limit", e.target.value)}
                          placeholder="e.g., 500m"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Memory Request</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_memory_request || "128Mi"}
                          onChange={(e) => handleFormChange(app.name, "resources_memory_request", e.target.value)}
                          placeholder="e.g., 128Mi"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Memory Limit</label>
                        <input
                          type="text"
                          value={formData[app.name]?.resources_memory_limit || "512Mi"}
                          onChange={(e) => handleFormChange(app.name, "resources_memory_limit", e.target.value)}
                          placeholder="e.g., 512Mi"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Horizontal Auto-scaling Configuration */}
                  <div className="space-y-3">
                    {selectedResources[app.name].includes("HorizontalPodAutoscaler") && (
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Min Replicas</label>
                          <input
                            type="number"
                            min="1"
                            value={formData[app.name]?.hpa_min_replicas || 1}
                            onChange={(e) => handleFormChange(app.name, "hpa_min_replicas", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>

                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Max Replicas</label>
                          <input
                            type="number"
                            min="1"
                            value={formData[app.name]?.hpa_max_replicas || 10}
                            onChange={(e) => handleFormChange(app.name, "hpa_max_replicas", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>

                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">Target CPU (%)</label>
                          <input
                            type="number"
                            min="1"
                            max="100"
                            value={formData[app.name]?.hpa_target_cpu || 80}
                            onChange={(e) => handleFormChange(app.name, "hpa_target_cpu", parseInt(e.target.value))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                          />
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Ingress Configuration */}
                  <div className="space-y-3">
                    {selectedResources[app.name].includes("Ingress") && (
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Ingress Host</label>
                        <input
                          type="text"
                          value={formData[app.name]?.ingress_host || `${app.name}.example.com`}
                          onChange={(e) => handleFormChange(app.name, "ingress_host", e.target.value)}
                          placeholder="e.g., myapp.example.com"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    )}
                  </div>

                  {/* Environment Variables */}
                  {selectedResources[app.name].includes("ConfigMap") && (
                    <div className="space-y-3">
                      <h5 className="font-medium text-gray-800">Environment Variables</h5>
                      <div className="space-y-2">
                        {Object.entries(formData[app.name]?.env_vars || {}).map(([key, value], index) => (
                          <div key={index} className="flex gap-2 items-center">
                            <div className="flex-1 grid grid-cols-2 gap-2">
                              <input
                                type="text"
                                placeholder="Variable name"
                                value={key}
                                onChange={(e) => {
                                  const newEnvVars = { ...formData[app.name]?.env_vars };
                                  delete newEnvVars[key];
                                  newEnvVars[e.target.value] = value;
                                  handleFormChange(app.name, "env_vars", newEnvVars);
                                }}
                                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                              />
                              <input
                                type="text"
                                placeholder="Variable value"
                                value={value}
                                onChange={(e) => handleEnvVarChange(app.name, key, e.target.value)}
                                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                              />
                            </div>
                            <div className="flex-none">
                              <button
                                onClick={() => handleDeleteEnvVar(app.name, key)}
                                className="px-2 py-1 bg-red-500 text-white rounded text-sm hover:bg-red-600 transition-colors duration-200"
                                title="Delete environment variable"
                              >
                                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                                  />
                                </svg>
                              </button>
                            </div>
                          </div>
                        ))}
                        <button
                          onClick={() =>
                            handleEnvVarChange(
                              app.name,
                              `VAR_${Object.keys(formData[app.name]?.env_vars || {}).length + 1}`,
                              ""
                            )
                          }
                          className="px-3 py-1 bg-gray-500 text-white rounded text-sm hover:bg-gray-600"
                        >
                          Add Environment Variable
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
                    <button
                      onClick={() => handleToggleExpand(app.name)}
                      className="px-4 py-2 bg-gray-500 text-white rounded-md hover:bg-gray-600"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => handleSaveAndDeployConfiguration(app.name)}
                      className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                      disabled={deployingApp === app.name}
                    >
                      {deployingApp === app.name ? "Deploying..." : "Deploy Application"}
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );

  if (loading) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="flex items-center justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          <span className="ml-3 text-gray-600">Loading Helm charts...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Error Loading Helm Charts</h3>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-semibold">Helm Charts</h2>
        <div className="flex items-center gap-3">
          {/* Kubernetes Context Chip */}
          {kubeContext && (
            <div
              className={`px-3 py-1 rounded-full text-sm flex items-center gap-2 align-middle ${
                kubeContext.connected
                  ? "bg-blue-100 text-blue-800 border border-blue-200"
                  : "bg-red-100 text-red-800 border border-red-200"
              }`}
              title={
                kubeContext.connected
                  ? `Cluster: ${kubeContext.cluster}\nNamespace: ${kubeContext.namespace}\nUser: ${kubeContext.user}`
                  : `Error: ${kubeContext.error || "Not connected"}`
              }
            >
              <HardDrive className="w-3 h-3" />
              <span className="font-medium">
                {kubeContext.connected ? kubeContext.context || "Connected" : "Disconnected"}
              </span>
              <button
                onClick={loadKubernetesContext}
                className="ml-1 hover:bg-opacity-20 hover:bg-gray-500 rounded p-0.5"
                title="Refresh Kubernetes context"
              >
                <RotateCw className="w-3 h-3" />
              </button>
            </div>
          )}

          {/* Health Status */}
          {healthStatus && (
            <div
              className={`px-3 py-1 rounded-full text-sm ${
                healthStatus.status === "healthy" ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
              }`}
            >
              {healthStatus.status === "healthy" ? "✅ Healthy" : "❌ Unhealthy"}
            </div>
          )}
        </div>
      </div>

      {/* Alert Display */}
      {renderAlert()}
      {renderHelmReleases()}
      {renderAppsTab()}
    </div>
  );
};

export default HelmCharts;
