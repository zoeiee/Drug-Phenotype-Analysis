import React, {
  useState as state,
  useEffect as effect,
  useRef as ref,
} from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowUpRight,
  ArrowRight,
  BookOpen,
  ChartNoAxesCombined,
  ChevronDown,
  Database,
  Download,
  LayoutDashboard,
  Menu,
  Microscope,
  Minus,
  Plus,
  RotateCcw,
  ScatterChart,
  ScanSearch,
  GitCompareArrows,
  X,
} from "lucide-react";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./style.css";
type Row = Record<string, any>;
type Obs = {
  tid: string;
  compound: string;
  dose: number;
  field: string;
  well: string;
  site: number;
  rep: number;
  plate: string;
  batch: string;
  moa: string;
  cid: string;
};
type Any = any;
const pages = [
  "Research overview",
  "Compound explorer",
  "Phenotypic landscape",
  "Mechanism similarity",
  "Concentration analysis",
  "Model benchmarking",
  "Data & methodology",
];
const icons = [
  LayoutDashboard,
  Microscope,
  ScatterChart,
  GitCompareArrows,
  Activity,
  ChartNoAxesCombined,
  BookOpen,
];
const colors = [
  "#42837e",
  "#b26f45",
  "#7573ac",
  "#326e9e",
  "#ab5159",
  "#518737",
  "#c29027",
  "#a25f8e",
  "#437eaa",
  "#168d98",
  "#82653f",
  "#856295",
];
const reps = [
  "Published",
  "Published DMSO",
  "Raw",
  "Vehicle",
  "PCA",
  "CNN",
  "Fusion",
  "Control AE",
];
const names: Row = {
  Published: "CellProfiler",
  "Published DMSO": "CellProfiler · DMSO",
  Raw: "Handcrafted",
  Vehicle: "Handcrafted · DMSO",
  PCA: "PCA · 12 components",
  CNN: "Frozen CNN",
  Fusion: "Fusion",
  "Control AE": "Control autoencoder",
};
const ch = ["DNA", "Actin", "Tubulin"],
  labels = ["DNA", "F-actin", "β-tubulin"],
  tints = ["#719aff", "#ff7964", "#5cd99c"];
const pct = (n: number) => (n == null ? "—" : (100 * n).toFixed(1) + "%");
const num = (n: number, d = 3) => (n == null ? "—" : n.toFixed(d));
const uniq = (items: any[]) => [...new Set(items)];
const dose = (r: Row) => (r.compound === "DMSO" ? "Vehicle" : r.dose + " µM");
function useData(url: string) {
  const [res, set] = state<{ url: string; val?: any; error?: boolean }>({
    url: "",
  });
  effect(() => {
    if (!url) return;
    let ok = true;
    fetch("/api/" + url)
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then((val) => {
        if (ok) set({ url, val });
      })
      .catch(() => {
        if (ok) set({ url, error: true });
      });
    return () => {
      ok = false;
    };
  }, [url]);
  return res.url === url ? res : { url };
}
function Empty({ error = false, children }: Any) {
  return (
    <div className="empty">
      {children ||
        (error
          ? "Data unavailable. Check the local API and reload."
          : "Loading observations…")}
    </div>
  );
}
function Pick({ value, items, on, label, format }: Any) {
  return (
    <label className="pick">
      {label && <small>{label}</small>}
      <span>
        <select
          aria-label={label || "Select"}
          value={value}
          onChange={(e) => on(e.target.value)}
        >
          {items.map((x: string) => (
            <option key={x} value={x}>
              {format ? format(x) : x}
            </option>
          ))}
        </select>
        <ChevronDown size={14} />
      </span>
    </label>
  );
}
function Panel({ title, action, children, cls = "" }: Any) {
  return (
    <section className={cls}>
      {title && (
        <header>
          <h3>{title}</h3>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}
function Link({ children, href }: Any) {
  return (
    <a className="btn" href={"/api/export/" + href} download>
      <Download size={15} />
      {children}
    </a>
  );
}
function KV({ rows }: Any) {
  return (
    <dl>
      {rows.map(([a, b]: any) => (
        <div key={a}>
          <dt>{a}</dt>
          <dd>{b}</dd>
        </div>
      ))}
    </dl>
  );
}
function Badge({ v, c }: Any) {
  return (
    <span className="badge">
      <i style={{ background: c.color(v) }} />
      {v}
    </span>
  );
}
function Table({ head, rows, click, selected }: Any) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {head.map((h: string) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r: any, i: number) => (
            <tr
              key={i}
              className={
                (click ? "click " : "") + (i === selected ? "selected" : "")
              }
              onClick={() => click?.(i)}
            >
              {r.map((v: any, j: number) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
type View = { zoom: number; x: number; y: number; gain: number[] };
const initial = { zoom: 1, x: 0, y: 0, gain: [1, 1, 1] };
function ImageField({ f, view = initial, move, solo = -1, caption }: Any) {
  const canvas = ref<HTMLCanvasElement>(null),
    drag = ref<number[]>([]),
    [bad, setBad] = state(false);
  const [images, load] = state<HTMLImageElement[]>([]);
  effect(() => {
    let live = true;
    setBad(false);
    load([]);
    Promise.all(
      ch.map(
        (n) =>
          new Promise<HTMLImageElement>((yes, no) => {
            const img = new Image();
            img.onload = () => yes(img);
            img.onerror = no;
            img.src = "/api/images/" + f + "/" + n;
          }),
      ),
    )
      .then((a) => {
        if (live) load(a);
      })
      .catch(() => {
        if (live) setBad(true);
      });
    return () => {
      live = false;
    };
  }, [f]);
  effect(() => {
    if (!images.length || !canvas.current) return;
    const ctx = canvas.current.getContext("2d", { willReadFrequently: true })!;
    const data = images.map((im) => {
      ctx.drawImage(im, 0, 0);
      return ctx.getImageData(0, 0, 1280, 1024).data;
    });
    const out = ctx.createImageData(1280, 1024),
      v = out.data;
    const g = view.gain.map((n: number, i: number) =>
      solo < 0 ? n : solo === i ? 1 : 0,
    );
    for (let i = 0; i < v.length; i += 4) {
      let d = data[0][i] * g[0],
        a = data[1][i] * g[1],
        t = data[2][i] * g[2];
      v[i] = a + 0.25 * d + 0.03 * t;
      v[i + 1] = t + 0.31 * d + 0.12 * a;
      v[i + 2] = d + 0.34 * t + 0.1 * a;
      v[i + 3] = 255;
    }
    ctx.putImageData(out, 0, 0);
  }, [images, view.gain, solo]);
  return (
    <div
      className={"image " + (move ? "drag" : "")}
      onPointerDown={(e) => {
        if (move) {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = [e.clientX, e.clientY, view.x, view.y];
        }
      }}
      onPointerMove={(e) => {
        if (!drag.current.length || !move) return;
        let [x, y, a, b] = drag.current;
        const limit = (n: number) =>
          Math.max(-(view.zoom - 1) * 50, Math.min(n, (view.zoom - 1) * 50));
        move({
          ...view,
          x: limit(a + ((e.clientX - x) * 100) / e.currentTarget.clientWidth),
          y: limit(b + ((e.clientY - y) * 100) / e.currentTarget.clientHeight),
        });
      }}
      onLostPointerCapture={() => (drag.current = [])}
    >
      {bad ? (
        <span>Image unavailable</span>
      ) : (
        <canvas
          aria-label={f + " microscopy"}
          ref={canvas}
          width={1280}
          height={1024}
          style={{
            opacity: images.length ? 1 : 0,
            objectFit: "contain",
            transform:
              "translate(" +
              view.x +
              "%," +
              view.y +
              "%) scale(" +
              view.zoom +
              ")",
          }}
        />
      )}
      {caption && <b>{caption}</b>}
    </div>
  );
}
function Viewer({ fields }: Any) {
  const [v, move] = state<View>(initial);
  const gain = (i: number, n: number) =>
    move({ ...v, gain: v.gain.map((x, j) => (j === i ? n : x)) });
  const solo = (i: number) =>
    move({ ...v, gain: ch.map((_, j) => (i === -1 || j === i ? 1 : 0)) });
  const zoom = (n: number) =>
    move({ ...v, zoom: Math.max(1, Math.min(5, v.zoom + n)), x: 0, y: 0 });
  return (
    <>
      <div className="presets">
        {["Composite", ...labels].map((n, i) => (
          <button
            key={n}
            className={
              v.gain.every((g, j) =>
                i === 0 ? g > 0 : j === i - 1 ? g > 0 : g === 0,
              )
                ? "active"
                : ""
            }
            onClick={() => solo(i - 1)}
          >
            {n}
          </button>
        ))}
      </div>
      <div className={"canvases " + (fields.length > 1 ? "double" : "")}>
        {fields.map((r: Obs, i: number) => (
          <ImageField
            key={i}
            f={r.field}
            view={v}
            move={move}
            caption={r.compound + " · " + dose(r)}
          />
        ))}
      </div>
      <div className="tools">
        {ch.map((n, i) => (
          <div key={n}>
            <button
              className={v.gain[i] ? "" : "muted"}
              onClick={() => gain(i, v.gain[i] ? 0 : 1)}
            >
              <i style={{ background: tints[i] }} />
              {labels[i]}
            </button>
            <input
              aria-label={n + " brightness"}
              type="range"
              min={0}
              max={2}
              step={0.05}
              value={v.gain[i]}
              onChange={(e) => gain(i, +e.target.value)}
            />
          </div>
        ))}
        <div className="row zoom">
          <button aria-label="Zoom out" onClick={() => zoom(-0.5)}>
            <Minus />
          </button>
          {v.zoom}×
          <button aria-label="Zoom in" onClick={() => zoom(0.5)}>
            <Plus />
          </button>
          <button aria-label="Reset view" onClick={() => move(initial)}>
            <RotateCcw />
          </button>
        </div>
      </div>
      <p className="note">
        Drag to pan after zooming. Toggle channels below the image. Brightness
        affects display only.
        {fields.length > 1 ? " Both views move together." : ""}
      </p>
    </>
  );
}
function Overview({ c }: Any) {
  const { q, r, go, classes, all, bench, rep } = c;
  const stats = bench.metrics.filter(
    (m: Row) => m.method === "Cosine" && m.representation === rep,
  );
  return (
    <>
      <div className="summary">
        {[
          [q.labelled, "Labelled compounds"],
          [q.treatments, "Treatments"],
          [q.classes, "Mechanism classes"],
          [q.weeks, "Experimental weeks"],
          [q.acquired, "Local TIFFs"],
        ].map(([n, t]) => (
          <div key={t}>
            <strong>{n}</strong>
            <span>{t}</span>
          </div>
        ))}
      </div>
      <div className="grid home">
        <Panel
          title="Fluorescence microscopy"
          action={
            <button className="text" onClick={() => go(1)}>
              Explore field <ArrowUpRight />
            </button>
          }
        >
          <div className="gallery">
            <ImageField f={r.field} caption="Composite" />
            <div>
              {ch.map((n, i) => (
                <ImageField f={r.field} key={n} solo={i} caption={labels[i]} />
              ))}
            </div>
          </div>
          <div className="pad row split">
            <div>
              <h3>
                {r.compound} <em>· {dose(r)}</em>
              </h3>
              <p>
                {r.plate} · {r.well.split("_").pop()} · Site {r.site}
              </p>
            </div>
            <Badge c={c} v={r.moa} />
          </div>
        </Panel>
        <div className="stack">
          <Panel
            title="Held-out retrieval"
            action={
              <button className="text" onClick={() => go(5)}>
                Compare <ArrowUpRight />
              </button>
            }
          >
            <div className="pad">
              <small>{names[rep]} · Cosine</small>
              {stats.map((m: Row) => (
                <div className="bar" key={m.protocol}>
                  <div className="row split">
                    <span>
                      {m.protocol === "NSC"
                        ? "Exclude compound"
                        : "Exclude compound & week"}
                    </span>
                    <b>{pct(m.accuracy)}</b>
                  </div>
                  <div>
                    <div
                      style={{
                        width: pct(m.accuracy),
                        background:
                          m.protocol === "NSC" ? "#285d7c" : "#388b83",
                      }}
                    />
                  </div>
                </div>
              ))}
              <p>
                Top-1 annotation agreement across {q.treatments} queries.{" "}
                {q.treatments - stats[1].positives} lack a same-class reference
                after week exclusion.
              </p>
            </div>
          </Panel>
          <Panel title="Study coverage" action={<Database size={17} />}>
            <div className="pad">
              <KV
                rows={[
                  ["Published CellProfiler wells", "632 · 55 plates"],
                  [
                    "Local analysis wells",
                    q.wells + " · " + q.plates + " plates",
                  ],
                  [
                    "Local analysis fields",
                    q.analysis_fields + " of " + q.fields.toLocaleString(),
                  ],
                  ["DMSO wells in panel", q.vehicle],
                  ["Unlabelled pairs excluded", q.unlabelled],
                ]}
              />
              <button className="text" onClick={() => go(6)}>
                View study design <ArrowRight />
              </button>
            </div>
          </Panel>
        </div>
      </div>
      <Panel
        title="Mechanism annotations"
        action={<small>103 treatments · select to inspect</small>}
      >
        <div className="classes">
          {classes.map((k: string) => (
            <button
              key={k}
              onClick={() => {
                c.select(all.find((a: Obs) => a.moa === k));
                go(1);
              }}
            >
              <Badge v={k} c={c} />
              <b>
                {
                  uniq(
                    all.filter((a: Obs) => a.moa === k).map((a: Obs) => a.tid),
                  ).length
                }
              </b>
            </button>
          ))}
        </div>
      </Panel>
    </>
  );
}
function Explorer({ c }: Any) {
  const { r, all, select, detail } = c;
  const rows = all.filter((x: Obs) => x.tid === r.tid),
    [filter, set] = state("");
  const w = detail?.wells.find((v: Row) => v.well === r.well);
  return (
    <>
      <div className="grid">
        <Panel
          title="Field viewer"
          action={<span className="mono">1280 × 1024 · 16-bit source</span>}
        >
          <Viewer fields={[r]} />
        </Panel>
        <div className="stack">
          <Panel title="Experimental record">
            <div className="pad">
              <Badge c={c} v={r.moa} />
              <KV
                rows={[
                  ["Treatment", r.tid],
                  ["Batch", r.batch],
                  ["Plate", r.plate],
                  ["Replicate ID", r.rep],
                  ["Wells in panel", uniq(rows.map((x: Obs) => x.well)).length],
                  ["Fields in panel", rows.length],
                ]}
              />
              <Pick
                value={r.well}
                label="Plate / well"
                items={uniq(rows.map((x: Obs) => x.well))}
                on={(v: string) => select(rows.find((x: Obs) => x.well === v))}
              />
              <Pick
                value={r.field}
                label="Field of view"
                items={rows
                  .filter((x: Obs) => x.well === r.well)
                  .map((x: Obs) => x.field)}
                on={(v: string) => select(rows.find((x: Obs) => x.field === v))}
                format={(v: string) => "Site " + v.split("_").pop()}
              />
            </div>
          </Panel>
          <Panel title="Well measurements">
            <div className="pad">
              {w && (
                <KV
                  rows={[
                    ["Nuclear candidates", num(w.DNA_count, 1)],
                    ["Median area · px²", num(w.DNA_area, 1)],
                    ["Circularity", num(w.DNA_circularity)],
                    ["F-actin edge strength", num(w.Actin_edge, 2)],
                  ]}
                />
              )}
              <p>Field medians. Nuclear contours are unvalidated estimates.</p>
            </div>
          </Panel>
        </div>
      </div>
      <Panel
        title="Handcrafted profile"
        action={
          <input
            placeholder="Filter measurements"
            value={filter}
            onChange={(e) => set(e.target.value)}
          />
        }
      >
        {w && (
          <Table
            head={[
              "Measurement",
              "Well",
              "Treatment",
              "DMSO deviation · treatment",
            ]}
            rows={c.features
              .filter((x: string) =>
                x.toLowerCase().includes(filter.toLowerCase()),
              )
              .map((x: string) => [
                x,
                num(w[x]),
                num(detail.profiles.Raw[x]),
                num(detail.profiles.Vehicle[x]),
              ])}
          />
        )}
      </Panel>
    </>
  );
}
function Landscape({ c }: Any) {
  const { r, all, classes, select } = c;
  const [mode, change] = state("PCA"),
    [color, paint] = state("Mechanism"),
    [moa, filter] = state("All mechanisms"),
    [comp, choose] = state("All compounds"),
    [week, batch] = state("All weeks"),
    [ctrl, highlight] = state(true);
  const { val: points, error } = useData("embeddings");
  if (!points) return <Empty error={error} />;
  const d: Row[] = points.filter(
    (o: Row) =>
      (moa === "All mechanisms" || moa === o.moa) &&
      (week === "All weeks" || o.batch === week) &&
      (comp === "All compounds" || o.compound === comp),
  );
  let x = mode === "PCA" ? "x" : "u",
    y = x === "x" ? "y" : "v";
  function scale(k: string, size: number) {
    let vals = points.map((a: Row) => a[k]),
      lo = Math.min(...vals),
      s = Math.max(...vals) - lo;
    return (v: number) => 32 + ((v - lo) * (size - 64)) / s;
  }
  const sx = scale(x, 640),
    sy = scale(y, 440),
    key: Row = {
      Mechanism: "moa",
      Compound: "compound",
      Week: "batch",
      Plate: "plate",
      "Dose (µM)": "dose",
    };
  const cats = uniq(points.map((o: Row) => o[key[color]])).sort();
  const fill = (v: any) =>
    color === "Mechanism"
      ? c.color(v)
      : "hsl(" + cats.indexOf(v) * 137.5 + " 47% 44%)";
  const axis = (i: number) =>
    mode === "PCA"
      ? "PC" + (i + 1) + " (" + pct(c.over.projection.variance[i]) + ")"
      : "UMAP " + (i + 1);
  return (
    <>
      <div className="row filters">
        <Pick
          label="Projection"
          value={mode}
          items={["PCA", "UMAP"]}
          on={change}
        />
        <Pick
          label="Color by"
          value={color}
          items={Object.keys(key)}
          on={paint}
        />
        <Pick
          label="Mechanism"
          value={moa}
          items={["All mechanisms", ...classes, "DMSO"]}
          on={filter}
        />
        <Pick
          label="Compound"
          value={comp}
          items={["All compounds", ...c.compounds]}
          on={choose}
        />
        <Pick
          label="Batch"
          value={week}
          items={["All weeks", ...uniq(points.map((o: Row) => o.batch))]}
          on={batch}
        />
        <label>
          <input
            type="checkbox"
            checked={ctrl}
            onChange={() => highlight(!ctrl)}
          />{" "}
          Ring DMSO
        </label>
      </div>
      <div className="grid">
        <Panel
          title={mode + " · vehicle-normalized wells"}
          action={
            <small>
              {d.length} of {points.length} wells
            </small>
          }
        >
          {!d.length ? (
            <Empty>No wells match these filters.</Empty>
          ) : (
            <svg className="plot" viewBox="0 0 640 470">
              {[0, 1, 2, 3, 4].map((i) => (
                <path
                  key={i}
                  stroke="#e8edf1"
                  d={
                    "M30 " +
                    (30 + i * 95) +
                    "h580 M" +
                    (30 + i * 145) +
                    " 30v380"
                  }
                />
              ))}
              <text x="320" y="453" textAnchor="middle">
                {axis(0)}
              </text>
              <text
                transform="translate(14,220) rotate(-90)"
                textAnchor="middle"
              >
                {axis(1)}
              </text>
              {d.map((o) => (
                <circle
                  key={o.well}
                  cx={sx(o[x])}
                  cy={440 - sy(o[y])}
                  r={o.well === r.well ? 9 : 5}
                  fill={fill(o[key[color]])}
                  stroke={
                    o.well === r.well
                      ? "#020d17"
                      : ctrl && o.moa === "DMSO"
                        ? "#334b58"
                        : "white"
                  }
                  strokeWidth={o.well === r.well ? 3 : 1}
                  opacity={0.85}
                  onClick={() =>
                    select(all.find((a: Obs) => a.well === o.well))
                  }
                >
                  <title>
                    {o.compound} · {dose(o)} · {o.well}
                  </title>
                </circle>
              ))}
            </svg>
          )}
          <div className="legend">
            {cats.map((k) => (
              <span key={k}>
                <i style={{ background: fill(k) }} />
                {k}
              </span>
            ))}
          </div>
          <p className="note">
            Exploratory projection on all panel wells. Two-dimensional distances
            can distort similarity.
          </p>
        </Panel>
        <Panel title="Selected well">
          <ImageField f={r.field} />
          <div className="pad">
            <h3>
              {r.compound} · {dose(r)}
            </h3>
            <Badge c={c} v={r.moa} />
            <p>
              {r.well} · Site {r.site}
            </p>
            {!d.some((o) => o.well === r.well) && (
              <p className="warn">Selection is outside the current filters.</p>
            )}
            <p>
              58 measurements · {mode} neighborhood trustworthiness{" "}
              {num(
                mode === "PCA"
                  ? c.over.projection.pca_trust
                  : c.over.projection.umap_trust,
              )}
            </p>
            <div className="row">
              <button className="btn" onClick={() => c.go(1)}>
                Profile
              </button>
              {r.moa !== "DMSO" && (
                <button className="btn primary" onClick={() => c.go(3)}>
                  Find matches
                </button>
              )}
            </div>
          </div>
        </Panel>
      </div>
    </>
  );
}
function Similarity({ c }: Any) {
  const { r, rep, all, detail } = c;
  const [metric, change] = state("Cosine"),
    [k, count] = state("5"),
    [strict, batch] = state(false),
    [exclude, same] = state(true),
    [idx, pick] = state(0);
  const suffix =
    "?representation=" +
    encodeURIComponent(rep) +
    "&metric=" +
    metric +
    "&k=" +
    k +
    "&strict=" +
    strict +
    "&exclude=" +
    exclude;
  const { val: data, error } = useData(
    r.moa === "DMSO" ? "" : "similarity/" + r.tid + suffix,
  );
  effect(() => {
    pick(0);
  }, [r.tid, suffix]);
  const hit = data?.matches[idx] || data?.matches[0];
  const refObs = all.find((a: Obs) => a.tid === hit?.tid);
  const other = useData(hit ? "treatments/" + hit.tid : "").val;
  if (r.moa === "DMSO")
    return (
      <Empty>Choose a labelled compound to search the reference library.</Empty>
    );
  return (
    <>
      <div className="filters row">
        <Pick
          label="Metric"
          items={["Cosine", "Correlation", "Euclidean"]}
          value={metric}
          on={change}
        />
        <Pick
          label="References"
          items={["3", "5", "10", "20"]}
          value={k}
          on={count}
        />
        <label>
          <input
            type="checkbox"
            checked={exclude}
            onChange={() => same(!exclude)}
          />{" "}
          Exclude compound
        </label>
        <label>
          <input
            type="checkbox"
            checked={strict}
            onChange={() => batch(!strict)}
          />{" "}
          Exclude week
        </label>
        <Link href={"similarity" + suffix + "&tid=" + r.tid}>Export</Link>
      </div>
      {!data ? (
        <Empty error={error} />
      ) : !hit ? (
        <Empty>{data.status}</Empty>
      ) : (
        <>
          <Panel
            title={
              names[rep] + " · " + data.candidates + " eligible treatments"
            }
            action={<span className="warn">{data.status}</span>}
          >
            <div className="comparison">
              <div>
                <small>Published query annotation</small>
                <Badge c={c} v={r.moa} />
              </div>
              <div>
                <small>Nearest reference annotation</small>
                <Badge c={c} v={data.inferred} />
              </div>
              <div>
                <small>Top score</small>
                <b>{num(data.matches[0].score)}</b>
              </div>
              <div>
                <small>Class margin</small>
                <b>{num(data.margin)}</b>
              </div>
            </div>
            <Table
              head={[
                "Rank",
                "Reference treatment",
                "Annotation",
                "Week",
                "Wells",
                "Score",
              ]}
              selected={data.matches.indexOf(hit)}
              click={pick}
              rows={data.matches.map((a: Row, i: number) => [
                i + 1,
                <b>
                  {a.compound} · {dose(a)}
                </b>,
                <Badge v={a.moa} c={c} />,
                a.batches,
                a.wells,
                num(a.score, 4),
              ])}
            />
            <p className="note">
              Select a row to compare. Weak below {num(data.threshold)} from the
              eligible library.{" "}
              {metric === "Euclidean" ? "Scores are negative distances. " : ""}
              {!exclude
                ? "Exploratory search includes other doses of the query compound. "
                : ""}
              Similarity cannot establish shared targets.
            </p>
          </Panel>
          <Panel
            title="Synchronized fields"
            action={
              <button
                className="text"
                onClick={() => {
                  c.select(refObs);
                  c.go(1);
                }}
              >
                Inspect reference <ArrowUpRight />
              </button>
            }
          >
            <Viewer fields={[r, refObs]} />
            <p className="note">
              Local examples · {r.field} and {refObs.field}. CellProfiler
              retrieval uses the wider S2 panel.
            </p>
          </Panel>
          {detail && other && (
            <Panel
              title="Matched morphology"
              action={<small>Handcrafted · DMSO deviations</small>}
            >
              <Table
                head={[
                  "Feature",
                  r.compound,
                  hit.compound + " (reference)",
                  "Absolute gap",
                ]}
                rows={[
                  "DNA_area",
                  "DNA_circularity",
                  "Actin_edge",
                  "Tubulin_entropy",
                  "DNA_count",
                  "Tubulin_mean",
                ].map((n) => {
                  let a = detail.profiles.Vehicle[n],
                    b = other.profiles.Vehicle[n];
                  const cell = (v: number) => (
                    <span
                      className="heat"
                      style={{
                        background:
                          "rgba(" +
                          (v > 0 ? "201,125,54," : "48,128,151,") +
                          Math.min(0.55, Math.abs(v) * 0.055) +
                          ")",
                      }}
                    >
                      {num(v)}
                    </span>
                  );
                  return [n, cell(a), cell(b), num(Math.abs(a - b))];
                })}
              />
              <p className="note">
                Blue indicates lower values than the plate vehicle median,
                orange indicates higher values. Color saturates at ±10 robust
                units.
              </p>
            </Panel>
          )}
          {detail?.contributions.length > 0 && (
            <Panel
              title="Logistic model contributions"
              action={<small>Separate model · vehicle features</small>}
            >
              <p className="note">
                Largest absolute contributions to the predicted{" "}
                {detail.contributions[0].prediction} logit. These describe a
                model association.
              </p>
              <div className="legend">
                {detail.contributions.map((o: Row) => (
                  <span key={o.feature}>
                    {o.feature} <b>{num(o.contribution)}</b>
                  </span>
                ))}
              </div>
            </Panel>
          )}
        </>
      )}
    </>
  );
}
function Concentration({ c }: Any) {
  const { r, all, select } = c;
  const [feat, set] = state("DNA_area");
  const unit =
    feat.endsWith("_area") || feat.endsWith("_area_sd")
      ? "px²"
      : feat.endsWith("_perimeter")
        ? "px"
        : feat.endsWith("_count")
          ? "candidates"
          : /_(mean|sd|p10|p90|median|p99)$/.test(feat)
            ? "recorded units"
            : feat.endsWith("_entropy")
              ? "bits"
              : "descriptor units";
  const { val: d, error } = useData(
    r.moa === "DMSO" ? "" : "concentrations/" + r.cid,
  );
  const observed = useData("compounds/" + r.cid).val;
  if (r.moa === "DMSO")
    return (
      <Empty>Vehicle controls have no compound concentration series.</Empty>
    );
  if (!d) return <Empty error={error} />;
  const absent = observed
    ?.filter((o: Row) => !o.in_panel)
    .map((o: Row) => o.dose);
  const targets = d.map((o: Row) => all.find((a: Obs) => a.tid === o.tid));
  function graph(k: string, title: string) {
    const mx = Math.max(...d.map((o: Row) => o[k])) || 1;
    const lo = Math.log10(d[0].dose),
      span = Math.log10(d.at(-1).dose) - lo;
    return (
      <Panel title={title} action={<small>n = {d.length}</small>}>
        <svg viewBox="0 0 460 272" className="plot">
          {[0, 0.25, 0.5, 0.75, 1].map((v) => (
            <g key={v}>
              <text textAnchor="end" x="58" y={216 - 182 * v}>
                {+(mx * v).toPrecision(3)}
              </text>
              <path stroke="#e1e7ef" d={"M65 " + (212 - 182 * v) + "h360"} />
            </g>
          ))}
          {d.map((o: Row, i: number) => {
            const x = span
              ? 80 + (326 * (Math.log10(o.dose) - lo)) / span
              : 244;
            return (
              <g key={o.tid}>
                <text textAnchor="middle" x={x} y="232">
                  {o.dose}
                </text>
                {o[k] != null && (
                  <circle
                    cx={x}
                    cy={212 - (182 * o[k]) / mx}
                    r={o.tid === r.tid ? 8 : 6}
                    fill={o.tid === r.tid ? "#1a4764" : "#338c7d"}
                    onClick={() => select(targets[i])}
                  >
                    <title>
                      {o.dose} µM · {num(o[k])}
                    </title>
                  </circle>
                )}
              </g>
            );
          })}
          <text x="245" y="261" textAnchor="middle">
            Observed concentration (µM, log scale)
          </text>
        </svg>
      </Panel>
    );
  }
  return (
    <>
      <div className="row filters">
        <Pick
          label="Raw measurement"
          value={feat}
          on={set}
          items={c.features}
        />
        <Link href="concentration">All concentrations</Link>
      </div>
      <div className="grid equal">
        {graph("distance", "Distance from DMSO · L2")}
        {graph(feat, feat.replaceAll("_", " ") + " · " + unit)}
      </div>
      <Panel title={r.compound + " · observed panel"}>
        <div className="strip">
          {targets.map((a: Obs) => (
            <button
              className={r.tid === a.tid ? "active" : ""}
              key={a.tid}
              onClick={() => select(a)}
            >
              <ImageField f={a.field} />
              {dose(a)}
            </button>
          ))}
        </div>
        <Table
          head={[
            "µM",
            "Wells",
            "Distance",
            feat,
            "Cosine¹",
            "CNN¹",
            "Nearest annotation²",
            "Score",
          ]}
          rows={d.map((o: Row) => [
            o.dose,
            o.wells,
            num(o.distance),
            num(o[feat]),
            num(o.similarity),
            num(o.embedding),
            o.nearest,
            num(o.score),
          ])}
          click={(i: number) => select(targets[i])}
          selected={d.findIndex((o: Row) => o.tid === r.tid)}
        />
        <p className="note">
          ¹ Cosine to lowest panel concentration for vehicle-normalized features
          and CNN. ² Vehicle cosine, compound excluded. Distance is in robust
          control units. Area in px², perimeter in px, intensity in recorded
          units.{" "}
          {d.length === 1
            ? "One observation cannot establish a trajectory."
            : ""}
        </p>
        <p className="note">
          Inventory doses outside this panel (µM) ·{" "}
          {absent?.join(", ") || "None listed"}. Unobserved doses and their
          effects are unknown.
        </p>
      </Panel>
    </>
  );
}
function Benchmark({ c }: Any) {
  const [mode, set] = state("NSC"),
    [method, change] = state("Cosine"),
    [tag, pick] = state("Published");
  const { metrics, matrices, encoder, times } = c.bench;
  const rows = metrics.filter(
    (o: Row) => o.protocol === mode && o.method === method,
  );
  const a = rows.find((o: Row) => o.representation === tag) || rows[0];
  const m = matrices[[a.representation, mode, method].join("|")];
  return (
    <>
      <div className="row filters">
        <Pick
          label="Protocol"
          value={mode}
          items={["NSC", "NSCB"]}
          format={(s: string) =>
            s === "NSC" ? "Exclude compound" : "Exclude compound & week"
          }
          on={set}
        />
        <Pick
          label="Method"
          value={method}
          items={uniq(metrics.map((o: Row) => o.method))}
          on={change}
        />
        <Link href="metrics">Metrics</Link>
        <Link href="predictions">Predictions</Link>
      </div>
      <Panel
        title="Leave-one-compound-out performance"
        action={
          <small>
            {a.compounds} compounds · {a.queries} queries
          </small>
        }
      >
        <p className="note">
          {a.positives} queries with an eligible positive ·{" "}
          {a.supported_classes}/{a.classes} supported classes ·{" "}
          {num(a.candidates, 1)} mean candidates. Select a row for class recall.
          Channel rows use vehicle-normalized measurements or masked CNN inputs.
        </p>
        <Table
          head={[
            "Representation",
            "Accuracy",
            "Macro F1",
            "Balanced",
            "Top 3",
            "Top 5",
            "MRR",
            "mAP",
            "Compound mean · 95% CI",
            "Run¹",
          ]}
          selected={rows.indexOf(a)}
          click={(i: number) => pick(rows[i].representation)}
          rows={rows.map((o: Row) => [
            names[o.representation] || o.representation,
            <span
              className="measure"
              style={{ backgroundSize: pct(o.accuracy) + " 100%" }}
            >
              {pct(o.accuracy)}
            </span>,
            num(o.macro),
            pct(o.balanced),
            pct(o.top3),
            pct(o.top5),
            num(o.mrr),
            num(o.map),
            pct(o.compound_mean) + " (" + pct(o.low) + "–" + pct(o.high) + ")",
            num(times[o.representation], 2) + " s",
          ])}
        />
        <p className="note">
          ¹ Evaluation time per representation across both protocols and
          applicable models. Encoders took {num(encoder.seconds, 1)} s on{" "}
          {encoder.threads} CPU threads. CellProfiler uses S2, other rows use
          the local subset. Same treatment keys, different image coverage.
        </p>
      </Panel>
      <Panel
        title={
          "Confusion matrix · " + (names[a.representation] || a.representation)
        }
        action={<small>True rows · predicted columns</small>}
      >
        <div className="scroll">
          <table className="matrix">
            <thead>
              <tr>
                <th>Annotation</th>
                {m.labels.map((s: string, i: number) => (
                  <th title={s} key={s}>
                    {i + 1}
                  </th>
                ))}
                <th>Recall</th>
              </tr>
            </thead>
            <tbody>
              {m.counts.map((row: number[], i: number) => (
                <tr key={i}>
                  <td>
                    {i + 1} · {m.labels[i]}
                  </td>
                  {row.map((n, j) => (
                    <td
                      key={j}
                      title={m.labels[i] + " → " + m.labels[j]}
                      style={{
                        background:
                          "rgba(36,127,122," +
                          (n / Math.max(1, ...row)) * 0.7 +
                          ")",
                      }}
                    >
                      {n || "·"}
                    </td>
                  ))}
                  <td>{pct(m.recall[i])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          Counts per treatment. Darker cells are larger within each row.
        </p>
      </Panel>
    </>
  );
}
function Method({ c }: Any) {
  const { val: d, error } = useData("methodology");
  if (!d) return <Empty error={error} />;
  return (
    <>
      <Panel title="Experimental design">
        <div className="pad prose">
          <h3>BBBC021v1 · MCF-7 · 24 h</h3>
          <p>
            Broad describes 113 small molecules at eight tested doses. The file
            contains {c.q.compounds} non-vehicle names and DMSO, 13,200 fields
            and 39,600 channel files. {c.q.unlabelled} pairs lack annotations.
            Missing doses can reflect inactivity, toxicity or imaging quality.
            Individual reasons are unknown.
          </p>
          <p>
            Week → plate → well → field → channel. Field summaries form well
            medians. Treatment profiles pool wells at a fixed concentration. The
            local panel has {c.q.analysis_fields} analysis fields plus{" "}
            {c.q.all_fields - c.q.analysis_fields} taxol repeat fields.
            Published measurements span 454,793 objects in 2,526 nonempty
            fields. Neither panel represents a random sample of chemicals.
          </p>
          <p>
            NSC excludes all doses of the query compound. NSCB also excludes
            shared weeks. Fold-specific scaling and PCA use eligible references.
            Vehicle calibration uses matched plate controls including those on
            query plates. Nearest annotations are exploratory. No clinical or
            binding inference.
          </p>
          <p>
            <a href="https://bbbc.broadinstitute.org/BBBC021">
              Broad catalogue
            </a>{" "}
            ·{" "}
            <a href="https://doi.org/10.1158/1535-7163.MCT-09-1148">
              Caie et al. 2010
            </a>{" "}
            ·{" "}
            <a href="https://doi.org/10.1177/1087057113503553">
              Ljosa et al. 2013
            </a>{" "}
            ·{" "}
            <a href="https://idr.openmicroscopy.org/study/idr0035/">IDR0035</a>
          </p>
          <p>
            Images and ground truth © AstraZeneca Pharmaceuticals. Local
            research use. Check permissions before redistribution.
          </p>
        </div>
      </Panel>
      <Panel title="Well similarity · vehicle-normalized cosine">
        <Table
          head={[
            "Pair group",
            "Pairs",
            "Wells",
            "Compounds",
            "Median cosine",
            "Mean",
          ]}
          rows={[
            ...d.pairs.filter((o: Row) => o.method === "Vehicle"),
            ...d.repeats.filter((o: Row) => o.group === "cross-week repeat"),
          ].map((o) => [
            o.group,
            o.n,
            o.wells,
            o.compounds,
            <span
              className="measure"
              style={{ backgroundSize: pct(o.median) + " 100%" }}
            >
              {num(o.median)}
            </span>,
            num(o.mean),
          ])}
        />
        <p className="note">
          Pair counts share samples. Cross-week repeats use the additional taxol
          wells.
        </p>
      </Panel>
      <Panel title="Profile exports">
        <div className="pad row">
          {[
            "metadata",
            "manifest",
            "config",
            "coefficients",
            "wells?representation=Raw",
            "treatments?representation=Raw",
            "wells",
            "treatments",
          ].map((x) => (
            <Link key={x} href={x}>
              {x.includes("?")
                ? "Handcrafted " + x.split("?")[0]
                : ["wells", "treatments"].includes(x)
                  ? "CellProfiler " + x
                  : x}
            </Link>
          ))}
        </div>
      </Panel>
      <Panel title="Methods">
        <div className="pad prose">
          {d.methods
            .split("\n\n")
            .slice(1)
            .map((v: string) => (
              <p key={v}>{v}</p>
            ))}
        </div>
      </Panel>
    </>
  );
}
const views = [
  Overview,
  Explorer,
  Landscape,
  Similarity,
  Concentration,
  Benchmark,
  Method,
];
function App() {
  const over = useData("overview"),
    bench = useData("benchmarks");
  const [page, nav] = state(0),
    [field, choose] = state(""),
    [rep, setRep] = state("Published"),
    [menu, toggle] = state(false);
  const all: Obs[] = over.val?.observations || [];
  const r =
    all.find((a) => a.field === field) ||
    all.find((a) => a.compound === "taxol" && a.dose === 0.3) ||
    all[0];
  const detail = useData(r ? "treatments/" + r.tid : "");
  if (!over.val || !bench.val)
    return <Empty error={over.error || bench.error} />;
  const compounds = uniq(all.map((a) => a.compound)).sort((a, b) =>
    a.localeCompare(b),
  );
  const classes = uniq(all.map((a) => a.moa))
    .filter((v) => v !== "DMSO")
    .sort();
  const group = all
    .filter((a) => a.compound === r.compound)
    .sort((a, b) => a.dose - b.dose);
  const select = (a: Obs) => choose(a.field);
  const go = (i: number) => {
    nav(i);
    toggle(false);
    window.scrollTo(0, 0);
  };
  const c = {
    r,
    all,
    classes,
    compounds,
    select,
    go,
    rep,
    detail: detail.val,
    features: over.val.features,
    bench: bench.val,
    q: over.val.quality,
    over: over.val,
    color: (v: string) => colors[classes.indexOf(v)] || "#a7b0bb",
  };
  const View = views[page];
  return (
    <>
      <aside className={menu ? "open" : ""}>
        <div className="brand">
          <svg width="34" height="34" viewBox="0 0 36 36" fill="none">
            <path d="M18 2 34 11 18 20 2 11Z" fill="#297d80" />
            <path
              d="m2 17 16 9 16-9M2 23l16 9 16-9"
              stroke="#244d65"
              strokeWidth="3.5"
              strokeLinejoin="round"
            />
          </svg>
          PhenoAtlas
          <button className="mobile" onClick={() => toggle(false)}>
            <X />
          </button>
        </div>
        <div className="study">
          <small>Active study</small>
          <b>
            BBBC021 <em>v1</em>
          </b>
          <p>MCF-7 · 24 h exposure</p>
        </div>
        <nav>
          {pages.map((s, i) => {
            const I = icons[i];
            return (
              <React.Fragment key={s}>
                {(i === 0 || i === 5) && (
                  <small>{i === 0 ? "Workspace" : "Validation"}</small>
                )}
                <button
                  className={page === i ? "on" : ""}
                  onClick={() => go(i)}
                >
                  <I size={17} />
                  {s}
                </button>
              </React.Fragment>
            );
          })}
        </nav>
        <footer>
          <span>
            <i /> Local workspace
          </span>
          <p>Research use only · {c.over.config.version}</p>
        </footer>
      </aside>
      {menu && <div className="shade" onClick={() => toggle(false)} />}
      <main>
        <div className="context">
          <button className="mobile" onClick={() => toggle(true)}>
            <Menu />
          </button>
          <Pick
            label="Compound"
            value={r.compound}
            items={compounds}
            on={(v: string) =>
              select(
                all
                  .filter((o) => o.compound === v)
                  .sort((a, b) => a.dose - b.dose)[0],
              )
            }
          />
          <Pick
            label="Concentration"
            items={uniq(group.map((a) => a.tid))}
            format={(k: string) => dose(group.find((a) => a.tid === k)!)}
            value={r.tid}
            on={(v: string) => select(group.find((a) => a.tid === v)!)}
          />
          {[0, 3].includes(page) ? (
            <Pick
              label="Representation"
              items={reps}
              value={rep}
              format={(v: string) => names[v]}
              on={setRep}
            />
          ) : (
            <div className="contextInfo">
              <small>Profile</small>
              {
                [
                  "",
                  "Handcrafted",
                  "Handcrafted · DMSO",
                  "",
                  "Handcrafted + CNN",
                  "All representations",
                  "Study design",
                ][page]
              }
            </div>
          )}
          <div className="contextInfo last">
            <small>Experimental context</small>
            {r.batch} · MCF-7 · {c.over.config.version}
          </div>
        </div>
        <article>
          <div className="title row split">
            <div>
              <h1>{pages[page]}</h1>
              <p>
                {
                  [
                    "Image-based mechanism profiling in MCF-7 cells",
                    "Inspect matched channels and well-level morphology",
                    "Explore well profiles and experimental covariates",
                    "Compare a query treatment with annotated references",
                    "Inspect measured concentrations without interpolation",
                    "Compare predictions on the same 103 held-out treatment keys",
                    "Review sample selection, control calibration and evaluation",
                  ][page]
                }
              </p>
            </div>
            {page === 0 && (
              <button className="btn primary" onClick={() => go(3)}>
                <ScanSearch size={16} />
                Find similar treatments
              </button>
            )}
          </div>
          <View c={c} />
        </article>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
