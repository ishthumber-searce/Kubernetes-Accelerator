import React, { useState, useEffect } from 'react';
import EKSConfigForm from './EKSConfigForm';
import EKSDeploymentDashboard from './EKSDeploymentDashboard';
import { eksHealthCheck, getApps } from '../api/client';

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

interface EKSComponentProps {
  configData?: any; // Configuration data from Excel upload
}

const EKSComponent: React.FC<EKSComponentProps> = ({ configData }) => {
  const [currentStep, setCurrentStep] = useState<'config' | 'deploy'>('config');
  const [eksConfig, setEksConfig] = useState<EKSConfiguration | null>(null);
  const [availableApps, setAvailableApps] = useState<string[]>([]);
  const [eksHealthy, setEksHealthy] = useState<boolean>(false);
  const [healthCheckLoading, setHealthCheckLoading] = useState<boolean>(true);

  useEffect(() => {
    checkEKSHealth();
    loadAvailableApps();
  }, []);

  useEffect(() => {
    if (configData && configData.length > 0) {
      const appNames = configData.map((app: any) => app.name);
      setAvailableApps(appNames);
    }
  }, [configData]);

  const checkEKSHealth = async () => {
    console.log('🔍 Starting EKS health check...');
    try {
      console.log('📡 Making API call to eks health endpoint');
      const response = await eksHealthCheck();
      console.log('✅ EKS Health response:', response);
      setEksHealthy(response.status === 'healthy');
    } catch (error) {
      console.error('❌ Failed to check EKS health:', error);
      setEksHealthy(false);
    } finally {
      setHealthCheckLoading(false);
    }
  };

  const loadAvailableApps = async () => {
    try {
      const response = await getApps();
      if (response.apps) {
        setAvailableApps(response.apps.map(app => app.name));
      }
    } catch (error) {
      console.error('Failed to load available apps:', error);
    }
  };

  const handleConfigurationChange = (config: EKSConfiguration) => {
    setEksConfig(config);
  };

  const proceedToDeployment = () => {
    if (eksConfig) {
      setCurrentStep('deploy');
    }
  };

  const backToConfiguration = () => {
    setCurrentStep('config');
  };

  const handleDeploymentComplete = (success: boolean) => {
    if (success) {
      // Optionally refresh data or show success message
      console.log('Deployment completed successfully');
    }
  };

  const handleClusterDeleted = () => {
    console.log('Cluster deleted, resetting component state');
    // Reset to configuration step to force re-evaluation
    setCurrentStep('config');
    setEksConfig(null);
    // Re-run health check to refresh component state
    setTimeout(() => {
      checkEKSHealth();
    }, 1000);
  };

  if (healthCheckLoading) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex items-center justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          <span className="ml-3 text-gray-600">Checking EKS system health...</span>
        </div>
      </div>
    );
  }

  if (!eksHealthy) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-900 mb-2">EKS System Check</h2>
          <p className="text-gray-600">Please ensure all dependencies are available before proceeding</p>
        </div>
        
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <div className="flex items-center">
            <svg className="w-5 h-5 text-red-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span className="text-red-800 font-medium">EKS system is not ready</span>
          </div>
          <div className="mt-2 text-sm text-red-700">
            Please ensure the following tools are installed and configured:
            <ul className="mt-2 ml-4 list-disc">
              <li>Terraform (for infrastructure provisioning)</li>
              <li>AWS CLI (for AWS API access)</li>
              <li>kubectl (for Kubernetes cluster management)</li>
              <li>AWS credentials configured</li>
            </ul>
          </div>
        </div>

        <button
          onClick={checkEKSHealth}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
        >
          Retry Health Check
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Step Indicator */}
      <div className="bg-white rounded-lg shadow-sm p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className={`flex items-center ${currentStep === 'config' ? 'text-blue-600' : 'text-green-600'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                currentStep === 'config' ? 'bg-blue-100' : 'bg-green-100'
              }`}>
                {currentStep === 'deploy' ? (
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <span className="font-semibold">1</span>
                )}
              </div>
              <span className="ml-2 font-medium">Configure EKS</span>
            </div>
            
            <div className="flex-1 h-0.5 bg-gray-200">
              <div className={`h-full transition-all duration-300 ${
                currentStep === 'deploy' ? 'bg-green-500 w-full' : 'bg-gray-200 w-0'
              }`}></div>
            </div>
            
            <div className={`flex items-center ${currentStep === 'deploy' ? 'text-blue-600' : 'text-gray-400'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                currentStep === 'deploy' ? 'bg-blue-100' : 'bg-gray-100'
              }`}>
                <span className="font-semibold">2</span>
              </div>
              <span className="ml-2 font-medium">Deploy Applications</span>
            </div>
          </div>
          
          {currentStep === 'deploy' && (
            <button
              onClick={backToConfiguration}
              className="px-3 py-1 text-sm text-blue-600 hover:text-blue-800"
            >
              ← Back to Configuration
            </button>
          )}
        </div>
      </div>

      {/* Main Content */}
      {currentStep === 'config' ? (
        <div className="space-y-6">
          <EKSConfigForm
            onConfigurationChange={handleConfigurationChange}
          />
          
          {eksConfig && (
            <div className="bg-white rounded-lg shadow-lg p-6">
              <div className="flex justify-between items-center">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">Configuration Summary</h3>
                  <p className="text-gray-600">
                    Cluster: {eksConfig.cluster_name} in {eksConfig.region}
                  </p>
                </div>
                <button
                  onClick={proceedToDeployment}
                  className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-semibold"
                >
                  Proceed to Deployment →
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        eksConfig && (
          <EKSDeploymentDashboard
            configuration={eksConfig}
            onDeploymentComplete={handleDeploymentComplete}
            onClusterDeleted={handleClusterDeleted}
          />
        )
      )}
    </div>
  );
};

export default EKSComponent;