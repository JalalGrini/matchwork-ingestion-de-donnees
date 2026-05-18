import { useState, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, List, Search, SlidersHorizontal, X, BookmarkCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { TinderSwipe } from "@/components/ui/tinder-like-swipe";
import type { JobCard } from "@/App";

interface RecommendationsPageProps {
  jobs: JobCard[];
  savedJobs: JobCard[];
  onSaveJob: (job: JobCard) => void;
  onSkip: (job: JobCard) => void;
  loading: boolean;
}

export function RecommendationsPage({ jobs, savedJobs, onSaveJob, onSkip, loading }: RecommendationsPageProps) {
  const [subView, setSubView] = useState<"swipe" | "list">("swipe");
  const [search, setSearch] = useState("");
  const [filterCity, setFilterCity] = useState("");
  const [filterSkill, setFilterSkill] = useState("");
  const [filterLanguage, setFilterLanguage] = useState("");
  const [filterDegree, setFilterDegree] = useState("");
  const [filterSource, setFilterSource] = useState("");
  const [showFilters, setShowFilters] = useState(false);

  const savedIds = new Set(savedJobs.map((j) => j.id));

  const cities = useMemo(() => [...new Set(jobs.map((j) => j.location).filter(Boolean))].sort(), [jobs]);
  const skills = useMemo(() => [...new Set(jobs.flatMap((j) => j.skills || []))].sort().slice(0, 30), [jobs]);
  const languages = useMemo(() => [...new Set(jobs.flatMap((j) => j.languages || []))].sort(), [jobs]);
  const sources = useMemo(() => [...new Set(jobs.map((j) => j.source).filter(Boolean))], [jobs]);

  const DEGREE_TITLE_MAP: Record<string, string[]> = {
    "Doctorat": ["data scientist", "ingénieur", "ingenieur", "chercheur", "researcher", "architect", "lead", "principal", "directeur", "manager"],
    "Bac+5": ["ingénieur", "ingenieur", "data scientist", "data engineer", "data analyst", "développeur", "developpeur", "developer", "manager", "responsable", "consultant", "architect", "chef de projet", "lead"],
    "Bac+3": ["développeur", "developpeur", "developer", "data analyst", "analyste", "technicien supérieur", "assistant", "administrateur", "consultant junior", "commercial"],
    "Bac+2": ["technicien", "assistant", "support", "opérateur", "commercial", "agent", "employé", "secrétaire", "comptable"],
    "Bac": ["agent", "employé", "ouvrier", "serveur", "vendeur", "opérateur", "manutentionnaire", "chauffeur"],
  };

  const filteredList = useMemo(() => {
    const q = search.toLowerCase();
    return jobs.filter((job) => {
      const matchSearch = !q || job.title.toLowerCase().includes(q) || job.company.toLowerCase().includes(q);
      const matchCity = !filterCity || job.location === filterCity;
      const matchSkill = !filterSkill || (job.skills || []).includes(filterSkill);
      const matchLanguage = !filterLanguage || (job.languages || []).includes(filterLanguage);
      const matchSource = !filterSource || job.source === filterSource;
      
      let matchDegree = true;
      if (filterDegree) {
        const keywords = DEGREE_TITLE_MAP[filterDegree] || [];
        const titleLower = job.title.toLowerCase();
        matchDegree = keywords.some(k => titleLower.includes(k));
      }

      return matchSearch && matchCity && matchSkill && matchLanguage && matchSource && matchDegree;
    });
  }, [jobs, search, filterCity, filterSkill, filterLanguage, filterSource, filterDegree]);

  const activeFilters = [filterCity, filterSkill, filterLanguage, filterSource, filterDegree].filter(Boolean).length;

  return (
    <div className="page-enter space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-3xl font-extrabold mb-1 flex items-center gap-2">
            <Sparkles className="text-blue-500" size={28} /> For You
          </h1>
          <p className="text-muted-foreground text-sm">
            {loading ? "Calculating matches…" : `${jobs.length} AI-matched jobs based on your profile`}
          </p>
        </div>

        {/* View toggle */}
        <div className="flex items-center gap-1 bg-secondary/50 p-1 rounded-xl border border-border/40">
          <button
            onClick={() => setSubView("swipe")}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${subView === "swipe" ? "bg-background text-foreground shadow-sm border border-border/40" : "text-muted-foreground hover:text-foreground"}`}
          >
            <Sparkles size={14} /> Swipe
          </button>
          <button
            onClick={() => setSubView("list")}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${subView === "list" ? "bg-background text-foreground shadow-sm border border-border/40" : "text-muted-foreground hover:text-foreground"}`}
          >
            <List size={14} /> Browse
          </button>
        </div>
      </div>

      {/* SWIPE VIEW */}
      <AnimatePresence mode="wait">
        {subView === "swipe" ? (
          <motion.div key="swipe" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }} transition={{ duration: 0.3 }}>
            {loading ? (
              <div className="flex items-center justify-center h-64">
                <div className="w-10 h-10 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <p className="text-sm text-muted-foreground mb-6">Swipe right to save · Swipe left to skip</p>
                <TinderSwipe
                  jobs={jobs}
                  onSwipeRight={onSaveJob}
                  onSwipeLeft={onSkip}
                  onFinished={() => {}}
                />
              </div>
            )}
          </motion.div>
        ) : (
          /* LIST VIEW */
          <motion.div key="list" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }} transition={{ duration: 0.3 }} className="space-y-4">
            {/* Search + filters */}
            <div className="flex gap-3 flex-wrap">
              <div className="relative flex-1 min-w-[200px]">
                <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
                <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search recommendations…" className="pl-9 h-10 rounded-xl bg-card" />
                {search && <button onClick={() => setSearch("")} className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"><X size={14} /></button>}
              </div>
              <Button variant={showFilters ? "default" : "outline"} onClick={() => setShowFilters((v) => !v)} className="h-10 rounded-xl gap-2">
                <SlidersHorizontal size={15} /> Filters
                {activeFilters > 0 && <span className="bg-white text-primary text-[10px] font-bold px-1.5 py-0.5 rounded-full">{activeFilters}</span>}
              </Button>
            </div>

            <AnimatePresence>
              {showFilters && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="overflow-hidden">
                  <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 p-5 rounded-2xl border border-border bg-card">
                    {[
                      { label: "Source", value: filterSource, set: setFilterSource, opts: sources as string[], ph: "All sources" },
                      { label: "City", value: filterCity, set: setFilterCity, opts: cities, ph: "All cities" },
                      { label: "IT/AI Skill", value: filterSkill, set: setFilterSkill, opts: skills, ph: "All skills" },
                      { label: "Language", value: filterLanguage, set: setFilterLanguage, opts: languages, ph: "All languages" },
                      { label: "Study Level", value: filterDegree, set: setFilterDegree, opts: Object.keys(DEGREE_TITLE_MAP), ph: "Any level" },
                    ].map((f) => (
                      <div key={f.label}>
                        <label className="block text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">{f.label}</label>
                        <select value={f.value} onChange={(e) => f.set(e.target.value)}
                          className="w-full h-10 rounded-xl border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
                        >
                          <option value="">{f.ph}</option>
                          {f.opts.map((o) => <option key={o} value={o}>{o}</option>)}
                        </select>
                      </div>
                    ))}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <p className="text-xs text-muted-foreground">{filteredList.length} results</p>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 mt-4">
              {filteredList.map((job, i) => {
                const isSaved = savedIds.has(job.id);
                return (
                  <motion.div key={job.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i * 0.03, 0.3) }}>
                    <div className="flex flex-col h-full p-4 rounded-2xl border border-border bg-card hover:border-primary/30 hover:shadow-md transition-all duration-200">
                      <div className="flex items-start justify-between gap-2">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/15 to-indigo-500/15 border border-blue-500/10 flex items-center justify-center font-bold text-blue-500 text-sm shrink-0">
                          {job.company?.charAt(0)}
                        </div>
                        <Button variant="ghost" size="sm" onClick={() => onSaveJob(job)}
                          className={`h-8 w-8 p-0 rounded-lg shrink-0 transition-colors ${isSaved ? "text-emerald-500 bg-emerald-500/10" : "text-muted-foreground hover:text-emerald-500"}`}
                        >
                          <BookmarkCheck size={15} />
                        </Button>
                      </div>
                      
                      <div className="flex-1 mt-3">
                        <p className="font-bold text-sm leading-tight mb-1 line-clamp-2">{job.title}</p>
                        <p className="text-xs text-muted-foreground truncate">{job.company} · {job.location}</p>
                      </div>

                      <div className="flex flex-wrap gap-1 mt-3 pt-3 border-t border-border/40">
                        {(job.skills || []).slice(0, 2).map((s) => (
                          <span key={s} className="job-pill bg-blue-500/8 text-blue-600 dark:text-blue-400 border border-blue-500/15">{s}</span>
                        ))}
                        {(job.languages || []).slice(0, 1).map((s) => (
                          <span key={s} className="job-pill bg-purple-500/8 text-purple-600 dark:text-purple-400 border border-purple-500/15">{s}</span>
                        ))}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
