"use client";

import React, { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Eye, EyeOff, ArrowRight, Briefcase, Code, Sparkles, Target } from "lucide-react";
import { cn } from "@/lib/utils";

// --- Neon Map Component ---
const DotMap = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  const routes = [
    { start: { x: 100, y: 150, delay: 0 }, end: { x: 200, y: 80, delay: 2 }, color: "#3b82f6" },
    { start: { x: 200, y: 80, delay: 2 }, end: { x: 260, y: 120, delay: 4 }, color: "#6366f1" },
    { start: { x: 50, y: 50, delay: 1 }, end: { x: 150, y: 180, delay: 3 }, color: "#8b5cf6" },
    { start: { x: 280, y: 60, delay: 0.5 }, end: { x: 180, y: 180, delay: 2.5 }, color: "#ec4899" },
    { start: { x: 300, y: 250, delay: 1.5 }, end: { x: 100, y: 300, delay: 3.5 }, color: "#3b82f6" },
  ];

  const generateDots = (width: number, height: number) => {
    const dots = [];
    const gap = 15;
    for (let x = 0; x < width; x += gap) {
      for (let y = 0; y < height; y += gap) {
        if (Math.random() > 0.4) {
          dots.push({ x, y, radius: 1, opacity: Math.random() * 0.3 + 0.05 });
        }
      }
    }
    return dots;
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const resizeObserver = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect;
      setDimensions({ width, height });
      canvas.width = width;
      canvas.height = height;
    });
    resizeObserver.observe(canvas.parentElement as Element);
    return () => resizeObserver.disconnect();
  }, []);

  useEffect(() => {
    if (!dimensions.width || !dimensions.height) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dots = generateDots(dimensions.width, dimensions.height);
    let animationFrameId: number;
    let startTime = Date.now();

    function drawDots() {
      ctx!.clearRect(0, 0, dimensions.width, dimensions.height);
      dots.forEach(dot => {
        ctx!.beginPath();
        ctx!.arc(dot.x, dot.y, dot.radius, 0, Math.PI * 2);
        ctx!.fillStyle = `rgba(255, 255, 255, ${dot.opacity})`;
        ctx!.fill();
      });
    }

    function drawRoutes() {
      const currentTime = (Date.now() - startTime) / 1000;
      routes.forEach(route => {
        const elapsed = currentTime - route.start.delay;
        if (elapsed <= 0) return;
        const duration = 3;
        const progress = Math.min(elapsed / duration, 1);
        const x = route.start.x + (route.end.x - route.start.x) * progress;
        const y = route.start.y + (route.end.y - route.start.y) * progress;
        
        ctx!.beginPath();
        ctx!.moveTo(route.start.x, route.start.y);
        ctx!.lineTo(x, y);
        ctx!.strokeStyle = route.color;
        ctx!.lineWidth = 1.5;
        ctx!.stroke();
        
        ctx!.beginPath();
        ctx!.arc(x, y, 3, 0, Math.PI * 2);
        ctx!.fillStyle = "#60a5fa";
        ctx!.fill();
        
        ctx!.beginPath();
        ctx!.arc(x, y, 8, 0, Math.PI * 2);
        ctx!.fillStyle = "rgba(96, 165, 250, 0.3)";
        ctx!.fill();
      });
    }
    
    function animate() {
      drawDots();
      drawRoutes();
      if ((Date.now() - startTime) / 1000 > 10) startTime = Date.now();
      animationFrameId = requestAnimationFrame(animate);
    }
    animate();
    return () => cancelAnimationFrame(animationFrameId);
  }, [dimensions]);

  return (
    <div className="absolute inset-0 w-full h-full opacity-60">
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" />
    </div>
  );
};

// --- Character Components ---
const Pupil = ({ size = 12, maxDistance = 5, pupilColor = "black", forceLookX, forceLookY }: any) => {
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const pupilRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => setMousePos({ x: e.clientX, y: e.clientY });
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  let posX = 0, posY = 0;
  if (forceLookX !== undefined && forceLookY !== undefined) {
    posX = forceLookX; posY = forceLookY;
  } else if (pupilRef.current) {
    const rect = pupilRef.current.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    const deltaX = mousePos.x - centerX;
    const deltaY = mousePos.y - centerY;
    const distance = Math.min(Math.sqrt(deltaX ** 2 + deltaY ** 2), maxDistance);
    const angle = Math.atan2(deltaY, deltaX);
    posX = Math.cos(angle) * distance;
    posY = Math.sin(angle) * distance;
  }

  return (
    <motion.div
      ref={pupilRef}
      animate={{ x: posX, y: posY }}
      transition={{ type: "spring", stiffness: 200, damping: 20 }}
      className="rounded-full"
      style={{ width: size, height: size, backgroundColor: pupilColor }}
    />
  );
};

const EyeBall = ({ size = 48, pupilSize = 16, isBlinking = false, forceLookX, forceLookY }: any) => {
  return (
    <motion.div
      animate={{ height: isBlinking ? 2 : size }}
      transition={{ duration: 0.1 }}
      className="rounded-full flex items-center justify-center overflow-hidden bg-white"
      style={{ width: size }}
    >
      {!isBlinking && <Pupil size={pupilSize} maxDistance={size/2 - pupilSize/2 - 2} forceLookX={forceLookX} forceLookY={forceLookY} />}
    </motion.div>
  );
};

const AnimatedSide = ({ password, showPassword, isTyping }: any) => {
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const [isPurpleBlinking, setIsPurpleBlinking] = useState(false);
  const [isBlackBlinking, setIsBlackBlinking] = useState(false);
  
  const purpleRef = useRef<HTMLDivElement>(null);
  const blackRef = useRef<HTMLDivElement>(null);
  const orangeRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => setMousePos({ x: e.clientX, y: e.clientY });
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      setIsPurpleBlinking(true); setTimeout(() => setIsPurpleBlinking(false), 150);
    }, Math.random() * 4000 + 3000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      setIsBlackBlinking(true); setTimeout(() => setIsBlackBlinking(false), 150);
    }, Math.random() * 4000 + 3000);
    return () => clearInterval(interval);
  }, []);

  const calcSkew = (ref: any) => {
    if (!ref.current) return 0;
    const rect = ref.current.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    return Math.max(-6, Math.min(6, -(mousePos.x - centerX) / 120));
  };

  const purpleSkew = calcSkew(purpleRef);
  const blackSkew = calcSkew(blackRef);
  const orangeSkew = calcSkew(orangeRef);

  const isLookingDown = password.length > 0 && showPassword;
  const isTypingMode = isTyping || (password.length > 0 && !showPassword);

  return (
    <div className="absolute inset-0 bg-gradient-to-br from-[#0c0e1a] to-[#121422] overflow-hidden flex flex-col items-center justify-end">
      <DotMap />
      
      {/* Dynamic Job Keywords */}
      <motion.div animate={{ y: [0, -12, 0] }} transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-20 left-8 bg-blue-500/10 border border-blue-500/30 text-blue-400 px-4 py-2 rounded-xl flex items-center gap-2 backdrop-blur-md shadow-[0_0_15px_rgba(59,130,246,0.15)] z-10"
      >
        <Code size={16} /> <span className="font-semibold tracking-wide text-xs">Senior Python / Django</span>
      </motion.div>

      <motion.div animate={{ y: [0, 12, 0] }} transition={{ duration: 5, repeat: Infinity, ease: "easeInOut", delay: 1.5 }}
        className="absolute top-40 right-8 bg-indigo-500/10 border border-indigo-500/30 text-indigo-400 px-4 py-2 rounded-xl flex items-center gap-2 backdrop-blur-md shadow-[0_0_15px_rgba(99,102,241,0.15)] z-10"
      >
        <Target size={16} /> <span className="font-semibold tracking-wide text-xs">Data Science Lead</span>
      </motion.div>

      <motion.div animate={{ y: [0, -10, 0] }} transition={{ duration: 4.5, repeat: Infinity, ease: "easeInOut", delay: 0.5 }}
        className="absolute bottom-52 left-10 bg-pink-500/10 border border-pink-500/30 text-pink-400 px-4 py-2 rounded-xl flex items-center gap-2 backdrop-blur-md shadow-[0_0_15px_rgba(236,72,153,0.15)] z-10"
      >
        <Sparkles size={16} /> <span className="font-semibold tracking-wide text-xs">98% AI Match</span>
      </motion.div>

      <motion.div animate={{ y: [0, 10, 0] }} transition={{ duration: 3.5, repeat: Infinity, ease: "easeInOut", delay: 2 }}
        className="absolute bottom-36 right-10 bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 px-4 py-2 rounded-xl flex items-center gap-2 backdrop-blur-md shadow-[0_0_15px_rgba(16,185,129,0.15)] z-10"
      >
        <Briefcase size={16} /> <span className="font-semibold tracking-wide text-xs">Remote Global</span>
      </motion.div>

      <div className="relative w-full h-[380px] flex items-end justify-center z-20">
        {/* Purple Character (Wider + Corporate Tie) */}
        <motion.div ref={purpleRef}
          animate={{ 
            height: isTypingMode ? 350 : 310,
            skewX: isLookingDown ? 0 : isTypingMode ? purpleSkew - 8 : purpleSkew,
            x: isTypingMode ? 30 : 0
          }}
          transition={{ type: "spring", stiffness: 90, damping: 15 }}
          className="absolute bottom-0 left-[20%] w-[190px] bg-gradient-to-t from-[#4f2db8] to-[#6C3FF5] rounded-t-3xl shadow-xl origin-bottom"
        >
          {/* Eyes */}
          <motion.div 
            animate={{ y: isLookingDown ? 30 : isTypingMode ? 50 : 35, x: isLookingDown ? 25 : isTypingMode ? 45 : 45 }}
            transition={{ type: "spring", stiffness: 120, damping: 15 }}
            className="absolute flex gap-8"
          >
            <EyeBall size={22} pupilSize={9} isBlinking={isPurpleBlinking} forceLookX={isLookingDown ? -5 : undefined} forceLookY={isLookingDown ? 5 : undefined} />
            <EyeBall size={22} pupilSize={9} isBlinking={isPurpleBlinking} forceLookX={isLookingDown ? -5 : undefined} forceLookY={isLookingDown ? 5 : undefined} />
          </motion.div>

          {/* Business Tie */}
          <div className="absolute top-[90px] left-[calc(50%-12px)] w-6 h-24 flex flex-col items-center pointer-events-none">
            {/* White Shirt Collar */}
            <div className="w-12 h-4 flex justify-between relative z-10">
              <div className="w-5 h-4 bg-white rotate-45 origin-top-left rounded-sm shadow-sm" />
              <div className="w-5 h-4 bg-white -rotate-45 origin-top-right rounded-sm shadow-sm" />
            </div>
            {/* Red Tie Knot */}
            <div className="w-4 h-3 bg-red-500 rounded-sm -mt-2 relative z-20 shadow-sm" />
            {/* Red Tie Body */}
            <div className="w-5 h-16 bg-red-500 rounded-b-md shadow-md mt-0.5 relative z-20" />
            <div className="w-0 h-0 border-l-[10px] border-l-transparent border-r-[10px] border-r-transparent border-t-[12px] border-t-red-500 relative z-20" />
          </div>
        </motion.div>

        {/* Black Character (Wider + Pocket & Pen) */}
        <motion.div ref={blackRef}
          animate={{ 
            skewX: isLookingDown ? 0 : isTypingMode ? blackSkew * 1.5 + 5 : blackSkew * 1.5,
            x: isTypingMode ? 10 : 0
          }}
          transition={{ type: "spring", stiffness: 100, damping: 15 }}
          className="absolute bottom-0 left-[53%] w-[130px] h-[240px] bg-gradient-to-t from-[#1a1a1a] to-[#2D2D2D] rounded-t-2xl shadow-xl origin-bottom border-t border-gray-700"
        >
          {/* Eyes */}
          <motion.div 
            animate={{ y: isLookingDown ? 20 : isTypingMode ? 10 : 25, x: isLookingDown ? 10 : isTypingMode ? 25 : 25 }}
            transition={{ type: "spring", stiffness: 120, damping: 15 }}
            className="absolute flex gap-6"
          >
            <EyeBall size={18} pupilSize={7} isBlinking={isBlackBlinking} forceLookX={isLookingDown ? -4 : undefined} forceLookY={isLookingDown ? 4 : undefined} />
            <EyeBall size={18} pupilSize={7} isBlinking={isBlackBlinking} forceLookX={isLookingDown ? -4 : undefined} forceLookY={isLookingDown ? 4 : undefined} />
          </motion.div>

          {/* Suit Pocket & Pen */}
          <div className="absolute top-[85px] left-[20px] w-9 h-11 border border-gray-600/30 rounded-b-md bg-[#242424]/60 flex items-start justify-center pt-1 pointer-events-none">
            {/* Pen Clip */}
            <div className="w-2 h-7 bg-blue-500 rounded-full relative shadow-md">
              <div className="w-1.5 h-1.5 bg-silver rounded-full absolute top-1 left-[1px]" />
            </div>
          </div>
        </motion.div>

        {/* Orange Character (Wider) */}
        <motion.div ref={orangeRef}
          animate={{ skewX: orangeSkew }}
          transition={{ type: "spring", stiffness: 80, damping: 15 }}
          className="absolute bottom-0 left-[5%] w-[210px] h-[140px] bg-gradient-to-t from-[#cc7247] to-[#FF9B6B] rounded-t-[100px] shadow-xl origin-bottom"
        >
          <div className="absolute top-[65px] left-[75px] flex gap-8">
            <Pupil size={14} pupilColor="#1a1a1a" forceLookX={isLookingDown ? 4 : undefined} forceLookY={isLookingDown ? -2 : undefined} />
            <Pupil size={14} pupilColor="#1a1a1a" forceLookX={isLookingDown ? 4 : undefined} forceLookY={isLookingDown ? -2 : undefined} />
          </div>
        </motion.div>
      </div>
    </div>
  );
};

// --- Reusable Input Component (DECLARED OUTSIDE to prevent focus loss) ---
const NeonInput = ({ id, label, type, value, setter, placeholder, isFocused, setIsFocused, isPass = false, showPassword, setShowPassword, setIsTyping }: any) => {
  return (
    <div className="mb-4 relative group">
      <label htmlFor={id} className={cn("block text-xs font-bold uppercase tracking-wider mb-1 transition-colors duration-300", isFocused ? "text-blue-400" : "text-gray-400")}>
        {label} <span className="text-blue-500">*</span>
      </label>
      <div className="relative">
        <Input
          id={id}
          type={isPass ? (showPassword ? "text" : "password") : type}
          value={value}
          onChange={(e) => setter(e.target.value)}
          placeholder={placeholder}
          required
          onFocus={() => { setIsFocused(true); if (isPass) setIsTyping(true); }}
          onBlur={() => { setIsFocused(false); if (isPass) setIsTyping(false); }}
          className="bg-[#10121d]/85 border-[#2a2d3a] placeholder:text-gray-600 text-white w-full h-11 px-4 rounded-xl transition-all duration-300 focus:border-blue-500 focus:ring-1 focus:ring-blue-500/50 hover:border-[#3a3d4a] shadow-[inset_0_2px_4px_rgba(0,0,0,0.2)] text-sm"
        />
        {isPass && (
          <button
            type="button"
            className="absolute inset-y-0 right-0 flex items-center pr-4 text-gray-500 hover:text-blue-400 transition-colors"
            onClick={() => setShowPassword(!showPassword)}
          >
            {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        )}
      </div>
    </div>
  );
};

// --- Reusable Button Component (DECLARED OUTSIDE) ---
const NeonButton = ({ children, onClick }: any) => {
  const [isHovered, setIsHovered] = useState(false);
  return (
    <motion.div onHoverStart={() => setIsHovered(true)} onHoverEnd={() => setIsHovered(false)} className="pt-2">
      <Button 
        type="submit" 
        onClick={onClick}
        className={cn(
          "w-full bg-gradient-to-r relative overflow-hidden from-blue-600 to-indigo-600 text-white h-11 rounded-xl text-sm font-bold transition-all duration-300 border border-blue-500/20",
          isHovered ? "shadow-[0_0_20px_rgba(59,130,246,0.4)] border-blue-400/50 scale-[1.01]" : "shadow-lg"
        )}
      >
        <span className="flex items-center justify-center z-10 relative">
          {children}
        </span>
        <AnimatePresence>
          {isHovered && (
            <motion.span
              initial={{ left: "-100%" }}
              animate={{ left: "100%" }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.8, ease: "easeInOut" }}
              className="absolute top-0 bottom-0 w-24 bg-gradient-to-r from-transparent via-white/30 to-transparent skew-x-12 z-0"
            />
          )}
        </AnimatePresence>
      </Button>
    </motion.div>
  );
};

// --- Main Component ---
export function AnimatedCharactersLogin({ onLogin, onRegister }: { onLogin: (e: string, p: string) => void, onRegister: (d: any) => void }) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isTyping, setIsTyping] = useState(false);

  // States to keep track of focused inputs safely
  const [focusedId, setFocusedId] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    console.log("Submit button clicked! isLogin =", isLogin);
    if (isLogin) {
      console.log("Executing onLogin inside handleSubmit with:", email, password);
      onLogin(email, password);
    } else {
      console.log("Executing onRegister inside handleSubmit with:", { email, password, name, phone });
      onRegister({ email, password, full_name: name, phone });
    }
  };

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-[#05060f] p-4 overflow-hidden font-sans">
      {/* Shortened height (660px) and wider bounds (1320px) to prevent scroll and maximize width */}
      <div className="w-full max-w-[1320px] h-[660px] bg-[#0a0c16] rounded-[28px] flex relative shadow-[0_0_50px_rgba(0,0,0,0.5)] overflow-hidden border border-[#1a1d2e]">
        
        {/* Left Side: Sign Up Form */}
        <div className="w-full lg:w-1/2 h-full px-8 md:px-14 flex flex-col justify-center overflow-y-auto custom-scrollbar">
          <motion.div initial={false} animate={{ opacity: !isLogin ? 1 : 0, scale: !isLogin ? 1 : 0.95 }} transition={{ duration: 0.4 }} className={!isLogin ? "block w-full" : "hidden"}>
            <div className="mb-6">
              <h1 className="text-3xl font-extrabold mb-1 text-transparent bg-clip-text bg-gradient-to-r from-white to-gray-400">Créer un compte</h1>
              <p className="text-gray-400 text-xs">Rejoignez l'élite des professionnels sur MatchWork</p>
            </div>
            <form onSubmit={handleSubmit} className="space-y-0.5">
              <NeonInput id="name" label="Nom complet" type="text" value={name} setter={setName} placeholder="Jalal Grini" isFocused={focusedId === "name"} setIsFocused={(val: boolean) => setFocusedId(val ? "name" : null)} />
              <NeonInput id="email_signup" label="Email professionnel" type="email" value={email} setter={setEmail} placeholder="jalal@entreprise.com" isFocused={focusedId === "email_signup"} setIsFocused={(val: boolean) => setFocusedId(val ? "email_signup" : null)} />
              <NeonInput id="phone" label="Téléphone" type="tel" value={phone} setter={setPhone} placeholder="+212 6XX XXX XXX" isFocused={focusedId === "phone"} setIsFocused={(val: boolean) => setFocusedId(val ? "phone" : null)} />
              <NeonInput id="pass_signup" label="Mot de passe" type="password" value={password} setter={setPassword} placeholder="••••••••" isPass showPassword={showPassword} setShowPassword={setShowPassword} setIsTyping={setIsTyping} isFocused={focusedId === "pass_signup"} setIsFocused={(val: boolean) => setFocusedId(val ? "pass_signup" : null)} />
              <NeonButton>Créer mon compte <ArrowRight className="ml-2 h-4 w-4" /></NeonButton>
            </form>
            <div className="text-center mt-6 text-xs text-gray-400">
              Déjà inscrit? <button type="button" onClick={() => setIsLogin(true)} className="text-blue-400 font-semibold hover:text-blue-300 transition-colors">Se connecter</button>
            </div>
          </motion.div>
        </div>

        {/* Right Side: Login Form */}
        <div className="w-full lg:w-1/2 h-full px-8 md:px-14 flex flex-col justify-center">
          <motion.div initial={false} animate={{ opacity: isLogin ? 1 : 0, scale: isLogin ? 1 : 0.95 }} transition={{ duration: 0.4 }} className={isLogin ? "block w-full" : "hidden"}>
            <div className="mb-8">
              <h1 className="text-3xl font-extrabold mb-1 text-transparent bg-clip-text bg-gradient-to-r from-white to-gray-400">Bon retour</h1>
              <p className="text-gray-400 text-xs">Accédez à votre espace MatchWork</p>
            </div>
            
            <form onSubmit={handleSubmit} className="space-y-4">
              <NeonInput id="email_login" label="Email professionnel" type="email" value={email} setter={setEmail} placeholder="votre@email.com" isFocused={focusedId === "email_login"} setIsFocused={(val: boolean) => setFocusedId(val ? "email_login" : null)} />
              <NeonInput id="pass_login" label="Mot de passe" type="password" value={password} setter={setPassword} placeholder="••••••••" isPass showPassword={showPassword} setShowPassword={setShowPassword} setIsTyping={setIsTyping} isFocused={focusedId === "pass_login"} setIsFocused={(val: boolean) => setFocusedId(val ? "pass_login" : null)} />
              <NeonButton>Se connecter <ArrowRight className="ml-2 h-4 w-4" /></NeonButton>
            </form>
            <div className="text-center mt-6 text-xs text-gray-400">
              Pas encore de compte? <button type="button" onClick={() => setIsLogin(false)} className="text-blue-400 font-semibold hover:text-blue-300 transition-colors">Créer un compte</button>
            </div>
          </motion.div>
        </div>

        {/* Sliding Animated Panel */}
        <motion.div 
          initial={false}
          animate={{ x: isLogin ? "0%" : "100%" }}
          transition={{ type: "spring", stiffness: 65, damping: 14, mass: 0.8 }}
          className="absolute top-0 left-0 w-1/2 h-full hidden lg:block z-30 shadow-[0_0_30px_rgba(0,0,0,0.6)] border-r border-[#1f2130]"
        >
          <AnimatedSide password={password} showPassword={showPassword} isTyping={isTyping} />
        </motion.div>
        
      </div>
    </div>
  );
}
