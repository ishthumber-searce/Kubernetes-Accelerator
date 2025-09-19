import React, { useState } from 'react';
import FileUpload from './components/FileUpload';
import ConfigPreview from './components/ConfigPreview';
import BuildDashboard from './components/BuildDashboard';
import AwsAuthComponent from './components/AwsAuthComponent';
import { UploadResponse } from './api/client';

function App() {
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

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
            <h1 className="text-2xl font-bold text-gray-900">
              Kubernetes Accelerator
            </h1>
            <div className="text-sm text-gray-500">
              Docker Build & Push Platform
            </div>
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
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">Error</h3>
                  <p className="text-sm text-red-700 mt-1">{error}</p>
                </div>
                <div className="ml-auto pl-3">
                  <button
                    onClick={() => setError(null)}
                    className="text-red-400 hover:text-red-600"
                  >
                    <span className="sr-only">Dismiss</span>
                    <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* AWS Authentication Section */}
          <AwsAuthComponent onCredentialsUpdated={() => {
            // Optionally refresh build dashboard or show notification
            console.log('AWS credentials updated');
          }} />

          {/* File Upload Section */}
          <FileUpload 
            onUploadSuccess={handleUploadSuccess}
            onUploadError={handleUploadError}
          />

          {/* Configuration Preview */}
          {uploadData && (
            <ConfigPreview
              data={uploadData.config_preview}
              filename={uploadData.filename}
              totalApps={uploadData.total_apps}
            />
          )}

          {/* Build Dashboard */}
          {uploadData && (
            <BuildDashboard configData={uploadData.config_preview} />
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="text-center text-sm text-gray-500">
            Kubernetes Accelerator - Streamline your Docker workflow
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
