import { motion } from "framer-motion";
import { Briefcase, LayoutDashboard, Sparkles, List, LogOut, Moon, Sun, BookmarkCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useTheme } from "@/contexts/ThemeContext";
import Dialog01 from "@/components/ui/ruixen-dialog";
import type { AppView } from "@/App";
import type { UserProfile } from "@/App";

interface NavbarProps {
  user: UserProfile | null;
  view: AppView;
  setView: (v: AppView) => void;
  onLogout: () => void;
  onProfileUpdate: (user: UserProfile) => void;
}

const navItems: { id: AppView; label: string; Icon: any }[] = [
  { id: "dashboard", label: "Dashboard", Icon: LayoutDashboard },
  { id: "jobs", label: "All Jobs", Icon: List },
  { id: "recommendations", label: "For You", Icon: Sparkles },
  { id: "saved", label: "Saved", Icon: BookmarkCheck },
];

export function Navbar({ user, view, setView, onLogout, onProfileUpdate }: NavbarProps) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="sticky top-0 z-50 border-b border-border/60 bg-background/80 backdrop-blur-xl transition-all duration-300">
      <div className="container mx-auto px-4 max-w-7xl h-16 flex items-center justify-between gap-4">
        {/* Logo */}
        <div className="flex items-center gap-2.5 shrink-0">
          <div className="bg-gradient-to-br from-blue-500 to-indigo-600 p-2 rounded-xl shadow-md shadow-blue-500/20">
            <Briefcase size={18} className="text-white" />
          </div>
          <span className="font-extrabold text-lg tracking-tight gradient-text">MatchWork</span>
        </div>

        {/* Nav */}
        <nav className="hidden md:flex items-center gap-1 bg-secondary/50 p-1 rounded-xl border border-border/40">
          {navItems.map(({ id, label, Icon }) => (
            <button
              key={id}
              onClick={() => setView(id)}
              className={`relative flex items-center gap-2 px-4 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                view === id
                  ? "text-foreground"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {view === id && (
                <motion.div
                  layoutId="nav-pill"
                  className="absolute inset-0 bg-background rounded-lg shadow-sm border border-border/40"
                  transition={{ type: "spring", stiffness: 300, damping: 30 }}
                />
              )}
              <Icon size={15} className="relative z-10" />
              <span className="relative z-10">{label}</span>
              {id === "recommendations" && (
                <span className="relative z-10 bg-blue-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full leading-none">
                  AI
                </span>
              )}
            </button>
          ))}
        </nav>

        {/* Right Actions */}
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleTheme}
            className="rounded-xl text-muted-foreground hover:text-foreground transition-all"
            title="Toggle theme"
          >
            <motion.div
              key={theme}
              initial={{ rotate: -30, opacity: 0, scale: 0.7 }}
              animate={{ rotate: 0, opacity: 1, scale: 1 }}
              transition={{ duration: 0.25 }}
            >
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            </motion.div>
          </Button>

          <Dialog01 user={user} onProfileUpdate={onProfileUpdate} />

          <Button
            variant="ghost"
            size="icon"
            onClick={onLogout}
            className="rounded-xl text-muted-foreground hover:text-red-500 transition-colors"
            title="Sign out"
          >
            <LogOut size={18} />
          </Button>
        </div>
      </div>

      {/* Mobile nav */}
      <div className="md:hidden flex items-center gap-1 px-4 pb-2 overflow-x-auto">
        {navItems.map(({ id, label, Icon }) => (
          <button
            key={id}
            onClick={() => setView(id)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
              view === id
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-secondary"
            }`}
          >
            <Icon size={13} />
            {label}
          </button>
        ))}
      </div>
    </header>
  );
}
