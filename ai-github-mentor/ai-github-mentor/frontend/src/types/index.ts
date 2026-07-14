export interface User {
  id: string;
  username: string;
  avatar_url: string | null;
  email: string | null;
}

export type RepoStatus =
  | "pending"
  | "cloning"
  | "analyzing"
  | "embedding"
  | "ready"
  | "failed";

export interface RepoListItem {
  id: string;
  full_name: string;
  github_url: string;
  status: RepoStatus;
  stars: number;
  created_at: string;
}

export interface FolderNode {
  name: string;
  type: "dir" | "file";
  children?: FolderNode[];
}

export interface RepoDetail {
  id: string;
  github_url: string;
  full_name: string;
  default_branch: string;
  status: RepoStatus;
  error_message: string | null;
  languages: Record<string, number> | null;
  frameworks: string[] | null;
  dependencies: Record<string, string[] | boolean> | null;
  folder_structure: FolderNode | null;
  file_stats: { total_files: number; total_dirs: number } | null;
  has_docker: boolean;
  has_ci: boolean;
  has_tests: boolean;
  readme_excerpt: string | null;
  stars: number;
  forks: number;
  open_issues: number;
  license: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  source_files: string[] | null;
  created_at: string;
}

export interface Report {
  id: string;
  type: "readme" | "documentation";
  content: string;
  created_at: string;
}
