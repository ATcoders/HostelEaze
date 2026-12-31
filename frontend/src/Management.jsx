import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, Plus } from "lucide-react";
import { Modal, useRows, Pager, api, Tag, date, TEMP, useHub } from "./ui";
function Import({ mode }) {
  const { fail, refresh } = useHub(),
    [file, set] = useState(),
    [preview, show] = useState(),
    [busy, wait] = useState(false);
  async function submit(commit) {
    wait(true);
    try {
      const { data } = await api.post("/admin/import/" + mode, file, {
        params: { preview: commit ? preview.preview : "" },
        headers: { "Content-Type": "application/octet-stream" },
        timeout: 300000,
      });
      if (commit) {
        show(null);
        fail("Imported " + data.valid + " records");
        refresh();
      } else show(data);
    } catch (e) {
      fail(e);
    } finally {
      wait(false);
    }
  }
  return (
    <article>
      <h3>Import {mode}</h3>
      <p>
        CSV or XLSX ·{" "}
        {mode === "students"
          ? "name, email, enrollment, category (boys or girls)"
          : "block, floor, room, seat, enrollment"}
      </p>
      <div className="tools">
        <input
          type="file"
          accept=".csv,.xlsx"
          onChange={(e) => {
            set(e.target.files[0]);
            show(null);
          }}
        />
        <button disabled={!file || busy} onClick={() => submit(false)}>
          {busy ? "Processing…" : "Preview import"}
        </button>
      </div>
      {preview && (
        <>
          <h3>
            {preview.valid} valid · {preview.rows.length - preview.valid}{" "}
            skipped
          </h3>
          <div className="scroll preview">
            <table>
              <thead>
                <tr>
                  {Object.keys(preview.rows[0]).map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {preview.rows.map((x) => (
                  <tr key={x.row}>
                    {Object.values(x).map((v, i) => (
                      <td key={i}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button
            disabled={busy || !preview.valid}
            onClick={() => submit(true)}
          >
            Import valid rows
          </button>
        </>
      )}
    </article>
  );
}
export function Reports({ initial = "" }) {
  const { blocks, user, act, policy } = useHub(),
    [url] = useSearchParams();
  const [p, set] = useState({
      status: initial,
      enrollment: url.get("enrollment") || "",
      block: 0,
      floor: 0,
      room: "",
    }),
    [offset, page] = useState(0);
  const rows = useRows("/records", { ...p, offset });
  function bind(k) {
    return {
      value: p[k],
      onChange: (e) => {
        page(0);
        set({
          ...p,
          [k]: e.target.value,
          ...(k === "block" ? { floor: 0 } : {}),
        });
      },
    };
  }
  function decide(r, action) {
    let reason = "";
    if (action === "cancel") {
      reason = prompt("Reason for cancelling the entire reservation");
      if (!reason) return;
    } else if (
      !confirm(
        action === "verify"
          ? "Have you physically verified " + r.name + "?"
          : r.kind === "group"
            ? "Confirm all three seats permanently?"
            : "Identity checked? Permanently allocate this seat to " +
              r.name +
              "?",
      )
    )
      return;
    act("/reservations/" + r.id, { action, claim: r.claim, reason });
  }
  return (
    <>
      {user.role === "admin" && <Import mode="allocations" />}
      <article>
        <div className="tools">
          <select {...bind("block")}>
            <option value="0">All blocks</option>
            {blocks.map((b) => (
              <option value={b.id} key={b.id}>
                {b.name}
              </option>
            ))}
          </select>
          <select {...bind("floor")}>
            <option value="0">All floors</option>
            {blocks
              .find((b) => b.id == p.block)
              ?.floors.map((f) => (
                <option value={f.id} key={f.id}>
                  Floor {f.number}
                </option>
              ))}
          </select>
          <select {...bind("status")}>
            <option value="">All statuses</option>
            {[TEMP, "CONFIRMED", "EXPIRED", "CANCELLED"].map((v) => (
              <option key={v} value={v}>
                {v === TEMP ? "Pending" : v}
              </option>
            ))}
          </select>
          <input placeholder="Enrollment number" {...bind("enrollment")} />
          <input placeholder="Room number" {...bind("room")} />
          <a className="button" href={"/api/export?" + new URLSearchParams(p)}>
            <Download size={16} />
            Export Excel
          </a>
        </div>
        <p>
          {policy.partial
            ? "A group can be confirmed after one identity check."
            : "Verify all three members before confirming a group."}{" "}
          Search by reservation details or clear the enrollment filter to see
          roommates.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Student",
                  "Location",
                  "Booking",
                  "Status",
                  "Verification",
                  "Booked",
                  "Expires",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.claim}>
                  <td>
                    {r.name}
                    <small>{r.enrollment}</small>
                  </td>
                  <td>
                    {r.block} · F{r.floor} · {r.room}
                    <small>Seat {r.seat}</small>
                  </td>
                  <td>
                    #{r.id} · {r.kind}
                  </td>
                  <td>
                    <Tag value={r.status} />
                    <small>{r.reason}</small>
                  </td>
                  <td>
                    {r.verified && "Verified "}
                    {user.role === "admin" && r.status === "CONFIRMED" && (
                      <button
                        className="danger"
                        onClick={() =>
                          confirm(
                            "Exceptional release of this entire confirmed allocation, including all group seats?",
                          ) && decide(r, "cancel")
                        }
                      >
                        Release allocation
                      </button>
                    )}
                    {r.status === TEMP && (
                      <div className="tools">
                        {r.kind === "group" && !r.verified && (
                          <button onClick={() => decide(r, "verify")}>
                            Verify
                          </button>
                        )}
                        <button onClick={() => decide(r, "confirm")}>
                          Confirm allocation
                        </button>
                        <button
                          className="danger"
                          onClick={() => decide(r, "cancel")}
                        >
                          Cancel
                        </button>
                      </div>
                    )}
                  </td>
                  <td>{date(r.booked)}</td>
                  <td>{date(r.expires)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!rows.length && <p>No matching reservations.</p>}
        <Pager offset={offset} count={rows.length} set={page} />
      </article>
    </>
  );
}
function EditPerson({ role, x, close }) {
  const { blocks, act } = useHub(),
    student = role === "student";
  const [p, set] = useState({
    enabled: true,
    blocks: [],
    category: "boys",
    manual: true,
    cancel: true,
    ...x,
  });
  function bind(k) {
    return {
      value: p[k] || "",
      onChange: (e) => set({ ...p, [k]: e.target.value }),
    };
  }
  return (
    <Modal title={(x.id ? "Edit " : "Add ") + role} close={close}>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          if (await act("/admin/" + role + "s", p)) close();
        }}
      >
        <label>
          Full name
          <input required {...bind("name")} />
        </label>
        <label>
          College email
          <input type="email" required {...bind("email")} />
        </label>
        {student ? (
          <>
            <label>
              Enrollment
              <input required {...bind("enrollment")} />
            </label>
            <label>
              Official hostel eligibility
              <select {...bind("category")}>
                <option value="boys">Boys</option>
                <option value="girls">Girls</option>
              </select>
            </label>
          </>
        ) : (
          <>
            <label>
              Password{" "}
              {x.id ? "· blank keeps existing" : "· optional for Microsoft sign-in (required for demo mode)"}
              <input
                type="password"
                minLength={12}
                required={false}
                {...bind("password")}
              />
            </label>
            <h3>Assigned blocks</h3>
            <div className="tools">
              {blocks.map((b) => (
                <label key={b.id}>
                  <input
                    type="checkbox"
                    checked={p.blocks.includes(b.id)}
                    onChange={(e) =>
                      set({
                        ...p,
                        blocks: e.target.checked
                          ? [...p.blocks, b.id]
                          : p.blocks.filter((id) => id !== b.id),
                      })
                    }
                  />
                  {b.name}
                </label>
              ))}
            </div>
          </>
        )}
        {(student ? ["enabled"] : ["enabled", "manual", "cancel"]).map((k) => (
          <label key={k}>
            <input
              type="checkbox"
              checked={p[k]}
              onChange={(e) => set({ ...p, [k]: e.target.checked })}
            />
            {
              {
                enabled: "Account enabled",
                manual: "Allow manual allocations",
                cancel: "Allow cancellations",
              }[k]
            }
          </label>
        ))}
        <button>Save {role}</button>
      </form>
    </Modal>
  );
}
export function People({ role }) {
  const [offset, page] = useState(0),
    [q, query] = useState(""),
    [x, set] = useState(),
    rows = useRows("/admin/people", { role, q, offset }),
    { blocks } = useHub();
  return (
    <>
      {x && <EditPerson role={role} x={x} close={() => set(null)} />}
      {role === "student" && <Import mode="students" />}
      <article>
        <div className="tools">
          <input
            placeholder="Search directory"
            value={q}
            onChange={(e) => {
              page(0);
              query(e.target.value);
            }}
          />
          <button onClick={() => set({})}>
            <Plus size={16} />
            Add {role}
          </button>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>{role === "student" ? "Enrollment" : "Blocks"}</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((v) => (
                <tr key={v.id}>
                  <td>{v.name}</td>
                  <td>{v.email}</td>
                  <td>
                    {v.enrollment ||
                      blocks
                        .filter((b) => v.blocks.includes(b.id))
                        .map((b) => b.name)
                        .join(", ")}
                  </td>
                  <td>
                    {!v.enabled
                      ? "Disabled"
                      : v.registered
                        ? "Active"
                        : "Unregistered"}
                  </td>
                  <td>
                    <button className="plain" onClick={() => set(v)}>
                      Edit
                    </button>
                    {v.enrollment && (
                      <Link to={"/reports?enrollment=" + v.enrollment}>
                        History
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pager offset={offset} set={page} count={rows.length} />
      </article>
    </>
  );
}
export function Policy() {
  const { act, policy } = useHub();
  return (
    <article>
      <h2>Booking policy</h2>
      <p>Temporary holds last 120 hours. Unconfirmed groups expire together.</p>
      {["booking", "partial"].map((k) => (
        <label className="record" key={k}>
          <input
            type="checkbox"
            checked={policy[k]}
            onChange={() =>
              act("/admin/policy", { ...policy, [k]: !policy[k] })
            }
          />
          {k === "booking"
            ? "Accept student bookings"
            : "Allow staff to confirm the entire group after one physical verification"}
        </label>
      ))}
    </article>
  );
}
export function Logs() {
  const [offset, page] = useState(0),
    rows = useRows("/admin/audit", { offset });
  return (
    <article>
      {rows.map((x) => (
        <div className="record" key={x.id}>
          <small>
            {date(x.created)} · {x.actor ? "User " + x.actor : "System"}
          </small>
          {x.action}
        </div>
      ))}
      <Pager offset={offset} set={page} count={rows.length} />
    </article>
  );
}
