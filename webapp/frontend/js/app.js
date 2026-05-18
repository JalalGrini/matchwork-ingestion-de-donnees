/**
 * MatchWork — Frontend Application
 * Complete SPA logic for auth, profile, skills, and job recommendations.
 */

const API = window.location.origin;

const App = {
  token: null,
  user: null,
  allSkills: [],
  selectedSkillIds: new Set(),
  currentPage: 'dashboard',

  // ─── INITIALIZATION ────────────────────────────────────────────
  init() {
    const saved = localStorage.getItem('matchwork_token');
    const savedUser = localStorage.getItem('matchwork_user');
    if (saved && savedUser) {
      this.token = saved;
      this.user = JSON.parse(savedUser);
      this.showDashboard();
    } else {
      this.showAuth();
    }
    this.initSkillSearch();
  },

  // ─── AUTH ──────────────────────────────────────────────────────
  showAuth() {
    document.getElementById('auth-view').classList.remove('hidden');
    document.getElementById('dashboard-view').classList.add('hidden');
  },

  showLogin() {
    document.getElementById('login-form').classList.remove('hidden');
    document.getElementById('signup-form').classList.add('hidden');
  },

  showSignup() {
    document.getElementById('login-form').classList.add('hidden');
    document.getElementById('signup-form').classList.remove('hidden');
  },

  async login(e) {
    e.preventDefault();
    const btn = document.getElementById('login-btn');
    btn.disabled = true;
    btn.textContent = 'Connexion...';
    try {
      const res = await this.api('/api/auth/login', 'POST', {
        email: document.getElementById('login-email').value,
        password: document.getElementById('login-password').value,
      });
      this.setSession(res.access_token, res.user);
      this.showDashboard();
      this.toast('Bienvenue, ' + res.user.full_name + ' !', 'success');
    } catch (err) {
      this.toast(err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = 'Se connecter';
    }
    return false;
  },

  async signup(e) {
    e.preventDefault();
    const btn = document.getElementById('signup-btn');
    btn.disabled = true;
    btn.textContent = 'Création...';
    try {
      const res = await this.api('/api/auth/signup', 'POST', {
        full_name: document.getElementById('signup-name').value,
        email: document.getElementById('signup-email').value,
        phone_number: document.getElementById('signup-phone').value || null,
        password: document.getElementById('signup-password').value,
      });
      this.setSession(res.access_token, res.user);
      this.showDashboard();
      this.toast('Compte créé ! Configurez votre profil.', 'success');
      this.navigate('profile');
    } catch (err) {
      this.toast(err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = 'Créer mon compte';
    }
    return false;
  },

  setSession(token, user) {
    this.token = token;
    this.user = user;
    localStorage.setItem('matchwork_token', token);
    localStorage.setItem('matchwork_user', JSON.stringify(user));
  },

  logout() {
    this.token = null;
    this.user = null;
    localStorage.removeItem('matchwork_token');
    localStorage.removeItem('matchwork_user');
    this.showAuth();
    this.showLogin();
    this.toast('Déconnecté', 'info');
  },

  // ─── DASHBOARD ─────────────────────────────────────────────────
  async showDashboard() {
    document.getElementById('auth-view').classList.add('hidden');
    document.getElementById('dashboard-view').classList.remove('hidden');
    this.updateUserUI();
    await this.loadProfile();
    this.navigate('dashboard');
  },

  updateUserUI() {
    if (!this.user) return;
    const initials = this.user.full_name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
    document.getElementById('user-avatar').textContent = initials;
    document.getElementById('user-name').textContent = this.user.full_name;
    document.getElementById('user-email').textContent = this.user.email;
  },

  // ─── NAVIGATION ────────────────────────────────────────────────
  navigate(page) {
    this.currentPage = page;
    document.querySelectorAll('.page').forEach(p => p.classList.add('hidden'));
    document.getElementById('page-' + page).classList.remove('hidden');
    document.querySelectorAll('.nav-item[data-page]').forEach(n => {
      n.classList.toggle('active', n.dataset.page === page);
    });
    // Load data for the page
    if (page === 'dashboard') this.loadStats();
    else if (page === 'recommendations') this.loadRecommendations();
    else if (page === 'saved') this.loadSaved();
    else if (page === 'profile') this.loadProfileForm();
  },

  toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
  },

  // ─── STATS ─────────────────────────────────────────────────────
  async loadStats() {
    try {
      const data = await this.api('/api/stats');
      document.getElementById('stat-total-jobs').textContent = this.formatNum(data.total_jobs);
      document.getElementById('stat-user-skills').textContent = this.formatNum(data.user_skills);
      document.getElementById('stat-recommendations').textContent = this.formatNum(data.total_recommendations);
      document.getElementById('stat-saved').textContent = this.formatNum(data.saved_jobs);

      // Top cities
      const citiesEl = document.getElementById('top-cities');
      if (data.top_cities && data.top_cities.length) {
        const maxCity = Math.max(...data.top_cities.map(c => c.job_count));
        citiesEl.innerHTML = data.top_cities.map(c => `
          <div style="display:flex;align-items:center;gap:12px">
            <span style="font-size:0.82rem;width:100px;color:var(--text-secondary)">${c.city_name}</span>
            <div style="flex:1;height:8px;background:rgba(255,255,255,0.05);border-radius:4px;overflow:hidden">
              <div style="height:100%;width:${(c.job_count/maxCity*100)}%;background:var(--accent-gradient);border-radius:4px;transition:width 0.6s ease"></div>
            </div>
            <span style="font-size:0.78rem;color:var(--text-muted);width:40px;text-align:right">${c.job_count}</span>
          </div>
        `).join('');
      } else {
        citiesEl.innerHTML = '<span style="color:var(--text-muted);font-size:0.85rem">Aucune donnée</span>';
      }

      // Top skills
      const skillsEl = document.getElementById('top-skills-demand');
      if (data.top_skills_demand && data.top_skills_demand.length) {
        const maxSkill = Math.max(...data.top_skills_demand.map(s => s.demand_count));
        skillsEl.innerHTML = data.top_skills_demand.map(s => `
          <div style="display:flex;align-items:center;gap:12px">
            <span style="font-size:0.82rem;width:100px;color:var(--text-secondary)">${s.skill_name}</span>
            <div style="flex:1;height:8px;background:rgba(255,255,255,0.05);border-radius:4px;overflow:hidden">
              <div style="height:100%;width:${(s.demand_count/maxSkill*100)}%;background:linear-gradient(90deg,#10b981,#059669);border-radius:4px;transition:width 0.6s ease"></div>
            </div>
            <span style="font-size:0.78rem;color:var(--text-muted);width:40px;text-align:right">${s.demand_count}</span>
          </div>
        `).join('');
      } else {
        skillsEl.innerHTML = '<span style="color:var(--text-muted);font-size:0.85rem">Aucune donnée</span>';
      }
    } catch (err) {
      console.error('Stats error:', err);
    }
  },

  // ─── RECOMMENDATIONS ───────────────────────────────────────────
  async loadRecommendations() {
    const container = document.getElementById('recommendations-container');
    const summary = document.getElementById('rec-summary');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Analyse en cours...</p></div>';

    try {
      const data = await this.api('/api/jobs/recommendations?limit=30&min_score=5');
      summary.textContent = `${data.total_recommendations} résultats sur ${this.formatNum(data.total_jobs_analyzed)} offres analysées · ${data.user_skill_count} compétences`;

      if (!data.recommendations.length) {
        container.innerHTML = `
          <div class="empty-state" style="grid-column:1/-1">
            <div class="empty-icon">🔍</div>
            <h3>Aucune recommandation</h3>
            <p>Ajoutez des compétences à votre profil pour recevoir des recommandations personnalisées.</p>
            <button class="btn btn-primary btn-sm" onclick="App.navigate('profile')" style="margin-top:16px">Configurer mon profil</button>
          </div>`;
        return;
      }

      container.innerHTML = data.recommendations.map(job => this.renderJobCard(job)).join('');
    } catch (err) {
      container.innerHTML = `<div class="empty-state" style="grid-column:1/-1"><div class="empty-icon">⚠️</div><h3>Erreur</h3><p>${err.message}</p></div>`;
    }
  },

  // ─── SAVED JOBS ────────────────────────────────────────────────
  async loadSaved() {
    const container = document.getElementById('saved-container');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Chargement...</p></div>';

    try {
      const data = await this.api('/api/jobs/saved');
      if (!data.saved_jobs.length) {
        container.innerHTML = `
          <div class="empty-state" style="grid-column:1/-1">
            <div class="empty-icon">💾</div>
            <h3>Aucun emploi sauvegardé</h3>
            <p>Sauvegardez des offres depuis vos recommandations.</p>
          </div>`;
        return;
      }
      container.innerHTML = data.saved_jobs.map(job => this.renderJobCard({...job, is_saved_by_user: true})).join('');
    } catch (err) {
      container.innerHTML = `<div class="empty-state" style="grid-column:1/-1"><div class="empty-icon">⚠️</div><h3>Erreur</h3><p>${err.message}</p></div>`;
    }
  },

  // ─── JOB CARD RENDERER ─────────────────────────────────────────
  renderJobCard(job) {
    const score = job.match_score || 0;
    const badgeClass = score >= 60 ? 'match-high' : score >= 30 ? 'match-medium' : 'match-low';
    const skills = (job.matching_skills || []).slice(0, 6);
    const saved = job.is_saved_by_user;

    return `
      <div class="glass-card job-card" data-posting-id="${job.posting_id}">
        <div class="job-card-header">
          <div class="job-title">${this.esc(job.job_title)}</div>
          <span class="match-badge ${badgeClass}">${score.toFixed(0)}%</span>
        </div>
        <div class="job-meta">
          <div class="job-meta-item"><span class="meta-icon">🏢</span>${this.esc(job.company_name)}</div>
          <div class="job-meta-item"><span class="meta-icon">📍</span>${this.esc(job.city_name)}</div>
          <div class="job-meta-item"><span class="meta-icon">🌐</span>${this.esc(job.source_name)}${job.date_posted ? ' · ' + job.date_posted : ''}</div>
          ${job.degree_match ? '<div class="job-meta-item"><span class="meta-icon">🎓</span><span style="color:var(--success)">Niveau correspond</span></div>' : ''}
          ${job.location_match ? '<div class="job-meta-item"><span class="meta-icon">📌</span><span style="color:var(--success)">Ville préférée</span></div>' : ''}
          <div class="job-meta-item"><span class="meta-icon">⚡</span>${job.skill_match_count}/${job.total_job_skills} compétences</div>
        </div>
        ${skills.length ? `<div class="job-skills">${skills.map(s => `<span class="skill-tag matched">${this.esc(s)}</span>`).join('')}</div>` : ''}
        <div class="job-actions">
          <button class="btn btn-sm ${saved ? 'btn-danger' : 'btn-secondary'}" onclick="App.toggleSave(${job.posting_id}, ${!saved})">
            ${saved ? '❌ Retirer' : '💾 Sauvegarder'}
          </button>
          ${job.job_link ? `<a href="${this.esc(job.job_link)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">🔗 Voir l'offre</a>` : ''}
        </div>
      </div>`;
  },

  async toggleSave(postingId, isSaved) {
    try {
      await this.api('/api/jobs/save', 'POST', { posting_id: postingId, is_saved: isSaved });
      this.toast(isSaved ? 'Offre sauvegardée' : 'Offre retirée', 'success');
      if (this.currentPage === 'recommendations') this.loadRecommendations();
      else if (this.currentPage === 'saved') this.loadSaved();
    } catch (err) {
      this.toast(err.message, 'error');
    }
  },

  // ─── PROFILE ───────────────────────────────────────────────────
  async loadProfile() {
    try {
      const profile = await this.api('/api/user/profile');
      this.user = profile;
      localStorage.setItem('matchwork_user', JSON.stringify(profile));
      this.updateUserUI();
    } catch (err) {
      if (err.message.includes('expired') || err.message.includes('401')) {
        this.logout();
      }
    }
  },

  async loadProfileForm() {
    await this.loadProfile();
    const u = this.user;
    if (!u) return;
    document.getElementById('prof-name').value = u.full_name || '';
    document.getElementById('prof-phone').value = u.phone_number || '';
    document.getElementById('prof-degree').value = u.degree_level || '';
    document.getElementById('prof-field').value = u.field_of_study || '';
    document.getElementById('prof-exp').value = u.years_of_experience || 0;
    document.getElementById('prof-city').value = u.preferred_city || '';
    document.getElementById('prof-bio').value = u.bio || '';

    // Load selected skills
    this.selectedSkillIds = new Set((u.skills || []).map(s => s.skill_id));
    this.renderSelectedSkills(u.skills || []);

    // Load all skills for dropdown
    if (!this.allSkills.length) {
      try {
        const data = await this.api('/api/skills?limit=500');
        this.allSkills = data.skills;
      } catch (err) {
        console.error('Skills load error:', err);
      }
    }
  },

  async saveProfile(e) {
    e.preventDefault();
    const btn = document.getElementById('save-profile-btn');
    btn.disabled = true;
    btn.textContent = 'Sauvegarde...';

    try {
      const body = {
        full_name: document.getElementById('prof-name').value,
        phone_number: document.getElementById('prof-phone').value || null,
        degree_level: document.getElementById('prof-degree').value || null,
        field_of_study: document.getElementById('prof-field').value || null,
        years_of_experience: parseInt(document.getElementById('prof-exp').value) || 0,
        preferred_city: document.getElementById('prof-city').value || null,
        bio: document.getElementById('prof-bio').value || null,
        skill_ids: Array.from(this.selectedSkillIds),
      };

      const updated = await this.api('/api/user/profile', 'POST', body);
      this.user = updated;
      localStorage.setItem('matchwork_user', JSON.stringify(updated));
      this.updateUserUI();
      this.toast('Profil sauvegardé avec succès !', 'success');
    } catch (err) {
      this.toast(err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = '💾 Sauvegarder le profil';
    }
    return false;
  },

  // ─── SKILL SEARCH & SELECTOR ───────────────────────────────────
  initSkillSearch() {
    const input = document.getElementById('skill-search');
    const dropdown = document.getElementById('skills-dropdown');
    if (!input) return;

    let debounce = null;
    input.addEventListener('input', () => {
      clearTimeout(debounce);
      debounce = setTimeout(() => this.filterSkills(input.value), 200);
    });

    input.addEventListener('focus', () => {
      if (input.value.length > 0 || this.allSkills.length) {
        this.filterSkills(input.value);
      }
    });

    document.addEventListener('click', (e) => {
      if (!e.target.closest('.skills-selector')) {
        dropdown.classList.add('hidden');
      }
    });
  },

  async filterSkills(query) {
    const dropdown = document.getElementById('skills-dropdown');

    // Load skills if not loaded
    if (!this.allSkills.length) {
      try {
        const data = await this.api('/api/skills?limit=500');
        this.allSkills = data.skills;
      } catch (err) {
        return;
      }
    }

    const q = query.toLowerCase().trim();
    const filtered = q
      ? this.allSkills.filter(s => s.skill_name.toLowerCase().includes(q))
      : this.allSkills.slice(0, 30);

    if (!filtered.length) {
      dropdown.innerHTML = '<div class="skill-option" style="color:var(--text-muted)">Aucune compétence trouvée</div>';
    } else {
      dropdown.innerHTML = filtered.slice(0, 30).map(s => {
        const isSelected = this.selectedSkillIds.has(s.skill_id);
        return `<div class="skill-option ${isSelected ? 'selected' : ''}" onclick="App.toggleSkill(${s.skill_id}, '${this.esc(s.skill_name)}')">
          <span>${this.esc(s.skill_name)}</span>
          <span>${isSelected ? '✓' : '+'}</span>
        </div>`;
      }).join('');
    }
    dropdown.classList.remove('hidden');
  },

  toggleSkill(skillId, skillName) {
    if (this.selectedSkillIds.has(skillId)) {
      this.selectedSkillIds.delete(skillId);
    } else {
      this.selectedSkillIds.add(skillId);
    }
    // Re-render
    const skills = this.allSkills.filter(s => this.selectedSkillIds.has(s.skill_id));
    this.renderSelectedSkills(skills);
    // Update dropdown
    const input = document.getElementById('skill-search');
    this.filterSkills(input.value);
  },

  renderSelectedSkills(skills) {
    const container = document.getElementById('selected-skills');
    if (!skills.length) {
      container.innerHTML = '<span style="color:var(--text-muted);font-size:0.8rem;padding:8px">Aucune compétence sélectionnée</span>';
      return;
    }
    container.innerHTML = skills.map(s => `
      <span class="selected-skill">
        ${this.esc(s.skill_name)}
        <span class="remove-skill" onclick="App.toggleSkill(${s.skill_id}, '${this.esc(s.skill_name)}')">&times;</span>
      </span>
    `).join('');
  },

  // ─── API HELPER ────────────────────────────────────────────────
  async api(path, method = 'GET', body = null) {
    const opts = {
      method,
      headers: { 'Content-Type': 'application/json' },
    };
    if (this.token) opts.headers['Authorization'] = 'Bearer ' + this.token;
    if (body) opts.body = JSON.stringify(body);

    const res = await fetch(API + path, opts);
    const data = await res.json();

    if (!res.ok) {
      const msg = data.detail || data.message || 'Erreur serveur';
      throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
    }
    return data;
  },

  // ─── UTILITIES ─────────────────────────────────────────────────
  toast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${type === 'success' ? '✅' : type === 'error' ? '❌' : 'ℹ️'}</span> ${this.esc(message)}`;
    container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 4000);
  },

  esc(str) {
    if (!str) return '';
    const d = document.createElement('div');
    d.textContent = str;
    return d.innerHTML;
  },

  formatNum(n) {
    if (n === undefined || n === null) return '—';
    return n.toLocaleString('fr-FR');
  },
};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => App.init());
