"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { fetchConfig } from "@/lib/api";
import { AppConfig } from "@/lib/types";

const DEFAULT_CONFIG: AppConfig = {
  max_file_size_mb: 50,
  allowed_mime_types: ["application/pdf"],
  llm_model: "unknown",
  max_tokens: 4096,
  embedding_model: "all-MiniLM-L6-v2",
  chunk_target_tokens: 512,
  rate_limit_rpm: 60,
  cost_input_rate: 3.0,
  cost_output_rate: 15.0,
};

export const ConfigContext = createContext<AppConfig>(DEFAULT_CONFIG);

export function useConfig(): AppConfig {
  return useContext(ConfigContext);
}

export function useConfigLoader(): {
  config: AppConfig;
  loading: boolean;
  error: string | null;
} {
  const [config, setConfig] = useState<AppConfig>(DEFAULT_CONFIG);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchConfig()
      .then((data) => {
        if (!cancelled) {
          setConfig(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message ?? "Failed to load configuration");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return { config, loading, error };
}
