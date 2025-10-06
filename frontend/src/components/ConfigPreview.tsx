import React from "react";
import { ConfigData } from "../api/client";
import { FileCog } from "lucide-react";

interface ConfigPreviewProps {
  data: ConfigData[] | null;
  filename?: string;
  totalApps?: number;
}

const ConfigPreview: React.FC<ConfigPreviewProps> = ({ data, filename, totalApps }) => {
  if (!data || data.length === 0) {
    return null;
  }

  const keys = Object.keys(data[0] || {});

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="bg-gradient-to-r from-purple-50 to-pink-50 px-6 py-4 border-b border-gray-100">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-purple-100 rounded-lg">
              <FileCog className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-900">Configuration Preview</h2>
              <p className="text-sm text-gray-600 mt-0.5">Review your parsed application settings</p>
            </div>
          </div>
          <div className="text-right">
            {filename && <div className="text-xs text-gray-500 mb-1">{filename}</div>}
            <div className="inline-flex items-center px-2.5 py-1 bg-purple-100 text-purple-700 text-xs font-medium rounded-full">
              {totalApps || data.length} apps
            </div>
          </div>
        </div>
      </div>

      <div className="p-6">
        <div className="overflow-x-auto">
          <table className="min-w-full table-auto">
            <thead>
              <tr className="bg-gray-50">
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider border-b border-gray-200">
                  #
                </th>
                {keys.map((key) => (
                  <th
                    key={key}
                    className="px-4 py-3 text-left text-xs font-medium text-gray-600 uppercase tracking-wider border-b border-gray-200"
                  >
                    {key.replace(/_/g, " ")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="bg-white">
              {data.map((row, index) => (
                <tr
                  key={index}
                  className={`hover:bg-gray-50 transition-colors ${index % 2 === 0 ? "bg-white" : "bg-gray-50/30"}`}
                >
                  <td className="px-4 py-3 text-sm font-medium text-gray-900 border-b border-gray-100">{index + 1}</td>
                  {keys.map((key) => (
                    <td key={key} className="px-4 py-3 text-sm text-gray-700 border-b border-gray-100">
                      <div className="max-w-xs truncate">
                        {typeof row[key] === "object" && row[key] !== null
                          ? JSON.stringify(row[key])
                          : String(row[key] || "")}
                      </div>
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {data.length > 5 && (
          <div className="bg-gray-50 px-6 py-3 border-t border-gray-100 text-center">
            <span className="text-xs text-gray-500">
              Showing {data.length} configuration{data.length > 1 ? "s" : ""}
            </span>
          </div>
        )}
      </div>
    </div>
  );
};

export default ConfigPreview;
