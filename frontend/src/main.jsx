import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    try {
      setError("");
      const response = await fetch("/api/temperature");
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "API request failed");
      setData(body);
    } catch (err) {
      setError(err.message);
    }
  }

  async function refresh() {
    try {
      const response = await fetch("/api/cache", { method: "POST" });
      if (!response.ok) throw new Error("Cache refresh failed");
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <main>
      <header>
        <div>
          <p className="eyebrow">CLOUD NATIVE PLATFORM</p>
          <h1>HiveBox</h1>
          <p className="muted">OpenSenseMap environmental monitoring</p>
        </div>
        <button onClick={refresh}>Refresh data</button>
      </header>
      {error && <p className="error">{error}</p>}
      {!data && !error && <p>Loading sensor data…</p>}
      {data && (
        <>
          <section className="hero">
            <div>
              <p className="eyebrow">AVERAGE TEMPERATURE</p>
              <strong>{data.temperature_average ?? "—"}°C</strong>
              <span>{data.temperature_status}</span>
            </div>
            <div className="stats">
              <p>Humidity <b>{data.humidity_average ?? "—"}%</b></p>
              <p>Pressure <b>{data.pressure_average ?? "—"} hPa</b></p>
              <p>Accessible boxes <b>{data.accessible_senseboxes}/{data.configured_senseboxes}</b></p>
            </div>
          </section>
          <h2>SenseBoxes</h2>
          <section className="boxes">
            {(data.senseboxes || []).map((box) => (
              <article key={box.box_id}>
                <b>{box.name || box.box_id}</b>
                <span className={box.accessible ? "ok" : "bad"}>
                  {box.accessible ? "Accessible" : "Unavailable"}
                </span>
                <p>{box.temperature ?? "—"}°C · {box.humidity ?? "—"}% humidity</p>
              </article>
            ))}
          </section>
          <p className="muted">Last refresh: {data.cache_refreshed_at || "not available"}</p>
        </>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
