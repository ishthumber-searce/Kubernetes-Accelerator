import React, { useState } from "react";
import FileUpload from "./components/FileUpload";
import ConfigPreview from "./components/ConfigPreview";
import BuildDashboard from "./components/BuildDashboard";
import AwsAuthComponent from "./components/AwsAuthComponent";
import HelmCharts from "./components/HelmCharts";
import EKSComponent from "./components/EKSComponent";
import { UploadResponse } from "./api/client";

function App() {
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [setAWSAuth, setSetAWSAuth] = useState(false);

  const handleUploadSuccess = (data: UploadResponse) => {
    setUploadData(data);
    setError(null);
  };

  const handleUploadError = (errorMessage: string) => {
    setError(errorMessage);
    setUploadData(null);
  };

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <h1 className="text-2xl font-bold text-gray-900">EKS Accelerator</h1>
            <div className="text-sm text-gray-500">Docker Build & EKS Deployment Platform</div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-8">
          {/* Error Display */}
          {error && (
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
                  <h3 className="text-sm font-medium text-red-800">Error</h3>
                  <p className="text-sm text-red-700 mt-1">{error}</p>
                </div>
                <div className="ml-auto pl-3">
                  <button onClick={() => setError(null)} className="text-red-400 hover:text-red-600">
                    <span className="sr-only">Dismiss</span>
                    <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          )}

          <div className="p-6 rounded-xl shadow-lg border border-blue-100">
            <div className="flex items-start space-x-4">
              <div className="flex-shrink-0">
                <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                  <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                    />
                  </svg>
                </div>
              </div>
              <div className="flex-1">
                <h3 className="text-2xl font-bold text-gray-900 mb-3">Cross-Account ECR Authentication</h3>
                <p className="text-gray-700 text-base leading-relaxed mb-6">
                  Deploying to a different AWS account? Enable cross-account authentication to securely push your Docker
                  images to ECR repositories across account boundaries.
                </p>
                <div className="flex space-x-4">
                  <button
                    className="group relative px-8 py-3 rounded-lg font-semibold text-white bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 transform transition-all duration-200 "
                    onClick={() => setSetAWSAuth(true)}
                  >
                    <span className="flex items-center space-x-2">
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      <span>Enable Authentication</span>
                    </span>
                  </button>
                  <button
                    className="px-8 py-3 rounded-lg font-semibold text-gray-700 bg-white border-2 border-gray-200 hover:bg-gray-50 hover:border-gray-300 transform transition-all duration-200 "
                    onClick={() => setSetAWSAuth(false)}
                  >
                    <span>Skip for Now</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* AWS Authentication Section */}
          {setAWSAuth && (
            <AwsAuthComponent
              onCredentialsUpdated={() => {
                // Optionally refresh build dashboard or show notification
                console.log("AWS credentials updated");
              }}
            />
          )}

          {/* File Upload Section */}
          <FileUpload onUploadSuccess={handleUploadSuccess} onUploadError={handleUploadError} />

          {/* Configuration Preview */}
          {uploadData && (
            <ConfigPreview
              data={uploadData.config_preview}
              filename={uploadData.filename}
              totalApps={uploadData.total_apps}
            />
          )}

          {/* Build Dashboard */}
          {uploadData && <BuildDashboard configData={uploadData.config_preview} />}

          {/* EKS Deployment */}
          {uploadData && <EKSComponent configData={uploadData.config_preview} />}

          {/* Helm Dashboard */}
          {uploadData && <HelmCharts configData={uploadData.config_preview} />}

        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="text-center text-sm text-gray-500">
            EKS Accelerator - Streamline your Docker to EKS workflow
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
