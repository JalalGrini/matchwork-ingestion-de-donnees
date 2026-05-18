import { motion } from "framer-motion";
import { BookmarkCheck, Building2, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { JobCard } from "@/App";

interface SavedJobsPageProps {
  savedJobs: JobCard[];
  onUnsaveJob: (job: JobCard) => void;
}

export function SavedJobsPage({ savedJobs, onUnsaveJob }: SavedJobsPageProps) {
  return (
    <div className="page-enter space-y-6">
      <div>
        <h1 className="text-3xl font-extrabold mb-1 flex items-center gap-2">
          <BookmarkCheck className="text-emerald-500" size={28} /> Saved Jobs
        </h1>
        <p className="text-muted-foreground text-sm">
          {savedJobs.length} {savedJobs.length === 1 ? "job" : "jobs"} saved for later
        </p>
      </div>

      {savedJobs.length === 0 ? (
        <div className="text-center py-20 text-muted-foreground">
          <BookmarkCheck size={40} className="mx-auto mb-3 opacity-20" />
          <p className="font-medium">You haven't saved any jobs yet.</p>
          <p className="text-sm mt-1">Swipe right on recommendations to save them here.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {savedJobs.map((job, i) => (
            <motion.div
              key={job.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: Math.min(i * 0.03, 0.3) }}
              className="flex flex-col p-4 rounded-2xl border border-border bg-card hover:border-emerald-500/30 hover:shadow-md transition-all duration-200"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/15 to-indigo-500/15 border border-blue-500/10 flex items-center justify-center font-bold text-blue-500 text-sm shrink-0">
                  {job.company?.charAt(0) || "?"}
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onUnsaveJob(job)}
                  className="h-8 w-8 p-0 rounded-lg text-emerald-500 bg-emerald-500/10 hover:bg-red-500/10 hover:text-red-500 transition-colors shrink-0"
                  title="Remove from saved"
                >
                  <BookmarkCheck size={15} />
                </Button>
              </div>

              <h3 className="font-bold text-sm leading-tight mt-3 mb-1 line-clamp-2">{job.title}</h3>
              
              <div className="flex flex-col gap-1 text-xs text-muted-foreground mb-3">
                <span className="flex items-center gap-1 truncate"><Building2 size={11} /> {job.company}</span>
                <span className="flex items-center gap-1 truncate"><MapPin size={11} /> {job.location}</span>
              </div>

              <div className="flex flex-wrap gap-1.5 mt-auto pt-3 border-t border-border/40">
                {(job.skills || []).slice(0, 3).map((s) => (
                  <span key={s} className="job-pill bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20" title="IT/Tech Skill">{s}</span>
                ))}
                {(job.languages || []).slice(0, 2).map((s) => (
                  <span key={s} className="job-pill bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20" title="Language">{s}</span>
                ))}
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
