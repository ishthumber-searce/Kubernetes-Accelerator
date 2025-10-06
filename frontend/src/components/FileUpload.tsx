import React, { useState } from "react";
import { uploadExcel, UploadResponse } from "../api/client";
import { CloudUpload } from "lucide-react";

interface FileUploadProps {
  onUploadSuccess: (data: UploadResponse) => void;
  onUploadError: (error: string) => void;
}

const FileUpload: React.FC<FileUploadProps> = ({ onUploadSuccess, onUploadError }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    setSelectedFile(file || null);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      onUploadError("Please select a file first");
      return;
    }

    setUploading(true);
    try {
      const result = await uploadExcel(selectedFile);
      onUploadSuccess(result);
      setSelectedFile(null);
    } catch (error: any) {
      const message = error.response?.data?.detail || error.message || "Upload failed";
      onUploadError(message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="bg-gradient-to-r from-green-50 to-emerald-50 px-6 py-4 border-b border-gray-100">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-green-100 rounded-lg">
            <CloudUpload className="w-5 h-5 text-green-600" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-gray-900">Upload Configuration</h2>
            <p className="text-sm text-gray-600 mt-0.5">Upload your Excel file to configure applications</p>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-5">
        <div className="flex items-center justify-center w-full">
          <label
            htmlFor="file-upload"
            className="flex flex-col items-center justify-center w-full h-28 border-2 border-gray-200 border-dashed rounded-xl cursor-pointer bg-gray-50/50 hover:bg-gray-100/50 hover:border-green-300 transition-all duration-200"
          >
            <div className="flex flex-col items-center justify-center py-4">
              <div className="p-3 bg-green-100 rounded-full mb-3">
                <CloudUpload className="w-6 h-6 text-green-600" />
              </div>
              <p className="text-sm text-gray-700 mb-1">
                <span className="font-medium">Choose file</span> or drag and drop
              </p>
              <p className="text-xs text-gray-500">Excel files (.xlsx, .xls)</p>
            </div>
            <input id="file-upload" type="file" className="hidden" accept=".xlsx,.xls" onChange={handleFileSelect} />
          </label>
        </div>

        {selectedFile && (
          <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg border border-green-200">
            <div className="flex items-center space-x-3">
              <div className="p-1.5 bg-green-100 rounded">
                <svg className="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                  />
                </svg>
              </div>
              <div>
                <span className="text-sm font-medium text-gray-900">{selectedFile.name}</span>
                <p className="text-xs text-gray-500">{(selectedFile.size / 1024).toFixed(1)} KB</p>
              </div>
            </div>
            <button
              onClick={() => setSelectedFile(null)}
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={!selectedFile || uploading}
          className={`w-full py-2.5 px-4 rounded-lg font-medium transition-all duration-200 ${
            !selectedFile || uploading
              ? "bg-gray-200 text-gray-500 cursor-not-allowed"
              : "bg-green-600 text-white hover:bg-green-700 shadow-sm hover:shadow"
          }`}
        >
          {uploading ? (
            <span className="flex items-center justify-center space-x-2">
              <svg className="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
              <span>Processing...</span>
            </span>
          ) : (
            "Upload & Parse Configuration"
          )}
        </button>
      </div>
    </div>
  );
};

export default FileUpload;
