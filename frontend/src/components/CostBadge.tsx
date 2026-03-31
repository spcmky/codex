import { useConfig } from "@/hooks/useConfig";
import { QueryMetadata } from "@/lib/types";

interface CostBadgeProps {
  metadata: QueryMetadata;
}

export default function CostBadge({ metadata }: CostBadgeProps) {
  const config = useConfig();
  const cost =
    (metadata.input_tokens * config.cost_input_rate +
      metadata.output_tokens * config.cost_output_rate) /
    1_000_000;
  const formattedCost = cost < 0.01 ? "<$0.01" : `$${cost.toFixed(3)}`;
  const totalTokens = metadata.input_tokens + metadata.output_tokens;

  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-3 py-1 text-xs text-gray-600 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-400"
      data-testid="cost-badge"
    >
      <span>{totalTokens.toLocaleString()} tokens</span>
      <span className="text-gray-300 dark:text-gray-600">|</span>
      <span>{formattedCost}</span>
      <span className="text-gray-300 dark:text-gray-600">|</span>
      <span>{metadata.model}</span>
    </div>
  );
}
