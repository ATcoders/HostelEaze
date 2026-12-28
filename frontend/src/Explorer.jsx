import React, { useState, useEffect } from "react";
import { Link, useSearchParams, useNavigate } from "react-router-dom";
import { BedSingle, Copy, Pencil, Plus, ArrowLeft } from "lucide-react";
import { useHub, api, date, Modal, Tag, TEMP } from "./ui";
function Structure({ item: x, close }) {
  const { act } = useHub();
  const [p, set] = useState(x);
  return (
    <Modal title={(x.id ? "Edit " : "Add ") + x.kind} close={close}>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          if (await act("/admin/structure", p)) close();
        }}
      >
        <label>
          {x.kind} {x.kind === "block" ? "name" : "number"}
          <input
            required
            value={p.name}
            onChange={(e) => set({ ...p, name: e.target.value })}
          />
        </label>
        {x.kind === "block" && (
          <label>
            Hostel category
            <select
              value={p.category}
              onChange={(e) => set({ ...p, category: e.target.value })}
            >
              <option value="boys">Boys</option>
              <option value="girls">Girls</option>
            </select>
          </label>
        )}
        {x.kind === "room" && (
          <>
            <label>
              Capacity
              <select
                value={p.capacity}
                onChange={(e) =>
                  set({ ...p, capacity: Number(e.target.value) })
                }
              >
                <option value="3">3 active seats</option>
                <option value="2">2 active seats</option>
                <option value="1">1 active seat</option>
              </select>
            </label>
            <label>
              <input
                type="checkbox"
                checked={p.enabled}
                onChange={(e) => set({ ...p, enabled: e.target.checked })}
              />{" "}
              Enabled
            </label>
          </>
        )}
        <button>Save {x.kind}</button>
        {x.kind === "floor" && x.id > 0 && (
          <button
            type="button"
            className="danger"
            onClick={async () => {
              if (
                confirm("Remove floor and unused rooms?") &&
                (await act("/admin/structure", { ...p, remove: true }))
              )
                close();
            }}
          >
            Remove floor
          </button>
        )}
      </form>
    </Modal>
  );
}
function color(r) {
  if (!r.enabled) return "disabled";
  if (r.seats.every((x) => x.status === "free")) return "free";
  if (r.seats.every((x) => ["CONFIRMED", "disabled"].includes(x.status)))
    return "full";
  return r.seats.some((x) => x.status === "free") ? "partial" : TEMP;
}
export default function Explorer() {
  const { blocks, user, revision, fail, team, policy, act, history } = useHub(),
    [query, setQuery] = useSearchParams(),
    nav = useNavigate();
  const [rooms, setRooms] = useState([]),
    [id, choose] = useState(),
    [edit, modify] = useState(),
    [seat, pick] = useState(),
    [search, filter] = useState(""),
    [enrollment, type] = useState(""),
    [busy, wait] = useState(false);
  const b = blocks.find((x) => x.id == query.get("block")),
    f = b?.floors.find((x) => x.id == query.get("floor")) || b?.floors[0];
  const r = rooms.find((x) => x.id === id),
    admin = user.role === "admin",
    student = user.role === "student",
    group = student && !!team;
  const vacant = r?.seats.filter((x) => x.status === "free").length;
  function close() {
    choose(null);
    pick(null);
    type("");
  }
  useEffect(() => {
    close();
    filter("");
    setRooms([]);
  }, [f?.id]);
  useEffect(() => {
    let live = true;
    if (f)
      api
        .get("/rooms/" + f.id)
        .then((x) => {
          if (live) setRooms(x.data);
        })
        .catch(fail);
    return () => {
      live = false;
    };
  }, [f?.id, revision]);
  function editor(kind, obj, parent = 0) {
    return (
      admin && (
        <button
          className="light"
          onClick={() => {
            close();
            modify({
              kind,
              parent,
              name: String(obj?.number || obj?.name || ""),
              id: obj?.id || 0,
              category: obj?.category || "boys",
              capacity: obj?.capacity || 3,
              enabled: obj?.enabled ?? true,
            });
          }}
        >
          {obj ? <Pencil size={15} /> : <Plus size={15} />}
          {obj ? "Edit" : "Add"} {kind}
        </button>
      )
    );
  }
  async function book() {
    wait(true);
    if (
      await act(
        "/book",
        { room: id, seat: group ? null : seat, group, enrollment },
        student ? "Reservation successful" : "Seat allocated",
      )
    ) {
      close();
      if (student) nav("/reservation");
    }
    wait(false);
  }
  const booked = history?.some((x) => [TEMP, "CONFIRMED"].includes(x.status));
  return (
    <>
      {edit && <Structure item={edit} close={() => modify(null)} />}
      {!b ? (
        <>
          <div className="line">
            <h2>Choose a block</h2>
            {editor("block")}
          </div>
          {["boys", "girls"]
            .filter((k) => !student || k === user.category)
            .map((k) => (
              <section key={k}>
                <h3>{k === "boys" ? "Boys’" : "Girls’"} Hostel</h3>
                <div className="cards">
                  {blocks
                    .filter((v) => v.category === k)
                    .map((x) => {
                      const pct = Math.round(
                        (100 * x.confirmed) / (x.total || 1),
                      );
                      return (
                        <Link
                          key={x.id}
                          to={"?block=" + x.id}
                          className="block"
                        >
                          <div className="line">
                            <h2>{x.name}</h2>
                            <span className="tag free">{x.free} free</span>
                          </div>
                          <p>
                            {x.floors.length} floors · {x.rooms} rooms
                          </p>
                          <progress value={pct} max="100" />
                          <div className="line">
                            <small>{pct}% occupied</small>
                            <small>{x.held} reserved</small>
                          </div>
                        </Link>
                      );
                    })}
                </div>
              </section>
            ))}
        </>
      ) : (
        <>
          <div className="tools">
            <Link to="/explore">
              <ArrowLeft size={17} /> All blocks
            </Link>
            <h2>Block {b.name}</h2>
            {editor("block", b)}
            {editor("floor", null, b.id)}
            {f && (
              <button
                className="light"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(
                      location.origin +
                        "/explore?block=" +
                        b.id +
                        "&floor=" +
                        f.id,
                    );
                    fail("Floor link copied");
                  } catch {
                    fail("Copy the address from your browser");
                  }
                }}
              >
                <Copy size={15} />
                Share floor
              </button>
            )}
          </div>
          {f ? (
            <div className="layout">
              <article className="floors">
                <small>FLOORS</small>
                {b.floors.map((x) => (
                  <button
                    key={x.id}
                    className={x.id === f.id ? "" : "plain"}
                    onClick={() => setQuery({ block: b.id, floor: x.id })}
                  >
                    Floor {x.number}
                  </button>
                ))}
              </article>
              <section>
                <div className="tools">
                  <h2>Floor {f.number}</h2>
                  {editor("floor", f, b.id)}
                  {editor("room", null, f.id)}
                  <input
                    placeholder="Search room"
                    value={search}
                    onChange={(e) => filter(e.target.value)}
                  />
                </div>
                <div className="legend">
                  {[
                    ["free", "Empty"],
                    ["partial", "Partial"],
                    [TEMP, "Reserved"],
                    ["full", "Full"],
                    ["disabled", "Disabled"],
                  ].map(([v, t]) => (
                    <span key={v}>
                      <i className={v} />
                      {t}
                    </span>
                  ))}
                </div>
                <div className="rooms">
                  {rooms
                    .filter((x) =>
                      x.number.toLowerCase().includes(search.toLowerCase()),
                    )
                    .map((x) => (
                      <button
                        className={"room " + color(x)}
                        key={x.id}
                        onClick={() => choose(x.id)}
                      >
                        <strong>{x.number}</strong>
                        <div>
                          {x.seats.map((y) => (
                            <BedSingle
                              aria-label={y.status}
                              key={y.number}
                              className={y.status}
                            />
                          ))}
                        </div>
                        <small>
                          {x.enabled
                            ? x.seats.filter((y) => y.status === "free")
                                .length + " of 3 free"
                            : "Disabled"}
                        </small>
                      </button>
                    ))}
                </div>
              </section>
            </div>
          ) : (
            <p>No floors in this block.</p>
          )}
          {r && (
            <Modal
              close={close}
              title={b.name + " · Floor " + f.number + " · Room " + r.number}
            >
              <div className="line">
                <p>{vacant} of 3 seats available</p>
                {editor("room", r, f.id)}
              </div>
              {r.seats.map((x) => (
                <button
                  key={x.number}
                  className={"seat " + (seat === x.number ? "selected" : "")}
                  disabled={group || x.status !== "free"}
                  onClick={() => pick(x.number)}
                >
                  <BedSingle /> Seat {x.number}{" "}
                  {x.student && (
                    <span>
                      {x.student.name}
                      <br />
                      {x.student.enrollment}
                    </span>
                  )}
                  <Tag value={x.status} />
                </button>
              ))}
              {student && (!policy.booking || booked) ? (
                <p>
                  {booked
                    ? "You already have an active booking."
                    : "Student bookings paused."}
                </p>
              ) : group &&
                (team.creator !== user.id ||
                  team.members.length !== 3 ||
                  vacant !== 3) ? (
                <p>
                  Only a group creator with three accepted members can book an
                  empty room.
                </p>
              ) : group || seat ? (
                <div className="record">
                  {student ? (
                    <>
                      <h3>
                        {group
                          ? "Reserve seats 1, 2 and 3 for your group?"
                          : "Reserve seat " + seat + "?"}
                      </h3>
                      <p>
                        120 hours · Expires around{" "}
                        {date(Date.now() + 432000000)}. The exact deadline is
                        set when you confirm.
                      </p>
                    </>
                  ) : (
                    <label>
                      Verified student enrollment
                      <input
                        value={enrollment}
                        onChange={(e) => type(e.target.value)}
                      />
                    </label>
                  )}
                  <button
                    disabled={
                      busy ||
                      (!student && !enrollment) ||
                      (!group && r.seats[seat - 1].status !== "free")
                    }
                    onClick={book}
                  >
                    {student
                      ? "Confirm reservation"
                      : "Confirm permanent allocation"}
                  </button>
                </div>
              ) : (
                <p>
                  {vacant ? "Select a vacant seat." : "No seats available."}
                </p>
              )}
            </Modal>
          )}
        </>
      )}
    </>
  );
}
