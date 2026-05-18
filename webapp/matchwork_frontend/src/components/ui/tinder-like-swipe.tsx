import { useState } from "react";
import { motion, useMotionValue, useTransform, AnimatePresence } from "framer-motion";
import { Check, X, Building2, MapPin, Briefcase } from "lucide-react";

export interface JobCard {
  id: number;
  title: string;
  company: string;
  location: string;
  description: string;
  skills: string[];
  languages?: string[];
}

interface TinderSwipeProps {
  jobs: JobCard[];
  onSwipeRight: (job: JobCard) => void;
  onSwipeLeft: (job: JobCard) => void;
  onFinished: () => void;
}

export function TinderSwipe({ jobs, onSwipeRight, onSwipeLeft, onFinished }: TinderSwipeProps) {
  const [cards, setCards] = useState<JobCard[]>(jobs);
  const activeIndex = cards.length - 1;

  const removeCard = (id: number) => {
    setCards((prev) => prev.filter((card) => card.id !== id));
    if (cards.length === 1) {
      onFinished();
    }
  };

  if (cards.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-[500px] w-full max-w-sm mx-auto text-center">
        <h3 className="text-2xl font-bold mb-2">No more jobs</h3>
        <p className="text-muted-foreground">Check back later for more recommendations!</p>
      </div>
    );
  }

  return (
    <div className="relative w-full max-w-sm h-[600px] mx-auto perspective-1000">
      <AnimatePresence>
        {cards.map((job, index) => {
          // Only render the top 5 cards to prevent DOM bloat and visual clutter
          if (index < activeIndex - 4) return null;
          
          const isTop = index === activeIndex;
          // Calculate a relative index for styling (0 is top, 1 is next, etc)
          const relativeIndex = activeIndex - index;
          
          return (
            <SwipeableCard
              key={job.id}
              job={job}
              isTop={isTop}
              relativeIndex={relativeIndex}
              onSwipeRight={() => {
                onSwipeRight(job);
                removeCard(job.id);
              }}
              onSwipeLeft={() => {
                onSwipeLeft(job);
                removeCard(job.id);
              }}
            />
          );
        })}
      </AnimatePresence>
    </div>
  );
}

function SwipeableCard({ job, isTop, relativeIndex, onSwipeRight, onSwipeLeft }: {
  job: JobCard;
  isTop: boolean;
  relativeIndex: number;
  onSwipeRight: () => void;
  onSwipeLeft: () => void;
}) {
  const x = useMotionValue(0);
  const rotate = useTransform(x, [-200, 200], [-15, 15]);
  const opacity = useTransform(x, [-200, -100, 0, 100, 200], [0, 1, 1, 1, 0]);

  const swipeRightOpacity = useTransform(x, [0, 100], [0, 1]);
  const swipeLeftOpacity = useTransform(x, [0, -100], [0, 1]);

  const handleDragEnd = (_event: any, info: any) => {
    if (info.offset.x > 100) {
      onSwipeRight();
    } else if (info.offset.x < -100) {
      onSwipeLeft();
    }
  };

  return (
    <motion.div
      style={{
        x: isTop ? x : 0,
        rotate: isTop ? rotate : 0,
        opacity: isTop ? opacity : 1,
        zIndex: 100 - relativeIndex,
        scale: isTop ? 1 : 1 - (relativeIndex * 0.05),
        y: isTop ? 0 : relativeIndex * 12,
      }}
      drag={isTop ? "x" : false}
      dragConstraints={{ left: 0, right: 0 }}
      onDragEnd={handleDragEnd}
      className="absolute top-0 left-0 w-full h-[500px] bg-background border border-border rounded-2xl shadow-xl flex flex-col overflow-hidden cursor-grab active:cursor-grabbing"
    >
      <div className="absolute top-8 left-8 z-10 pointer-events-none">
        <motion.div style={{ opacity: swipeRightOpacity }} className="text-4xl font-black text-green-500 border-4 border-green-500 rounded-md px-2 py-1 rotate-[-15deg]">
          SAVE
        </motion.div>
      </div>
      <div className="absolute top-8 right-8 z-10 pointer-events-none">
        <motion.div style={{ opacity: swipeLeftOpacity }} className="text-4xl font-black text-red-500 border-4 border-red-500 rounded-md px-2 py-1 rotate-[15deg]">
          NOPE
        </motion.div>
      </div>

      <div className="p-6 flex-1 flex flex-col gap-4">
        <div>
          <h2 className="text-2xl font-bold leading-tight mb-2">{job.title}</h2>
          <div className="flex items-center text-muted-foreground text-sm gap-2 mb-1">
            <Building2 size={16} />
            <span>{job.company}</span>
          </div>
          <div className="flex items-center text-muted-foreground text-sm gap-2">
            <MapPin size={16} />
            <span>{job.location}</span>
          </div>
        </div>

        <div className="bg-secondary/50 p-4 rounded-xl flex-1 overflow-hidden relative">
          <h4 className="font-semibold mb-2 flex items-center gap-2"><Briefcase size={16} /> Description</h4>
          <p className="text-sm text-muted-foreground leading-relaxed line-clamp-6">
            {job.description}
          </p>
          <div className="absolute bottom-0 left-0 w-full h-12 bg-gradient-to-t from-secondary/50 to-transparent pointer-events-none" />
        </div>

        <div className="flex flex-wrap gap-2 mt-auto">
          {(job.skills || []).slice(0, 3).map((skill: string, idx: number) => (
            <span key={idx} className="bg-primary/10 text-primary px-3 py-1 rounded-full text-xs font-medium" title="IT/Tech Skill">
              {skill}
            </span>
          ))}
          {(job.languages || []).slice(0, 2).map((skill: string, idx: number) => (
            <span key={idx} className="bg-purple-500/10 text-purple-600 px-3 py-1 rounded-full text-xs font-medium" title="Language">
              {skill}
            </span>
          ))}
        </div>
      </div>

      {isTop && (
        <div className="flex items-center justify-center gap-6 p-4 border-t border-border/50">
          <button
            onClick={() => onSwipeLeft()}
            className="w-16 h-16 rounded-full bg-background border-2 border-red-500/20 text-red-500 flex items-center justify-center shadow-sm hover:bg-red-50 transition-colors"
          >
            <X size={32} />
          </button>
          <button
            onClick={() => onSwipeRight()}
            className="w-16 h-16 rounded-full bg-background border-2 border-green-500/20 text-green-500 flex items-center justify-center shadow-sm hover:bg-green-50 transition-colors"
          >
            <Check size={32} />
          </button>
        </div>
      )}
    </motion.div>
  );
}
