import { QueryMetadata } from "@/lib/types";

interface CostBadgeProps {
  metadata: QueryMetadata;
}

// Approximate pricing per 1M tokens (input/output)
const PRICING: Record<string, { input: number; output: number }> = {
  default: { input: 3.0, output: 15.0 },
};

function estimateCost(metadata: QueryMetadata): string {
  const pricing = PRICING[metadata.model] ?? PRICING.default;
  const cost =
    (metadata.input_tokens * pricing.input + metadata.output_tokens * pricing.output) / 1_000_000;
  return cost < 0.01 ? `<$0.01` : `$${cost.toFixed(3)}`;
}

export default function CostBadge({ metadata }: CostBadgeProps) {
  const totalTokens = metadata.input_tokens + metadata.output_tokens;

  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-3 py-1 text-xs text-gray-600 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-400"
      data-testid="cost-badge"
    >
      <span>{totalTokens.toLocaleString()} tokens</span>
      <span className="text-gray-300 dark:text-gray-600">|</span>
      <span>{estimateCost(metadata)}</span>
      <span className="text-gray-300 dark:text-gray-600">|</span>
      <span>{metadata.model}</span>
    </div>
  );
}
