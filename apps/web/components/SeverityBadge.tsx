type SeverityBadgeProps = {
  severity: "critical" | "high" | "medium" | "low" | "info";
};

const colors = {
  critical: "var(--cg-danger)",
  high: "var(--cg-danger)",
  medium: "var(--cg-warning)",
  low: "var(--cg-accent)",
  info: "var(--cg-muted)"
};

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <span style={{ color: colors[severity], fontWeight: 700, textTransform: "capitalize" }}>
      {severity}
    </span>
  );
}
