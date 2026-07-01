type SeverityBadgeProps = {
  severity: "critical" | "high" | "medium" | "low" | "info";
};

const colors = {
  critical: "#b42318",
  high: "#c2410c",
  medium: "#a16207",
  low: "#2563eb",
  info: "#475569"
};

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <span style={{ color: colors[severity], fontWeight: 700, textTransform: "capitalize" }}>
      {severity}
    </span>
  );
}
