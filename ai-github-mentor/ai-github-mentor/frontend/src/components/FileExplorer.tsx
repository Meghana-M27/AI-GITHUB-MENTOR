import { useState } from "react";
import { ChevronRight, Folder, File } from "lucide-react";
import type { FolderNode } from "../types";

function TreeNode({ node, depth }: { node: FolderNode; depth: number }) {
  const [open, setOpen] = useState(depth < 1);
  const isDir = node.type === "dir";

  if (!isDir) {
    return (
      <div
        className="flex items-center gap-1.5 py-1 text-ink-muted hover:text-ink text-xs font-mono"
        style={{ paddingLeft: `${depth * 16 + 20}px` }}
      >
        <File size={13} className="shrink-0 text-ink-faint" />
        <span className="truncate">{node.name}</span>
      </div>
    );
  }

  return (
    <div>
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1.5 py-1 w-full text-left text-ink hover:text-signal text-xs font-mono"
        style={{ paddingLeft: `${depth * 16}px` }}
      >
        <ChevronRight
          size={13}
          className={`shrink-0 transition-transform ${open ? "rotate-90" : ""}`}
        />
        <Folder size={13} className="shrink-0 text-signal/80" />
        <span className="truncate">{node.name}</span>
      </button>
      {open && node.children && (
        <div>
          {node.children.map((child, i) => (
            <TreeNode key={`${child.name}-${i}`} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function FileExplorer({ tree }: { tree: FolderNode | null }) {
  if (!tree) {
    return <p className="text-ink-faint text-sm p-4">No folder structure available yet.</p>;
  }
  return (
    <div className="max-h-96 overflow-y-auto py-2">
      <TreeNode node={tree} depth={0} />
    </div>
  );
}
