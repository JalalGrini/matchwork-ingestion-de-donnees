import { useState, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Search, SlidersHorizontal, X, MapPin, Building2, BookmarkCheck, BookmarkPlus, ChevronDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { JobCard } from "@/App";

interface JobsPageProps {
  jobs: JobCard[];
  savedJobs: JobCard[];
  onSaveJob: (job: JobCard) => void;
  onUnsaveJob: (job: JobCard) => void;
  loading: boolean;
}

export function JobsPage({ jobs, savedJobs, onSaveJob, onUnsaveJob, loading }: JobsPageProps) {
  const [search, setSearch] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [filterSource, setFilterSource] = useState<string>("");
  const [filterCity, setFilterCity] = useState<string>("");
  const [filterSkill, setFilterSkill] = useState<string>("");
  const [filterLanguage, setFilterLanguage] = useState<string>("");
  const [filterDegree, setFilterDegree] = useState<string>("");
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const savedIds = new Set(savedJobs.map((j) => j.id));

  const sources = useMemo(() => [...new Set(jobs.map((j) => j.source).filter(Boolean))], [jobs]);
  const cities = useMemo(() => [...new Set(jobs.map((j) => j.location).filter(Boolean))].sort(), [jobs]);
  const skills = useMemo(() => {
    const all = jobs.flatMap((j) => j.skills || []);
    return [...new Set(all)].sort().slice(0, 30);
  }, [jobs]);

  const languages = useMemo(() => {
    const all = jobs.flatMap((j) => j.languages || []);
    return [...new Set(all)].sort();
  }, [jobs]);

  const DEGREE_TITLE_MAP: Record<string, string[]> = {
    "Doctorat": ["data scientist", "ingénieur", "ingenieur", "chercheur", "researcher", "architect", "lead", "principal", "directeur", "manager"],
    "Bac+5": ["ingénieur", "ingenieur", "data scientist", "data engineer", "data analyst", "développeur", "developpeur", "developer", "manager", "responsable", "consultant", "architect", "chef de projet", "lead"],
    "Bac+3": ["développeur", "developpeur", "developer", "data analyst", "analyste", "technicien supérieur", "assistant", "administrateur", "consultant junior", "commercial"],
    "Bac+2": ["technicien", "assistant", "support", "opérateur", "commercial", "agent", "employé", "secrétaire", "comptable"],
    "Bac": ["agent", "employé", "ouvrier", "serveur", "vendeur", "opérateur", "manutentionnaire", "chauffeur"],
  };

  const filtered = useMemo(() => {
    return jobs.filter((job) => {
      const q = search.toLowerCase();
      const matchesSearch = !q || job.title.toLowerCase().includes(q) || job.company.toLowerCase().includes(q);
      const matchesSource = !filterSource || job.source === filterSource;
      const matchesCity = !filterCity || job.location === filterCity;
      const matchesSkill = !filterSkill || (job.skills || []).includes(filterSkill);
      const matchesLanguage = !filterLanguage || (job.languages || []).includes(filterLanguage);
      
      let matchesDegree = true;
      if (filterDegree) {
        const keywords = DEGREE_TITLE_MAP[filterDegree] || [];
        const titleLower = job.title.toLowerCase();
        matchesDegree = keywords.some(k => titleLower.includes(k));
      }

      return matchesSearch && matchesSource && matchesCity && matchesSkill && matchesLanguage && matchesDegree;
    });
  }, [jobs, search, filterSource, filterCity, filterSkill, filterLanguage, filterDegree]);

  const activeFilters = [filterSource, filterCity, filterSkill, filterLanguage, filterDegree].filter(Boolean).length;

  const clearFilters = () => {
    setFilterSource("");
    setFilterCity("");
    setFilterSkill("");
    setFilterLanguage("");
    setFilterDegree("");
  };

  return (
    <div className="page-enter space-y-6">
      <div>
        <h1 className="text-3xl font-extrabold mb-1">All Jobs</h1>
        <p className="text-muted-foreground text-sm">{loading ? "Loading…" : `${filtered.length} of ${jobs.length} jobs`}</p>
      </div>

      {/* Search + Filter Bar */}
      <div className="flex gap-3 flex-wrap">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by title or company…"
            className="pl-9 h-10 rounded-xl bg-card border-border"
          />
          {search && (
            <button onClick={() => setSearch("")} className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground">
              <X size={14} />
            </button>
          )}
        </div>
        <Button
          variant={showFilters ? "default" : "outline"}
          onClick={() => setShowFilters((v) => !v)}
          className="h-10 rounded-xl gap-2"
        >
          <SlidersHorizontal size={15} />
          Filters
          {activeFilters > 0 && (
            <span className="bg-white text-primary text-[10px] font-bold px-1.5 py-0.5 rounded-full leading-none">{activeFilters}</span>
          )}
        </Button>
        {activeFilters > 0 && (
          <Button variant="ghost" size="sm" onClick={clearFilters} className="h-10 rounded-xl text-muted-foreground hover:text-foreground gap-1">
            <X size={13} /> Clear
          </Button>
        )}
      </div>

      {/* Filter Panel */}
      <AnimatePresence>
        {showFilters && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25, ease: "easeInOut" }}
            className="overflow-hidden"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 p-5 rounded-2xl border border-border bg-card">
              <FilterSelect label="Source" value={filterSource} onChange={setFilterSource} options={sources as string[]} placeholder="All sources" />
              <FilterSelect label="City" value={filterCity} onChange={setFilterCity} options={cities} placeholder="All cities" />
              <FilterSelect label="IT/AI Skill" value={filterSkill} onChange={setFilterSkill} options={skills} placeholder="All skills" />
              <FilterSelect label="Language" value={filterLanguage} onChange={setFilterLanguage} options={languages} placeholder="All languages" />
              <FilterSelect label="Study Level" value={filterDegree} onChange={setFilterDegree} options={Object.keys(DEGREE_TITLE_MAP)} placeholder="Any level" />
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Active filter chips */}
      {activeFilters > 0 && (
        <div className="flex flex-wrap gap-2">
          {filterSource && <FilterChip label={filterSource} onRemove={() => setFilterSource("")} />}
          {filterCity && <FilterChip label={filterCity} onRemove={() => setFilterCity("")} />}
          {filterSkill && <FilterChip label={filterSkill} onRemove={() => setFilterSkill("")} />}
          {filterLanguage && <FilterChip label={filterLanguage} onRemove={() => setFilterLanguage("")} />}
          {filterDegree && <FilterChip label={filterDegree} onRemove={() => setFilterDegree("")} />}
        </div>
      )}

      {/* Job List */}
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => <div key={i} className="h-20 rounded-2xl shimmer" />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-20 text-muted-foreground">
          <Search size={40} className="mx-auto mb-3 opacity-20" />
          <p className="font-medium">No jobs match your search.</p>
          <p className="text-sm mt-1">Try different keywords or clear filters.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {filtered.map((job, i) => {
            const isSaved = savedIds.has(job.id);
            const isExpanded = expandedId === job.id;
            return (
              <motion.div
                key={job.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: Math.min(i * 0.03, 0.3) }}
              >
                <div className="flex flex-col h-full rounded-2xl border border-border bg-card hover:border-primary/30 hover:shadow-md transition-all duration-200">
                  <div className="flex items-start justify-between gap-2 p-4">
                    <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-blue-500/15 to-indigo-500/15 border border-blue-500/10 flex items-center justify-center font-bold text-blue-500 text-base shrink-0">
                      {job.company?.charAt(0) || "?"}
                    </div>
                    <div className="flex items-center gap-1 shrink-0">
                      <Button
                        variant="ghost" size="sm"
                        onClick={() => isSaved ? onUnsaveJob(job) : onSaveJob(job)}
                        className={`h-8 w-8 p-0 rounded-lg transition-colors ${isSaved ? "text-emerald-500 bg-emerald-500/10 hover:bg-red-500/10 hover:text-red-500" : "text-muted-foreground hover:text-emerald-500"}`}
                        title={isSaved ? "Remove saved" : "Save job"}
                      >
                        {isSaved ? <BookmarkCheck size={15} /> : <BookmarkPlus size={15} />}
                      </Button>
                      <Button
                        variant="ghost" size="sm"
                        onClick={() => setExpandedId(isExpanded ? null : job.id)}
                        className="h-8 w-8 p-0 rounded-lg text-muted-foreground hover:text-foreground"
                      >
                        <motion.div animate={{ rotate: isExpanded ? 180 : 0 }} transition={{ duration: 0.2 }}>
                          <ChevronDown size={15} />
                        </motion.div>
                      </Button>
                    </div>
                  </div>

                  <div className="px-4 flex-1">
                    <h3 className="font-bold text-sm leading-tight mb-2 line-clamp-2">{job.title}</h3>
                    <div className="flex flex-col gap-1 text-xs text-muted-foreground mb-3">
                      <span className="flex items-center gap-1 truncate"><Building2 size={11} /> {job.company}</span>
                      <span className="flex items-center gap-1 truncate"><MapPin size={11} /> {job.location}</span>
                      {job.source && <span className="flex items-center gap-1 truncate opacity-75">{job.source}</span>}
                    </div>
                  </div>

                  {/* Skills */}
                  <div className="px-4 pb-4 mt-auto">
                    <div className="flex flex-wrap gap-1.5 pt-3 border-t border-border/40">
                      {(job.skills || []).slice(0, 3).map((s) => (
                        <span key={s} className="job-pill bg-blue-500/8 text-blue-600 dark:text-blue-400 border border-blue-500/15" title="IT/Tech Skill">{s}</span>
                      ))}
                      {(job.languages || []).slice(0, 2).map((s) => (
                        <span key={s} className="job-pill bg-purple-500/8 text-purple-600 dark:text-purple-400 border border-purple-500/15" title="Language">{s}</span>
                      ))}
                    </div>
                  </div>

                  <AnimatePresence>
                    {isExpanded && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.25, ease: "easeInOut" }}
                        className="overflow-hidden"
                      >
                        <div className="border-t border-border/60 px-4 py-3 text-sm text-muted-foreground leading-relaxed">
                          {job.description || "No description available."}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function FilterSelect({ label, value, onChange, options, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; options: string[]; placeholder: string;
}) {
  return (
    <div>
      <label className="block text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full h-10 rounded-xl border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
      >
        <option value="">{placeholder}</option>
        {options.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    </div>
  );
}

function FilterChip({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full bg-primary/10 text-primary border border-primary/20">
      {label}
      <button onClick={onRemove} className="hover:bg-primary/20 rounded-full p-0.5 transition-colors">
        <X size={10} />
      </button>
    </span>
  );
}
