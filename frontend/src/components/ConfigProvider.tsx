"use client";

import { ConfigContext, useConfigLoader } from "@/hooks/useConfig";

export default function ConfigProvider({ children }: { children: React.ReactNode }) {
  const { config, loading, error } = useConfigLoader();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-sm text-gray-500">Loading configuration...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-sm text-red-600" role="alert">
          Failed to load configuration: {error}
        </p>
      </div>
    );
  }

  return (
    <ConfigContext.Provider value={config}>
      {children}
    </ConfigContext.Provider>
  );
}
