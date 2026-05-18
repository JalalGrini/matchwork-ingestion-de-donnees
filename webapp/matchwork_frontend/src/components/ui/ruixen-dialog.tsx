"use client";

import { useCharacterLimit } from "@/hooks/use-character-limit";
import { useImageUpload } from "@/hooks/use-image-upload";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogFooter,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { ImagePlus, User, Check } from "lucide-react";
import { useId, useState, useEffect } from "react";
import type { UserProfile } from "@/App";

interface Dialog01Props {
  user?: UserProfile | null;
  onProfileUpdate?: (updatedUser: UserProfile) => void;
}

export default function Dialog01({ user, onProfileUpdate }: Dialog01Props) {
  const id = useId();
  const maxLength = 180;
  const { value, characterCount, handleChange, maxLength: limit } = useCharacterLimit({
    maxLength,
    initialValue: user?.bio || "",
  });

  const [availableSkills, setAvailableSkills] = useState<{skill_id: number, skill_name: string, skill_category: string}[]>([]);
  const [selectedSkillIds, setSelectedSkillIds] = useState<Set<number>>(new Set());
  const [itSearch, setItSearch] = useState("");
  const [langSearch, setLangSearch] = useState("");

  // Load user's current skills
  useEffect(() => {
    if (user?.skills) {
      setSelectedSkillIds(new Set(user.skills.map(s => s.skill_id)));
    }
  }, [user]);

  // Fetch all available skills
  useEffect(() => {
    fetch("http://localhost:8000/api/skills?limit=200")
      .then(res => res.json())
      .then(data => {
        if (data.skills) setAvailableSkills(data.skills);
      })
      .catch(console.error);
  }, []);

  const toggleSkill = (id: number) => {
    const next = new Set(selectedSkillIds);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setSelectedSkillIds(next);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const token = localStorage.getItem("matchwork_token");
    if (!token) return;

    // Grab values directly from the DOM to keep it simple
    const fullName = (document.getElementById(`${id}-name`) as HTMLInputElement)?.value;
    const city = (document.getElementById(`${id}-city`) as HTMLInputElement)?.value;
    const degree = (document.getElementById(`${id}-degree`) as HTMLSelectElement)?.value;
    const exp = parseInt((document.getElementById(`${id}-exp`) as HTMLInputElement)?.value || "0");

    try {
      const res = await fetch("http://localhost:8000/api/user/profile", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          full_name: fullName,
          preferred_city: city,
          degree_level: degree || null,
          years_of_experience: exp,
          bio: value,
          skill_ids: Array.from(selectedSkillIds)
        })
      });

      if (res.ok) {
        const updatedUser = await res.json();
        if (onProfileUpdate) onProfileUpdate(updatedUser);
      }
    } catch (err) {
      console.error("Failed to update profile:", err);
    }
  };

  const { previewUrl, fileInputRef, handleThumbnailClick, handleFileChange } = useImageUpload();
  const initials = user?.full_name?.split(" ").map((n) => n[0]).join("").slice(0, 2).toUpperCase() || "U";

  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" className="rounded-xl gap-2 h-9">
          <User size={14} />
          <span className="hidden sm:inline">Profile</span>
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-xl p-0 overflow-hidden rounded-2xl border border-border">
        {/* Banner */}
        <div className="px-6 py-4 h-32" style={{ background: "linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%)" }} />

        {/* Avatar */}
        <div className="-mt-14 flex justify-center">
          <div className="relative">
            <Avatar className="h-24 w-24 border-4 border-background shadow-lg rounded-full">
              <AvatarImage src={previewUrl || undefined} alt="Profile" />
              <AvatarFallback className="bg-gradient-to-br from-blue-500 to-indigo-600 text-white text-2xl font-bold">{initials}</AvatarFallback>
            </Avatar>
            <button
              onClick={handleThumbnailClick}
              className="absolute bottom-0 right-0 flex h-8 w-8 items-center justify-center rounded-full bg-black/60 text-white hover:bg-black/80 transition-colors"
              aria-label="Change profile picture"
            >
              <ImagePlus size={14} />
            </button>
            <input type="file" ref={fileInputRef} onChange={handleFileChange} className="hidden" accept="image/*" />
          </div>
        </div>

        {/* Name + role display */}
        <div className="text-center -mt-1 px-6">
          <p className="font-bold text-lg">{user?.full_name || "Your Name"}</p>
          <p className="text-sm text-muted-foreground">{user?.email || ""}</p>
          {user?.degree_level && (
            <p className="text-xs text-muted-foreground mt-0.5">{user.degree_level} · {user.years_of_experience ?? 0} yrs exp · {user.preferred_city || "Location"}</p>
          )}
        </div>

        {/* Form */}
        <div className="max-h-[45vh] overflow-y-auto px-6 py-4 space-y-4">
          <form id={`profile-form-${id}`} onSubmit={handleSave} className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 space-y-1.5">
                <Label htmlFor={`${id}-name`}>Full Name</Label>
                <Input id={`${id}-name`} placeholder="Your full name" defaultValue={user?.full_name || ""} />
              </div>
              <div className="flex-1 space-y-1.5">
                <Label htmlFor={`${id}-city`}>Preferred City</Label>
                <Input id={`${id}-city`} placeholder="Casablanca" defaultValue={user?.preferred_city || ""} />
              </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 space-y-1.5">
                <Label htmlFor={`${id}-degree`}>Degree Level</Label>
                <select
                  id={`${id}-degree`}
                  defaultValue={user?.degree_level || ""}
                  className="w-full h-9 rounded-lg border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
                >
                  <option value="">Select…</option>
                  {["Bac", "Bac+2", "Bac+3", "Bac+5", "Doctorat", "Autre"].map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div className="flex-1 space-y-1.5">
                <Label htmlFor={`${id}-exp`}>Years of Experience</Label>
                <Input id={`${id}-exp`} type="number" min={0} max={40} defaultValue={user?.years_of_experience ?? 0} />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor={`${id}-bio`}>About</Label>
              <Textarea
                id={`${id}-bio`}
                placeholder="Tell us a little about yourself…"
                value={value}
                onChange={handleChange}
                maxLength={limit}
                className="resize-none"
              />
              <p className="text-xs text-muted-foreground text-right">{limit - characterCount} chars left</p>
            </div>

            <div className="space-y-4 border-t border-border/40 pt-4 mt-2">
              <Label className="text-base font-bold">Your IT & Tech Skills</Label>
              {availableSkills.filter(s => selectedSkillIds.has(s.skill_id) && s.skill_category === 'IT/AI').length === 0 ? (
                <p className="text-sm text-muted-foreground italic mb-4">No IT skills selected yet.</p>
              ) : (
                <div className="flex flex-wrap gap-2 mb-4">
                  {availableSkills.filter(s => selectedSkillIds.has(s.skill_id) && s.skill_category === 'IT/AI').map((skill) => (
                    <button
                      key={skill.skill_id}
                      type="button"
                      onClick={() => toggleSkill(skill.skill_id)}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-500 text-emerald-950 shadow-sm hover:bg-emerald-600 transition-all"
                    >
                      {skill.skill_name}
                      <Check size={12} />
                    </button>
                  ))}
                </div>
              )}

              <Label className="text-base font-bold">Your Languages</Label>
              {availableSkills.filter(s => selectedSkillIds.has(s.skill_id) && s.skill_category === 'Language').length === 0 ? (
                <p className="text-sm text-muted-foreground italic mb-4">No languages selected yet.</p>
              ) : (
                <div className="flex flex-wrap gap-2 mb-4">
                  {availableSkills.filter(s => selectedSkillIds.has(s.skill_id) && s.skill_category === 'Language').map((skill) => (
                    <button
                      key={skill.skill_id}
                      type="button"
                      onClick={() => toggleSkill(skill.skill_id)}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-purple-500 text-purple-950 shadow-sm hover:bg-purple-600 transition-all"
                    >
                      {skill.skill_name}
                      <Check size={12} />
                    </button>
                  ))}
                </div>
              )}

              <Label className="text-base font-bold block mt-6">Add IT & Tech Skills</Label>
              <Input 
                placeholder="Search IT skills..." 
                value={itSearch} 
                onChange={e => setItSearch(e.target.value)} 
                className="mb-2 h-8 text-xs"
              />
              <div className="flex flex-wrap gap-2 max-h-40 overflow-y-auto p-3 bg-secondary/30 rounded-xl border border-border">
                {availableSkills
                  .filter(s => s.skill_category === 'IT/AI' && !selectedSkillIds.has(s.skill_id) && s.skill_name.toLowerCase().includes(itSearch.toLowerCase()))
                  .map((skill) => (
                  <button
                    key={skill.skill_id}
                    type="button"
                    onClick={() => toggleSkill(skill.skill_id)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-background text-muted-foreground hover:bg-secondary border border-border transition-all"
                  >
                    {skill.skill_name}
                  </button>
                ))}
              </div>

              <Label className="text-base font-bold block mt-4">Add Languages</Label>
              <Input 
                placeholder="Search languages..." 
                value={langSearch} 
                onChange={e => setLangSearch(e.target.value)} 
                className="mb-2 h-8 text-xs"
              />
              <div className="flex flex-wrap gap-2 max-h-40 overflow-y-auto p-3 bg-secondary/30 rounded-xl border border-border">
                {availableSkills
                  .filter(s => s.skill_category === 'Language' && !selectedSkillIds.has(s.skill_id) && s.skill_name.toLowerCase().includes(langSearch.toLowerCase()))
                  .map((skill) => (
                  <button
                    key={skill.skill_id}
                    type="button"
                    onClick={() => toggleSkill(skill.skill_id)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-background text-muted-foreground hover:bg-secondary border border-border transition-all"
                  >
                    {skill.skill_name}
                  </button>
                ))}
              </div>
              
              <p className="text-xs text-muted-foreground pt-2">Select all skills that apply to get better AI matches.</p>
            </div>
          </form>
        </div>

        <DialogFooter className="border-t border-border px-6 py-4 bg-background rounded-b-2xl">
          <DialogClose asChild>
            <Button variant="outline" className="rounded-xl">Cancel</Button>
          </DialogClose>
          <DialogClose asChild>
            <Button type="submit" form={`profile-form-${id}`} className="rounded-xl">Save Changes</Button>
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
