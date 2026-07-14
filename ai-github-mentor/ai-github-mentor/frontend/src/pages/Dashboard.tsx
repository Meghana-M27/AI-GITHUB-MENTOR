import { useEffect, useState, useCallback } from "react";
import type { FormEvent } from "react";
import { Plus, Loader2 } from "lucide-react";
import Navbar from "../components/Navbar";
import RepoCard from "../components/RepoCard";
import { repoApi } from "../api/client";
import type { RepoListItem } from "../types";

export default function Dashboard() {
  const [repos, setRepos] = useState<RepoListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [url, setUrl] = useState("");
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadRepos = useCallback(async () => {
    try {
      const data = await repoApi.list();
      setRepos(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRepos();
    const interval = setInterval(loadRepos, 4000);
    return () => clearInterval(interval);
  }, [loadRepos]);

  const handleImport = async (e: FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setImporting(true);
    setError(null);
    try {
      await repoApi.import(url.trim());
      setUrl("");
      await loadRepos();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to import repository");
    } finally {
      setImporting(false);
    }
  };

  const handleDelete = async (id: string) => {
    setRepos((prev) => prev.filter((r) => r.id !== id));
    try {
      await repoApi.remove(id);
    } catch {
      loadRepos();
    }
  };

  return (
    <div className="min-h-screen bg-base">
      <Navbar />
      <main className="max-w-6xl mx-auto px-6 py-10">
        <div className="mb-10">
          <h1 className="font-display text-2xl font-semibold text-ink">Your repositories</h1>
          <p className="text-ink-muted text-sm mt-1">
            Import a GitHub repository to get an AI mentor that understands it.
          </p>
        </div>

        <form onSubmit={handleImport} className="flex flex-col sm:flex-row gap-3 mb-3">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://github.com/owner/repository"
            className="input-field font-mono text-sm"
            disabled={importing}
          />
          <button
            type="submit"
            disabled={importing || !url.trim()}
            className="btn-primary flex items-center justify-center gap-2 whitespace-nowrap"
          >
            {importing ? <Loader2 size={16} className="animate-spin" /> : <Plus size={16} />}
            Import repository
          </button>
        </form>
        {error && <p className="text-diff-remove text-sm font-mono mb-6">{error}</p>}

        {loading ? (
          <div className="flex justify-center py-20">
            <Loader2 className="animate-spin text-ink-faint" />
          </div>
        ) : repos.length === 0 ? (
          <div className="card p-12 text-center mt-8">
            <p className="text-ink-muted">
              No repositories yet. Paste a GitHub URL above to get started.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-8">
            {repos.map((repo) => (
              <RepoCard key={repo.id} repo={repo} onDelete={handleDelete} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
