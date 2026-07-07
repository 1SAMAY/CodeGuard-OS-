import { useRouter } from "next/router";
import { useEffect, useMemo, useState } from "react";
import type { CSSProperties, KeyboardEvent } from "react";
import { Layout } from "../components/Layout";
import { getRepositoryGraph, type RepositoryGraph, type RepositoryGraphNode } from "../lib/api";

type ProjectedNode = RepositoryGraphNode & {
  screenX: number;
  screenY: number;
  scale: number;
  opacity: number;
  radius: number;
};

const graphWidth = 1120;
const graphHeight = 720;

const controlStyle: CSSProperties = {
  border: "1px solid var(--cg-border)",
  borderRadius: 6,
  background: "var(--cg-surface)",
  color: "var(--cg-text)",
  padding: "9px 10px"
};

const cardStyle: CSSProperties = {
  border: "1px solid var(--cg-border)",
  borderRadius: 8,
  background: "var(--cg-surface)",
  padding: 16
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value >= 10 ? 1 : 2)} ${units[index]}`;
}

function nodeColor(node: RepositoryGraphNode): string {
  if (node.kind === "folder") {
    return "var(--cg-accent)";
  }
  if (node.risk_score >= 70) {
    return "var(--cg-danger)";
  }
  if (node.risk_score >= 40) {
    return "var(--cg-warning)";
  }
  if (node.language.includes("TypeScript")) {
    return "#7c3aed";
  }
  if (node.language.includes("JavaScript")) {
    return "#d97706";
  }
  if (node.language === "Python") {
    return "#2563eb";
  }
  if (node.language === "CSS" || node.language === "SCSS") {
    return "#0891b2";
  }
  return "var(--cg-success)";
}

function projectNodes(nodes: RepositoryGraphNode[]): ProjectedNode[] {
  if (nodes.length === 0) {
    return [];
  }

  const rawPoints = nodes.map((node) => ({
    node,
    x: node.x + node.z * 0.24,
    y: node.y - node.z * 0.16
  }));
  const minX = Math.min(...rawPoints.map((point) => point.x));
  const maxX = Math.max(...rawPoints.map((point) => point.x));
  const minY = Math.min(...rawPoints.map((point) => point.y));
  const maxY = Math.max(...rawPoints.map((point) => point.y));
  const spanX = Math.max(maxX - minX, 1);
  const spanY = Math.max(maxY - minY, 1);
  const padding = 58;

  return rawPoints.map(({ node, x, y }) => {
    const depthScale = Math.max(0.78, Math.min(1.34, 1 + node.z / 480));
    const baseRadius =
      node.kind === "folder"
        ? 13 + Math.min(15, Math.sqrt(Math.max(node.file_count, 1)) * 1.7)
        : 5 + Math.min(8, Math.log2(Math.max(node.size_bytes, 1)) / 2.4);

    return {
      ...node,
      screenX: padding + ((x - minX) / spanX) * (graphWidth - padding * 2),
      screenY: padding + ((y - minY) / spanY) * (graphHeight - padding * 2),
      scale: depthScale,
      opacity: Math.max(0.45, Math.min(1, 0.72 + node.z / 620)),
      radius: baseRadius * depthScale
    };
  });
}

function detailRow(label: string, value: string | number | boolean) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "120px 1fr", gap: 12, padding: "7px 0" }}>
      <span style={{ color: "var(--cg-muted)" }}>{label}</span>
      <strong style={{ overflowWrap: "anywhere" }}>{String(value)}</strong>
    </div>
  );
}

export default function Repository3DPage() {
  const router = useRouter();
  const projectId = String(router.query.projectId ?? "");
  const [graph, setGraph] = useState<RepositoryGraph | null>(null);
  const [search, setSearch] = useState("");
  const [languageFilter, setLanguageFilter] = useState("all");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!projectId || projectId === "undefined") {
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    getRepositoryGraph(projectId)
      .then((result) => {
        setGraph(result);
        setSelectedNodeId(result.nodes.find((node) => node.kind === "folder" && node.path === "/")?.id ?? result.nodes[0]?.id ?? null);
      })
      .catch(() => {
        setGraph(null);
        setSelectedNodeId(null);
        setErrorMessage("Repository graph is not available for this project yet. Run a scan first.");
      })
      .finally(() => setLoading(false));
  }, [projectId]);

  const visibleNodes = useMemo(() => {
    if (!graph) {
      return [];
    }
    const query = search.trim().toLowerCase();
    return graph.nodes.filter((node) => {
      const matchesLanguage = languageFilter === "all" || node.kind === "folder" || node.language === languageFilter;
      const matchesSearch = !query || `${node.label} ${node.path} ${node.language}`.toLowerCase().includes(query);
      return matchesLanguage && matchesSearch;
    });
  }, [graph, languageFilter, search]);

  const visibleNodeIds = useMemo(() => new Set(visibleNodes.map((node) => node.id)), [visibleNodes]);
  const projectedNodes = useMemo(() => projectNodes(visibleNodes), [visibleNodes]);
  const projectedNodeMap = useMemo(() => new Map(projectedNodes.map((node) => [node.id, node])), [projectedNodes]);
  const visibleEdges = useMemo(
    () => graph?.edges.filter((edge) => visibleNodeIds.has(edge.source) && visibleNodeIds.has(edge.target)) ?? [],
    [graph, visibleNodeIds]
  );
  const selectedNode = useMemo(
    () => graph?.nodes.find((node) => node.id === selectedNodeId) ?? null,
    [graph, selectedNodeId]
  );

  function selectNode(nodeId: string) {
    setSelectedNodeId(nodeId);
  }

  function handleNodeKeyDown(event: KeyboardEvent<SVGGElement>, nodeId: string) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      selectNode(nodeId);
    }
  }

  return (
    <Layout>
      <h1>3D Repository Graph</h1>
      <p style={{ color: "var(--cg-muted)", maxWidth: 880 }}>
        {graph ? `${graph.project_name} - ${graph.summary.file_count} files - ${graph.summary.dependency_edges} dependency edges` : "Loading repository graph..."}
      </p>

      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "end", marginBottom: 18 }}>
        <label style={{ display: "grid", gap: 6, minWidth: 260 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Search</span>
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="File, folder, or language"
            style={controlStyle}
          />
        </label>
        <label style={{ display: "grid", gap: 6, minWidth: 200 }}>
          <span style={{ color: "var(--cg-muted)", fontSize: 13 }}>Language</span>
          <select value={languageFilter} onChange={(event) => setLanguageFilter(event.target.value)} style={controlStyle}>
            <option value="all">all</option>
            {graph?.languages.map((language) => (
              <option key={language} value={language}>
                {language}
              </option>
            ))}
          </select>
        </label>
      </div>

      {errorMessage ? <p style={{ color: "var(--cg-danger)" }}>{errorMessage}</p> : null}
      {loading ? <p style={{ color: "var(--cg-muted)" }}>Loading graph...</p> : null}

      {graph && graph.nodes.length === 0 ? (
        <p style={{ color: "var(--cg-muted)" }}>This scan did not produce repository graph nodes.</p>
      ) : null}

      {graph && graph.nodes.length > 0 ? (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 12, marginBottom: 18 }}>
            <div style={cardStyle}>
              <span style={{ color: "var(--cg-muted)" }}>Folders</span>
              <strong style={{ display: "block", fontSize: 24 }}>{graph.summary.folder_count}</strong>
            </div>
            <div style={cardStyle}>
              <span style={{ color: "var(--cg-muted)" }}>Files</span>
              <strong style={{ display: "block", fontSize: 24 }}>{graph.summary.file_count}</strong>
            </div>
            <div style={cardStyle}>
              <span style={{ color: "var(--cg-muted)" }}>Dependencies</span>
              <strong style={{ display: "block", fontSize: 24 }}>{graph.summary.dependency_edges}</strong>
            </div>
            <div style={cardStyle}>
              <span style={{ color: "var(--cg-muted)" }}>Circular</span>
              <strong style={{ display: "block", fontSize: 24 }}>{graph.summary.circular_edges}</strong>
            </div>
            <div style={cardStyle}>
              <span style={{ color: "var(--cg-muted)" }}>External Imports</span>
              <strong style={{ display: "block", fontSize: 24 }}>{graph.summary.external_imports}</strong>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 320px", gap: 18, alignItems: "start" }}>
            <section
              style={{
                ...cardStyle,
                minHeight: 620,
                overflow: "hidden",
                background:
                  "linear-gradient(135deg, color-mix(in srgb, var(--cg-surface) 92%, var(--cg-accent)), var(--cg-surface))"
              }}
            >
              {visibleNodes.length === 0 ? (
                <p style={{ color: "var(--cg-muted)" }}>No nodes match the current filters.</p>
              ) : (
                <svg
                  viewBox={`0 0 ${graphWidth} ${graphHeight}`}
                  role="img"
                  aria-label="3D repository graph"
                  style={{ width: "100%", height: "min(68vh, 720px)", minHeight: 560, display: "block" }}
                >
                  <defs>
                    <filter id="node-shadow" x="-30%" y="-30%" width="160%" height="160%">
                      <feDropShadow dx="0" dy="6" stdDeviation="7" floodOpacity="0.24" />
                    </filter>
                  </defs>
                  <g>
                    {visibleEdges.map((edge) => {
                      const source = projectedNodeMap.get(edge.source);
                      const target = projectedNodeMap.get(edge.target);
                      if (!source || !target) {
                        return null;
                      }
                      const isDependency = edge.kind === "dependency";
                      const stroke = edge.is_circular ? "var(--cg-danger)" : isDependency ? "var(--cg-accent)" : "var(--cg-border)";
                      const opacity = isDependency ? 0.58 : 0.2;
                      return (
                        <line
                          key={edge.id}
                          x1={source.screenX}
                          y1={source.screenY}
                          x2={target.screenX}
                          y2={target.screenY}
                          stroke={stroke}
                          strokeWidth={edge.is_circular ? 3 : isDependency ? 2 : 1}
                          strokeOpacity={opacity}
                        />
                      );
                    })}
                  </g>
                  <g>
                    {[...projectedNodes].sort((left, right) => left.z - right.z).map((node) => {
                      const selected = node.id === selectedNodeId;
                      return (
                        <g
                          key={node.id}
                          role="button"
                          tabIndex={0}
                          aria-label={`${node.kind} ${node.path}`}
                          onClick={() => selectNode(node.id)}
                          onKeyDown={(event) => handleNodeKeyDown(event, node.id)}
                          style={{ cursor: "pointer", outline: "none" }}
                        >
                          <circle
                            cx={node.screenX}
                            cy={node.screenY}
                            r={selected ? node.radius + 5 : node.radius}
                            fill={nodeColor(node)}
                            fillOpacity={node.opacity}
                            stroke={selected ? "var(--cg-text)" : "var(--cg-surface)"}
                            strokeWidth={selected ? 3 : 1.5}
                            filter="url(#node-shadow)"
                          />
                          {node.kind === "folder" || selected ? (
                            <text
                              x={node.screenX}
                              y={node.screenY + node.radius + 18}
                              textAnchor="middle"
                              fill="var(--cg-text)"
                              fontSize={selected ? 14 : 11}
                              style={{ pointerEvents: "none" }}
                            >
                              {node.label}
                            </text>
                          ) : null}
                          <title>{`${node.path} - ${node.language} - risk ${node.risk_score}`}</title>
                        </g>
                      );
                    })}
                  </g>
                </svg>
              )}
            </section>

            <aside style={cardStyle}>
              <h2 style={{ marginTop: 0 }}>Node Details</h2>
              {selectedNode ? (
                <>
                  <strong style={{ display: "block", fontSize: 20, overflowWrap: "anywhere" }}>{selectedNode.label}</strong>
                  <p style={{ color: "var(--cg-muted)", overflowWrap: "anywhere" }}>{selectedNode.path}</p>
                  {detailRow("Type", selectedNode.kind)}
                  {detailRow("Language", selectedNode.language)}
                  {detailRow("Size", formatBytes(selectedNode.size_bytes))}
                  {detailRow("Lines", selectedNode.total_lines)}
                  {detailRow("Code Lines", selectedNode.code_lines)}
                  {detailRow("Risk", `${selectedNode.risk_score}/100`)}
                  {detailRow("Issues", selectedNode.issue_count)}
                  {detailRow("Security", selectedNode.security_issue_count)}
                  {detailRow("Dead Code", selectedNode.dead_code_count)}
                  {detailRow("Duplicate", selectedNode.duplicate_count)}
                  {detailRow("Incoming", selectedNode.incoming_count)}
                  {detailRow("Outgoing", selectedNode.outgoing_count)}
                  {detailRow("Orphan", selectedNode.orphan)}
                </>
              ) : (
                <p style={{ color: "var(--cg-muted)" }}>Select a graph node to inspect its real scan details.</p>
              )}
            </aside>
          </div>
        </>
      ) : null}
    </Layout>
  );
}
