type ScoreCardProps = {
  label: string;
  score: number;
};

export function ScoreCard({ label, score }: ScoreCardProps) {
  const color = score >= 80 ? "var(--cg-success)" : score >= 60 ? "var(--cg-warning)" : "var(--cg-danger)";

  return (
    <section
      style={{
        border: "1px solid var(--cg-border)",
        borderRadius: 8,
        padding: 18,
        background: "var(--cg-surface)"
      }}
    >
      <div style={{ color: "var(--cg-muted)", fontSize: 13 }}>{label}</div>
      <div style={{ color, fontSize: 34, fontWeight: 700 }}>{score}</div>
    </section>
  );
}
