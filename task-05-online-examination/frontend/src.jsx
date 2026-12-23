import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8005";
let token = sessionStorage.getItem("examdesk-token");

async function api(path, method = "GET", data) {
  let response;
  try {
    response = await fetch(BASE + path, {
      method, headers: { ...(token ? { Authorization: "Bearer " + token } : {}),
        ...(data ? { "Content-Type": "application/json" } : {}) },
      body: data ? JSON.stringify(data) : undefined,
    });
  } catch { throw new Error("Could not reach the backend. Check your connection and try again."); }
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Check the form values and try again.");
  return result;
}

function useData(path) {
  const [state, setState] = useState({});
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    api(path).then(data => active && setState({ path, retry, data }))
      .catch(error => active && setState({ path, retry, error: error.message }));
    return () => { active = false; };
  }, [path, retry]);
  return { ...(state.path === path && state.retry === retry ? state : {}), reload: () => setRetry(n => n + 1) };
}

function Pending({ result }) {
  return <div className="panel empty">{result.error ? <><p role="alert">{result.error}</p><button onClick={result.reload}>Try again</button></> : <span className="loader" role="status">Loading…</span>}</div>;
}

const percent = row => Math.round(100 * row.score / row.total);
const dateText = value => new Date(value).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
const letters = "ABCD";
function Logo() { return <div className="logo"><span className="logo-icon">E<span>✓</span></span><strong>ExamDesk</strong></div>; }
function ErrorMessage({ error }) { return error ? <p className="error" role="alert">{error}</p> : null; }

function SignIn({ onLogin }) {
  const [register, setRegister] = useState(false);
  const [values, setValues] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const result = await api(register ? "/auth/register" : "/auth/login", "POST", values);
      token = result.token; sessionStorage.setItem("examdesk-token", token);
      onLogin(result.user);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  const fillDemo = admin => {
    setRegister(false);
    setValues({ name: "", email: (admin ? "admin" : "student") + "@examdesk.example.com", password: admin ? "AdminDemo123!" : "StudentDemo123!" });
    setError("");
  };
  return <div className="login-layout">
    <section className="login-art"><Logo/><div className="login-art-main"><div className="orbit orbit-one"/><div className="orbit orbit-two"/>
      <p className="eyebrow">ONLINE EXAMINATION</p><h1>Make every<br/>attempt count.</h1>
      <p>Practice at your pace, take timed assessments and review your performance in one place.</p>
      <div className="mock-paper"><div className="mock-top"><span>Python Foundations</span><span>4 / 5 correct</span></div><div className="mock-line"/><div className="mock-answer"><span>✓</span><div><b>Assessment completed</b><small>Results calculated automatically</small></div><strong>80%</strong></div></div>
    </div><p className="login-foot">ExamDesk · Assessment workspace</p></section>
    <main className="login-main"><div className="login-form"><p className="eyebrow muted">ASSESSMENT PORTAL</p><h2>{register ? "Create an account" : "Welcome back"}</h2><p className="muted">{register ? "Register to access available exams." : "Sign in to access your examination workspace."}</p>
      <form onSubmit={submit}><ErrorMessage error={error}/>
        {register && <label>Full name<input required minLength={2} value={values.name} onChange={e => setValues({ ...values, name: e.target.value })}/></label>}
        <label>Email address<input type="email" required autoComplete="username" value={values.email} onChange={e => setValues({ ...values, email: e.target.value })}/></label>
        <label>Password<input type="password" required minLength={8} autoComplete={register ? "new-password" : "current-password"} value={values.password} onChange={e => setValues({ ...values, password: e.target.value })}/></label>
        <button className="primary wide" disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>
      </form><p className="switch">{register ? "Already have an account?" : "New student?"} <button className="text-btn" onClick={() => { setRegister(!register); setError(""); }}>{register ? "Sign in" : "Create an account"}</button></p>
      <div className="demo-box"><b>Try the demo</b><div><button onClick={() => fillDemo(false)}>Student</button><button onClick={() => fillDemo(true)}>Administrator</button></div></div>
    </div></main>
  </div>;
}

function Dashboard({ user, go }) {
  const result = useData("/exams");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);
  if (!result.data) return <Pending result={result}/>;
  const exams = result.data;
  const completed = exams.filter(e => e.attempt?.submitted);
  const active = exams.filter(e => e.attempt && !e.attempt.submitted);
  const average = completed.length ? Math.round(completed.reduce((sum, e) => sum + percent(e.attempt), 0) / completed.length) : null;
  async function start(exam) {
    setBusy(exam.id); setError("");
    try { const attempt = await api("/exams/" + exam.id + "/start", "POST"); go("attempt/" + attempt.id); }
    catch (err) { setError(err.message); }
    finally { setBusy(null); }
  }
  return <>
    <div className="welcome"><div><p className="eyebrow">YOUR LEARNING SPACE</p><h1>Welcome, {user.name.split(" ")[0]}.</h1><p>Pick an assessment to begin. Your progress is saved as you go.</p></div><div className="welcome-art"><div className="ring"/><div className="mini-paper"><div/><div/><div/><span>✓</span></div></div></div>
    <div className="stats"><Stat label="Available exams" value={exams.length} icon="▤"/><Stat label="Completed" value={completed.length} icon="✓"/><Stat label="In progress" value={active.length} icon="◷"/><Stat label="Average score" value={average === null ? "—" : average + "%"} icon="↗"/></div>
    <div className="section-title"><div><h2>Available assessments</h2><p>Choose a subject and make a start.</p></div><span className="muted">{exams.length} exams</span></div>
    <ErrorMessage error={error}/><div className="exam-grid">{exams.map((exam, i) => <article className="exam-card" key={exam.id} style={{ "--delay": i * 70 + "ms" }}>
      <div className={"subject-icon subject-" + (i % 3)}>{["{ }", "▦", "⌘"][i % 3]}</div><span className="subject-label">{exam.subject}</span>
      <h3>{exam.title}</h3><p>{exam.description}</p><div className="exam-meta"><span>◷ {exam.minutes} min</span><span>▤ {exam.count} questions</span></div>
      <button className={exam.attempt?.submitted ? "secondary wide" : "primary wide"} disabled={busy !== null} onClick={() => start(exam)}>{exam.attempt?.submitted ? "View result" : exam.attempt ? "Resume test" : "Start test"} <span>→</span></button>
    </article>)}</div>{!exams.length && <div className="panel empty">No published assessments yet.</div>}
  </>;
}
function Stat({ label, value, icon }) { return <div className="stat"><span className="stat-icon">{icon}</span><div><span>{label}</span><strong>{value}</strong></div></div>; }

function AttemptScreen({ id, go }) {
  const result = useData("/attempts/" + id);
  if (!result.data) return <Pending result={result}/>;
  if (result.data.submitted) return <Review attempt={result.data} go={go}/>;
  return <TestRoom key={id} attempt={result.data} onFinish={result.reload} go={go}/>;
}

function TestRoom({ attempt, onFinish, go }) {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState(attempt.answers);
  const [remaining, setRemaining] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [confirm, setConfirm] = useState(false);
  const end = useRef(Date.now() + new Date(attempt.deadline).getTime() - new Date(attempt.server_time).getTime());
  const timerSubmitted = useRef(false);
  const count = Object.keys(answers).length;
  const current = attempt.questions[index];
  async function finish() {
    setBusy(true); setError("");
    try { await api("/attempts/" + attempt.id + "/submit", "POST"); onFinish(); }
    catch (err) { setError(err.message); timerSubmitted.current = false; }
    finally { setBusy(false); }
  }
  useEffect(() => {
    function tick() {
      const seconds = Math.max(0, Math.ceil((end.current - Date.now()) / 1000));
      setRemaining(seconds);
      if (seconds === 0 && !timerSubmitted.current) { timerSubmitted.current = true; finish(); }
    }
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, []);
  async function choose(choice) {
    setBusy(true); setError("");
    try {
      await api("/attempts/" + attempt.id + "/answer", "PUT", { index, choice });
      setAnswers(old => ({ ...old, [index]: choice }));
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  const clock = String(Math.floor(remaining / 60)).padStart(2, "0") + ":" + String(remaining % 60).padStart(2, "0");
  return <><div className="test-header"><div><button className="text-btn back-link" onClick={() => go("exams")}>← Assessments</button><h1>{attempt.exam.title}</h1></div><div className={"timer " + (remaining < 60 ? "urgent" : "")}><span>TIME REMAINING</span><strong>{clock}</strong></div></div>
    <div className="test-layout"><section className="panel question-panel"><div className="question-top"><b>Question {index + 1} of {attempt.total}</b><span>{count} answered</span></div><div className="progress"><i style={{ width: 100 * count / attempt.total + "%" }}/></div>
      <h2>{current.prompt}</h2><ErrorMessage error={error}/><div className="answers">{current.options.map((option, n) => <button key={n} disabled={busy || remaining === 0} onClick={() => choose(n)} className={"answer " + (answers[index] === n ? "chosen" : "")} aria-pressed={answers[index] === n}><span className="letter">{letters[n]}</span><span>{option}</span><span className="radio"/></button>)}</div>
      <div className="question-nav"><button disabled={index === 0 || busy} onClick={() => setIndex(index - 1)}>← Previous</button><button className="primary" disabled={busy} onClick={() => index === attempt.total - 1 ? setConfirm(true) : setIndex(index + 1)}>{index === attempt.total - 1 ? "Review submission" : "Next question →"}</button></div>
    </section><aside className="panel navigator"><h3>Question navigator</h3><p>Select any question to revisit it.</p><div className="question-grid">{attempt.questions.map((_, n) => <button key={n} disabled={busy} onClick={() => setIndex(n)} className={(answers[n] !== undefined ? "answered " : "") + (n === index ? "current" : "")}>{n + 1}</button>)}</div><div className="legend"><span><i className="done"/> Answered</span><span><i/> Unanswered</span></div><button className="primary wide" disabled={busy} onClick={() => setConfirm(true)}>Submit test</button><p className="muted">Answers save immediately. The timer continues if you leave.</p></aside></div>
    {confirm && <div className="overlay"><section className="panel modal" role="dialog" aria-modal="true" aria-label="Confirm submission"><h2>Submit your test?</h2><p>{count} of {attempt.total} questions answered. {attempt.total - count ? "Unanswered questions will receive zero marks." : "All questions are answered."} Your submission is final.</p><ErrorMessage error={error}/><div className="row"><button disabled={busy} onClick={() => setConfirm(false)}>Keep working</button><button className="primary" disabled={busy} onClick={finish}>Submit now</button></div></section></div>}
  </>;
}

function Review({ attempt, go }) {
  const score = percent(attempt);
  return <><button className="text-btn back-link" onClick={() => go("results")}>← Results</button><div className="result-hero panel"><div className="score-ring" style={{ "--score": score + "%" }}><div><strong>{score}%</strong><span>Final score</span></div></div><div><p className="eyebrow muted">ASSESSMENT COMPLETE</p><h1>{attempt.exam.title}</h1><p>{attempt.score} of {attempt.total} correct · Submitted {dateText(attempt.submitted)}</p><button className="primary" onClick={() => go("exams")}>Back to assessments</button></div></div>
    <div className="section-title"><div><h2>Answer review</h2><p>Review your choices and the explanation for each question.</p></div></div>
    <div className="review-list">{attempt.questions.map((q, n) => {
      const choice = attempt.answers[n], correct = choice === q.correct;
      return <article className="panel review-card" key={n}><div className="review-top"><h3>{n + 1}. {q.prompt}</h3><span className={"badge " + (correct ? "green" : "red")}>{correct ? "Correct" : choice === undefined ? "Unanswered" : "Incorrect"}</span></div><div className="review-choices">{q.options.map((option, i) => <div key={i} className={i === q.correct ? "right" : i === choice ? "wrong" : ""}>{letters[i]}. {option} {i === choice && <small> · Your answer</small>} {i === q.correct && <small> · Correct answer</small>}</div>)}</div><p className="explanation">{q.explanation}</p></article>;
    })}</div></>;
}

function Results({ go }) {
  const result = useData("/results");
  if (!result.data) return <Pending result={result}/>;
  const rows = result.data;
  return <><div className="page-title"><h1>My performance</h1><p>Review your completed assessments and track your scores.</p></div><div className="stats three"><Stat label="Tests completed" value={rows.length} icon="✓"/><Stat label="Average score" value={rows.length ? Math.round(rows.reduce((sum, r) => sum + percent(r), 0) / rows.length) + "%" : "—"} icon="↗"/><Stat label="Best score" value={rows.length ? Math.max(...rows.map(percent)) + "%" : "—"} icon="★"/></div>
    <section className="panel"><h2>Results history</h2>{rows.length ? <div className="result-list">{rows.map(r => <div key={r.id} className="result-row"><div><b>{r.exam.title}</b><small>{r.exam.subject} · {dateText(r.submitted)}</small></div><div className="result-score"><div className="progress"><i style={{ width: percent(r) + "%" }}/></div><b>{percent(r)}%</b></div><button onClick={() => go("attempt/" + r.id)}>Review →</button></div>)}</div> : <div className="empty"><p>No completed tests yet.</p><button className="primary" onClick={() => go("exams")}>Browse assessments</button></div>}</section></>;
}

function AdminExams({ go }) {
  const result = useData("/admin/exams");
  const [error, setError] = useState("");
  const [working, setWorking] = useState(null);
  async function publish(id) {
    setWorking(id); setError("");
    try { await api("/admin/exams/" + id + "/publish", "POST"); result.reload(); }
    catch (err) { setError(err.message); }
    finally { setWorking(null); }
  }
  return <><div className="page-title row"><div><h1>Manage examinations</h1><p>Create assessments, prepare questions and publish them to students.</p></div><button className="primary" onClick={() => go("edit/new")}>+ New exam</button></div><ErrorMessage error={error}/>
    {!result.data ? <Pending result={result}/> : <section className="panel"><h2>Examination library</h2><div className="table-wrap"><table><thead><tr>{["Examination", "Duration", "Questions", "Status", "Actions"].map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{result.data.map(e => <tr key={e.id}><td><b>{e.title}</b><small>{e.subject}</small></td><td>{e.minutes} min</td><td>{e.count}</td><td><span className={"badge " + (e.published ? "green" : "")}>{e.published ? "Published" : "Draft"}</span></td><td><div className="row"><button onClick={() => go("edit/" + e.id)}>{e.published ? "View" : "Edit"}</button>{!e.published && <button className="primary" disabled={working !== null} onClick={() => publish(e.id)}>Publish</button>}</div></td></tr>)}</tbody></table></div></section>}
  </>;
}
const blankQuestion = () => ({ prompt: "", options: ["", "", "", ""], correct: 0, explanation: "" });
function ExamEditor({ id, go }) {
  const result = useData("/admin/exams");
  if (!result.data) return <Pending result={result}/>;
  const exam = id === "new" ? null : result.data.find(e => String(e.id) === id);
  if (id !== "new" && !exam) return <p>Exam unavailable.</p>;
  return <Editor key={id} exam={exam} go={go}/>;
}
function Editor({ exam, go }) {
  const [form, setForm] = useState(exam || { title: "", subject: "", description: "", minutes: 10, questions: [blankQuestion()] });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const locked = exam?.published;
  const update = (key, value) => setForm(old => ({ ...old, [key]: value }));
  const changeQuestion = (index, key, value) => update("questions", form.questions.map((q, n) => n === index ? { ...q, [key]: value } : q));
  async function save(e) {
    e.preventDefault(); setBusy(true); setError("");
    try { await api(exam ? "/admin/exams/" + exam.id : "/admin/exams", exam ? "PUT" : "POST", form); go("manage"); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <><button className="text-btn back-link" onClick={() => go("manage")}>← Examinations</button><div className="page-title"><h1>{locked ? "Published examination" : exam ? "Edit examination" : "Create examination"}</h1><p>{locked ? "Published questions are locked so existing results stay consistent." : "Draft your exam and its answer key. Publish it from the examination library."}</p></div>
    <form onSubmit={save}><ErrorMessage error={error}/><fieldset disabled={locked || busy} className="panel editor-section"><h2>Exam details</h2><div className="form-grid"><label>Title<input required value={form.title} onChange={e => update("title", e.target.value)}/></label><label>Subject<input required value={form.subject} onChange={e => update("subject", e.target.value)}/></label><label>Duration (minutes)<input type="number" min={1} max={180} required value={form.minutes} onChange={e => update("minutes", Number(e.target.value))}/></label><label>Description<textarea required value={form.description} onChange={e => update("description", e.target.value)}/></label></div></fieldset>
      {form.questions.map((q, n) => <fieldset disabled={locked || busy} className="panel editor-section" key={n}><div className="row"><h2>Question {n + 1}</h2>{!locked && form.questions.length > 1 && <button type="button" onClick={() => update("questions", form.questions.filter((_, i) => i !== n))}>Remove</button>}</div><label>Question prompt<input required value={q.prompt} onChange={e => changeQuestion(n, "prompt", e.target.value)}/></label><div className="form-grid">{q.options.map((option, i) => <label key={i}>Option {letters[i]}<input required value={option} onChange={e => changeQuestion(n, "options", q.options.map((v, j) => i === j ? e.target.value : v))}/></label>)}</div><label>Correct answer<select value={q.correct} onChange={e => changeQuestion(n, "correct", Number(e.target.value))}>{[0,1,2,3].map(i => <option value={i} key={i}>Option {letters[i]}</option>)}</select></label><label>Explanation<textarea required value={q.explanation} onChange={e => changeQuestion(n, "explanation", e.target.value)}/></label></fieldset>)}
      {!locked && <div className="row"><button type="button" disabled={form.questions.length >= 50 || busy} onClick={() => update("questions", [...form.questions, blankQuestion()])}>+ Add question</button><button className="primary" disabled={busy}>{busy ? "Saving…" : "Save draft"}</button></div>}</form></>;
}
function downloadCsv(rows) {
  const headers = ["Student", "Email", "Exam", "Status", "Score", "Total", "Percentage", "Submitted"];
  const content = [headers, ...rows.map(r => [r.student, r.email, r.exam.title, r.submitted ? "Completed" : "In progress", r.score ?? "", r.total, r.submitted ? percent(r) : "", r.submitted || ""])]
    .map(row => row.map(v => '"' + String(v).replace(/^[=+@-]/, "'$&").replaceAll('"', '""') + '"').join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: "exam-performance.csv" });
  link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function AdminReport() {
  const result = useData("/admin/report");
  const [filter, setFilter] = useState("");
  if (!result.data) return <Pending result={result}/>;
  const rows = result.data.filter(r => (r.student + " " + r.email + " " + r.exam.title).toLowerCase().includes(filter.toLowerCase()));
  const completed = rows.filter(r => r.submitted);
  return <><div className="page-title row"><div><h1>Performance reports</h1><p>Monitor submissions and export scores for assessment review.</p></div><button className="primary" onClick={() => downloadCsv(rows)}>↓ Export CSV</button></div><div className="stats three"><Stat label="Total attempts" value={rows.length} icon="▤"/><Stat label="Completed" value={completed.length} icon="✓"/><Stat label="Average score" value={completed.length ? Math.round(completed.reduce((sum, r) => sum + percent(r), 0) / completed.length) + "%" : "—"} icon="↗"/></div>
    <section className="panel"><div className="row"><h2>Candidate results</h2><input className="filter-input" aria-label="Search results" placeholder="Search student or exam" value={filter} onChange={e => setFilter(e.target.value)}/></div><div className="table-wrap"><table><thead><tr>{["Candidate", "Examination", "Status", "Score", "Submitted"].map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map(r => <tr key={r.id}><td><b>{r.student}</b><small>{r.email}</small></td><td>{r.exam.title}</td><td><span className={"badge " + (r.submitted ? "green" : "")}>{r.submitted ? "Completed" : "In progress"}</span></td><td>{r.submitted ? r.score + "/" + r.total + " (" + percent(r) + "%)" : "—"}</td><td>{r.submitted ? dateText(r.submitted) : "—"}</td></tr>)}</tbody></table></div>{!rows.length && <p className="empty">No matching attempts.</p>}</section></>;
}

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(token));
  const [route, setRoute] = useState(window.location.hash.slice(1) || "");
  useEffect(() => {
    const change = () => setRoute(window.location.hash.slice(1));
    window.addEventListener("hashchange", change);
    if (token) api("/auth/me").then(setUser).catch(() => { token = null; sessionStorage.removeItem("examdesk-token"); }).finally(() => setLoading(false));
    return () => window.removeEventListener("hashchange", change);
  }, []);
  function go(path) { window.location.hash = path; }
  function onLogin(person) { setUser(person); go(person.role === "admin" ? "manage" : "exams"); }
  async function signOut() {
    try { await api("/auth/logout", "POST"); } finally { token = null; sessionStorage.removeItem("examdesk-token"); setUser(null); go(""); }
  }
  if (loading) return <div className="center">Loading workspace…</div>;
  if (!user) return <SignIn onLogin={onLogin}/>;
  const admin = user.role === "admin";
  const nav = admin ? [["manage", "Examinations", "▤"], ["report", "Performance reports", "↗"]] : [["exams", "Assessments", "▤"], ["results", "My results", "↗"]];
  const [page, id] = route.split("/");
  let content = admin ? <AdminExams go={go}/> : <Dashboard user={user} go={go}/>;
  if (admin && page === "report") content = <AdminReport/>;
  if (admin && page === "edit") content = <ExamEditor id={id} go={go}/>;
  if (!admin && page === "results") content = <Results go={go}/>;
  if (!admin && page === "attempt") content = <AttemptScreen id={id} go={go}/>;
  return <div className="workspace"><aside className="sidebar"><Logo/><div className="role-label">{admin ? "ADMINISTRATOR" : "STUDENT WORKSPACE"}</div><nav>{nav.map(([path, text, icon]) => <button key={path} className={page === path || (!page && path === nav[0][0]) ? "active" : ""} onClick={() => go(path)}><span>{icon}</span>{text}</button>)}</nav><div className="sidebar-bottom"><div className="avatar">{user.name.charAt(0)}</div><div><b>{user.name}</b><small>{admin ? "Administrator" : "Student"}</small></div></div><button className="logout" onClick={signOut}>⇥ Sign out</button></aside><div className="main-area"><header className="topbar"><span>{admin ? "Administration" : "Student portal"} <i>/</i> {nav.find(n => n[0] === page)?.[1] || (page === "attempt" ? "Examination" : "Workspace")}</span><span className="top-date">{dateText(new Date())}</span></header><main className="content" key={route}>{content}</main></div></div>;
}

createRoot(document.getElementById("root")).render(<App/>);
