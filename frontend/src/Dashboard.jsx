import React, { useState, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import {
  Bed,
  Clock3,
  CheckCircle2,
  Users,
  ArrowRight,
  Ticket,
  Building2,
  Bell,
} from "lucide-react";
import Chart from "chart.js/auto";
import { api, Campus, date, Tag, Timer, TEMP, useHub } from "./ui";
function Stats() {
  const { blocks, user } = useHub();
  return (
    <div className="stats">
      {[
        ["free", "Available seats", Bed, "free"],
        ["held", "Temporarily reserved", Clock3, TEMP],
        ["confirmed", "Permanently allocated", CheckCircle2, "CONFIRMED"],
        ...(user.role === "student"
          ? []
          : [
              ["rooms", "Total rooms", Building2],
              ["total", "Total seats", Bed],
              ["pending", "Awaiting verification", Users],
              ["expiring", "Seats expiring in 24h", Clock3],
            ]),
      ].map(([key, title, I, c]) => (
        <article key={key}>
          <div className={"mark " + c}>
            <I />
          </div>
          <div>
            <small>{title}</small>
            <h2>
              {blocks.reduce((n, b) => n + b[key], 0).toLocaleString("en-IN")}
            </h2>
          </div>
        </article>
      ))}
    </div>
  );
}
export function Overview() {
  const { user, history, team, invitations } = useHub();
  const student = user.role === "student",
    r = history?.find((x) => [TEMP, "CONFIRMED"].includes(x.status));
  return (
    <>
      <section className="hero">
        <Campus />
        <small>
          {student
            ? user.enrollment +
              "  /  " +
              user.category.toUpperCase() +
              "’ HOSTEL"
            : "CAMPUS HOUSING"}
        </small>
        <h1>Welcome, {user.name.split(" ")[0]}</h1>
        <p>
          {student
            ? "Explore rooms and manage your stay."
            : "Review occupancy and manage allocations."}
        </p>
        <Link className="button" to="/explore">
          {student ? "Explore Hostels" : "Manage rooms"}
          <ArrowRight size={17} />
        </Link>
      </section>
      <h2>{student ? "Seat availability" : "Housing overview"}</h2>
      <Stats />
      {student ? (
        <div className="split">
          <article>
            <div className="line">
              <h2>
                <Ticket /> My reservation
              </h2>
              <Link to="/reservation">History →</Link>
            </div>
            {r ? (
              <BookingCard r={r} />
            ) : (
              <>
                <h3>No active reservation</h3>
                <p>
                  Choose a vacant seat or book an empty room with two friends.
                </p>
                <Link to="/explore" className="button">
                  Book a Seat
                </Link>
              </>
            )}
          </article>
          <article>
            <h2>
              <Users /> My group
            </h2>
            <h3>
              {team
                ? team.members.length + " of 3 joined"
                : invitations.length + " pending invitations"}
            </h3>
            <p>
              {team
                ? team.members.map((v) => v.name).join(" · ")
                : "Invite roommates using their enrollment numbers."}
            </p>
            <Link className="button light" to="/group">
              {team || invitations.length ? "View group" : "Create a Group"}
            </Link>
          </article>
        </div>
      ) : (
        <>
          <Link
            className="button"
            to={user.role === "admin" ? "/reports" : "/pending"}
          >
            Review reservations <ArrowRight size={16} />
          </Link>
          <Occupancy />
        </>
      )}
      <Notes brief />
    </>
  );
}
function BookingCard({ r }) {
  const { act } = useHub();
  return (
    <div className="record">
      <div className="line">
        <h3>
          {r.block} · {r.room} / Seat {r.seat}
        </h3>
        <Tag value={r.status} />
      </div>
      <p>
        Floor {r.floor} · {r.kind} · Booked {date(r.booked)}
      </p>
      {r.status === TEMP && (
        <>
          <Timer end={r.expires} />
          <p>Visit your warden by {date(r.expires)}.</p>
          {r.kind === "individual" && (
            <button
              className="danger"
              onClick={() =>
                confirm("Release this seat?") &&
                act("/reservations/" + r.id, {
                  action: "cancel",
                  reason: "Released by student",
                })
              }
            >
              Cancel reservation
            </button>
          )}
        </>
      )}
      {r.reason && <p>{r.reason}</p>}
      {r.confirmed && <p>Confirmed {date(r.confirmed)}</p>}
    </div>
  );
}
export function HistoryPage() {
  const { history } = useHub();
  return (
    <article>
      <h2>Reservation history</h2>
      {history.length ? (
        history.map((r) => <BookingCard r={r} key={r.id} />)
      ) : (
        <p>
          No bookings yet. <Link to="/explore">Explore hostels</Link>
        </p>
      )}
    </article>
  );
}
export function Notes({ brief = false }) {
  const { notes, act, unread } = useHub();
  return (
    <article>
      <div className="line">
        <h2>
          <Bell /> {brief ? "Recent updates" : "Inbox"}
        </h2>
        {unread > 0 && (
          <button className="plain" onClick={() => act("/read")}>
            Mark all read
          </button>
        )}
      </div>
      {!notes.length && <p>You’re up to date.</p>}
      {notes.slice(0, brief ? 3 : 100).map((n) => (
        <div className="record" key={n.id}>
          {n.unread && <b className="dot">● </b>}
          {n.message}
          <p>{date(n.created)}</p>
        </div>
      ))}
    </article>
  );
}
export function Profile() {
  const { user } = useHub();
  return (
    <article>
      <h2>{user.name}</h2>
      <p>{user.email}</p>
      <p>
        {user.role} · {user.enrollment}{" "}
        {user.category && user.category + "’ hostel"}
      </p>
    </article>
  );
}
export function Group() {
  const { user, team: t, invitations, act, fail } = useHub(),
    [friend, set] = useState();
  const send = (action, extra) =>
    act("/group", { action, ...extra }, "Group updated");
  const creator = t?.creator === user.id;
  return (
    <>
      <article>
        <div className="line">
          <h2>Roommates · {t?.members.length || 0}/3</h2>
          {t && <Tag value={t.state} />}
        </div>
        {!t ? (
          <>
            <p>
              Create a group and invite two eligible students. All three need to
              accept before the creator can book.
            </p>
            <button onClick={() => send("create")}>Create Group</button>
          </>
        ) : (
          <>
            {t.members.concat(t.pending).map((v, i) => (
              <div className="record line" key={v.id}>
                {v.name} · {v.enrollment}
                <Tag
                  value={
                    v.id === t.creator
                      ? "Creator"
                      : i < t.members.length
                        ? "Joined"
                        : "Invited"
                  }
                />
              </div>
            ))}
            {creator &&
              t.state === "open" &&
              t.members.length + t.pending.length < 3 && (
                <>
                  <form
                    className="tools"
                    onSubmit={async (e) => {
                      e.preventDefault();
                      try {
                        set(
                          (
                            await api.get("/lookup", {
                              params: {
                                enrollment: e.target.elements.enrollment.value,
                              },
                            })
                          ).data,
                        );
                      } catch (e) {
                        fail(e);
                      }
                    }}
                  >
                    <input
                      name="enrollment"
                      required
                      placeholder="Friend’s enrollment number"
                      onChange={() => set(null)}
                    />
                    <button>Search</button>
                  </form>
                  {friend && (
                    <div className="line">
                      {friend.name}
                      <button
                        onClick={async () => {
                          await send("invite", {
                            enrollment: friend.enrollment,
                          });
                          set(null);
                        }}
                      >
                        Send invitation
                      </button>
                    </div>
                  )}
                </>
              )}
            {t.state === "open" && (
              <div className="tools">
                {creator && t.members.length === 3 && (
                  <Link className="button" to="/explore">
                    Find an empty room
                  </Link>
                )}
                <button
                  className="danger"
                  onClick={() =>
                    confirm(
                      "Leave this group? If you created it, this closes it for everyone.",
                    ) && send("leave")
                  }
                >
                  {creator ? "Close group" : "Leave group"}
                </button>
              </div>
            )}
          </>
        )}
      </article>
      <article>
        <h2>Invitations</h2>
        {!invitations.length && <p>No open invitations.</p>}
        {invitations.map((i) => (
          <div className="tools" key={i.id}>
            {i.creator.name} · {i.creator.enrollment}
            {["accept", "reject"].map((a) => (
              <button key={a} onClick={() => send(a, { invitation: i.id })}>
                {a}
              </button>
            ))}
          </div>
        ))}
      </article>
    </>
  );
}
function Occupancy({ floors = false }) {
  const { blocks } = useHub(),
    ref = useRef(),
    [id, set] = useState("");
  const items = floors
    ? (blocks.find((b) => b.id == id) || blocks[0])?.floors || []
    : blocks;
  useEffect(() => {
    const chart = new Chart(ref.current, {
      type: "bar",
      data: {
        labels: items.map((x) => x.name || "F" + x.number),
        datasets: [
          ["confirmed", "Confirmed", "#193b69"],
          ["held", "Reserved", "#6699fa"],
          ["free", "Available", "#38baa0"],
        ].map(([k, label, backgroundColor]) => ({
          label,
          backgroundColor,
          data: items.map((x) => x[k]),
        })),
      },
      options: {
        maintainAspectRatio: false,
        animation: false,
        scales: {
          x: { stacked: true },
          y: { stacked: true, beginAtZero: true },
        },
      },
    });
    return () => chart.destroy();
  }, [items]);
  return (
    <article>
      <div className="line">
        <h2>{floors ? "Floor" : "Block"} occupancy</h2>
        {floors && (
          <select onChange={(e) => set(e.target.value)}>
            {blocks.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        )}
      </div>
      <div className="chart">
        <canvas ref={ref} />
      </div>
    </article>
  );
}
export function Analytics() {
  const { breakdown } = useHub(),
    ref = useRef();
  useEffect(() => {
    const chart = new Chart(ref.current, {
      type: "bar",
      data: {
        labels: ["Individual", "Group"],
        datasets: ["CONFIRMED", TEMP, "EXPIRED", "CANCELLED"].map((st, i) => ({
          label: st === TEMP ? "Reserved" : st,
          backgroundColor: ["#193b69", "#6699fa", "#eba741", "#dc6464"][i],
          data: ["individual", "group"].map(
            (k) =>
              breakdown.find((x) => x.kind === k && x.status === st)?.count ||
              0,
          ),
        })),
      },
      options: { maintainAspectRatio: false },
    });
    return () => chart.destroy();
  }, [breakdown]);
  return (
    <>
      <Stats />
      <Occupancy />
      <Occupancy floors />
      <article>
        <h2>Bookings by type</h2>
        <div className="chart">
          <canvas ref={ref} />
        </div>
      </article>
    </>
  );
}
