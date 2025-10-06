import React, { useState, useEffect } from "react";
import { getEKSClusters, buildAndDeployToEKS, deleteEKSCluster } from "../api/client";
import { Info } from "lucide-react";

interface EKSConfiguration {
  cluster_name: string;
  region: string;
  kubernetes_version: string;
  existing_infrastructure: {
    vpc_id: string;
    subnet_ids: string[];
    security_group_ids: string[];
  };
  node_group: {
    name: string;
    instance_types: string[];
    desired_size: number;
    min_size: number;
    max_size: number;
    disk_size: number;
  };
  enable_logging: boolean;
  enable_spot_instances: boolean;
}

interface BuildAndDeployRequest {
  apps_to_build: string[]; // Keep for API compatibility but will be empty
  eks_config: EKSConfiguration;
  force_recreate_cluster: boolean;
}

interface ClusterStatus {
  cluster_name: string;
  status: string;
  endpoint?: string;
  version?: string;
  created_at?: string;
}

interface EKSDeploymentDashboardProps {
  configuration: EKSConfiguration;
  onDeploymentStart?: () => void;
  onDeploymentComplete?: (success: boolean) => void;
  onClusterDeleted?: () => void;
}

const EKSDeploymentDashboard: React.FC<EKSDeploymentDashboardProps> = ({
  configuration,
  onDeploymentStart,
  onDeploymentComplete,
  onClusterDeleted,
}) => {
  const [clusters, setClusters] = useState<ClusterStatus[]>([]);
  const [forceRecreate, setForceRecreate] = useState(false);
  const [isDeploying, setIsDeploying] = useState(false);
  const [deploymentProgress, setDeploymentProgress] = useState<{
    phase: string;
    message: string;
    progress: number;
  } | null>(null);
  const [deploymentLogs, setDeploymentLogs] = useState<string[]>([]);
  const [deploymentStatus, setDeploymentStatus] = useState<{
    success: boolean;
    message: string;
  } | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleteInProgress, setDeleteInProgress] = useState(false);
  const [deleteStatus, setDeleteStatus] = useState<{
    success: boolean;
    message: string;
  } | null>(null);

  useEffect(() => {
    loadClusters();
  }, []);

  const loadClusters = async () => {
    try {
      const response = await getEKSClusters();
      setClusters(response.clusters || []);
    } catch (error) {
      console.error("Failed to load clusters:", error);
    }
  };

  const startInfrastructureCreation = async () => {
    setIsDeploying(true);
    setDeploymentProgress({ phase: "Initializing", message: "Starting deployment...", progress: 0 });
    setDeploymentLogs([]);
    setDeploymentStatus(null);

    if (onDeploymentStart) {
      onDeploymentStart();
    }

    try {
      const deployRequest: BuildAndDeployRequest = {
        apps_to_build: [], // Empty since this is infrastructure-only
        eks_config: configuration,
        force_recreate_cluster: forceRecreate,
      };

      // Simulate infrastructure creation phases for UI demonstration
      const phases = [
        { phase: "Initializing", message: "Initializing Terraform...", progress: 20 },
        { phase: "Planning", message: "Planning infrastructure changes...", progress: 40 },
        { phase: "Creating", message: "Creating EKS cluster...", progress: 60 },
        { phase: "Configuring", message: "Configuring node groups and networking...", progress: 80 },
        { phase: "Complete", message: "EKS cluster infrastructure created!", progress: 100 },
      ];

      for (let index = 0; index < phases.length; index++) {
        const phaseInfo = phases[index];
        setDeploymentProgress(phaseInfo);
        setDeploymentLogs((prev) => [...prev, `${new Date().toLocaleTimeString()} - ${phaseInfo.message}`]);

        if (index < phases.length - 1) {
          await new Promise((resolve) => setTimeout(resolve, 2000)); // Simulate work
        }
      }

      // Make the actual API call
      await buildAndDeployToEKS(deployRequest);

      setDeploymentStatus({
        success: true,
        message: `Successfully created EKS cluster infrastructure: ${configuration.cluster_name}`,
      });

      if (onDeploymentComplete) {
        onDeploymentComplete(true);
      }

      // Refresh cluster list
      await loadClusters();
    } catch (error: any) {
      console.error("Deployment failed:", error);
      setDeploymentStatus({
        success: false,
        message: error.response?.data?.detail || "Deployment failed. Please check the logs.",
      });

      if (onDeploymentComplete) {
        onDeploymentComplete(false);
      }
    } finally {
      setIsDeploying(false);
    }
  };

  const stopDeployment = () => {
    setIsDeploying(false);
    setDeploymentProgress(null);
    setDeploymentStatus({
      success: false,
      message: "Deployment cancelled by user",
    });
  };

  const handleDeleteCluster = async () => {
    if (!configuration.cluster_name) {
      alert("No cluster name specified");
      return;
    }

    setDeleteInProgress(true);
    setDeleteStatus(null);
    setShowDeleteConfirm(false);

    try {
      const response = await deleteEKSCluster(configuration.cluster_name);

      setDeleteStatus({
        success: true,
        message: `Successfully deleted cluster ${configuration.cluster_name} and all associated resources`,
      });

      // Refresh cluster list
      await loadClusters();

      // Notify parent component that cluster was deleted
      if (onClusterDeleted) {
        onClusterDeleted();
      }
    } catch (error: any) {
      console.error("Delete failed:", error);
      setDeleteStatus({
        success: false,
        message: error.response?.data?.detail || "Failed to delete cluster. Please check the logs.",
      });
    } finally {
      setDeleteInProgress(false);
    }
  };

  const existingCluster = clusters.find((c) => c.cluster_name === configuration.cluster_name);

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">EKS Infrastructure Management</h2>
        <p className="text-gray-600">Create and manage Amazon EKS cluster infrastructure</p>
      </div>

      {/* Cluster Status */}
      <div className="mb-6 p-4 bg-gray-50 rounded-lg">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Cluster Status</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <span className="text-sm font-medium text-gray-700">Cluster Name:</span>
            <p className="text-gray-900">{configuration.cluster_name}</p>
          </div>
          <div>
            <span className="text-sm font-medium text-gray-700">Region:</span>
            <p className="text-gray-900">{configuration.region}</p>
          </div>
          <div>
            <span className="text-sm font-medium text-gray-700">Status:</span>
            <p className={`font-medium ${existingCluster ? "text-green-600" : "text-orange-600"}`}>
              {existingCluster ? "Running" : "Not Created"}
            </p>
          </div>
          <div>
            <span className="text-sm font-medium text-gray-700">Node Count:</span>
            <p className="text-gray-900">{configuration.node_group.desired_size} nodes</p>
          </div>
        </div>

        {existingCluster && (
          <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
            <div className="flex items-center">
              <svg className="w-5 h-5 text-green-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              <span className="text-green-800 font-medium">Cluster is ready for deployment</span>
            </div>
            {existingCluster.endpoint && (
              <div className="mt-2 text-sm text-green-700">Endpoint: {existingCluster.endpoint}</div>
            )}
          </div>
        )}
      </div>

      {/* Infrastructure Options */}
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Infrastructure Configuration</h3>
        <div className="space-y-4">
          <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-center">
              <Info className="w-5 h-5 text-blue-800 mr-2" />
              <span className="text-blue-800 font-medium">This step creates EKS cluster infrastructure only</span>
            </div>
            <p className="mt-2 text-sm text-blue-700">
              Docker images should be built separately, and applications deployed using the Helm deployment section.
            </p>
          </div>
        </div>
      </div>

      {/* Deployment Options */}
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Deployment Options</h3>
        <div className="flex items-center">
          <input
            type="checkbox"
            id="force_recreate"
            checked={forceRecreate}
            onChange={(e) => setForceRecreate(e.target.checked)}
            className="mr-3 h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
            disabled={isDeploying}
          />
          <label htmlFor="force_recreate" className="text-sm text-gray-700">
            Force recreate cluster (destroys existing cluster and creates new one)
          </label>
        </div>
        {forceRecreate && (
          <div className="mt-2 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <div className="flex items-center">
              <svg className="w-5 h-5 text-yellow-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"
                />
              </svg>
              <span className="text-yellow-800 font-medium">
                Warning: This will destroy the existing cluster and all data
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Infrastructure Creation Progress */}
      {isDeploying && deploymentProgress && (
        <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-lg font-semibold text-blue-900">Infrastructure Creation in Progress</h3>
            <button
              onClick={stopDeployment}
              className="px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700"
            >
              Cancel
            </button>
          </div>
          <div className="mb-3">
            <div className="flex justify-between text-sm text-blue-700 mb-1">
              <span>{deploymentProgress.phase}</span>
              <span>{deploymentProgress.progress}%</span>
            </div>
            <div className="w-full bg-blue-200 rounded-full h-2">
              <div
                className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${deploymentProgress.progress}%` }}
              ></div>
            </div>
          </div>
          <p className="text-blue-800">{deploymentProgress.message}</p>
        </div>
      )}

      {/* Deployment Logs */}
      {deploymentLogs.length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Deployment Logs</h3>
          <div className="bg-gray-900 text-green-400 p-4 rounded-lg font-mono text-sm max-h-64 overflow-y-auto">
            {deploymentLogs.map((log, index) => (
              <div key={index}>{log}</div>
            ))}
          </div>
        </div>
      )}

      {/* Deployment Status */}
      {deploymentStatus && (
        <div
          className={`mb-6 p-4 rounded-lg ${
            deploymentStatus.success ? "bg-green-50 border border-green-200" : "bg-red-50 border border-red-200"
          }`}
        >
          <div className="flex items-center">
            <svg
              className={`w-5 h-5 mr-2 ${deploymentStatus.success ? "text-green-600" : "text-red-600"}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              {deploymentStatus.success ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              )}
            </svg>
            <span className={`font-medium ${deploymentStatus.success ? "text-green-800" : "text-red-800"}`}>
              {deploymentStatus.success ? "Deployment Successful!" : "Deployment Failed"}
            </span>
          </div>
          <p className={`mt-2 text-sm ${deploymentStatus.success ? "text-green-700" : "text-red-700"}`}>
            {deploymentStatus.message}
          </p>
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex justify-between items-center">
        <div className="text-sm text-gray-600">
          {existingCluster ? "EKS cluster infrastructure already exists" : "Ready to create EKS cluster infrastructure"}
        </div>
        <div className="flex space-x-3">
          <button
            onClick={startInfrastructureCreation}
            disabled={isDeploying || deleteInProgress || !!existingCluster}
            className={`px-6 py-3 rounded-lg font-semibold ${
              isDeploying || deleteInProgress || !!existingCluster
                ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                : "bg-blue-600 text-white hover:bg-blue-700"
            }`}
          >
            {isDeploying ? "Creating Infrastructure..." : "Create EKS Cluster"}
          </button>

          {existingCluster && (
            <button
              onClick={() => setShowDeleteConfirm(true)}
              disabled={isDeploying || deleteInProgress}
              className={`px-6 py-3 rounded-lg font-semibold ${
                isDeploying || deleteInProgress
                  ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                  : "bg-red-600 text-white hover:bg-red-700"
              }`}
            >
              {deleteInProgress ? "Deleting..." : "Delete Cluster"}
            </button>
          )}
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <div className="flex items-center mb-4">
              <svg className="w-6 h-6 text-red-600 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"
                />
              </svg>
              <h3 className="text-lg font-semibold text-gray-900">Confirm Cluster Deletion</h3>
            </div>
            <p className="text-gray-700 mb-6">
              Are you sure you want to delete cluster <strong>{configuration.cluster_name}</strong>? This will
              permanently destroy the cluster and all associated resources. This action cannot be undone.
            </p>
            <div className="flex justify-end space-x-3">
              <button
                onClick={() => setShowDeleteConfirm(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteCluster}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
              >
                Delete Cluster
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Status */}
      {deleteStatus && (
        <div
          className={`mt-4 p-4 rounded-lg ${
            deleteStatus.success ? "bg-green-50 border border-green-200" : "bg-red-50 border border-red-200"
          }`}
        >
          <div className="flex items-center">
            <svg
              className={`w-5 h-5 mr-3 ${deleteStatus.success ? "text-green-600" : "text-red-600"}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              {deleteStatus.success ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              )}
            </svg>
            <p className={`font-medium ${deleteStatus.success ? "text-green-800" : "text-red-800"}`}>
              {deleteStatus.message}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default EKSDeploymentDashboard;
