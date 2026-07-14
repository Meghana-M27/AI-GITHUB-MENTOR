import { Link } from "react-router-dom";
import { Star, GitCommitHorizontal, Trash2 } from "lucide-react";
import type { RepoListItem } from "../types";

const STATUS_STYLES: Record<string, string> = {
  pending: "text-ink-faint",
  cloning: "text-signal",
  analyzing: "text-signal",
  embedding: "text-signal",
  ready: "text-diff-add",
  failed: "text-diff-remove",
};

export default function RepoCard({
  repo,
  onDelete,
}: {
  repo: RepoListItem;
  onDelete: (id: string) => void;
}) {
  const isProcessing = ["pending", "cloning", "analyzing", "embedding"].includes(repo.status);

  return (
    <div className="card p-5 flex flex-col gap-4 hover:border-signal/40 transition-colors group">
      <div className="flex items-start justify-between">
        <Link to={`/repos/${repo.id}`} className="flex items-center gap-2 min-w-0">
          <GitCommitHorizontal size={16} className="text-ink-faint shrink-0" />
          <span className="font-mono text-sm text-ink truncate">{repo.full_name}</span>
        </Link>
        <button
          onClick={() => onDelete(repo.id)}
          className="text-ink-faint hover:text-diff-remove transition-colors opacity-0 group-hover:opacity-100"
          aria-label="Remove repository"
        >
          <Trash2 size={15} />
        </button>
      </div>

      <div className="flex items-center justify-between text-xs">
        <span className={`font-mono flex items-center gap-1.5 ${STATUS_STYLES[repo.status]}`}>
          {isProcessing && (
            <span className="w-1.5 h-1.5 rounded-full bg-current animate-pulse" />
          )}
          {repo.status}
        </span>
        <span className="flex items-center gap-1 text-ink-muted">
          <Star size={13} />
          {repo.stars}
        </span>
      </div>

      <Link
        to={`/repos/${repo.id}`}
        className="text-xs text-signal hover:text-signal-soft font-mono mt-auto"
      >
        Open repository →
      </Link>
    </div>
  );
}
