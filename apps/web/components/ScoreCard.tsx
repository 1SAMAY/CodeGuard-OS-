type ScoreCardProps = {
  label: string;
  score: number;
};

export function ScoreCard({ label, score }: ScoreCardProps) {
  const color = score >= 80 ? "#2f7d46" : score >= 60 ? "#9a6b00" : "#b83232";

  return (
    <section style={{ border: "1px solid #d8ddd5", borderRadius: 8, padding: 18, background: "#ffffff" }}>
      <div style={{ color: "#59635a", fontSize: 13 }}>{label}</div>
      <div style={{ color, fontSize: 34, fontWeight: 700 }}>{score}</div>
    </section>
  );
}
