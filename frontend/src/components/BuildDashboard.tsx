import React, { useState, useEffect } from 'react';
import { AppInfo, getApps, buildApp, pushApp, buildAllApps, generateDockerfiles } from '../api/client';

interface BuildDashboardProps {
  configData: any[] | null;
}

interface BuildStatus {
  [appName: string]: {
    building: boolean;
    pushing: boolean;
    buildSuccess: boolean;
    pushSuccess: boolean;
    error?: string;
    imageUri?: string;
  };
}

const BuildDashboard: React.FC<BuildDashboardProps> = ({ configData }) => {
  const [apps, setApps] = useState<AppInfo[]>([]);
  const [buildStatus, setBuildStatus] = useState<BuildStatus>({});
  const [dockerfilesGenerated, setDockerfilesGenerated] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [buildingAll, setBuildingAll] = useState(false);

  const loadApps = async () => {
    try {
      const response = await getApps();
      setApps(response.apps);
      
      // Initialize build status for all apps
      const initialStatus: BuildStatus = {};
      response.apps.forEach(app => {
        initialStatus[app.name] = {
          building: false,
          pushing: false,
          buildSuccess: false,
          pushSuccess: false,
        };
      });
      setBuildStatus(initialStatus);
    } catch (error) {
      console.error('Error loading apps:', error);
    }
  };

  useEffect(() => {
    loadApps();
  }, [dockerfilesGenerated]);

  const handleGenerateDockerfiles = async () => {
    if (!configData || configData.length === 0) {
      alert('Please upload and parse an Excel file first');
      return;
    }

    setGenerating(true);
    try {
      await generateDockerfiles();
      setDockerfilesGenerated(true);
      await loadApps(); // Reload apps after generation
    } catch (error: any) {
      alert('Error generating Dockerfiles: ' + (error.response?.data?.detail || error.message));
    } finally {
      setGenerating(false);
    }
  };

  const handleBuildApp = async (appName: string) => {
    setBuildStatus(prev => ({
      ...prev,
      [appName]: { ...prev[appName], building: true, error: undefined }
    }));

    try {
      const result = await buildApp(appName);
      setBuildStatus(prev => ({
        ...prev,
        [appName]: {
          ...prev[appName],
          building: false,
          buildSuccess: true,
          imageUri: result.image_uri
        }
      }));
    } catch (error: any) {
      setBuildStatus(prev => ({
        ...prev,
        [appName]: {
          ...prev[appName],
          building: false,
          buildSuccess: false,
          error: error.response?.data?.detail || error.message
        }
      }));
    }
  };

  const handlePushApp = async (appName: string) => {
    setBuildStatus(prev => ({
      ...prev,
      [appName]: { ...prev[appName], pushing: true, error: undefined }
    }));

    try {
      const result = await pushApp(appName);
      setBuildStatus(prev => ({
        ...prev,
        [appName]: {
          ...prev[appName],
          pushing: false,
          pushSuccess: true,
          imageUri: result.image_uri
        }
      }));
    } catch (error: any) {
      setBuildStatus(prev => ({
        ...prev,
        [appName]: {
          ...prev[appName],
          pushing: false,
          pushSuccess: false,
          error: error.response?.data?.detail || error.message
        }
      }));
    }
  };

  const handleBuildAll = async () => {
    setBuildingAll(true);
    try {
      const result = await buildAllApps();
      // Update status based on results
      result.results.forEach((appResult: any) => {
        setBuildStatus(prev => ({
          ...prev,
          [appResult.app_name]: {
            ...prev[appResult.app_name],
            buildSuccess: appResult.status === 'success',
            error: appResult.status === 'failed' ? appResult.error : undefined,
            imageUri: appResult.image_uri
          }
        }));
      });
    } catch (error: any) {
      alert('Error building all apps: ' + (error.response?.data?.detail || error.message));
    } finally {
      setBuildingAll(false);
    }
  };

  const getStatusIcon = (appName: string) => {
    const status = buildStatus[appName];
    if (!status) return null;

    if (status.building || status.pushing) {
      return <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>;
    }

    if (status.error) {
      return <span className="text-red-600">❌</span>;
    }

    if (status.pushSuccess) {
      return <span className="text-green-600">✅ Pushed</span>;
    }

    if (status.buildSuccess) {
      return <span className="text-yellow-600">🔨 Built</span>;
    }

    return <span className="text-gray-400">⏳ Ready</span>;
  };

  return (
    <div className="space-y-6">
      {/* Generate Dockerfiles Section */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold">Generate Dockerfiles</h2>
          {configData && (
            <span className="text-sm text-gray-500">
              {configData.length} app{configData.length > 1 ? 's' : ''} configured
            </span>
          )}
        </div>
        
        <button
          onClick={handleGenerateDockerfiles}
          disabled={!configData || generating}
          className={`w-full py-2 px-4 rounded-md font-medium ${
            !configData || generating
              ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
              : 'bg-green-600 text-white hover:bg-green-700'
          }`}
        >
          {generating ? 'Generating...' : 'Generate Dockerfiles'}
        </button>
      </div>

      {/* Build Dashboard */}
      {dockerfilesGenerated && apps.length > 0 && (
        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">Build Dashboard</h2>
            <button
              onClick={handleBuildAll}
              disabled={buildingAll}
              className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-300"
            >
              {buildingAll ? 'Building All...' : 'Build All Apps'}
            </button>
          </div>

          <div className="space-y-3">
            {apps.map((app) => (
              <div key={app.name} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center space-x-4">
                  <div className="font-medium">{app.name}</div>
                  <div className="flex items-center space-x-2">
                    {getStatusIcon(app.name)}
                  </div>
                  {buildStatus[app.name]?.imageUri && (
                    <div className="text-xs text-gray-500 max-w-md truncate">
                      {buildStatus[app.name].imageUri}
                    </div>
                  )}
                </div>

                <div className="flex space-x-2">
                  <button
                    onClick={() => handleBuildApp(app.name)}
                    disabled={buildStatus[app.name]?.building}
                    className="bg-yellow-600 text-white px-3 py-1 rounded text-sm hover:bg-yellow-700 disabled:bg-gray-300"
                  >
                    {buildStatus[app.name]?.building ? 'Building...' : 'Build'}
                  </button>
                  
                  <button
                    onClick={() => handlePushApp(app.name)}
                    disabled={buildStatus[app.name]?.pushing || !buildStatus[app.name]?.buildSuccess}
                    className="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700 disabled:bg-gray-300"
                  >
                    {buildStatus[app.name]?.pushing ? 'Pushing...' : 'Push'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {dockerfilesGenerated && apps.length === 0 && (
        <div className="bg-yellow-50 border border-yellow-200 p-4 rounded-lg">
          <p className="text-yellow-800">No apps found. Please check your configuration and try generating Dockerfiles again.</p>
        </div>
      )}
    </div>
  );
};

export default BuildDashboard;
