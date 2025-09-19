import React, { useState, useEffect } from 'react';
import { assumeRole, getCurrentCredentials, clearCredentials, AssumeRoleRequest, CurrentCredentials } from '../api/client';

interface AwsAuthComponentProps {
  onCredentialsUpdated?: () => void;
}

const AwsAuthComponent: React.FC<AwsAuthComponentProps> = ({ onCredentialsUpdated }) => {
  const [roleArn, setRoleArn] = useState('');
  const [sessionName, setSessionName] = useState('kubernetes-accelerator-session');
  const [externalId, setExternalId] = useState('');
  const [loading, setLoading] = useState(false);
  const [currentCredentials, setCurrentCredentials] = useState<CurrentCredentials | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    loadCurrentCredentials();
  }, []);

  const loadCurrentCredentials = async () => {
    try {
      const credentials = await getCurrentCredentials();
      setCurrentCredentials(credentials);
    } catch (error: any) {
      console.error('Error loading current credentials:', error);
    }
  };

  const handleAssumeRole = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!roleArn.trim()) {
      setError('Role ARN is required');
      return;
    }

    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const request: AssumeRoleRequest = {
        role_arn: roleArn.trim(),
        session_name: sessionName.trim() || 'kubernetes-accelerator-session',
        external_id: externalId.trim() || undefined,
        duration_seconds: 3600 // 1 hour
      };

      const response = await assumeRole(request);
      
      if (response.success) {
        setSuccess(`Successfully assumed role! Credentials expire at ${new Date(response.expires_at!).toLocaleString()}`);
        await loadCurrentCredentials();
        if (onCredentialsUpdated) {
          onCredentialsUpdated();
        }
        // Clear form
        setRoleArn('');
        setExternalId('');
      } else {
        setError('Failed to assume role');
      }
    } catch (error: any) {
      setError(error.response?.data?.detail || error.message || 'Failed to assume role');
    } finally {
      setLoading(false);
    }
  };

  const handleClearCredentials = async () => {
    try {
      await clearCredentials();
      setSuccess('Credentials cleared successfully');
      await loadCurrentCredentials();
      if (onCredentialsUpdated) {
        onCredentialsUpdated();
      }
    } catch (error: any) {
      setError(error.response?.data?.detail || error.message || 'Failed to clear credentials');
    }
  };

  const getCredentialStatusBadge = () => {
    if (!currentCredentials) return null;

    if (!currentCredentials.valid) {
      return <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
        ❌ Invalid
      </span>;
    }

    const typeColors = {
      'assumed-role': 'bg-blue-100 text-blue-800',
      'temporary': 'bg-yellow-100 text-yellow-800',
      'long-term': 'bg-green-100 text-green-800',
      'unknown': 'bg-gray-100 text-gray-800'
    };

    const color = typeColors[currentCredentials.credential_type as keyof typeof typeColors] || typeColors.unknown;

    return <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>
      ✅ {currentCredentials.credential_type?.replace('-', ' ') || 'Valid'}
    </span>;
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-semibold">AWS Authentication</h2>
        {getCredentialStatusBadge()}
      </div>

      {/* Current Credentials Status */}
      {currentCredentials && (
        <div className="mb-6 p-4 bg-gray-50 rounded-lg">
          <h3 className="text-sm font-medium text-gray-700 mb-2">Current Status</h3>
          {currentCredentials.valid ? (
            <div className="space-y-1 text-sm">
              <div><strong>Account:</strong> {currentCredentials.account_id}</div>
              <div><strong>Region:</strong> {currentCredentials.region}</div>
              <div><strong>Access Key:</strong> {currentCredentials.access_key_preview}</div>
              {currentCredentials.role_name && (
                <div><strong>Role:</strong> {currentCredentials.role_name}</div>
              )}
              <div><strong>Session Token:</strong> {currentCredentials.has_session_token ? 'Present' : 'None'}</div>
            </div>
          ) : (
            <div className="text-red-600 text-sm">
              {currentCredentials.error || 'No valid credentials found'}
            </div>
          )}
        </div>
      )}

      {/* Assume Role Form */}
      <form onSubmit={handleAssumeRole} className="space-y-4">
        <div>
          <label htmlFor="roleArn" className="block text-sm font-medium text-gray-700 mb-1">
            Role ARN *
          </label>
          <input
            type="text"
            id="roleArn"
            value={roleArn}
            onChange={(e) => setRoleArn(e.target.value)}
            placeholder="arn:aws:iam::123456789012:role/YourRoleName"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            required
          />
          <p className="text-xs text-gray-500 mt-1">
            The ARN of the role to assume (from your CloudFormation output)
          </p>
        </div>

        <div>
          <label htmlFor="sessionName" className="block text-sm font-medium text-gray-700 mb-1">
            Session Name
          </label>
          <input
            type="text"
            id="sessionName"
            value={sessionName}
            onChange={(e) => setSessionName(e.target.value)}
            placeholder="kubernetes-accelerator-session"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label htmlFor="externalId" className="block text-sm font-medium text-gray-700 mb-1">
            External ID
          </label>
          <input
            type="text"
            id="externalId"
            value={externalId}
            onChange={(e) => setExternalId(e.target.value)}
            placeholder="Optional external ID for additional security"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex space-x-3">
          <button
            type="submit"
            disabled={loading || !roleArn.trim()}
            className={`flex-1 py-2 px-4 rounded-md font-medium ${
              loading || !roleArn.trim()
                ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                : 'bg-blue-600 text-white hover:bg-blue-700'
            }`}
          >
            {loading ? 'Assuming Role...' : 'Assume Role'}
          </button>
          
          <button
            type="button"
            onClick={handleClearCredentials}
            className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
          >
            Clear Credentials
          </button>
        </div>
      </form>

      {/* Success/Error Messages */}
      {error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
          <div className="text-red-800 text-sm">{error}</div>
        </div>
      )}

      {success && (
        <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-md">
          <div className="text-green-800 text-sm">{success}</div>
        </div>
      )}

      {/* Help Text */}
      <div className="mt-6 p-4 bg-blue-50 rounded-lg">
        <h4 className="text-sm font-medium text-blue-800 mb-2">How to get Role ARN:</h4>
        <ol className="text-xs text-blue-700 space-y-1">
          <li>1. Deploy the CloudFormation template in the target AWS account</li>
          <li>2. Copy the Role ARN from the CloudFormation outputs</li>
          <li>3. Paste it above and click "Assume Role"</li>
          <li>4. The credentials will be automatically updated in the backend</li>
        </ol>
      </div>
    </div>
  );
};

export default AwsAuthComponent;
