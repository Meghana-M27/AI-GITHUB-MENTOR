import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useParams, Link } from "react-router-dom";
import {
  ArrowLeft,
  Loader2,
  RefreshCw,
  FileText,
  BookOpen,
  Download,
  Container,
  Workflow,
  FlaskConical,
} from "lucide-react";
import Navbar from "../components/Navbar";
import SummaryCards from "../components/SummaryCards";
import FileExplorer from "../components/FileExplorer";
import ChatPanel from "../components/ChatPanel";
import ReactMarkdown from "react-markdown";
import { repoApi, docsApi } from "../api/client";
import type { RepoDetail, Report } from "../types";

const PROCESSING_LABEL: Record<string, string> = {
  pending: "Queued for processing…",
  cloning: "Cloning repository…",
  analyzing: "Analyzing structure and dependencies…",
  embedding: "Indexing source code for AI chat…",
};

export default function RepoView() {
  const { repoId } = useParams<{ repoId: string }>();
  const [repo, setRepo] = useState<RepoDetail | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [activeReport, setActiveReport] = useState<Report | null>(null);
  const [generating, setGenerating] = useState<"readme" | "documentation" | null>(null);

  const loadRepo = useCallback(async () => {
    if (!repoId) return;
    const data = await repoApi.get(repoId);
    setRepo(data);
  }, [repoId]);

  useEffect(() => {
    loadRepo();
  }, [loadRepo]);

  useEffect(() => {
    if (!repo || repo.status === "ready" || repo.status === "failed") return;
    const interval = setInterval(loadRepo, 3000);
    return () => clearInterval(interval);
  }, [repo, loadRepo]);

  useEffect(() => {
    if (repoId && repo?.status === "ready") {
      docsApi.list(repoId).then(setReports);
    }
  }, [repoId, repo?.status]);

  const generateReport = async (type: "readme" | "documentation") => {
    if (!repoId) return;
    setGenerating(type);
    try {
      const report =
        type === "readme"
          ? await docsApi.generateReadme(repoId)
          : await docsApi.generateDocs(repoId);
      setReports((prev) => [report, ...prev]);
      setActiveReport(report);
    } finally {
      setGenerating(null);
    }
  };

  if (!repo) {
    return (
      <div className="min-h-screen bg-base flex items-center justify-center">
        <Loader2 className="animate-spin text-ink-faint" />
      </div>
    );
  }

  const isProcessing = !["ready", "failed"].includes(repo.status);

  return (
    <div className="min-h-screen bg-base">
      <Navbar />
      <main className="max-w-6xl mx-auto px-6 py-8">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-ink-faint hover:text-ink text-sm mb-6"
        >
          <ArrowLeft size={14} />
          Back to repositories
        </Link>

        <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
          <div>
            <h1 className="font-display text-2xl font-semibold text-ink">{repo.full_name}</h1>
            <a
              href={repo.github_url}
              target="_blank"
              rel="noreferrer"
              className="text-signal text-sm font-mono hover:underline"
            >
              {repo.github_url}
            </a>
          </div>
          <div className="flex items-center gap-2">
            {repo.has_docker && <Badge icon={<Container size={12} />} label="Docker" />}
            {repo.has_ci && <Badge icon={<Workflow size={12} />} label="CI" />}
            {repo.has_tests && <Badge icon={<FlaskConical size={12} />} label="Tests" />}
            {repo.license && <Badge label={repo.license} />}
          </div>
        </div>

        {isProcessing && (
          <div className="card p-4 mb-6 flex items-center gap-3">
            <Loader2 className="animate-spin text-signal" size={18} />
            <div>
              <p className="text-ink text-sm font-medium">
                {PROCESSING_LABEL[repo.status] || "Processing…"}
              </p>
              <p className="text-ink-faint text-xs">This can take a minute for larger repositories.</p>
            </div>
          </div>
        )}

        {repo.status === "failed" && (
          <div className="card p-4 mb-6 border-diff-remove/40 bg-diff-removeSoft/30">
            <p className="text-diff-remove text-sm font-medium">Processing failed</p>
            <p className="text-ink-muted text-xs mt-1 font-mono">{repo.error_message}</p>
            <button
              onClick={() => repoApi.reprocess(repo.id).then(loadRepo)}
              className="btn-secondary text-xs mt-3 inline-flex items-center gap-1.5"
            >
              <RefreshCw size={13} />
              Retry
            </button>
          </div>
        )}

        {repo.status === "ready" && (
          <>
            <SummaryCards repo={repo} />

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
              <div className="lg:col-span-1 space-y-6">
                <div className="card">
                  <div className="px-4 py-3 border-b border-base-border">
                    <h3 className="font-display text-sm font-semibold text-ink">Languages</h3>
                  </div>
                  <div className="p-4 space-y-2">
                    {Object.entries(repo.languages || {}).map(([lang, pct]) => (
                      <div key={lang}>
                        <div className="flex justify-between text-xs text-ink-muted font-mono mb-1">
                          <span>{lang}</span>
                          <span>{pct}%</span>
                        </div>
                        <div className="h-1.5 bg-base-raised rounded-full overflow-hidden">
                          <div
                            className="h-full bg-signal rounded-full"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    ))}
                    {(repo.frameworks || []).length > 0 && (
                      <div className="pt-3 mt-3 border-t border-base-border flex flex-wrap gap-1.5">
                        {repo.frameworks!.map((f) => (
                          <Badge key={f} label={f} />
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="card">
                  <div className="px-4 py-3 border-b border-base-border">
                    <h3 className="font-display text-sm font-semibold text-ink">Folder structure</h3>
                  </div>
                  <FileExplorer tree={repo.folder_structure} />
                </div>

                <div className="card p-4 space-y-2">
                  <h3 className="font-display text-sm font-semibold text-ink mb-2">Generate docs</h3>
                  <button
                    onClick={() => generateReport("readme")}
                    disabled={generating !== null}
                    className="btn-secondary w-full text-xs flex items-center justify-center gap-1.5"
                  >
                    {generating === "readme" ? (
                      <Loader2 size={13} className="animate-spin" />
                    ) : (
                      <FileText size={13} />
                    )}
                    Generate README
                  </button>
                  <button
                    onClick={() => generateReport("documentation")}
                    disabled={generating !== null}
                    className="btn-secondary w-full text-xs flex items-center justify-center gap-1.5"
                  >
                    {generating === "documentation" ? (
                      <Loader2 size={13} className="animate-spin" />
                    ) : (
                      <BookOpen size={13} />
                    )}
                    Generate documentation
                  </button>

                  {reports.length > 0 && (
                    <div className="pt-2 space-y-1">
                      {reports.map((r) => (
                        <button
                          key={r.id}
                          onClick={() => setActiveReport(r)}
                          className="w-full text-left text-xs font-mono text-ink-muted hover:text-signal px-2 py-1.5 rounded hover:bg-base-raised flex items-center justify-between"
                        >
                          <span>{r.type} · {new Date(r.created_at).toLocaleTimeString()}</span>
                          <Download size={12} />
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="lg:col-span-2">
                {activeReport ? (
                  <div className="card">
                    <div className="px-4 py-3 border-b border-base-border flex items-center justify-between">
                      <h3 className="font-display text-sm font-semibold text-ink capitalize">
                        {activeReport.type}
                      </h3>
                      <button
                        onClick={() => setActiveReport(null)}
                        className="text-ink-faint hover:text-ink text-xs"
                      >
                        Back to chat
                      </button>
                    </div>
                    <div className="p-6 prose-chat max-h-[520px] overflow-y-auto">
                      <ReactMarkdown>{activeReport.content}</ReactMarkdown>
                    </div>
                  </div>
                ) : (
                  <ChatPanel repoId={repo.id} repoStatus={repo.status} />
                )}
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}

function Badge({ icon, label }: { icon?: ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1 text-[11px] font-mono text-ink-muted border border-base-border rounded-full px-2.5 py-1">
      {icon}
      {label}
    </span>
  );
}
