import React from 'react';
import { ConfigData } from '../api/client';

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
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-semibold">Configuration Preview</h2>
        <div className="text-sm text-gray-500">
          {filename && <span className="mr-4">File: {filename}</span>}
          <span>Total Apps: {totalApps || data.length}</span>
        </div>
      </div>
      
      <div className="overflow-x-auto">
        <table className="min-w-full table-auto border-collapse">
          <thead>
            <tr className="bg-gray-50">
              <th className="border border-gray-200 px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                #
              </th>
              {keys.map((key) => (
                <th
                  key={key}
                  className="border border-gray-200 px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                >
                  {key.replace(/_/g, ' ')}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {data.map((row, index) => (
              <tr key={index} className={index % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                <td className="border border-gray-200 px-4 py-2 text-sm text-gray-900">
                  {index + 1}
                </td>
                {keys.map((key) => (
                  <td key={key} className="border border-gray-200 px-4 py-2 text-sm text-gray-900">
                    {typeof row[key] === 'object' && row[key] !== null
                      ? JSON.stringify(row[key])
                      : String(row[key] || '')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      
      {data.length > 5 && (
        <div className="mt-4 text-sm text-gray-500 text-center">
          Showing {data.length} configuration{data.length > 1 ? 's' : ''}
        </div>
      )}
    </div>
  );
};

export default ConfigPreview;
