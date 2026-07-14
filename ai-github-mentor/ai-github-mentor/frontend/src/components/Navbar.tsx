import { Link } from "react-router-dom";
import { GitBranch, LogOut } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="border-b border-base-border bg-base-surface/80 backdrop-blur sticky top-0 z-10">
      <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-display font-semibold text-ink">
          <GitBranch size={18} className="text-signal" />
          <span>ai-github-mentor</span>
        </Link>
        {user && (
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              {user.avatar_url && (
                <img
                  src={user.avatar_url}
                  alt={user.username}
                  className="w-7 h-7 rounded-full border border-base-border"
                />
              )}
              <span className="text-sm text-ink-muted font-mono">{user.username}</span>
            </div>
            <button
              onClick={logout}
              className="text-ink-faint hover:text-ink transition-colors"
              aria-label="Log out"
              title="Log out"
            >
              <LogOut size={18} />
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
