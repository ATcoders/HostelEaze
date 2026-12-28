import React, {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
} from "react";
import axios from "axios";
import { X, Clock3, Building2 } from "lucide-react";
export const api = axios.create({ baseURL: "/api", timeout: 60000 });
export const Hub = createContext();
export const useHub = () => useContext(Hub);
export const date = (t) =>
  t
    ? new Date(t).toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "—";
export const TEMP = "TEMPORARILY_RESERVED";
export const status = {
  CONFIRMED: "Confirmed",
  [TEMP]: "Reserved",
  EXPIRED: "Expired",
  CANCELLED: "Cancelled",
  free: "Available",
  disabled: "Disabled",
};
export function Timer({ end }) {
  const [t, set] = useState(Date.now());
  useEffect(() => {
    const i = setInterval(() => set(Date.now()), 1000);
    return () => clearInterval(i);
  }, []);
  const x = Math.max(0, Math.floor((Date.parse(end) - t) / 1000));
  return (
    <span className="timer">
      <Clock3 size={16} />
      {Math.floor(x / 86400)}d{" "}
      {String(Math.floor(x / 3600) % 24).padStart(2, "0")}h{" "}
      {Math.floor(x / 60) % 60}m {x % 60}s
    </span>
  );
}
export function Modal({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close}>
      <div className="line">
        <h2>{title}</h2>
        <button className="icon" aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Pager({ offset, set, count }) {
  return (
    <div className="line">
      <button
        className="light"
        disabled={!offset}
        onClick={() => set(offset - 100)}
      >
        Previous
      </button>{" "}
      Page {offset / 100 + 1}
      <button
        className="light"
        disabled={count < 100}
        onClick={() => set(offset + 100)}
      >
        Next
      </button>
    </div>
  );
}
export function Campus() {
  return (
    <svg className="campus" viewBox="0 0 420 210" aria-hidden="true">
      <circle cx="295" cy="92" r="80" fill="#ffda89" />
      <path d="M0 210Q180 98 430 145V210" fill="#6ac2ba" />
      {[
        [44, 100, 4],
        [263, 71, 5],
        [125, 39, 7],
      ].map(([x, y, n], i) => (
        <g transform={"translate(" + x + " " + y + ")"} key={i}>
          <path d="M0 0L50 -21L151 0V180H0Z" fill="#fff1cf" />
          <path d="M0 0L50 -21V180H0Z" fill="#84aece" />
          <path d="M-5 -2L50 -26L156 -3V4L50 -17L-5 6" fill="#12335a" />
          {Array.from({ length: n }, (_, j) => (
            <g key={j} transform={"translate(0 " + j * 24 + ")"}>
              <path
                d="M10 11l10 -4v13l-10 4M29 4l11 -4v13l-11 4"
                fill="#28517a"
              />
              {[62, 83, 104, 125].map((k) => (
                <rect
                  key={k}
                  x={k}
                  y={6}
                  width="13"
                  height="13"
                  fill="#34537b"
                />
              ))}
              <path d="M50 22H151" stroke="#dcb88f" strokeWidth="3" />
            </g>
          ))}
        </g>
      ))}
      {[35, 86, 290, 326, 389].map((x, i) => (
        <g key={x} transform={"translate(" + x + " " + (i % 2) * 17 + ")"}>
          <ellipse
            cx="0"
            cy="155"
            rx="22"
            ry="43"
            fill={i % 2 ? "#19aa92" : "#08786f"}
          />
          <path
            d="M0 210V145M0 172l12 -15M0 185l-11 -15"
            stroke="#124656"
            strokeWidth="4"
          />
        </g>
      ))}
    </svg>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <Building2 />
      HostelEase
    </div>
  );
}
export function Tag({ value }) {
  return <span className={"tag " + value}>{status[value] || value}</span>;
}
export function useRows(url, params = {}) {
  const { revision, fail } = useHub(),
    [rows, set] = useState([]);
  useEffect(() => {
    let live = true;
    set([]);
    api
      .get(url, { params })
      .then((r) => live && set(r.data))
      .catch(fail);
    return () => {
      live = false;
    };
  }, [url, JSON.stringify(params), revision]);
  return rows;
}
