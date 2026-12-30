"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { browserSupabase, supabaseConfigured } from "@/lib/supabase";

type Project = { id: string; title: string; workflow: string; current_step: string; status: string; updated_at: string };

export default function Home() {
  const supabase = useMemo(() => browserSupabase(), []);
  const [screen, setScreen] = useState<"landing" | "auth" | "dashboard">("landing");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [message, setMessage] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [title, setTitle] = useState("");
  const [workflow, setWorkflow] = useState("sempro");

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) {
        setUserEmail(data.session.user.email ?? "");
        setScreen("dashboard");
        loadProjects(data.session.user.id);
      }
    });
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => {
      setUserEmail(session?.user.email ?? "");
      if (session) setScreen("dashboard");
    });
    return () => listener.subscription.unsubscribe();
  }, [supabase]);

  async function loadProjects(userId: string) {
    if (!supabase) return;
    const { data, error } = await supabase.from("projects").select("id,title,workflow,current_step,status,updated_at").eq("owner_id", userId).order("updated_at", { ascending: false });
    if (error) setMessage(error.message);
    else setProjects((data ?? []) as Project[]);
  }

  async function handleAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    if (!supabase) {
      setMessage("Cloud belum dikonfigurasi. Isi environment Supabase di Vercel terlebih dahulu.");
      return;
    }
    const result = authMode === "login"
      ? await supabase.auth.signInWithPassword({ email, password })
      : await supabase.auth.signUp({ email, password, options: { emailRedirectTo: window.location.origin, data: { username } } });
    if (result.error) setMessage(result.error.message);
    else if (authMode === "register" && !result.data.session) setMessage("Akun dibuat. Periksa email untuk konfirmasi sebelum masuk.");
    else setScreen("dashboard");
  }

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase || !title.trim()) return;
    const { data } = await supabase.auth.getUser();
    if (!data.user) return setMessage("Sesi login sudah berakhir.");
    const { error } = await supabase.from("projects").insert({ owner_id: data.user.id, title: title.trim(), workflow, current_step: "intake", status: "active", last_action: "Project dibuat" });
    if (error) setMessage(error.message);
    else { setTitle(""); setMessage("Project tersimpan."); loadProjects(data.user.id); }
  }

  async function logout() {
    await supabase?.auth.signOut();
    setProjects([]); setScreen("landing"); setMessage("");
  }

  if (screen === "landing") return <main className="landing"><div className="landing-stage"><div className="moon" aria-hidden="true" /><button className="start" onClick={() => setScreen(supabaseConfigured ? "auth" : "auth")}>START</button></div></main>;

  if (screen === "auth") return (
    <main className="auth-page"><div className="shell"><header className="topline"><span className="wordmark">ZAZOUIM</span><span className="muted">Cloud workspace</span></header><div className="auth-layout"><div className="auth-copy"><h1>Risetmu punya tempat untuk pulang.</h1><p>Masuk dari perangkat mana pun untuk melanjutkan draft, sumber, dan revisi dari titik terakhir.</p><div className="trace"><span className="mono">ruang kerja online</span><span className="mono muted">status dan checkpoint tersimpan di cloud</span></div></div><section className="auth-panel"><span className="mono">Akun Zazouim</span><h2>{authMode === "login" ? "Masuk ke workspace" : "Buat akun"}</h2><p>{supabaseConfigured ? "Akun ini menghubungkan project dan checkpoint milikmu." : "UI online sudah aktif; database cloud belum dihubungkan."}</p><form onSubmit={handleAuth}>{authMode === "register" && <label className="field">Nama pengguna<input value={username} onChange={(event) => setUsername(event.target.value)} required /></label>}<label className="field">Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label><label className="field">Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={8} required /></label><button className="submit" type="submit">{authMode === "login" ? "Masuk" : "Daftar"}</button></form><div className="switch"><button className="logout" onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setMessage(""); }}>{authMode === "login" ? "Belum punya akun? Daftar" : "Sudah punya akun? Masuk"}</button></div>{message && <div className="notice"><strong>{message}</strong></div>}</section></div></div></main>
  );

  return <main className="dashboard"><div className="shell"><header className="topline"><span className="wordmark">ZAZOUIM</span><span className="muted">{userEmail}<button className="logout" onClick={logout}>Keluar</button></span></header><section className="dash-head"><div><span className="mono">Workspace penelitian</span><h1>Masukannya dulu.<br />Strukturnya menyusul.</h1></div><p>Project, sumber, revisi, dan checkpoint berada di satu tempat. Proses AI belum dijalankan tanpa tindakanmu.</p></section><div className="dash-grid"><section className="panel"><span className="mono">Project</span><h2>Project terakhir</h2>{projects.length ? <div className="project-list">{projects.map((project) => <div className="project-row" key={project.id}><div><strong>{project.title}</strong><span className="muted">{project.workflow} · {project.current_step}</span></div><span className="mono">{project.status}</span></div>)}</div> : <p className="empty">Belum ada project cloud.</p>}</section><section className="panel"><span className="mono">Intake</span><h2>Buat project</h2><form onSubmit={createProject}><label className="field">Judul penelitian<input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Judul yang sudah disetujui" required /></label><label className="field">Tahap kerja<select value={workflow} onChange={(event) => setWorkflow(event.target.value)}><option value="sempro">Sempro</option><option value="proposal">Proposal</option><option value="chapter-1">Bab 1</option><option value="chapter-2">Bab 2</option><option value="chapter-3">Bab 3</option><option value="journal">Jurnal</option><option value="custom">Custom</option></select></label><button className="submit" type="submit">Simpan project</button></form>{message && <div className="notice"><strong>{message}</strong></div>}</section></div></div></main>;
}
