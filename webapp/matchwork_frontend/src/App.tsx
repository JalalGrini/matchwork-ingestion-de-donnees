import { useState, useEffect, useCallback } from 'react';
import { AnimatedCharactersLogin } from '@/components/ui/animated-characters-login-page';
import { Navbar } from '@/components/layout/Navbar';
import { DashboardPage } from '@/components/pages/DashboardPage';
import { JobsPage } from '@/components/pages/JobsPage';
import { RecommendationsPage } from '@/components/pages/RecommendationsPage';
import { SavedJobsPage } from '@/components/pages/SavedJobsPage';

export interface JobCard {
  id: number;
  title: string;
  company: string;
  location: string;
  description: string;
  skills: string[];
  languages?: string[];
  degree_level?: string;
  source?: string;
  matchScore?: number;
  isSaved?: boolean;
}

export interface UserProfile {
  user_id: number;
  full_name: string;
  email: string;
  degree_level?: string;
  preferred_city?: string;
  years_of_experience?: number;
  bio?: string;
  skills?: { skill_id: number; skill_name: string }[];
}

export type AppView = 'dashboard' | 'jobs' | 'recommendations' | 'saved';

const API_BASE = "http://localhost:8000";

function mapJob(job: any): JobCard {
  let rawSkills = job.matching_skills ?? job.skills ?? [];
  
  // If the backend returned the JSON_AGG as a raw string, parse it
  if (typeof rawSkills === 'string') {
    try {
      rawSkills = JSON.parse(rawSkills);
    } catch (e) {
      rawSkills = [];
    }
  }

  let itSkills: string[] = [];
  let langSkills: string[] = [];
  
  if (Array.isArray(rawSkills) && rawSkills.length > 0) {
    if (typeof rawSkills[0] === 'string') {
      itSkills = rawSkills; // Fallback for old endpoints
    } else {
      itSkills = rawSkills.filter((s: any) => s?.category === 'IT/AI').map((s: any) => s?.name).filter(Boolean);
      langSkills = rawSkills.filter((s: any) => s?.category === 'Language').map((s: any) => s?.name).filter(Boolean);
    }
  }

  return {
    id: job.posting_id ?? job.id,
    title: job.job_title ?? job.title ?? "Unknown",
    company: job.company_name ?? job.company ?? "Unknown",
    location: job.city_name ?? job.location ?? "Remote",
    description: job.job_description ?? job.description ?? "",
    skills: itSkills,
    languages: langSkills,
    degree_level: job.degree_level ?? null,
    source: job.source_name ?? job.source,
    matchScore: job.match_score,
    isSaved: job.is_saved_by_user ?? false,
  };
}

function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('matchwork_token'));
  const [user, setUser] = useState<UserProfile | null>(() => {
    const stored = localStorage.getItem('matchwork_user');
    return stored ? JSON.parse(stored) : null;
  });
  const [recommendations, setRecommendations] = useState<JobCard[]>([]);
  const [allJobs, setAllJobs] = useState<JobCard[]>([]);
  const [savedJobs, setSavedJobs] = useState<JobCard[]>([]);
  const [view, setView] = useState<AppView>('dashboard');
  const [loadingRecs, setLoadingRecs] = useState(false);
  const [loadingAllJobs, setLoadingAllJobs] = useState(false);

  // On mount / token change: fetch everything from DB
  useEffect(() => {
    if (token) {
      fetchRecommendations();
      fetchAllJobs();
      fetchSavedJobs(); // ← restores saved state from DB on refresh
    }
  }, [token]);

  const fetchRecommendations = useCallback(async () => {
    if (!token) return;
    setLoadingRecs(true);
    try {
      const res = await fetch(`${API_BASE}/api/jobs/recommendations?limit=200&min_score=0`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        console.error("Recommendations error:", res.status, await res.text());
        return;
      }
      const data = await res.json();
      const formatted = (data.recommendations || []).map(mapJob);
      setRecommendations(formatted);
    } catch (err) {
      console.error("fetchRecommendations:", err);
    } finally {
      setLoadingRecs(false);
    }
  }, [token]);

  const fetchAllJobs = useCallback(async () => {
    if (!token) return;
    setLoadingAllJobs(true);
    try {
      const res = await fetch(`${API_BASE}/api/jobs/all?limit=5000`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        console.error("All jobs error:", res.status, await res.text());
        return;
      }
      const data = await res.json();
      const formatted = (data.jobs || []).map(mapJob);
      setAllJobs(formatted);
    } catch (err) {
      console.error("fetchAllJobs:", err);
    } finally {
      setLoadingAllJobs(false);
    }
  }, [token]);

  // FIX: Load saved jobs from the database on every page load
  const fetchSavedJobs = useCallback(async () => {
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE}/api/jobs/saved`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const data = await res.json();
      const formatted = (data.saved_jobs || []).map(mapJob);
      setSavedJobs(formatted);
    } catch (err) {
      console.error("fetchSavedJobs:", err);
    }
  }, [token]);

  const handleLogin = async (email: string, pass: string) => {
    console.log("handleLogin called for", email);
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password: pass }),
      });
      console.log("login status:", res.status);
      if (!res.ok) throw new Error("Login failed: " + res.status);
      const data = await res.json();
      setToken(data.access_token);
      localStorage.setItem('matchwork_token', data.access_token);
      const profileRes = await fetch(`${API_BASE}/api/user/profile`, {
        headers: { Authorization: `Bearer ${data.access_token}` },
      });
      const profile = await profileRes.json();
      setUser(profile);
      localStorage.setItem('matchwork_user', JSON.stringify(profile));
    } catch (err) {
      console.error("handleLogin error:", err);
      alert("Authentication failed: " + err);
    }
  };

  const handleRegister = async (data: any) => {
    console.log("handleRegister called for", data.email);
    try {
      const res = await fetch(`${API_BASE}/api/auth/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: data.email,
          password: data.password,
          full_name: data.full_name,
          phone_number: data.phone,
        }),
      });
      console.log("signup status:", res.status);
      if (!res.ok) throw new Error("Registration failed: " + res.status);
      await handleLogin(data.email, data.password);
    } catch (err) {
      console.error("handleRegister error:", err);
      alert("Registration failed: " + err);
    }
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    setRecommendations([]);
    setAllJobs([]);
    setSavedJobs([]);
    localStorage.removeItem('matchwork_token');
    localStorage.removeItem('matchwork_user');
  };

  // Save a job: persist to DB AND update local state immediately
  const handleSaveJob = async (job: JobCard) => {
    try {
      const res = await fetch(`${API_BASE}/api/jobs/save`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ posting_id: job.id, is_saved: true }),
      });
      if (res.ok) {
        // Update local state so it's reflected instantly without needing a refresh
        setSavedJobs((prev) => {
          if (prev.some((j) => j.id === job.id)) return prev; // already saved
          return [{ ...job, isSaved: true }, ...prev];
        });
      } else {
        console.error("Save job failed:", res.status, await res.text());
      }
    } catch (err) {
      console.error("handleSaveJob error:", err);
    }
  };

  const handleUnsaveJob = async (job: JobCard) => {
    try {
      const res = await fetch(`${API_BASE}/api/jobs/save`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ posting_id: job.id, is_saved: false }),
      });
      if (res.ok) {
        setSavedJobs((prev) => prev.filter((j) => j.id !== job.id));
      }
    } catch (err) {
      console.error("handleUnsaveJob error:", err);
    }
  };

  const handleProfileUpdate = (updatedUser: UserProfile) => {
    setUser(updatedUser);
    localStorage.setItem('matchwork_user', JSON.stringify(updatedUser));
  };

  if (!token) {
    return <AnimatedCharactersLogin onLogin={handleLogin} onRegister={handleRegister} />;
  }

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <Navbar
        user={user}
        view={view}
        setView={setView}
        onLogout={handleLogout}
        onProfileUpdate={handleProfileUpdate}
      />
      <main className="flex-1 container mx-auto px-4 py-8 max-w-7xl">
        {view === 'dashboard' && (
          <DashboardPage
            user={user}
            jobs={recommendations}
            savedJobs={savedJobs}
            loadingJobs={loadingRecs}
            onNavigate={setView}
            onSaveJob={handleSaveJob}
            onRefresh={fetchRecommendations}
          />
        )}
        {view === 'jobs' && (
          <JobsPage
            jobs={allJobs}
            savedJobs={savedJobs}
            onSaveJob={handleSaveJob}
            onUnsaveJob={handleUnsaveJob}
            loading={loadingAllJobs}
          />
        )}
        {view === 'recommendations' && (
          <RecommendationsPage
            jobs={recommendations}
            savedJobs={savedJobs}
            onSaveJob={handleSaveJob}
            onSkip={() => {}}
            loading={loadingRecs}
          />
        )}
        {view === 'saved' && (
          <SavedJobsPage
            savedJobs={savedJobs}
            onUnsaveJob={handleUnsaveJob}
          />
        )}
      </main>
    </div>
  );
}

export default App;
