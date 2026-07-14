import { motion } from "framer-motion";
import type { ReactNode } from "react";
import { GitBranch, Sparkles, Search, FileText } from "lucide-react";
import { authApi } from "../api/client";

const NODES = [
  { x: 40, y: 60 },
  { x: 40, y: 140 },
  { x: 140, y: 100 },
  { x: 140, y: 200 },
  { x: 240, y: 140 },
  { x: 240, y: 260 },
  { x: 340, y: 180 },
];

const EDGES = [
  [0, 1],
  [0, 2],
  [1, 3],
  [2, 4],
  [3, 5],
  [4, 6],
  [5, 6],
];

export default function Login() {
  return (
    <div className="min-h-screen bg-base bg-grid-fade bg-[size:22px_22px] flex flex-col lg:flex-row">
      {/* Left: hero / signature visual */}
      <div className="flex-1 flex flex-col justify-center px-10 lg:px-20 py-16 relative overflow-hidden">
        <div className="max-w-xl">
          <div className="flex items-center gap-2 text-signal font-mono text-sm mb-6">
            <GitBranch size={16} />
            <span>ai-github-mentor</span>
          </div>
          <h1 className="font-display text-4xl lg:text-5xl font-bold leading-tight text-ink">
            Read any repo
            <br />
            like its author.
          </h1>
          <p className="mt-6 text-ink-muted text-lg leading-relaxed">
            Paste a GitHub URL. Get an AI mentor that has actually read the
            code — architecture, dependencies, and the exact file that
            answers your question.
          </p>

          <div className="mt-10 space-y-4">
            <Feature icon={<Search size={16} />} text="Ask 'where is auth implemented?' and get a cited answer." />
            <Feature icon={<Sparkles size={16} />} text="Auto-detected languages, frameworks, and architecture." />
            <Feature icon={<FileText size={16} />} text="One-click README and developer documentation generation." />
          </div>

          <a
            href={authApi.githubLoginUrl()}
            className="btn-primary inline-flex items-center gap-2 mt-10 text-base"
          >
            <GitHubMark />
            Continue with GitHub
          </a>
          <p className="text-ink-faint text-xs mt-3 font-mono">
            We only read what you give us access to.
          </p>
        </div>
      </div>

      {/* Right: animated commit graph */}
      <div className="flex-1 flex items-center justify-center bg-base-surface border-l border-base-border relative min-h-[320px] lg:min-h-screen">
        <svg viewBox="0 0 400 320" className="w-full h-full max-w-lg p-10">
          {EDGES.map(([a, b], i) => {
            const n1 = NODES[a];
            const n2 = NODES[b];
            return (
              <motion.path
                key={i}
                d={`M ${n1.x} ${n1.y} C ${(n1.x + n2.x) / 2} ${n1.y}, ${(n1.x + n2.x) / 2} ${n2.y}, ${n2.x} ${n2.y}`}
                stroke="#2A2F40"
                strokeWidth="2"
                fill="none"
                initial={{ pathLength: 0, opacity: 0 }}
                animate={{ pathLength: 1, opacity: 1 }}
                transition={{ duration: 1, delay: i * 0.15, ease: "easeInOut" }}
              />
            );
          })}
          {NODES.map((n, i) => (
            <motion.circle
              key={i}
              cx={n.x}
              cy={n.y}
              r={i === NODES.length - 1 ? 8 : 6}
              fill={i === NODES.length - 1 ? "#E8A33D" : i % 3 === 0 ? "#3FB950" : "#5D6178"}
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ duration: 0.4, delay: 0.3 + i * 0.15 }}
            />
          ))}
          <motion.text
            x={200}
            y={300}
            textAnchor="middle"
            className="fill-ink-faint font-mono"
            fontSize="11"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1.6 }}
          >
            main · analyzed in real time
          </motion.text>
        </svg>
      </div>
    </div>
  );
}

function Feature({ icon, text }: { icon: ReactNode; text: string }) {
  return (
    <div className="flex items-start gap-3">
      <div className="mt-0.5 text-signal">{icon}</div>
      <p className="text-ink-muted text-sm">{text}</p>
    </div>
  );
}

function GitHubMark() {
  return (
    <svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0016 8c0-4.42-3.58-8-8-8z" />
    </svg>
  );
}
