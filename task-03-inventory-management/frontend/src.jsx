import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import config from "./config";
import "./style.css";

const { title, label, route, fields, columns, identity } = config;
const inventory = label === "product";
const staff = label === "employee";
const api = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8013";
const today = () => new Date().toLocaleDateString("en-CA");

async function request(path, method = "GET", data) {
  let response;
  try {
    response = await fetch(api + path, {
      method,
      headers: data ? { "Content-Type": "application/json" } : undefined,
      body: data ? JSON.stringify(data) : undefined,
    });
  } catch {
    throw new Error("Could not reach the server. Check that the backend is running.");
  }
  if (response.status === 204) return;
  if (response.ok) return response.json();
  const detail = (await response.json().catch(() => ({}))).detail;
  const error = new Error(typeof detail === "string" ? detail : "Check the entries below and try again.");
  if (Array.isArray(detail)) {
    error.fields = Object.fromEntries(detail.map(item => [item.loc.at(-1), item.msg]));
    if (method === "GET") error.message = detail.map(item => item.msg).join(" ");
  } else if (!detail) {
    error.message = "The server could not complete the request.";
  }
  throw error;
}

function useData(path) {
  const [result, setResult] = useState({});
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!path) return;
    let current = true;
    request(path)
      .then(data => { if (current) setResult({ path, attempt, data }); })
      .catch(error => { if (current) setResult({ path, attempt, error: error.message }); });
    return () => { current = false; };
  }, [path, attempt]);
  return {
    ...(result.path === path && result.attempt === attempt ? result : {}),
    reload: () => setAttempt(value => value + 1),
  };
}

function Loading({ result }) {
  if (result.error) return <div className="empty" role="alert"><p>{result.error}</p><button onClick={result.reload}>Try again</button></div>;
  return <p className="empty" role="status">Loading…</p>;
}

function Form({ schema, initial = {}, submit, cancel, options, action = "Save changes" }) {
  const [values, setValues] = useState(initial);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  async function send(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const payload = Object.fromEntries(schema.map(([key, , type]) => {
      const value = values[key] ?? "";
      if (type === "active") return [key, value !== "false" && value !== false];
      if (["number", "department"].includes(type)) return [key, value === "" ? null : Number(value)];
      return [key, value];
    }));
    try { await submit(payload); }
    catch (issue) { setError(issue); }
    finally { setBusy(false); }
  }
  return <form className="card form" onSubmit={send}>
    {error && <p className="error" role="alert">{error.message}</p>}
    <div className="fields">
      {schema.map(([key, text, type = "text", min, max]) => {
        const props = {
          "aria-label": text,
          value: values[key] ?? "", required: true, disabled: busy,
          onChange: event => setValues({ ...values, [key]: event.target.value }),
          "aria-invalid": Boolean(error?.fields?.[key]),
          "aria-describedby": error?.fields?.[key] ? key + "-error" : undefined,
        };
        return <label key={key}>{text}
          {type === "department" ? <select {...props}><option value="">Choose department</option>{options.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
            : type === "active" ? <select {...props}><option value="true">Active</option><option value="false">Inactive</option></select>
            : <input {...props} type={type} min={min} max={max}/>}
          {error?.fields?.[key] && <small id={key + "-error"} className="error">{error.fields[key]}</small>}
        </label>;
      })}
    </div>
    {schema.some(([key]) => key === "active") && <p className="muted">Inactive employees stay on record and appear in headcount reports.</p>}
    <div className="actions"><button type="button" onClick={cancel} disabled={busy}>Cancel</button><button className="primary" disabled={busy}>{busy ? "Saving…" : action}</button></div>
  </form>;
}

function Table({ headers, children, caption }) {
  return <div className="card table-wrap" tabIndex={0} role="region" aria-label={caption}>
    <table><thead><tr>{headers.map(text => <th scope="col" key={text}>{text}</th>)}</tr></thead><tbody>{children}</tbody></table>
  </div>;
}

function Confirm({ heading, details, action, submit, cancel }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <section className="card form">
    <h2>{heading}</h2><p>{details}</p>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="actions"><button onClick={cancel} autoFocus disabled={busy}>Cancel</button>
      <button className="danger" disabled={busy} onClick={async () => {
        setBusy(true);
        try { await submit(); }
        catch (issue) { setError(Object.values(issue.fields || {})[0] || issue.message); }
        finally { setBusy(false); }
      }}>{action}</button>
    </div>
  </section>;
}

function csv(rows, filename) {
  const content = rows.map(row => row.map(value => {
    let cell = String(value ?? "");
    if (typeof value === "string" && /^[=+@\-\s]/.test(cell)) cell = "'" + cell;
    return '"' + cell.replaceAll('"', '""') + '"';
  }).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\uFEFF", content], { type: "text/csv;charset=utf-8" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Report() {
  const [dates, setDates] = useState({ start: "", end: today() });
  const params = new URLSearchParams(Object.entries(dates).filter(([, value]) => value));
  const result = useData(inventory ? "/report?" + params : "/report");
  const { data } = result;
  if (staff) {
    const rows = data ? [...data.rows, { department: "Organization total", ...data.totals }] : [];
    const headers = ["Department", "Active", "Inactive", "Total"];
    return <>
      <div className="section-heading"><h2>Headcount by department</h2><button disabled={!data} onClick={() => csv([headers, ...rows.map(Object.values)], "headcount.csv")}>Export CSV</button></div>
      {data ? <Table headers={headers} caption="Department headcount">{rows.map((row, index) =>
        <tr key={index} className={index === rows.length - 1 ? "total" : ""}>
          <th scope="row">{row.department}</th><td>{row.active}</td><td>{row.inactive}</td><td>{row.total}</td>
        </tr>)}</Table> : <Loading result={result}/>}
    </>;
  }
  const movementHeaders = ["Date", "Product", "Type", "Quantity", "Reference"];
  const stockHeaders = ["SKU", "Product", "Balance", "Unit"];
  const movements = data?.movements.map(row => [row.day, row.sku + " · " + row.name, row.kind, row.quantity, row.note]) || [];
  return <>
    <div className="section-heading"><h2>Movement history</h2><button disabled={!data} onClick={() => csv([
      ["Stock as of " + data.end], stockHeaders, ...data.stock.map(row => [row.sku, row.name, row.balance, row.unit]),
      [], ["Movements"], movementHeaders, ...movements,
    ], "inventory-report.csv")}>Export CSV</button></div>
    <div className="filters">
      <label>From<input type="date" value={dates.start} onChange={event => setDates({ ...dates, start: event.target.value })}/></label>
      <label>Through<input type="date" value={dates.end} onChange={event => setDates({ ...dates, end: event.target.value })}/></label>
    </div>
    {data ? <>
      {movements.length ? <Table headers={movementHeaders} caption="Stock movements">{movements.map((row, index) =>
        <tr key={data.movements[index].id}>{row.map((value, column) => <td key={column}>{value}</td>)}</tr>)}</Table>
        : <p className="empty">No movements in this date range.</p>}
      <h2>Stock as of {data.end}</h2>
      <Table headers={stockHeaders} caption="Historical stock">{data.stock.map(row => <tr key={row.sku}><td>{row.sku}</td><td>{row.name}</td><td>{row.balance}</td><td>{row.unit}</td></tr>)}</Table>
    </> : <Loading result={result}/>}
  </>;
}

function App() {
  const [path, setPath] = useState(window.location.hash.slice(1) || "/");
  const [filters, setFilters] = useState({});
  const [page, setPage] = useState(1);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    function change() { setPath(window.location.hash.slice(1) || "/"); }
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const [, segment, key, mode] = path.split("/");
  const atRegister = segment === "";
  const atDepartments = staff && segment === "departments";
  const atReport = segment === "report";
  const selected = segment === route.slice(1) && /^\d+$/.test(key || "");
  const params = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  if (staff) params.set("page", page);
  const collection = useData(atRegister ? route + "?" + params : null);
  const options = useData(inventory ? "/categories" : "/departments");
  const detail = useData(selected ? route + "/" + key : null);
  const choices = options.data || [];
  const department = atDepartments && choices.find(item => String(item.id) === key);
  const rows = staff ? collection.data?.rows : collection.data;

  function navigate(target) {
    setNotice("");
    window.location.hash = target;
  }
  function refresh(target, message) {
    collection.reload();
    detail.reload();
    options.reload();
    navigate(target);
    setNotice(message);
  }
  function filter(event) {
    setFilters({ ...filters, [event.target.name]: event.target.value });
    setPage(1);
  }
  function clear() {
    setFilters({});
    setPage(1);
  }
  function cell(row, field) {
    if (staff && field === "department_id") return choices.find(item => item.id === row.department_id)?.name || "Department " + row.department_id;
    if (field === "active") return <span className={row.active ? "pill" : "pill muted"}>{row.active ? "Active" : "Inactive"}</span>;
    if (field === "level") return row.archived ? "Archived" : row.stock <= row.reorder ? <span className="pill low">Reorder</span> : "In stock";
    if (field === "stock") return row.stock + " " + row.unit;
    return row[field];
  }
  function itemPath(row) { return route + "/" + row.id; }

  let content;
  if (atRegister) {
    const filtered = Object.values(filters).some(Boolean);
    content = <>
      <div className="stock-overview">
        <div><span>PRODUCTS IN VIEW</span><strong>{rows?.length ?? "—"}</strong></div>
        <div><span>REORDER ALERTS</span><strong>{rows ? rows.filter(row => !row.archived && row.stock <= row.reorder).length : "—"}</strong></div>
        <div><span>OUT OF STOCK</span><strong>{rows ? rows.filter(row => !row.archived && row.stock === 0).length : "—"}</strong></div>
      </div>
      <div className="section-heading"><h2>Stock register</h2><a className="button primary" href={"#" + route + "/new"}>+ Add product</a></div>
      <div className="filters">
        <label className="search">Search<input type="search" name="q" placeholder={config.search} value={filters.q || ""} onChange={filter}/></label>
        <label>{inventory ? "Category" : "Department"}
          <select aria-label={inventory ? "Category" : "Department"} name={inventory ? "category" : staff ? "department_id" : "department"} value={filters.category || filters.department_id || filters.department || ""} onChange={filter}>
            <option value="">All {inventory ? "categories" : "departments"}</option>
            {choices.map(item => <option key={staff ? item.id : item} value={staff ? item.id : item}>{staff ? item.name : item}</option>)}
          </select>
        </label>
        {label === "student" ? <label>Semester<select aria-label="Semester" name="semester" value={filters.semester || ""} onChange={filter}><option value="">All semesters</option>
          {Array.from({ length: 8 }, (_, index) => <option key={index} value={index + 1}>{index + 1}</option>)}</select></label>
          : <label>Status<select aria-label="Status" name="status" value={filters.status || ""} onChange={filter}>
            {(staff ? [["", "All statuses"], ["active", "Active"], ["inactive", "Inactive"]] :
              [["", "Active products"], ["low", "At reorder level"], ["healthy", "Above reorder level"], ["archived", "Archived"]])
              .map(([value, text]) => <option key={value} value={value}>{text}</option>)}</select></label>}
        {filtered && <button onClick={clear}>Clear filters</button>}
      </div>
      {options.error && <p role="alert" className="error">{options.error} <button onClick={options.reload}>Retry options</button></p>}
      {!rows ? <Loading result={collection}/> : rows.length ? <>
        <Table headers={[...columns.map(([, name]) => name), "Actions"]} caption={title}>
          {rows.map(row => <tr key={row.id}>{columns.map(([field]) => <td key={field}>
            {field === "name" ? <a className="stock-name" href={"#" + itemPath(row)}>{row.name}</a> : field === "stock" ? <div className="stock-quantity"><strong>{row.stock}</strong><small>{row.unit}</small><span className="stock-meter" aria-hidden="true"><i style={{width: Math.min(100, row.stock / Math.max(1, row.reorder * 2) * 100) + "%"}}/></span></div> : cell(row, field)}</td>)}
            <td><div className="row-actions">
              {inventory && !row.archived ? <>
                <a href={"#" + itemPath(row) + "/receipt"}>Receive</a><a href={"#" + itemPath(row) + "/issue"}>Issue</a>
              </> : <a href={"#" + itemPath(row)} aria-label={"Open " + row.name}>Open</a>}
            </div></td>
          </tr>)}
        </Table>
        <div className="list-footer"><span>{staff ? collection.data.total : rows.length} {staff ? "employees" : inventory ? "products" : "students"}</span>
          {staff && <div className="row-actions"><button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page}</span>
            <button disabled={page * collection.data.per_page >= collection.data.total} onClick={() => setPage(page + 1)}>Next</button></div>}
        </div>
      </> : <div className="card empty"><p>{filtered ? "No records match these filters." : page > 1 ? "There are no records on this page." : "There are no records in the register yet."}</p>
        {filtered ? <button onClick={clear}>Clear filters</button> : page > 1 ? <button onClick={() => setPage(page - 1)}>Previous page</button> :
          <a className="button primary" href={"#" + route + "/new"}>Add {label}</a>}</div>}
    </>;
  } else if (atDepartments) {
    if (!options.data) content = <Loading result={options}/>;
    else if (key === "new" || (department && mode === "edit")) content = <>
      <h2>{department ? "Rename department" : "Add department"}</h2>
      <Form key={path} schema={[["name", "Department name"]]} initial={department || {}} cancel={() => navigate("/departments")}
        submit={async values => {
          await request(department ? "/departments/" + key : "/departments", department ? "PUT" : "POST", values);
          refresh("/departments", "Department saved.");
        }}/>
    </>;
    else if (department && mode === "delete") content = <Confirm key={path} heading={"Delete " + department.name + "?"}
      details="All assigned employees must be transferred before a department can be deleted." action="Delete department"
      cancel={() => navigate("/departments")} submit={async () => {
        await request("/departments/" + key, "DELETE");
        refresh("/departments", "Department deleted.");
      }}/>;
    else content = <>
      <div className="section-heading"><h2>Departments</h2><a className="button primary" href="#/departments/new">Add department</a></div>
      {choices.length ? <Table headers={["Department", "Actions"]} caption="Departments">
        {choices.map(item => <tr key={item.id}><td>{item.name}</td><td><div className="row-actions">
          <a href={"#/departments/" + item.id + "/edit"}>Rename</a><a href={"#/departments/" + item.id + "/delete"}>Delete</a>
        </div></td></tr>)}
      </Table> : <p className="card empty">Add a department before registering employees.</p>}
    </>;
  } else if (atReport && (inventory || staff)) {
    content = <Report/>;
  } else if (selected && !detail.data) {
    content = <Loading result={detail}/>;
  } else if (selected || (segment === route.slice(1) && key === "new")) {
    const row = detail.data;
    const back = row ? itemPath(row) : "/";
    if (!row || mode === "edit") {
      const schema = fields.filter(([field]) => !(row && field === "opening"));
      content = <>
        <h2>{row ? "Edit " + row.name : "Add " + label}</h2>
        {staff && choices.length === 0 ? <p className="card empty"><a href="#/departments/new">Add a department</a> before assigning an employee.</p> :
          <Form key={path} schema={schema} initial={row || { active: true, opening: 0, reorder: 0 }} options={choices}
            action={row ? "Save changes" : "Add " + label} cancel={() => navigate(back)} submit={async values => {
              const saved = await request(row ? back : route, row ? "PUT" : "POST", values);
              refresh(itemPath(saved), row ? "Changes saved." : "Record added.");
            }}/>}
      </>;
    } else if (mode === "delete" || mode === "archive") {
      content = <Confirm key={path} heading={(inventory ? "Archive " : "Delete ") + row.name + "?"}
        details={row[identity] + (inventory ? " will keep its movement history and stop accepting new movements." : " will be permanently removed.")}
        action={inventory ? "Archive product" : "Delete " + label} cancel={() => navigate(back)}
        submit={async () => {
          await request(inventory ? back + "/archive" : back, inventory ? "POST" : "DELETE");
          refresh("/", inventory ? "Product archived." : "Record deleted.");
        }}/>;
    } else if (inventory && ["receipt", "issue"].includes(mode) && !row.archived) {
      const action = mode === "receipt" ? "Receive stock" : "Issue stock";
      content = <>
        <h2>{action}</h2><p>{row.name} · {row.sku} · {row.stock} {row.unit} on hand</p>
        <Form key={path} schema={[["quantity", "Quantity", "number", 1], ["day", "Movement date", "date"], ["note", "Reference or note"]]}
          initial={{ day: today() }} action={action} cancel={() => navigate("/")} submit={async values => {
            await request(back + "/movements/" + mode, "POST", values);
            refresh("/", "Stock movement recorded.");
          }}/>
      </>;
    } else content = <>
      <div className="section-heading"><h2>{row.name}</h2><a className="button primary" href={"#" + back + "/edit"}>Edit {label}</a></div>
      <section className="card form"><dl className="fields">
        {fields.filter(([field]) => field !== "opening").map(([field, caption]) => <div key={field}><dt>{caption}</dt><dd>{cell(row, field)}</dd></div>)}
        {inventory && <><div><dt>On hand</dt><dd>{cell(row, "stock")}</dd></div><div><dt>Stock status</dt><dd>{cell(row, "level")}</dd></div></>}
      </dl>
      <div className="actions">{(!inventory || !row.archived) && <a className="button outline-danger" href={"#" + back + (inventory ? "/archive" : "/delete")}>{inventory ? "Archive product" : "Delete " + label}</a>}</div></section>
    </>;
  } else content = <p className="empty">Page unavailable. <a href="#/">Return to the register</a></p>;

  return <>
    <header><div className="wrap top"><a className="brand" href="#/"><span className="mark">{config.mark}</span>{title}</a>
      {(staff || inventory) && <nav aria-label="Main navigation">
        <a aria-current={atRegister ? "page" : undefined} href="#/">{staff ? "Directory" : "Stock register"}</a>
        {staff && <a aria-current={atDepartments ? "page" : undefined} href="#/departments">Departments</a>}
        <a aria-current={atReport ? "page" : undefined} href="#/report">{staff ? "Headcount" : "History & report"}</a>
      </nav>}
    </div></header>
    <main className="wrap">
      {atRegister ? <div className="intro"><h1>{title}</h1><p>{config.description}</p></div>
        : <a className="back" href={atDepartments ? "#/departments" : "#/"}>← {atDepartments ? "Departments" : staff ? "Directory" : "Register"}</a>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {content}
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App/>);
