import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const sampleProject = {
  materials: {
    brick: {
      name: "Brick example",
      density_kg_m3: 1800,
      heat_capacity_j_kgk: 850,
      conductivity_w_mk: 0.8,
      mu: 15,
      porosity_m3_m3: 0.28
    },
    insulation: {
      name: "Mineral wool example",
      density_kg_m3: 35,
      heat_capacity_j_kgk: 840,
      conductivity_w_mk: 0.037,
      mu: 1.3,
      porosity_m3_m3: 0.95
    }
  },
  assembly: {
    layers: [
      { name: "outer_brick", material: "brick", thickness_m: 0.115, cells: 3 },
      { name: "insulation", material: "insulation", thickness_m: 0.14, cells: 4 },
      { name: "inner_brick", material: "brick", thickness_m: 0.115, cells: 3 }
    ]
  },
  climate: {
    hours: 168,
    exterior: {
      series: [
        { hour: 0, temp_c: 20, rh: 0.5 },
        { hour: 22, temp_c: -5, rh: 1.0 }
      ]
    },
    interior: { temp_c: 21, rh: 0.45 }
  },
  surface: {
    sky_temperature_offset_k: -6,
    exterior: {
      heat_transfer_w_m2k: 19,
      vapor_transfer_s_m: 0,
      shortwave_absorptivity: 0.4,
      longwave_emissivity: 0.9,
      explicit_radiation: true
    },
    interior: { heat_transfer_w_m2k: 8, vapor_transfer_s_m: 0 }
  },
  simulation: { hours: 168, timestep_s: 3600, initial_temp_c: 20, initial_rh: 0.8 }
};

async function post(path: string, body: unknown) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

function stepExteriorClimate() {
  return {
    series: [
      { hour: 0, temp_c: 20, rh: 0.5 },
      { hour: 22, temp_c: -5, rh: 1.0 }
    ]
  };
}

function App() {
  const [projectText, setProjectText] = useState(JSON.stringify(sampleProject, null, 2));
  const [summary, setSummary] = useState("");
  const [rows, setRows] = useState<any[]>([]);
  const project = useMemo(() => JSON.parse(projectText), [projectText]);

  async function calculate(kind: "u-value" | "glaser" | "transient") {
    const data = await post(`/api/calculate/${kind}`, { project });
    if (kind === "u-value") {
      setSummary(`U = ${data.u_value_w_m2k.toFixed(4)} W/m2K`);
      setRows(data.interfaces);
    } else if (kind === "glaser") {
      setSummary(`Kondensrisk: ${data.condensation_risk ? "ja" : "nej"}`);
      setRows(data.interfaces);
    } else {
      setSummary(`Transienta rader: ${data.nodes.length}`);
      setRows(data.layers.slice(-30));
    }
  }

  return (
    <main>
      <aside>
        <h1>Hygro1D</h1>
        <button onClick={() => setProjectText(JSON.stringify({ ...sampleProject, climate: { ...sampleProject.climate, exterior: stepExteriorClimate() } }, null, 2))}>Ladda stegexempel</button>
        <textarea value={projectText} onChange={(event) => setProjectText(event.target.value)} />
      </aside>
      <section>
        <div className="toolbar">
          <button onClick={() => calculate("u-value")}>U-värde</button>
          <button onClick={() => calculate("glaser")}>Glaser</button>
          <button onClick={() => calculate("transient")}>Transient</button>
        </div>
        <pre>{summary}</pre>
        <table>
          <tbody>
            {rows.map((row, index) => (
              <tr key={index}>
                {Object.entries(row).slice(0, 8).map(([key, value]) => (
                  <td key={key}>{typeof value === "number" ? value.toFixed(4) : String(value)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
