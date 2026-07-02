type FileTreeProps = {
  files: string[];
};

export function FileTree({ files }: FileTreeProps) {
  return (
    <ul
      style={{
        background: "var(--cg-surface)",
        border: "1px solid var(--cg-border)",
        borderRadius: 8,
        padding: 18
      }}
    >
      {files.length === 0 ? <li>No files scanned yet.</li> : files.map((file) => <li key={file}>{file}</li>)}
    </ul>
  );
}
