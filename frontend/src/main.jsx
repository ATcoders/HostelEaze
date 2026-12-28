import { createPortal } from "react-dom";
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useLocation,
} from "react-router-dom";
import {
  LayoutDashboard,
  Building2,
  Ticket,
  Users,
  Bell,
  User,
  LogOut,
  Menu,
  Settings,
  ChartColumn,
  ClipboardCheck,
  History,
  FileDown,
  GraduationCap,
  ShieldCheck,
  NotebookText,
  X,
} from "lucide-react";
import { Hub, api, Brand, TEMP } from "./ui";
import Auth from "./Auth";
import {
  Overview,
  Group,
  HistoryPage,
  Profile,
  Notes,
  Analytics,
} from "./Dashboard";
import Explorer from "./Explorer";
import { People, Policy, Logs, Reports } from "./Management";
import "./styles.css";
const pages = {
  student: [
    ["explore", "Explore Hostels", Building2, <Explorer />],
    ["reservation", "My Reservation", Ticket, <HistoryPage />],
    ["group", "My Group", Users, <Group />],
  ],
  warden: [
    ["explore", "Room Management", Building2, <Explorer />],
    [
      "pending",
      "Pending Verification",
      ClipboardCheck,
      <Reports initial={TEMP} />,
    ],
    [
      "confirmed",
      "Confirmed Allocations",
      ShieldCheck,
      <Reports initial="CONFIRMED" />,
    ],
    ["expired", "Expired Reservations", History, <Reports initial="EXPIRED" />],
    ["reports", "Reports", FileDown, <Reports />],
  ],
  admin: [
    ["explore", "Hostel Management", Building2, <Explorer />],
    ["students", "Students", GraduationCap, <People role="student" />],
    ["wardens", "Wardens", ShieldCheck, <People role="warden" />],
    ["reports", "Reservations", Ticket, <Reports />],
    ["analytics", "Analytics", ChartColumn, <Analytics />],
    ["settings", "Settings", Settings, <Policy />],
    ["logs", "Audit Logs", NotebookText, <Logs />],
  ],
};
function App() {
  const [data, set] = useState(),
    [revision, bump] = useState(0),
    [toast, say] = useState(""),
    [menu, toggle] = useState(false),
    [live, online] = useState(false);
  const loc = useLocation(),
    timer = useRef(),
    seq = useRef(0);
  function fail(e) {
    if (e.response?.status === 401) set(null);
    say(
      typeof e === "string"
        ? e
        : e.response?.data?.detail || "Cannot connect. Please retry.",
    );
    clearTimeout(timer.current);
    timer.current = setTimeout(() => say(""), 4000);
  }
  async function refresh() {
    const n = ++seq.current;
    try {
      const r = await api.get("/home");
      if (n === seq.current) {
        set(r.data);
        bump((x) => x + 1);
      }
    } catch (e) {
      if (e.response?.status === 401) set(null);
      else fail(e);
    }
  }
  async function act(url, p = {}, msg = "Changes saved") {
    try {
      await api.post(url, p);
      await refresh();
      fail(msg);
      return true;
    } catch (e) {
      fail(e);
      return false;
    }
  }
  useEffect(() => {
    refresh();
  }, []);
  useEffect(() => {
    toggle(false);
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  const user = data?.user;
  useEffect(() => {
    if (!user) return;
    let ws,
      dead = false,
      retry,
      debounce;
    function connect() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/api/live",
      );
      ws.onopen = () => {
        online(true);
        refresh();
      };
      ws.onmessage = (e) => {
        if (e.data === "refresh") {
          clearTimeout(debounce);
          debounce = setTimeout(refresh, 150);
        }
      };
      ws.onclose = () => {
        online(false);
        if (!dead) retry = setTimeout(connect, 3500);
      };
    }
    connect();
    const t = setInterval(refresh, 60000);
    return () => {
      dead = true;
      clearTimeout(retry);
      clearTimeout(debounce);
      clearInterval(t);
      ws.close();
    };
  }, [user?.id]);
  const notice =
    toast &&
    createPortal(
      <div role="status" className="toast">
        {toast}
      </div>,
      document.querySelector("dialog") || document.body,
    );
  if (!user)
    return (
      <>
        {notice}
        {data === undefined ? (
          <button onClick={refresh}>Connecting · Retry</button>
        ) : (
          <Auth refresh={refresh} fail={fail} />
        )}
      </>
    );
  const nav = [
    [
      "",
      user.role === "student" ? "Dashboard" : "Overview",
      LayoutDashboard,
      <Overview />,
    ],
    ...pages[user.role],
    ["notifications", "Notifications", Bell, <Notes />],
    ["profile", "Profile", User, <Profile />],
  ];
  const title =
    nav.find((x) => x[0] === loc.pathname.split("/")[1])?.[1] || "Overview";
  return (
    <Hub.Provider value={{ ...data, act, refresh, fail, revision }}>
      {notice}
      <aside className={"rail " + (menu ? "open" : "")}>
        <Brand />
        <small>
          {user.role === "admin" ? "Super admin" : user.role} portal
        </small>
        <nav>
          {nav.map(([path, title, I]) => (
            <NavLink
              key={path}
              to={"/" + path}
              end={!path}
              onClick={() => toggle(false)}
            >
              <I size={19} />
              {title}
            </NavLink>
          ))}
        </nav>
        <button
          className="logout"
          onClick={async () => {
            try {
              await api.post("/auth/logout");
              location.assign("/");
            } catch (e) {
              fail(e);
            }
          }}
        >
          <LogOut size={18} /> Sign out
        </button>
      </aside>
      <main className="app">
        <header>
          <button
            className="icon mobile"
            onClick={() => toggle(!menu)}
            aria-label="Menu"
          >
            {menu ? <X /> : <Menu />}
          </button>
          <h2>{title}</h2>
          <span className="live">{live ? "● Live" : "○ Reconnecting"}</span>
          <Link className="bell" to="/notifications" aria-label="Notifications">
            <Bell size={21} />
            {data.unread > 0 && <b>{data.unread}</b>}
          </Link>
          <Link className="avatar" to="/profile">
            {user.name
              .split(" ")
              .map((x) => x[0])
              .slice(0, 2)}
          </Link>
        </header>
        <div className="content">
          <Routes>
            {nav.map(([path, , , el]) => (
              <Route
                key={path}
                path={"/" + path + "/*"}
                element={React.cloneElement(el, { key: path })}
              />
            ))}{" "}
          </Routes>
        </div>
      </main>
    </Hub.Provider>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
