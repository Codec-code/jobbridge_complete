/**
 * app.js – JobBridge SPA application logic.
 * Handles view routing, event binding, and all UI interactions.
 */

"use strict";

// ── State ─────────────────────────────────────────────────────────────────────
let currentJobPage = 1;
let currentApplyJobId = null;
let selectedRole = "employee";

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initNav();
  loadLandingStats();
  loadJobs();

  // Form submit handlers
  document.getElementById("postJobForm")?.addEventListener("submit", handlePostJob);
  document.getElementById("employeeProfileForm")?.addEventListener("submit", handleSaveEmployeeProfile);
  document.getElementById("employerProfileForm")?.addEventListener("submit", handleSaveEmployerProfile);
});


// ── Navigation ────────────────────────────────────────────────────────────────

function showView(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  const v = document.getElementById(`view-${name}`);
  if (v) {
    v.classList.add("active");
    window.scrollTo(0, 0);
  }

  // Lazy-load data when views are opened
  if (name === "my-applications") loadMyApplications();
  if (name === "my-jobs")         loadMyJobs();
  if (name === "browse-talent")   loadTalent();
  if (name === "notifications")   loadNotifications();
  if (name === "admin-dashboard") loadAdminDashboard();
  if (name === "verification-submit") loadMyVerifications();
  if (name === "employee-profile") loadEmployeeProfileForm();
  if (name === "employer-profile") loadEmployerProfileForm();
}

function goDashboard() {
  const role = Auth.getRole();
  if (role === "employer") { showView("employer-dashboard"); loadEmployerDashboard(); }
  else if (role === "employee") { showView("employee-dashboard"); loadEmployeeDashboard(); }
  else if (role === "admin") showView("admin-dashboard");
  else showView("landing");
}

function goProfile() {
  const role = Auth.getRole();
  if (role === "employer") showView("employer-profile");
  else showView("employee-profile");
}


// ── Nav bar ───────────────────────────────────────────────────────────────────

function initNav() {
  if (Auth.isLoggedIn()) {
    updateNavForLogin();
    loadUnreadCount();
  }
}

async function updateNavForLogin() {
  const res = await AuthAPI.me();
  if (!res.ok) return;
  const user = res.data;
  const name = user.profile?.full_name || user.profile?.company_name || user.email;
  document.getElementById("navAuth").classList.add("hidden");
  document.getElementById("navUser").classList.remove("hidden");
  document.getElementById("navAvatar").textContent = (name[0] || "U").toUpperCase();
  document.getElementById("dropdownName").textContent = name;
  const roleEl = document.getElementById("dropdownRole");
  roleEl.textContent = user.role;
  roleEl.className = `badge badge-${user.role}`;
}

function updateNavForLogout() {
  document.getElementById("navAuth").classList.remove("hidden");
  document.getElementById("navUser").classList.add("hidden");
}

function toggleAvatarMenu() {
  document.getElementById("avatarDropdown").classList.toggle("hidden");
}
document.addEventListener("click", e => {
  if (!e.target.closest(".avatar-menu")) {
    document.getElementById("avatarDropdown")?.classList.add("hidden");
  }
});

async function loadUnreadCount() {
  const res = await NotificationsAPI.list({ unread: true, per_page: 1 });
  if (res.ok && res.data.unread_count > 0) {
    document.getElementById("notifDot")?.classList.remove("hidden");
  }
}


// ── Landing stats ─────────────────────────────────────────────────────────────

async function loadLandingStats() {
  const [jobsRes, adminRes] = await Promise.allSettled([
    JobsAPI.list({ per_page: 1 }),
    fetch("http://localhost:5000/api/health"),  // just a ping
  ]);

  const jobsData = jobsRes.status === "fulfilled" ? jobsRes.value : null;
  if (jobsData?.ok) {
    document.getElementById("statJobs").textContent = jobsData.data.total ?? "—";
  }

  // Fetch admin stats if admin is logged in
  if (Auth.getRole() === "admin") {
    const stats = await AdminAPI.stats();
    if (stats.ok) {
      document.getElementById("statEmployers").textContent = stats.data.users.verified_employers;
      document.getElementById("statEmployees").textContent = stats.data.users.verified_employees;
    }
  } else {
    document.getElementById("statEmployers").textContent = "✓";
    document.getElementById("statEmployees").textContent = "✓";
  }
}


// ── Auth modals ───────────────────────────────────────────────────────────────

function openModal(name) {
  document.getElementById(`modal-${name}`)?.classList.remove("hidden");
}

function closeModal(name) {
  document.getElementById(`modal-${name}`)?.classList.add("hidden");
  clearMsg(`${name}Msg`);
}

function closeModalOutside(e, name) {
  if (e.target.classList.contains("modal-overlay")) closeModal(name);
}

function switchModal(from, to) {
  closeModal(from);
  openModal(to);
}

function setRole(role) {
  selectedRole = role;
  document.getElementById("roleEmployee").classList.toggle("active", role === "employee");
  document.getElementById("roleEmployer").classList.toggle("active", role === "employer");
  document.getElementById("regNameWrap").style.display    = role === "employee" ? "" : "none";
  document.getElementById("regCompanyWrap").style.display = role === "employer" ? "" : "none";
}

async function register() {
  const payload = {
    role:         selectedRole,
    email:        document.getElementById("regEmail").value.trim(),
    password:     document.getElementById("regPassword").value,
    full_name:    document.getElementById("regName").value.trim(),
    company_name: document.getElementById("regCompany").value.trim(),
  };

  showMsg("registerMsg", "Creating account…", "");
  const res = await AuthAPI.register(payload);
  if (res.ok) {
    Auth.save(res.data);
    closeModal("register");
    updateNavForLogin();
    showToast("Account created! Welcome 🎉", "success");
    goDashboard();
  } else {
    const errs = res.errors ? Object.values(res.errors).join(" ") : "";
    showMsg("registerMsg", res.message + (errs ? ` ${errs}` : ""), "failure");
  }
}

async function login() {
  const payload = {
    email:    document.getElementById("loginEmail").value.trim(),
    password: document.getElementById("loginPassword").value,
  };

  showMsg("loginMsg", "Signing in…", "");
  const res = await AuthAPI.login(payload);
  if (res.ok) {
    Auth.save(res.data);
    closeModal("login");
    updateNavForLogin();
    showToast("Welcome back!", "success");
    goDashboard();
  } else {
    showMsg("loginMsg", res.message || "Login failed.", "failure");
  }
}

async function logout() {
  await AuthAPI.logout();
  Auth.clear();
  updateNavForLogout();
  showView("landing");
  showToast("Logged out.", "");
}


// ── Jobs board ────────────────────────────────────────────────────────────────

async function loadJobs(page = 1) {
  currentJobPage = page;
  const params = buildJobSearchParams(page);
  const container = document.getElementById("jobsList");
  container.innerHTML = '<div class="loading-state">Loading jobs…</div>';

  const res = await JobsAPI.list(params);
  if (!res.ok) {
    container.innerHTML = '<div class="empty-state">Could not load jobs. Is the server running?</div>';
    return;
  }

  const { items, total, total_pages } = res.data;
  if (!items.length) {
    container.innerHTML = '<div class="empty-state">No jobs found. Try adjusting your search.</div>';
    renderPagination("jobsPagination", 1, 1, loadJobs);
    return;
  }

  container.innerHTML = items.map(jobCard).join("");
  renderPagination("jobsPagination", page, total_pages, loadJobs);
}

function buildJobSearchParams(page) {
  const params = { page, per_page: 12 };
  const q     = document.getElementById("searchQ")?.value.trim();
  const loc   = document.getElementById("searchLocation")?.value.trim();
  const type  = document.getElementById("searchType")?.value;
  const level = document.getElementById("searchLevel")?.value;
  if (q)     params.q     = q;
  if (loc)   params.location = loc;
  if (type)  params.job_type = type;
  if (level) params.experience_level = level;
  return params;
}

function searchJobs() { loadJobs(1); }

function jobCard(j) {
  const company  = j.employer?.company_name || "Company";
  const verified = j.employer?.verification_status === "verified";
  const logo     = company[0].toUpperCase();
  const salary   = j.salary_min
    ? `${j.salary_currency} ${fmtNum(j.salary_min)}${j.salary_max ? "–" + fmtNum(j.salary_max) : "+"}`
    : "Salary not listed";

  return `
  <div class="job-card" onclick="openJobDetail(${j.id})">
    <div class="job-card-company">
      <div class="company-logo">${logo}</div>
      <div>
        <div class="company-name">${esc(company)}</div>
        ${verified ? '<div class="verified-badge">✓ VERIFIED</div>' : ""}
      </div>
    </div>
    <div class="job-title">${esc(j.title)}</div>
    <div class="job-meta">
      <span class="tag">${fmt(j.job_type)}</span>
      <span class="tag">${fmt(j.experience_level)}</span>
      ${j.location ? `<span class="tag">${esc(j.location)}</span>` : ""}
    </div>
    ${j.skills?.slice(0,3).map(s => `<span class="tag tag-accent">${esc(s)}</span>`).join(" ")}
    <div class="job-salary" style="margin-top:10px"><strong>${salary}</strong></div>
  </div>`;
}

async function openJobDetail(id) {
  showView("job-detail");
  const mainEl    = document.getElementById("jobDetailContent");
  const sidebarEl = document.getElementById("jobDetailSidebar");
  mainEl.innerHTML    = '<div class="loading-state">Loading…</div>';
  sidebarEl.innerHTML = "";

  const res = await JobsAPI.get(id);
  if (!res.ok) { mainEl.innerHTML = '<div class="empty-state">Job not found.</div>'; return; }
  const j = res.data;

  mainEl.innerHTML = `
    <button class="btn btn-ghost" style="margin-bottom:20px" onclick="showView('jobs-board')">← Back to Jobs</button>
    <h1>${esc(j.title)}</h1>
    <div class="job-meta" style="margin:12px 0">
      <span class="tag">${fmt(j.job_type)}</span>
      <span class="tag">${fmt(j.experience_level)}</span>
      ${j.location ? `<span class="tag">${esc(j.location)}</span>` : ""}
      ${j.employer?.verification_status === "verified" ? '<span class="tag tag-green">✓ Verified Employer</span>' : ""}
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:20px">
      ${j.skills?.map(s => `<span class="tag tag-accent">${esc(s)}</span>`).join("") || ""}
    </div>
    <h3>About the Role</h3>
    <p>${esc(j.description).replace(/\n/g,"<br/>")}</p>
    ${j.requirements ? `<h3>Requirements</h3><p>${esc(j.requirements).replace(/\n/g,"<br/>")}</p>` : ""}
    ${j.benefits     ? `<h3>Benefits</h3><p>${esc(j.benefits).replace(/\n/g,"<br/>")}</p>` : ""}
  `;

  const salary = j.salary_min
    ? `${j.salary_currency} ${fmtNum(j.salary_min)}${j.salary_max ? " – " + fmtNum(j.salary_max) : "+"} / yr`
    : "Not disclosed";

  sidebarEl.innerHTML = `
    <div class="sidebar-card">
      <h4>Quick Info</h4>
      <div class="sidebar-row"><span>Company</span><span>${esc(j.employer?.company_name || "—")}</span></div>
      <div class="sidebar-row"><span>Type</span><span>${fmt(j.job_type)}</span></div>
      <div class="sidebar-row"><span>Level</span><span>${fmt(j.experience_level)}</span></div>
      <div class="sidebar-row"><span>Location</span><span>${esc(j.location || "—")}</span></div>
      <div class="sidebar-row"><span>Salary</span><span>${salary}</span></div>
      ${j.deadline ? `<div class="sidebar-row"><span>Deadline</span><span>${j.deadline}</span></div>` : ""}
      <div class="sidebar-row"><span>Applicants</span><span>${j.application_count ?? "—"}</span></div>
    </div>
    ${applyButton(j)}
  `;
}

function applyButton(j) {
  if (!Auth.isLoggedIn()) {
    return `<button class="btn btn-primary full-width" onclick="openModal('login')">Log in to Apply</button>`;
  }
  if (Auth.getRole() !== "employee") return "";
  return `<button class="btn btn-primary full-width" onclick="openApplyModal(${j.id}, '${esc(j.title)}')">Apply Now →</button>`;
}

function openApplyModal(jobId, jobTitle) {
  currentApplyJobId = jobId;
  document.getElementById("applyJobTitle").textContent = jobTitle;
  const resume = document.getElementById("epResume")?.value || "";
  document.getElementById("applyResume").value = resume;
  openModal("apply");
}

async function submitApplication() {
  if (!currentApplyJobId) return;
  const payload = {
    job_id:          currentApplyJobId,
    cover_letter:    document.getElementById("applyCoverLetter").value.trim(),
    resume_snapshot: document.getElementById("applyResume").value.trim() || undefined,
  };
  showMsg("applyMsg", "Submitting…", "");
  const res = await ApplicationsAPI.submit(payload);
  if (res.ok) {
    closeModal("apply");
    showToast("Application submitted! 🎉", "success");
    document.getElementById("applyCoverLetter").value = "";
  } else {
    showMsg("applyMsg", res.message || "Submission failed.", "failure");
  }
}


// ── Dashboards ────────────────────────────────────────────────────────────────

async function loadEmployeeDashboard() {
  const res = await AuthAPI.me();
  if (!res.ok) return;
  const name = res.data.profile?.full_name || "there";
  document.getElementById("empDashGreeting").textContent = `Welcome back, ${name}`;

  const apps = await ApplicationsAPI.mine({ per_page: 1 });
  if (apps.ok) {
    document.getElementById("appCountLabel").textContent =
      `You have ${apps.data.total} application${apps.data.total !== 1 ? "s" : ""} on file.`;
  }
}

async function loadEmployerDashboard() {
  const res = await AuthAPI.me();
  if (!res.ok) return;
  const company = res.data.profile?.company_name || "your company";
  document.getElementById("empDashCompany").textContent = company;
}


// ── My applications (employee) ────────────────────────────────────────────────

async function loadMyApplications() {
  const container = document.getElementById("myApplicationsList");
  container.innerHTML = '<div class="loading-state">Loading…</div>';
  const res = await ApplicationsAPI.mine();
  if (!res.ok) { container.innerHTML = '<div class="empty-state">Could not load applications.</div>'; return; }

  const items = res.data.items;
  if (!items.length) {
    container.innerHTML = '<div class="empty-state">You haven\'t applied for any jobs yet.</div>';
    return;
  }

  container.innerHTML = items.map(a => `
    <div class="app-card">
      <div>
        <div class="app-card-title">${esc(a.job?.title || "Job")}</div>
        <div class="app-card-company">Applied ${fmtDate(a.applied_at)}</div>
      </div>
      <div style="display:flex;gap:10px;align-items:center">
        <span class="status-pill status-${a.status}">${fmt(a.status)}</span>
        ${a.status !== "hired" && a.status !== "rejected" && a.status !== "withdrawn"
          ? `<button class="btn btn-sm btn-ghost" onclick="withdrawApp(${a.id})">Withdraw</button>`
          : ""}
      </div>
    </div>
  `).join("");
}

async function withdrawApp(id) {
  if (!confirm("Withdraw this application?")) return;
  const res = await ApplicationsAPI.withdraw(id);
  if (res.ok) { showToast("Application withdrawn.", ""); loadMyApplications(); }
  else showToast(res.message || "Failed.", "error");
}


// ── My jobs (employer) ────────────────────────────────────────────────────────

async function loadMyJobs() {
  const container = document.getElementById("myJobsList");
  container.innerHTML = '<div class="loading-state">Loading…</div>';
  const res = await JobsAPI.mine();
  if (!res.ok) { container.innerHTML = '<div class="empty-state">Could not load jobs.</div>'; return; }

  const items = res.data.items;
  if (!items.length) {
    container.innerHTML = '<div class="empty-state">No job postings yet. <a href="#" onclick="showView(\'post-job\')">Post your first job →</a></div>';
    return;
  }

  container.innerHTML = items.map(j => `
    <div class="job-card">
      <div class="job-title">${esc(j.title)}</div>
      <div class="job-meta">
        <span class="tag">${fmt(j.job_type)}</span>
        <span class="tag tag-${j.status === "open" ? "green" : ""}">${j.status}</span>
        ${j.location ? `<span class="tag">${esc(j.location)}</span>` : ""}
      </div>
      <div style="font-size:13px;color:var(--ink-muted);margin:8px 0">${j.application_count ?? 0} applicants · Posted ${fmtDate(j.created_at)}</div>
      <div style="display:flex;gap:8px;margin-top:12px">
        <button class="btn btn-sm btn-ghost" onclick="viewApplicationsForJob(${j.id})">View Applicants</button>
        ${j.status === "open" ? `<button class="btn btn-sm btn-danger" onclick="closeJob(${j.id})">Close</button>` : ""}
      </div>
    </div>
  `).join("");
}

async function closeJob(id) {
  if (!confirm("Close this job posting?")) return;
  const res = await JobsAPI.delete(id);
  if (res.ok) { showToast("Job closed.", ""); loadMyJobs(); }
  else showToast(res.message || "Failed.", "error");
}

async function viewApplicationsForJob(jobId) {
  // Show applicants in a basic overlay for the skeleton
  const container = document.getElementById("myJobsList");
  container.innerHTML = '<div class="loading-state">Loading applicants…</div>';
  const res = await ApplicationsAPI.forJob(jobId);
  if (!res.ok) { container.innerHTML = '<div class="empty-state">Failed to load.</div>'; return; }

  const items = res.data.items;
  const back  = `<button class="btn btn-ghost" style="margin-bottom:16px" onclick="loadMyJobs()">← Back to Jobs</button>`;
  if (!items.length) {
    container.innerHTML = back + '<div class="empty-state">No applications yet.</div>';
    return;
  }

  container.innerHTML = back + items.map(a => `
    <div class="app-card">
      <div>
        <div class="app-card-title">${esc(a.employee?.full_name || "Candidate")}</div>
        <div class="app-card-company">${esc(a.employee?.title || "")} · Applied ${fmtDate(a.applied_at)}</div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <span class="status-pill status-${a.status}">${fmt(a.status)}</span>
        <select onchange="changeAppStatus(${a.id}, this.value)" style="padding:5px 10px;border:1px solid var(--border);border-radius:4px;font-size:13px">
          <option value="">Update Status…</option>
          <option value="under_review">Under Review</option>
          <option value="shortlisted">Shortlisted</option>
          <option value="interview">Interview</option>
          <option value="offered">Offered</option>
          <option value="hired">Hired</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
    </div>
  `).join("");
}

async function changeAppStatus(appId, status) {
  if (!status) return;
  const res = await ApplicationsAPI.updateStatus(appId, { status });
  if (res.ok) showToast(`Status updated to "${fmt(status)}"`, "success");
  else showToast(res.message || "Failed.", "error");
}


// ── Post job form ─────────────────────────────────────────────────────────────

async function handlePostJob(e) {
  e.preventDefault();
  const payload = {
    title:            document.getElementById("pjTitle").value.trim(),
    description:      document.getElementById("pjDesc").value.trim(),
    requirements:     document.getElementById("pjReq").value.trim()     || undefined,
    benefits:         document.getElementById("pjBenefits").value.trim()|| undefined,
    location:         document.getElementById("pjLocation").value.trim()|| undefined,
    job_type:         document.getElementById("pjType").value,
    experience_level: document.getElementById("pjLevel").value,
    salary_min:       parseFloat(document.getElementById("pjSalMin").value) || undefined,
    salary_max:       parseFloat(document.getElementById("pjSalMax").value) || undefined,
    deadline:         document.getElementById("pjDeadline").value       || undefined,
    skills:           document.getElementById("pjSkills").value.split(",").map(s => s.trim()).filter(Boolean),
  };

  showMsg("postJobMsg", "Posting job…", "");
  const res = await JobsAPI.create(payload);
  if (res.ok) {
    showMsg("postJobMsg", "Job posted successfully! 🎉", "success");
    e.target.reset();
    showToast("Job live on the board! 🚀", "success");
  } else {
    showMsg("postJobMsg", res.message || "Failed to post job.", "failure");
  }
}


// ── Browse talent ─────────────────────────────────────────────────────────────

async function loadTalent(page = 1) {
  const container = document.getElementById("talentList");
  container.innerHTML = '<div class="loading-state">Loading candidates…</div>';
  const params = { page, per_page: 12 };
  const skill  = document.getElementById("talentSkill")?.value.trim();
  const loc    = document.getElementById("talentLocation")?.value.trim();
  const avail  = document.getElementById("talentAvail")?.value;
  if (skill) params.skill = skill;
  if (loc)   params.location = loc;
  if (avail) params.availability = avail;

  const res = await ProfilesAPI.listEmployees(params);
  if (!res.ok) { container.innerHTML = '<div class="empty-state">Could not load candidates. Ensure you are verified.</div>'; return; }

  const items = res.data.items;
  if (!items.length) { container.innerHTML = '<div class="empty-state">No matching candidates found.</div>'; return; }

  container.innerHTML = items.map(p => `
    <div class="talent-card">
      <div class="talent-card-top">
        <div class="talent-avatar">${(p.full_name[0] || "?").toUpperCase()}</div>
        <div>
          <div class="talent-name">${esc(p.full_name)} <span class="verified-badge">${p.verification_status === "verified" ? "✓" : ""}</span></div>
          <div class="talent-title-text">${esc(p.title || "—")}</div>
          <div style="font-size:12px;color:var(--ink-muted)">${esc(p.location || "")} · ${p.years_experience}y exp</div>
        </div>
      </div>
      <div class="talent-skills">${(p.skills || []).slice(0,5).map(s => `<span class="tag tag-accent">${esc(s)}</span>`).join("")}</div>
    </div>
  `).join("");
}

function searchTalent() { loadTalent(1); }


// ── Profile forms ─────────────────────────────────────────────────────────────

async function loadEmployeeProfileForm() {
  const res = await AuthAPI.me();
  if (!res.ok) return;
  const p = res.data.profile;
  if (!p) return;

  document.getElementById("epName").value     = p.full_name || "";
  document.getElementById("epTitle").value    = p.title || "";
  document.getElementById("epBio").value      = p.bio || "";
  document.getElementById("epLocation").value = p.location || "";
  document.getElementById("epPhone").value    = p.phone || "";
  document.getElementById("epLinkedin").value = p.linkedin_url || "";
  document.getElementById("epPortfolio").value= p.portfolio_url || "";
  document.getElementById("epResume").value   = p.resume_url || "";
  document.getElementById("epExp").value      = p.years_experience || 0;
  document.getElementById("epAvail").value    = p.availability || "immediately";
  document.getElementById("epSkills").value   = (p.skills || []).join(", ");

  const badge = document.getElementById("profileVerifBadge");
  badge.textContent = fmt(p.verification_status || "unverified");
  badge.className = `verification-pill verif-${p.verification_status || "unverified"}`;
  document.getElementById("profileAvatar").textContent = (p.full_name[0] || "?").toUpperCase();
}

async function handleSaveEmployeeProfile(e) {
  e.preventDefault();
  const payload = {
    full_name:     document.getElementById("epName").value.trim(),
    title:         document.getElementById("epTitle").value.trim() || undefined,
    bio:           document.getElementById("epBio").value.trim() || undefined,
    location:      document.getElementById("epLocation").value.trim() || undefined,
    phone:         document.getElementById("epPhone").value.trim() || undefined,
    linkedin_url:  document.getElementById("epLinkedin").value.trim() || undefined,
    portfolio_url: document.getElementById("epPortfolio").value.trim() || undefined,
    resume_url:    document.getElementById("epResume").value.trim() || undefined,
    years_experience: parseInt(document.getElementById("epExp").value) || 0,
    availability:  document.getElementById("epAvail").value,
    skills:        document.getElementById("epSkills").value.split(",").map(s => s.trim()).filter(Boolean),
  };

  showMsg("profileMsg", "Saving…", "");
  const res = await ProfilesAPI.updateEmployee(payload);
  if (res.ok) showMsg("profileMsg", "Profile saved!", "success");
  else showMsg("profileMsg", res.message || "Save failed.", "failure");
}

async function loadEmployerProfileForm() {
  const res = await AuthAPI.me();
  if (!res.ok) return;
  const p = res.data.profile;
  if (!p) return;
  document.getElementById("erCompany").value  = p.company_name || "";
  document.getElementById("erIndustry").value = p.industry || "";
  document.getElementById("erSize").value     = p.company_size || "1-10";
  document.getElementById("erLocation").value = p.location || "";
  document.getElementById("erDesc").value     = p.description || "";
  document.getElementById("erWebsite").value  = p.website || "";
  document.getElementById("erLogo").value     = p.logo_url || "";
}

async function handleSaveEmployerProfile(e) {
  e.preventDefault();
  const payload = {
    company_name: document.getElementById("erCompany").value.trim(),
    industry:     document.getElementById("erIndustry").value.trim() || undefined,
    company_size: document.getElementById("erSize").value,
    location:     document.getElementById("erLocation").value.trim() || undefined,
    description:  document.getElementById("erDesc").value.trim() || undefined,
    website:      document.getElementById("erWebsite").value.trim() || undefined,
    logo_url:     document.getElementById("erLogo").value.trim() || undefined,
  };
  showMsg("employerProfileMsg", "Saving…", "");
  const res = await ProfilesAPI.updateEmployer(payload);
  if (res.ok) showMsg("employerProfileMsg", "Profile saved!", "success");
  else showMsg("employerProfileMsg", res.message || "Save failed.", "failure");
}


// ── Verification ──────────────────────────────────────────────────────────────

async function submitVerification() {
  const payload = {
    document_type: document.getElementById("verifDocType").value,
    document_url:  document.getElementById("verifDocUrl").value.trim(),
  };
  if (!payload.document_url) { showMsg("verifMsg", "Please provide a document URL.", "failure"); return; }

  showMsg("verifMsg", "Submitting…", "");
  const res = await VerificationAPI.submit(payload);
  if (res.ok) {
    showMsg("verifMsg", "Submitted! Our team will review within 1–2 business days.", "success");
    document.getElementById("verifDocUrl").value = "";
    loadMyVerifications();
  } else {
    showMsg("verifMsg", res.message || "Submission failed.", "failure");
  }
}

async function loadMyVerifications() {
  const container = document.getElementById("myVerifList");
  const res = await VerificationAPI.myRequests();
  if (!res.ok || !res.data.length) { container.innerHTML = ""; return; }

  container.innerHTML = `<h4 style="margin-bottom:10px;font-size:13px;color:var(--ink-muted)">YOUR SUBMISSIONS</h4>` +
    res.data.map(r => `
      <div class="verif-item">
        <span>${fmt(r.document_type)}</span>
        <span class="status-pill status-${r.status}">${fmt(r.status)}</span>
        <span style="font-size:12px;color:var(--ink-muted)">${fmtDate(r.submitted_at)}</span>
      </div>
    `).join("");
}


// ── Notifications ─────────────────────────────────────────────────────────────

async function loadNotifications() {
  const container = document.getElementById("notificationsList");
  container.innerHTML = '<div class="loading-state">Loading…</div>';
  const res = await NotificationsAPI.list();
  if (!res.ok) { container.innerHTML = '<div class="empty-state">Could not load notifications.</div>'; return; }

  const items = res.data.items;
  if (!items.length) { container.innerHTML = '<div class="empty-state">No notifications yet.</div>'; return; }

  container.innerHTML = items.map(n => `
    <div class="notif-item ${n.is_read ? "" : "unread"}" onclick="markNotifRead(${n.id}, this)">
      <div class="notif-title">${esc(n.title)}</div>
      ${n.body ? `<div class="notif-body">${esc(n.body)}</div>` : ""}
      <div class="notif-time">${fmtDate(n.created_at)}</div>
    </div>
  `).join("");

  document.getElementById("notifDot")?.classList.add("hidden");
}

async function markNotifRead(id, el) {
  el.classList.remove("unread");
  await NotificationsAPI.markRead(id);
}

async function markAllRead() {
  await NotificationsAPI.markAllRead();
  loadNotifications();
  showToast("All notifications cleared.", "");
}


// ── Admin dashboard ───────────────────────────────────────────────────────────

async function loadAdminDashboard() {
  const [statsRes, verifRes] = await Promise.all([
    AdminAPI.stats(),
    VerificationAPI.list({ status: "pending" }),
  ]);

  if (statsRes.ok) renderAdminStats(statsRes.data);
  if (verifRes.ok) renderVerifQueue(verifRes.data.items);
}

function renderAdminStats(d) {
  const grid = document.getElementById("adminStatsGrid");
  const cards = [
    ["Total Users",          d.users.total],
    ["Employers",            d.users.employers],
    ["Employees",            d.users.employees],
    ["Verified Employers",   d.users.verified_employers],
    ["Verified Employees",   d.users.verified_employees],
    ["Open Jobs",            d.jobs.open],
    ["Total Applications",   d.applications.total],
    ["Hires Made",           d.applications.hired],
    ["Pending Verifications",d.verifications.pending],
  ];
  grid.innerHTML = cards.map(([label, val]) => `
    <div class="stat-card">
      <div class="stat-label">${label}</div>
      <div class="stat-val">${val ?? "—"}</div>
    </div>`).join("");
}

function renderVerifQueue(items) {
  const container = document.getElementById("adminVerifList");
  if (!items.length) { container.innerHTML = '<div class="empty-state">No pending verifications. ✓</div>'; return; }

  container.innerHTML = items.map(r => `
    <div class="verif-queue-item">
      <div class="verif-queue-info">
        <h4>User #${r.user_id} — ${fmt(r.document_type)}</h4>
        <p>Submitted ${fmtDate(r.submitted_at)} · <a href="${r.document_url}" target="_blank">View Document ↗</a></p>
      </div>
      <div class="verif-actions">
        <button class="btn btn-sm btn-success" onclick="adminReview(${r.id},'approved',this)">Approve</button>
        <button class="btn btn-sm btn-danger"  onclick="adminReview(${r.id},'rejected',this)">Reject</button>
      </div>
    </div>
  `).join("");
}

async function adminReview(id, decision, btn) {
  btn.disabled = true;
  const notes = decision === "rejected" ? prompt("Rejection reason (optional):") || "" : "";
  const res = await VerificationAPI.review(id, { decision, notes });
  if (res.ok) {
    showToast(`Request ${decision}. ✓`, decision === "approved" ? "success" : "");
    loadAdminDashboard();
  } else {
    showToast(res.message || "Action failed.", "error");
    btn.disabled = false;
  }
}


// ── Pagination ────────────────────────────────────────────────────────────────

function renderPagination(containerId, currentPage, totalPages, loadFn) {
  const container = document.getElementById(containerId);
  if (!container || totalPages <= 1) { if (container) container.innerHTML = ""; return; }

  let html = "";
  if (currentPage > 1) html += `<button onclick="${loadFn.name}(${currentPage - 1})">← Prev</button>`;

  const start = Math.max(1, currentPage - 2);
  const end   = Math.min(totalPages, currentPage + 2);
  for (let i = start; i <= end; i++) {
    html += `<button class="${i === currentPage ? "active" : ""}" onclick="${loadFn.name}(${i})">${i}</button>`;
  }
  if (currentPage < totalPages) html += `<button onclick="${loadFn.name}(${currentPage + 1})">Next →</button>`;
  container.innerHTML = html;
}


// ── Toast ─────────────────────────────────────────────────────────────────────

let toastTimer;
function showToast(message, type = "") {
  const t = document.getElementById("toast");
  t.textContent = message;
  t.className   = `toast${type ? " " + type : ""}`;
  t.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add("hidden"), 3500);
}


// ── Form messages ─────────────────────────────────────────────────────────────

function showMsg(id, text, type) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = text;
  el.className   = `form-msg${type ? " " + type : ""}`;
  el.classList.remove("hidden");
}
function clearMsg(id) {
  const el = document.getElementById(id);
  if (el) { el.textContent = ""; el.classList.add("hidden"); }
}


// ── Utilities ─────────────────────────────────────────────────────────────────

function esc(str) {
  if (typeof str !== "string") return String(str ?? "");
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}
function fmt(str) {
  if (!str) return "";
  return str.replace(/_/g," ").replace(/\b\w/g, c => c.toUpperCase());
}
function fmtNum(n) {
  if (!n && n !== 0) return "";
  return Number(n).toLocaleString();
}
function fmtDate(iso) {
  if (!iso) return "";
  try { return new Date(iso).toLocaleDateString("en-GB", { day:"numeric", month:"short", year:"numeric" }); }
  catch { return iso; }
}
