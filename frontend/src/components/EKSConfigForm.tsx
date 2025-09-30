import React, { useState, useEffect } from 'react';
import { validateEKSConfig } from '../api/client';

// Type definitions based on the backend models
interface ExistingInfrastructure {
  vpc_id: string;
  subnet_ids: string[];
  security_group_ids: string[];
}

interface NodeGroupConfig {
  name: string;
  instance_types: string[];
  desired_size: number;
  min_size: number;
  max_size: number;
  disk_size: number;
}

interface EKSConfiguration {
  cluster_name: string;
  region: string;
  kubernetes_version: string;
  existing_infrastructure: ExistingInfrastructure;
  node_group: NodeGroupConfig;
  enable_logging: boolean;
  enable_spot_instances: boolean;
}

interface EKSConfigFormProps {
  onConfigurationChange: (config: EKSConfiguration) => void;
  initialConfig?: Partial<EKSConfiguration>;
}

const EKSConfigForm: React.FC<EKSConfigFormProps> = ({ 
  onConfigurationChange, 
  initialConfig 
}) => {
  const [config, setConfig] = useState<EKSConfiguration>({
    cluster_name: '',
    region: 'ap-south-1',
    kubernetes_version: '1.28',
    existing_infrastructure: {
      vpc_id: '',
      subnet_ids: [],
      security_group_ids: []
    },
    node_group: {
      name: 'main-nodes',
      instance_types: ['t3.small'],
      desired_size: 1,
      min_size: 1,
      max_size: 3,
      disk_size: 20
    },
    enable_logging: true,
    enable_spot_instances: false
  });

  const [validation, setValidation] = useState<{
    valid: boolean;
    errors: string[];
    warnings: string[];
    estimated_cost?: string;
  } | null>(null);

  const [isValidating, setIsValidating] = useState(false);

  // AWS regions (comprehensive list)
  const regions = [
    // US Regions
    'us-east-1', 'us-east-2', 'us-west-1', 'us-west-2',
    // Europe Regions
    'eu-west-1', 'eu-west-2', 'eu-west-3', 'eu-central-1', 'eu-north-1',
    // Asia Pacific Regions
    'ap-south-1', 'ap-south-2',
    'ap-southeast-1', 'ap-southeast-2', 'ap-southeast-3',
    'ap-northeast-1', 'ap-northeast-2', 'ap-northeast-3',
    // Other Regions
    'ca-central-1', 'sa-east-1'
  ];

  // Kubernetes versions
  const kubernetesVersions = ['1.28', '1.29', '1.30'];

  // Instance types
  const instanceTypes = [
    't3.small', 't3.medium', 't3.large', 't3.xlarge',
    'm5.large', 'm5.xlarge', 'm5.2xlarge',
    'c5.large', 'c5.xlarge'
  ];

  useEffect(() => {
    if (initialConfig) {
      setConfig(prev => ({ ...prev, ...initialConfig }));
    }
  }, [initialConfig]);

  useEffect(() => {
    onConfigurationChange(config);
  }, [config, onConfigurationChange]);

  const handleInputChange = (
    field: string,
    value: any,
    nestedField?: string
  ) => {
    setConfig(prev => {
      if (nestedField) {
        const parentObj = prev[field as keyof EKSConfiguration] as any;
        return {
          ...prev,
          [field]: {
            ...parentObj,
            [nestedField]: value
          }
        };
      }
      return {
        ...prev,
        [field]: value
      };
    });
  };

  const handleSubnetChange = (index: number, value: string) => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        subnet_ids: prev.existing_infrastructure.subnet_ids.map((item, i) => 
          i === index ? value : item
        )
      }
    }));
  };

  const handleSecurityGroupChange = (index: number, value: string) => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        security_group_ids: prev.existing_infrastructure.security_group_ids.map((item, i) => 
          i === index ? value : item
        )
      }
    }));
  };

  const addSubnet = () => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        subnet_ids: [...prev.existing_infrastructure.subnet_ids, '']
      }
    }));
  };

  const removeSubnet = (index: number) => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        subnet_ids: prev.existing_infrastructure.subnet_ids.filter((_, i) => i !== index)
      }
    }));
  };

  const addSecurityGroup = () => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        security_group_ids: [...prev.existing_infrastructure.security_group_ids, '']
      }
    }));
  };

  const removeSecurityGroup = (index: number) => {
    setConfig(prev => ({
      ...prev,
      existing_infrastructure: {
        ...prev.existing_infrastructure,
        security_group_ids: prev.existing_infrastructure.security_group_ids.filter((_, i) => i !== index)
      }
    }));
  };

  const validateConfiguration = async () => {
    setIsValidating(true);
    try {
      const response = await validateEKSConfig(config);
      setValidation(response);
    } catch (error: any) {
      if (error.response?.data?.detail) {
        const errors = Array.isArray(error.response.data.detail) 
          ? error.response.data.detail.map((e: any) => e.msg || e.message || 'Validation error')
          : [error.response.data.detail];
        setValidation({
          valid: false,
          errors,
          warnings: []
        });
      } else {
        setValidation({
          valid: false,
          errors: ['Failed to validate configuration'],
          warnings: []
        });
      }
    }
    setIsValidating(false);
  };



  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">EKS Cluster Configuration</h2>
        <p className="text-gray-600 mb-4">Configure your Amazon EKS cluster infrastructure</p>
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <div className="flex items-center">
            <svg className="w-5 h-5 text-blue-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span className="text-blue-800 font-medium">Infrastructure Configuration Only</span>
          </div>
          <p className="mt-2 text-sm text-blue-700">
            This step configures EKS cluster infrastructure (cluster, node groups, networking). 
            Application deployment will be handled separately using Helm charts.
          </p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Basic Configuration */}
        <div className="border-b border-gray-200 pb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Basic Configuration</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Cluster Name *
              </label>
              <input
                type="text"
                value={config.cluster_name}
                onChange={(e) => handleInputChange('cluster_name', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="my-eks-cluster"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                AWS Region *
              </label>
              <select
                value={config.region}
                onChange={(e) => handleInputChange('region', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {regions.map(region => (
                  <option key={region} value={region}>{region}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Kubernetes Version
              </label>
              <select
                value={config.kubernetes_version}
                onChange={(e) => handleInputChange('kubernetes_version', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {kubernetesVersions.map(version => (
                  <option key={version} value={version}>{version}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Infrastructure Configuration */}
        <div className="border-b border-gray-200 pb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Existing Infrastructure</h3>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                VPC ID *
              </label>
              <input
                type="text"
                value={config.existing_infrastructure.vpc_id}
                onChange={(e) => handleInputChange('existing_infrastructure', e.target.value, 'vpc_id')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="vpc-xxxxxxxxx"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Subnet IDs * (minimum 2 for HA)
              </label>
              {config.existing_infrastructure.subnet_ids.map((subnet, index) => (
                <div key={index} className="flex mb-2">
                  <input
                    type="text"
                    value={subnet}
                    onChange={(e) => handleSubnetChange(index, e.target.value)}
                    className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="subnet-xxxxxxxxx"
                  />
                  {config.existing_infrastructure.subnet_ids.length > 2 && (
                    <button
                      type="button"
                      onClick={() => removeSubnet(index)}
                      className="ml-2 px-3 py-2 text-red-600 hover:text-red-800"
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
              <button
                type="button"
                onClick={addSubnet}
                className="text-blue-600 hover:text-blue-800 text-sm"
              >
                + Add Subnet
              </button>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Security Group IDs *
              </label>
              {config.existing_infrastructure.security_group_ids.map((sg, index) => (
                <div key={index} className="flex mb-2">
                  <input
                    type="text"
                    value={sg}
                    onChange={(e) => handleSecurityGroupChange(index, e.target.value)}
                    className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="sg-xxxxxxxxx"
                  />
                  {config.existing_infrastructure.security_group_ids.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeSecurityGroup(index)}
                      className="ml-2 px-3 py-2 text-red-600 hover:text-red-800"
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
              <button
                type="button"
                onClick={addSecurityGroup}
                className="text-blue-600 hover:text-blue-800 text-sm"
              >
                + Add Security Group
              </button>
            </div>
          </div>
        </div>

        {/* Node Group Configuration */}
        <div className="border-b border-gray-200 pb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Node Group Configuration</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Node Group Name
              </label>
              <input
                type="text"
                value={config.node_group.name}
                onChange={(e) => handleInputChange('node_group', e.target.value, 'name')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Instance Types
              </label>
              <select
                multiple
                value={config.node_group.instance_types}
                onChange={(e) => handleInputChange('node_group', Array.from(e.target.selectedOptions, option => option.value), 'instance_types')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {instanceTypes.map(type => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Desired Size
              </label>
              <input
                type="number"
                min="1"
                max="10"
                value={config.node_group.desired_size}
                onChange={(e) => handleInputChange('node_group', parseInt(e.target.value), 'desired_size')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Min Size
              </label>
              <input
                type="number"
                min="1"
                max="10"
                value={config.node_group.min_size}
                onChange={(e) => handleInputChange('node_group', parseInt(e.target.value), 'min_size')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Size
              </label>
              <input
                type="number"
                min="1"
                max="20"
                value={config.node_group.max_size}
                onChange={(e) => handleInputChange('node_group', parseInt(e.target.value), 'max_size')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Disk Size (GB)
              </label>
              <input
                type="number"
                min="20"
                max="100"
                value={config.node_group.disk_size}
                onChange={(e) => handleInputChange('node_group', parseInt(e.target.value), 'disk_size')}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </div>

        {/* Feature Flags */}
        <div className="border-b border-gray-200 pb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Features</h3>
          <div className="space-y-4">
            <div className="flex items-center">
              <input
                type="checkbox"
                id="enable_logging"
                checked={config.enable_logging}
                onChange={(e) => handleInputChange('enable_logging', e.target.checked)}
                className="mr-3 h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <label htmlFor="enable_logging" className="text-sm text-gray-700">
                Enable control plane logging (API, audit, authenticator, controller manager, scheduler)
              </label>
            </div>
            <div className="flex items-center">
              <input
                type="checkbox"
                id="enable_spot_instances"
                checked={config.enable_spot_instances}
                onChange={(e) => handleInputChange('enable_spot_instances', e.target.checked)}
                className="mr-3 h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <label htmlFor="enable_spot_instances" className="text-sm text-gray-700">
                Enable spot instances for cost optimization (may affect availability)
              </label>
            </div>
          </div>
        </div>

        {/* Validation */}
        <div className="flex justify-between items-center">
          <button
            type="button"
            onClick={validateConfiguration}
            disabled={isValidating}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
          >
            {isValidating ? 'Validating...' : 'Validate Configuration'}
          </button>

          {validation && (
            <div className={`px-4 py-2 rounded-md ${validation.valid ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
              {validation.valid ? (
                <div>
                  ✅ Configuration Valid
                  {validation.estimated_cost && (
                    <div className="text-sm">Cost: {validation.estimated_cost}</div>
                  )}
                </div>
              ) : (
                <div>
                  ❌ Configuration Invalid
                  <div className="text-sm">{validation.errors[0]}</div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default EKSConfigForm;