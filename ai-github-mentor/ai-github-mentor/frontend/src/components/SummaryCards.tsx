import { Star, GitFork, AlertCircle, FileCode, FolderTree, Boxes } from "lucide-react";
import type { RepoDetail } from "../types";

export default function SummaryCards({ repo }: { repo: RepoDetail }) {
  const items = [
    { icon: <Star size={15} />, label: "Stars", value: repo.stars },
    { icon: <GitFork size={15} />, label: "Forks", value: repo.forks },
    { icon: <AlertCircle size={15} />, label: "Open issues", value: repo.open_issues },
    { icon: <FileCode size={15} />, label: "Files", value: repo.file_stats?.total_files ?? "—" },
    { icon: <FolderTree size={15} />, label: "Directories", value: repo.file_stats?.total_dirs ?? "—" },
    { icon: <Boxes size={15} />, label: "Indexed chunks", value: repo.chunk_count },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
      {items.map((item) => (
        <div key={item.label} className="card p-4">
          <div className="flex items-center gap-1.5 text-ink-faint text-xs mb-2">
            {item.icon}
            <span>{item.label}</span>
          </div>
          <div className="font-display text-xl font-semibold text-ink">{item.value}</div>
        </div>
      ))}
    </div>
  );
}
