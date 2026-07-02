import { SeverityBadge } from "./SeverityBadge";

type Issue = {
  id: string;
  severity: "critical" | "high" | "medium" | "low" | "info";
  title: string;
  filePath: string;
  lineNumber?: number;
};

type IssueListProps = {
  issues: Issue[];
};

export function IssueList({ issues }: IssueListProps) {
  if (issues.length === 0) {
    return <p style={{ color: "var(--cg-muted)" }}>No issues found yet.</p>;
  }

  return (
    <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--cg-surface)" }}>
      <thead>
        <tr>
          <th align="left">Severity</th>
          <th align="left">Issue</th>
          <th align="left">File</th>
        </tr>
      </thead>
      <tbody>
        {issues.map((issue) => (
          <tr key={issue.id}>
            <td style={{ borderTop: "1px solid var(--cg-border)", padding: "12px 8px" }}>
              <SeverityBadge severity={issue.severity} />
            </td>
            <td style={{ borderTop: "1px solid var(--cg-border)", padding: "12px 8px" }}>{issue.title}</td>
            <td style={{ borderTop: "1px solid var(--cg-border)", padding: "12px 8px" }}>
              {issue.filePath}
              {issue.lineNumber ? `:${issue.lineNumber}` : ""}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
