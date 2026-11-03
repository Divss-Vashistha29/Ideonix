import { useEffect, useState } from "react";
import AuthScreen from "./AuthScreen.jsx";
import { loadRealData } from "./data/liveData.js";

// Shows the login screen until there is a token, then loads real data before the app appears.
export default function Gate({ children }) {
  const [authed, setAuthed] = useState(Boolean(localStorage.getItem("token")));
  const [state, setState] = useState("loading"); // loading | ready | error

  useEffect(() => {
    if (!authed) return;
    let alive = true;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setState("loading");
    loadRealData()
      .then(() => alive && setState("ready"))
      .catch(() => alive && setState("error"));
    return () => {
      alive = false;
    };
  }, [authed]);

  if (!authed) return <AuthScreen onDone={() => setAuthed(true)} />;
  if (state === "loading") return <p style={{ color: "#1b1f4b", padding: 40 }}>Loading your workspace...</p>;
  if (state === "error")
    return (
      <div style={{ color: "#1b1f4b", padding: 40 }}>
        <p>We could not reach the Ideonix server. Check your connection and try again.</p>
        <button className="primary-button" onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  return children;
}