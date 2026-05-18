import { motion } from "framer-motion";
import { Sparkles, Briefcase, BookmarkCheck, TrendingUp, Zap, ArrowRight, RefreshCw, MapPin, Code, Target, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { TinderSwipe } from "@/components/ui/tinder-like-swipe";
import type { JobCard, UserProfile, AppView } from "@/App";

interface DashboardPageProps {
  user: UserProfile | null;
  jobs: JobCard[];
  savedJobs: JobCard[];
  loadingJobs: boolean;
  onNavigate: (v: AppView) => void;
  onSaveJob: (job: JobCard) => void;
  onRefresh: () => void;
}

const fadeUp = {
  hidden: { opacity: 0, y: 18 },
  show: (i: number) => ({ opacity: 1, y: 0, transition: { delay: i * 0.07, duration: 0.4, ease: "easeOut" as const } }),
};

export function DashboardPage({ user, jobs, savedJobs, loadingJobs, onNavigate, onSaveJob, onRefresh }: DashboardPageProps) {
  const topSkills = user?.skills?.slice(0, 5) || [];
  const topJobs = jobs.slice(0, 3);

  return (
    <div className="page-enter space-y-8">
      {/* Hero greeting */}
      <motion.div variants={fadeUp} custom={0} initial="hidden" animate="show">
        <h1 className="text-3xl md:text-4xl font-extrabold mb-1">
          Bonjour, <span className="gradient-text">{user?.full_name?.split(" ")[0] || "there"} 👋</span>
        </h1>
        <p className="text-muted-foreground text-base">Here's what's happening with your career today.</p>
      </motion.div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "AI Matches", value: jobs.length, icon: Sparkles, color: "from-blue-500 to-indigo-500", bg: "bg-blue-500/10", text: "text-blue-500" },
          { label: "Saved Jobs", value: savedJobs.length, icon: BookmarkCheck, color: "from-emerald-500 to-teal-500", bg: "bg-emerald-500/10", text: "text-emerald-500" },
          { label: "Skills", value: topSkills.length, icon: Code, color: "from-purple-500 to-pink-500", bg: "bg-purple-500/10", text: "text-purple-500" },
          { label: "Match Rate", value: jobs.length > 0 ? "94%" : "—", icon: Target, color: "from-orange-500 to-red-500", bg: "bg-orange-500/10", text: "text-orange-500" },
        ].map((stat, i) => (
          <motion.div key={stat.label} variants={fadeUp} custom={i + 1} initial="hidden" animate="show">
            <div className="stat-card group cursor-default">
              <div className={`inline-flex p-2.5 rounded-xl ${stat.bg} mb-3`}>
                <stat.icon size={20} className={stat.text} />
              </div>
              <div className={`text-3xl font-extrabold mb-0.5 text-transparent bg-clip-text bg-gradient-to-r ${stat.color}`}>
                {loadingJobs ? "—" : stat.value}
              </div>
              <div className="text-xs font-medium text-muted-foreground">{stat.label}</div>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Swipe section (spans 1 col on lg) */}
        <motion.div variants={fadeUp} custom={5} initial="hidden" animate="show" className="lg:col-span-1">
          <div className="rounded-2xl border border-border bg-card p-5 h-full flex flex-col">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-base flex items-center gap-2">
                <Zap size={16} className="text-yellow-500" /> Quick Swipe
              </h2>
              <Button variant="ghost" size="sm" onClick={onRefresh} className="text-xs text-muted-foreground h-7 px-2" disabled={loadingJobs}>
                <RefreshCw size={13} className={loadingJobs ? "animate-spin" : ""} />
              </Button>
            </div>
            {loadingJobs ? (
              <div className="flex-1 flex items-center justify-center">
                <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              </div>
            ) : jobs.length > 0 ? (
              <div className="flex-1 flex flex-col">
                <TinderSwipe
                  jobs={jobs.slice(0, 5)}
                  onSwipeRight={onSaveJob}
                  onSwipeLeft={() => {}}
                  onFinished={() => {}}
                />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => onNavigate("recommendations")}
                  className="mt-3 w-full text-xs"
                >
                  See all recommendations <ArrowRight size={13} className="ml-1" />
                </Button>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center gap-3 py-8">
                <Briefcase size={32} className="text-muted-foreground/30" />
                <p className="text-sm text-muted-foreground">Complete your profile to get AI job matches</p>
              </div>
            )}
          </div>
        </motion.div>

        {/* Right column */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {/* Top Matches */}
          <motion.div variants={fadeUp} custom={6} initial="hidden" animate="show">
            <div className="rounded-2xl border border-border bg-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-bold text-base flex items-center gap-2">
                  <TrendingUp size={16} className="text-blue-500" /> Top Matches for You
                </h2>
                <Button variant="ghost" size="sm" onClick={() => onNavigate("recommendations")} className="text-xs text-muted-foreground h-7">
                  See all <ChevronRight size={13} />
                </Button>
              </div>
              {loadingJobs ? (
                <div className="space-y-3">
                  {[1, 2, 3].map((i) => (
                    <div key={i} className="h-16 rounded-xl shimmer" />
                  ))}
                </div>
              ) : topJobs.length === 0 ? (
                <p className="text-sm text-muted-foreground text-center py-6">No recommendations yet. Update your profile!</p>
              ) : (
                <div className="space-y-3">
                  {topJobs.map((job, i) => (
                    <motion.div key={job.id} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.08 }}
                      className="flex items-center gap-4 p-3 rounded-xl border border-border/60 hover:border-primary/30 hover:bg-accent/40 transition-all duration-200 group"
                    >
                      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/20 to-indigo-500/20 flex items-center justify-center shrink-0 font-bold text-blue-500 text-sm">
                        {job.company?.charAt(0) || "?"}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-sm truncate">{job.title}</p>
                        <p className="text-xs text-muted-foreground flex items-center gap-1">
                          <MapPin size={10} /> {job.company} · {job.location}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {job.skills.slice(0, 1).map((s) => (
                          <span key={s} className="job-pill bg-blue-500/10 text-blue-500 hidden sm:block">{s}</span>
                        ))}
                        <Button size="sm" variant="ghost" onClick={() => onSaveJob(job)}
                          className="h-7 w-7 p-0 rounded-lg text-muted-foreground hover:text-emerald-500 hover:bg-emerald-500/10">
                          <BookmarkCheck size={14} />
                        </Button>
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}
            </div>
          </motion.div>

          {/* Skills + Quick Actions */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <motion.div variants={fadeUp} custom={7} initial="hidden" animate="show">
              <div className="rounded-2xl border border-border bg-card p-5 h-full">
                <h2 className="font-bold text-sm mb-3 flex items-center gap-2"><Code size={14} className="text-purple-500" /> Your Skills</h2>
                {topSkills.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {topSkills.map((s) => (
                      <span key={s.skill_id} className="job-pill bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">{s.skill_name}</span>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">Add skills to your profile to improve matches.</p>
                )}
              </div>
            </motion.div>

            <motion.div variants={fadeUp} custom={8} initial="hidden" animate="show">
              <div className="rounded-2xl border border-border bg-card p-5 h-full">
                <h2 className="font-bold text-sm mb-3 flex items-center gap-2"><Zap size={14} className="text-yellow-500" /> Quick Actions</h2>
                <div className="space-y-2">
                  {[
                    { label: "Browse all jobs", action: () => onNavigate("jobs"), icon: Briefcase },
                    { label: "View recommendations", action: () => onNavigate("recommendations"), icon: Sparkles },
                  ].map((item) => (
                    <button key={item.label} onClick={item.action}
                      className="w-full flex items-center gap-2.5 text-left px-3 py-2 rounded-lg text-sm text-muted-foreground hover:text-foreground hover:bg-accent transition-all duration-200 group"
                    >
                      <item.icon size={14} className="text-primary" />
                      {item.label}
                      <ChevronRight size={13} className="ml-auto opacity-0 group-hover:opacity-100 transition-opacity" />
                    </button>
                  ))}
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </div>

      {/* Saved jobs preview */}
      {savedJobs.length > 0 && (
        <motion.div variants={fadeUp} custom={9} initial="hidden" animate="show">
          <div className="rounded-2xl border border-border bg-card p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-base flex items-center gap-2">
                <BookmarkCheck size={16} className="text-emerald-500" /> Saved Jobs ({savedJobs.length})
              </h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {savedJobs.slice(0, 3).map((job) => (
                <div key={job.id} className="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/20">
                  <p className="font-semibold text-sm truncate">{job.title}</p>
                  <p className="text-xs text-muted-foreground mt-0.5">{job.company}</p>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
}
