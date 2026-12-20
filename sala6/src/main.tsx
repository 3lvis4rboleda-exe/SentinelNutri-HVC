/// <reference types="vite/client" />
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Activity,
  History,
  Plus,
  Network,
  Users,
  Check,
  ChevronDown,
  Play,
} from "lucide-react";
import type { Viewport } from "@xyflow/react";
import { Diagram, type Item } from "./Graph";
import { Button } from "./ui/button";
import logo from "./logo.svg";
import "./style.css";

const root = "/api/ssdm/v1";
const titles = [
  "Preparación",
  "Puntos de vista",
  "Weltanschauung",
  "Sistemas relevantes",
  "Definiciones básicas",
  "Análisis CATWOE",
  "Modelos conceptuales",
  "Modelo de tarea primaria tentativo",
  "Modelo de tarea primaria confirmado",
  "Modelo de tarea primaria confirmado y validado",
];
const short = [
  "Inicio",
  "Entrevistas",
  "Perspectivas",
  "Sistemas",
  "Definiciones",
  "CATWOE",
  "Modelos",
  "Tentativo",
  "Confirmado",
  "Validación",
];
const labels: Record<string, string> = {
  running: "En curso",
  waiting: "Etapa completa",
  paused: "En pausa",
  cancelled: "Cancelada",
  validated: "Validado en simulación",
  pending: "Validación pendiente",
  review: "Revisión necesaria",
  error: "Interrumpida",
  insufficient: "Información insuficiente",
  pause: "Pausar",
  cancel: "Cancelar",
  resume: "Continuar",
  retry: "Reintentar",
  next: "Siguiente",
  C_beneficiarios: "C · Beneficiarios",
  C_victimas: "C · Víctimas",
  A: "A · Actores",
  T_entrada: "T · Entrada",
  T_salida: "T · Salida problemática",
  W: "W · Weltanschauung",
  O: "O · Dueños (Owners)",
  E: "E · Entorno",
  creencia: "Creencia",
  sintesis: "Síntesis",
  definicion: "Definición básica",
  catwoe: "CATWOE",
  condiciones: "Condiciones",
  justificacion: "Justificación",
  observacion: "Observación",
  decision: "Decisión",
  razon: "Razón",
  veredicto: "Veredicto",
  propuesta: "Propuesta de cambio",
  relacion: "Relación",
  candidata: "Con apoyo de dos o más",
  revision: "Conciliación",
  base: "Definición preconfirmada",
  analista: "Análisis independiente",
  independiente: "Reconstrucción independiente",
  voto: "Veredicto",
  saved: "Resultado guardado",
  claimed: "Operación reservada",
  rejected: "Corrección solicitada",
  created: "Simulación creada",
  "vote.saved": "Veredicto guardado",
};
const lens = ["Institucional", "Organizacional", "Tecnológica", "Social"];
type Run = {
  key: string;
  id: string;
  stage: string;
  mode: string;
  status: string;
  created: number;
  count: number;
  actor: string;
  actions: string[];
  revision: number;
  kind: string;
  model: string;
  number: number;
  total: number;
  completed: number;
  error?: string;
  gaps?: Record<string, string[]>;
  busy: boolean;
  stopping: string;
  agent: number;
};
type Log = {
  seq: number;
  snapshot: Run;
  type: string;
  key?: string;
  error?: string;
  draft?: object;
};
type Actor = {
  actor: string;
  institucion: string;
  rol: string;
  fuente: string;
  origen: string;
  motivo: string;
};
type Health = {
  api: boolean;
  n8n: boolean;
  ollama: boolean;
  database: string;
  generate: boolean;
  replay: boolean;
  dashboard: string;
  supervisor: boolean;
  fixture?: boolean;
};
const num = (i: number) => String(i).padStart(2, "0");
const date = (t: number) =>
  new Date(t * 1000).toLocaleString("es-PE", {
    dateStyle: "medium",
    timeStyle: "short",
  });
async function api<T>(path: string, body?: object, key?: string): Promise<T> {
  const res = await fetch(root + path, {
    cache: "no-store",
    ...(body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(key ? { "Idempotency-Key": key } : {}),
          },
          body: JSON.stringify(body),
        }
      : {}),
  });
  if (!res.ok)
    throw Error(
      res.status === 409
        ? "El estado cambió. Actualiza la vista."
        : "Solicitud fallida (" + res.status + ")",
    );
  return res.json();
}
function Fields({ data }: { data: Record<string, any> }) {
  return (
    <dl>
      {Object.entries(data)
        .filter(
          ([k, v]) =>
            ![
              "nodes",
              "edges",
              "inputs",
              "outputs",
              "descripcion",
              "turnos",
            ].includes(k) && v !== "",
        )
        .map(([k, v]) => (
          <div key={k}>
            <dt>{labels[k] || k.replaceAll("_", " ")}</dt>
            <dd>
              {Array.isArray(v) ? (
                v.map((x, i) =>
                  typeof x === "object" ? (
                    <Fields key={i} data={x} />
                  ) : (
                    String(x) + " "
                  ),
                )
              ) : typeof v === "object" ? (
                <Fields data={v} />
              ) : typeof v === "boolean" ? (
                v ? (
                  "Sí"
                ) : (
                  "No"
                )
              ) : (
                String(v)
              )}
            </dd>
          </div>
        ))}
    </dl>
  );
}
function Home({
  open,
  health,
  fail,
}: {
  open: (r: Run, replay: boolean) => void;
  health?: Health;
  fail: (s: string) => void;
}) {
  const [runs, setRuns] = useState<Run[]>([]),
    [mode, setMode] = useState("demo"),
    [busy, setBusy] = useState(false),
    [offset, setOffset] = useState(0);
  const key = useRef("");
  useEffect(() => {
    api<Run[]>("/runs?offset=" + offset)
      .then(setRuns)
      .catch((e) => fail(e.message));
  }, [offset]);
  async function start() {
    if (busy) return;
    setBusy(true);
    try {
      key.current ||= crypto.randomUUID();
      open(await api<Run>("/runs", { mode }, key.current), false);
    } catch (e) {
      fail(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <section className="intro">
        <div>
          <span className="eyebrow">
            Sala 6 · Metodología de sistemas suaves
          </span>
          <h1>SSDM Agéntico</h1>
          <p>
            Explora cómo las alertas de SentinelNutri se convierten en
            decisiones coordinadas en Huancavelica y qué obstáculos encuentran
            en el camino.
          </p>
          <div className="stats">
            <span>
              <Users />
              10 actores
            </span>
            <span>
              <Network />
              13 modelos
            </span>
            <span>
              <Check />
              Hasta 63 productos
            </span>
          </div>
        </div>
        <div className="setup">
          <h2>Nueva simulación</h2>
          <p>Elige cómo avanzar entre etapas.</p>
          <div className="seg">
            {[
              ["demo", "Demostración"],
              ["auto", "Autónomo"],
            ].map(([v, l]) => (
              <button
                key={v}
                aria-pressed={mode === v}
                onClick={() => {
                  setMode(v);
                  key.current = "";
                }}
              >
                {l}
              </button>
            ))}
          </div>
          <p>
            {mode === "demo"
              ? "Tú decides cuándo pasar a la siguiente etapa."
              : "El supervisor avanzará tras cada comprobación."}
          </p>
          <Button
            className="w-full"
            disabled={busy || !health?.generate}
            onClick={start}
          >
            <Plus size={18} /> Iniciar simulación
          </Button>
          {!health?.generate && (
            <p>
              Generación en espera. Puedes reproducir el historial disponible.
            </p>
          )}
        </div>
      </section>
      <div className="services row" role="status">
        <b>
          <Activity size={18} /> Servicios
        </b>
        {health
          ? Object.entries({
              API: health.api,
              [health.database]: health.replay,
              n8n: health.n8n,
              Ollama: health.ollama,
              Supervisor: health.supervisor,
            }).map(([k, v]) => (
              <span key={k} className={v ? "ok" : "off"}>
                {k} · {v ? "Disponible" : "Sin conexión"}
              </span>
            ))
          : "Comprobando conexión…"}
      </div>
      <section>
        <div className="row">
          <History />
          <h2>Historial de simulaciones</h2>
        </div>
        {!runs.length && <p>Aún no hay ejecuciones en esta página.</p>}
        {runs.map((r) => (
          <div className="history" key={r.id}>
            <div>
              <strong>{date(r.created)}</strong>
              <p>
                {r.id.slice(0, 8)} ·{" "}
                {r.mode === "demo" ? "Demostración" : "Autónomo"} · {r.model}
              </p>
            </div>
            <div>
              <b>{labels[r.status]}</b>
              <p>
                Etapa {r.stage} · {r.count} productos
              </p>
            </div>
            <div className="row">
              <Button variant="outline" onClick={() => open(r, true)}>
                <Play size={16} /> Reproducir
              </Button>
              <Button onClick={() => open(r, false)}>
                {r.actions.length ? "Continuar" : "Consultar"}{" "}
                <ArrowRight size={16} />
              </Button>
            </div>
          </div>
        ))}
        <div className="row">
          {offset > 0 && (
            <Button variant="ghost" onClick={() => setOffset(offset - 25)}>
              Más recientes
            </Button>
          )}
          {runs.length === 25 && (
            <Button variant="ghost" onClick={() => setOffset(offset + 25)}>
              Más antiguas
            </Button>
          )}
        </div>
      </section>
    </>
  );
}

function Detail({
  r,
  replay,
  fail,
}: {
  r: Run;
  replay: boolean;
  fail: (s: string) => void;
}) {
  const path = "/runs/" + r.id,
    url = root + path;
  const [items, setItems] = useState<Item[]>([]),
    [actors, setActors] = useState<Actor[]>([]),
    [logs, setLogs] = useState<Log[]>([]);
  const [actor, setActor] = useState("STK-01"),
    [step, setStep] = useState(
      replay ? 0 : +r.stage - (r.status === "waiting" ? 1 : 0),
    );
  const [compare, setCompare] = useState(false),
    [sync, setSync] = useState<Viewport>({ x: 8, y: 8, zoom: 0.34 });
  const [seq, setSeq] = useState(1),
    [play, setPlay] = useState(false),
    [mini, setMini] = useState(false),
    [offline, setOffline] = useState(false),
    [busy, setBusy] = useState(false);
  const [round, setRound] = useState(0);
  const latest = logs.at(-1)?.seq || 0,
    at = replay ? seq : latest;
  const state = logs.find((l) => l.seq === at)?.snapshot || r;
  const visible = items.filter((x) => x.seq <= at),
    people = visible.length ? actors : [];
  const stage = num(step);
  const current = visible.filter((x) => x.stage === stage);
  const prep = visible[0]?.content;
  const all = visible.filter((x) => x.actor === actor);
  const get = (k: string) => visible.find((x) => x.key === k);
  const selected = people.find((a) => a.actor === actor);
  const waiting = state.status === "waiting";
  const max = Number(state.stage) - (waiting ? 1 : 0);
  const lock = useRef(false);
  useEffect(() => {
    let closed = false,
      stream: EventSource | undefined,
      seen = 0;
    async function load() {
      const history: Log[] = [];
      while (true) {
        const batch = await api<Log[]>(
          path + "/replay?limit=500&after=" + seen,
        );
        history.push(...batch);
        seen = history.at(-1)?.seq || 0;
        if (batch.length < 500) break;
      }
      if (closed) return;
      setLogs(history);
      if (replay) {
        setSeq(history.find((x) => x.key)?.seq || 1);
        return;
      }
      stream = new EventSource(root + path + "/events?after=" + seen);
      stream.onopen = () => setOffline(false);
      stream.onerror = () => setOffline(true);
      stream.onmessage = (e) => {
        const l: Log = JSON.parse(e.data);
        setLogs((prev) =>
          (prev.at(-1)?.seq || 0) < l.seq ? [...prev, l] : prev,
        );
      };
    }
    load().catch((e) => fail(String(e)));
    return () => {
      closed = true;
      stream?.close();
    };
  }, []);
  const saved = logs.filter((x) => x.key).length;
  useEffect(() => {
    let valid = true;
    Promise.all([
      api<Item[]>(path + "/artifacts"),
      api<Actor[]>(path + "/actors"),
    ])
      .then(([v, a]) => {
        if (valid) {
          setItems(v);
          setActors(a);
        }
      })
      .catch((e) => fail(String(e)));
    return () => {
      valid = false;
    };
  }, [saved]);
  useEffect(() => {
    if (!play) return;
    const id = setInterval(() => {
      setSeq((s) => Math.min(latest, s + 1));
    }, 650);
    return () => clearInterval(id);
  }, [play, latest]);
  useEffect(() => {
    if (replay) {
      setStep(Math.max(0, max));
      if (state.actor) setActor(state.actor);
      if (seq === latest) setPlay(false);
    }
  }, [seq]);
  async function action(a: string) {
    if (
      replay ||
      lock.current ||
      (a === "cancel" &&
        !confirm("¿Cancelar la simulación? Se conservará lo ya guardado."))
    )
      return;
    lock.current = true;
    setBusy(true);
    try {
      const next = await api<Run>(path + "/actions", {
        action: a,
        revision: state.revision,
      });
      if (a === "next") setStep(+next.stage);
    } catch (e) {
      fail(String(e));
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function go(i: number) {
    setStep(i);
    setCompare(false);
    setPlay(false);
    window.scrollTo(0, 0);
  }
  function jump(key: string, n?: string) {
    const x = get(key);
    if (!x) return;
    go(+x.stage);
    if (x.actor) setActor(x.actor);
    setTimeout(
      () =>
        document
          .getElementById(key + (n ? "-" + n : ""))
          ?.scrollIntoView({ block: "center" }),
      180,
    );
  }
  function trace(x: Item) {
    return (
      <details>
        <summary>Evidencia y ejecución · {x.key}</summary>
        <p>
          SSDM-{num(x.agent)} · Ejecución {x.execution} · {x.model} ·
          Instrucciones {x.version}
        </p>
        <p>{x.evaluator}</p>
        <div className="row">
          {x.inputs.map((k) =>
            get(k) ? (
              <button key={k} onClick={() => jump(k)}>
                {k}
              </button>
            ) : (
              <span key={k}>{k}</span>
            ),
          )}
        </div>
      </details>
    );
  }
  function card(x: Item) {
    const { matriz, decisiones, ...rest } = x.content;
    return (
      <div className="result" key={x.key} id={x.key}>
        <h3>
          {labels[x.kind] || titles[+x.stage]}{" "}
          {x.kind === "analista" ? lens[x.number - 1] : x.actor}{" "}
          {x.kind === "revision" ? "· ronda " + x.number : ""}
        </h3>
        <Fields data={rest} />
        {x.content.turnos?.map((t: string) => (
          <button
            key={t}
            onClick={() => jump("01:" + x.actor + ":" + t.slice(1))}
          >
            Consultar turno {t}
          </button>
        ))}
        {x.content.nodes && <Diagram item={x} url={url} jump={jump} />}
        {matriz && (
          <details>
            <summary>Matriz de coincidencias y diferencias</summary>
            <Fields data={matriz} />
          </details>
        )}
        {decisiones && (
          <details>
            <summary>Decisiones justificadas ({decisiones.length})</summary>
            <Fields data={decisiones} />
          </details>
        )}
        {trace(x)}
      </div>
    );
  }
  const directory = (
    <aside className="directory">
      <h3>Actores</h3>
      {people.map((a) => (
        <button
          key={a.actor}
          aria-pressed={actor === a.actor}
          onClick={() => setActor(a.actor)}
        >
          <span className="avatar">{a.actor.slice(-2)}</span>
          <span>
            {a.institucion}
            <small>{a.rol}</small>
          </span>
          {current.some((x) => x.actor === a.actor) && (
            <Check aria-label="Con registro" size={16} />
          )}
        </button>
      ))}
    </aside>
  );
  const next = step === max && waiting && !replay;
  const nav = (
    <div className="row spread">
      <Button variant="outline" disabled={!step} onClick={() => go(step - 1)}>
        <ArrowLeft size={16} />
        Anterior
      </Button>
      <Button
        disabled={busy || step === 9 || (!next && step >= max)}
        onClick={() => (next ? action("next") : go(step + 1))}
      >
        Siguiente
        <ArrowRight size={16} />
      </Button>
    </div>
  );
  const votes = current.filter((x) => x.kind === "voto");
  const rounds = [...new Set(votes.map((x) => x.number))];
  const chosen = rounds.includes(round) ? round : rounds.at(-1);
  const final = get("09::1");
  return (
    <>
      <div className="row spread ribbon">
        <span>
          {r.id.slice(0, 8)} · {r.model} · {state.count} de 63 productos
        </span>
        {!replay && (
          <div className="row">
            {["pdf", "xlsx"].map((f) => (
              <a key={f} href={url + "/exports/" + f}>
                Descargar {f.toUpperCase()} ↓
              </a>
            ))}
          </div>
        )}
      </div>
      {replay && (
        <section>
          <b>Reproducción de solo lectura</b>
          <div className="row">
            <Button onClick={() => setPlay(!play)}>
              {play ? "Pausar" : "Reproducir"}
            </Button>
            <input
              aria-label="Evento histórico"
              type="range"
              min={1}
              max={latest || 1}
              value={seq}
              onChange={(e) => {
                setPlay(false);
                setSeq(+e.target.value);
              }}
            />{" "}
            Evento {seq} de {latest}
            <Button variant="outline" onClick={() => setSeq(latest)}>
              Ver cierre
            </Button>
          </div>
        </section>
      )}
      <nav aria-label="Etapas">
        {short.map((t, i) => (
          <button
            key={t}
            title={titles[i]}
            aria-current={step === i ? "step" : undefined}
            disabled={i > max}
            onClick={() => go(i)}
          >
            <b>{num(i)}</b> {i ? t : "Preparación"}
            <span className="sr-only"> · {titles[i]}</span>
          </button>
        ))}
      </nav>
      <select
        aria-label="Elegir etapa"
        className="mobile"
        value={step}
        onChange={(e) => go(+e.target.value)}
      >
        {titles.map((t, i) => (
          <option key={i} value={i} disabled={i > max}>
            {num(i)} · {t}
          </option>
        ))}
      </select>
      <div className="row spread heading">
        <div>
          <span className="eyebrow">
            Etapa {stage} · {labels[state.status]}
          </span>
          <h1>
            {step === 9 && !final
              ? "Validación del modelo de tarea primaria"
              : titles[step]}
          </h1>
        </div>
        {nav}
      </div>
      {offline && (
        <p role="alert" className="notice">
          Conexión interrumpida. Reconectando desde el evento {latest}…
        </p>
      )}
      {state.gaps && (
        <details>
          <summary>
            Entrevistas con información insuficiente (
            {Object.keys(state.gaps).length})
          </summary>
          {Object.entries(state.gaps).map(([code, missing]) => (
            <p key={code}>
              <button onClick={() => jump("01:" + code + ":3")}>
                {code} · T3
              </button>{" "}
              · Sin evidencia sobre {missing.join(", ")}
            </p>
          ))}
        </details>
      )}
      {state.error && (
        <p role="alert" className="notice">
          {state.error}
        </p>
      )}
      {step === 0 && prep && (
        <>
          <section>
            <h2>Pregunta común</h2>
            <p>{prep.pregunta}</p>
            {trace(visible[0])}
          </section>
          <div className="cards">
            {people.map((a) => (
              <article key={a.actor}>
                <div className="row">
                  <span className="avatar">{a.actor.slice(-2)}</span>
                  <b>
                    {a.actor} · {a.institucion}
                  </b>
                </div>
                <h3>{a.rol}</h3>
                <p>{a.motivo}</p>
                <small>
                  {a.origen} · {a.fuente}
                </small>
                <p>
                  {visible.some((x) => x.actor === a.actor)
                    ? "Con entrevista"
                    : "Seleccionado"}
                </p>
              </article>
            ))}
          </div>
          <details>
            <summary>Candidatos descartados</summary>
            <Fields data={prep.descartes} />
          </details>
        </>
      )}
      {step > 0 && step <= 6 && (
        <>
          {step > 1 && step < 6 && (
            <div className="seg">
              <button aria-pressed={!compare} onClick={() => setCompare(false)}>
                Ficha individual
              </button>
              <button aria-pressed={compare} onClick={() => setCompare(true)}>
                Comparar actores
              </button>
            </div>
          )}
          {compare && step < 6 ? (
            <div className="cards">{current.map(card)}</div>
          ) : (
            <div className={step === 1 ? "panels interview" : "panels"}>
              {directory}
              <section>
                <h2>{selected?.rol}</h2>
                {step === 6 &&
                  all.filter((x) => ["02", "04"].includes(x.kind)).map(card)}
                {current
                  .filter((x) => x.actor === actor)
                  .map((x) =>
                    step === 1 ? (
                      <div className="turn" id={x.key} key={x.key}>
                        <strong>Entrevistador · T{x.number}</strong>
                        <p>{x.content.pregunta}</p>
                        <div className="bubble">
                          <b>{x.actor}</b>
                          <p>{x.content.respuesta}</p>
                        </div>
                        <p>
                          <strong>Síntesis · </strong>
                          {x.content.sintesis}
                        </p>
                        {!!x.content.faltantes.length && (
                          <p>
                            Falta indagar en {x.content.faltantes.join(", ")}
                          </p>
                        )}
                        {trace(x)}
                      </div>
                    ) : (
                      card(x)
                    ),
                  )}
                {!current.some((x) => x.actor === actor) && (
                  <p>Sin resultado confirmado para este actor.</p>
                )}
              </section>
              {step === 1 && selected && (
                <aside>
                  <h3>{selected.institucion}</h3>
                  <p>{selected.motivo}</p>
                  <small>{selected.fuente}</small>
                  <h3>
                    {new Set(current.map((i) => i.actor)).size} de 10 con
                    respuestas
                  </h3>
                </aside>
              )}
            </div>
          )}
        </>
      )}
      {step === 7 && current.map(card)}
      {step === 8 && (
        <>
          {current.filter((x) => x.kind === "base").map(card)}
          {current
            .filter((x) => x.kind === "analista")
            .map((x) => (
              <details key={x.key}>
                <summary>Analista · {lens[x.number - 1]}</summary>
                {card(x)}
              </details>
            ))}
          {get("independiente::1") && (
            <section>
              <h2>Comparación con zoom sincronizado</h2>
              <div className="pair">
                {[get("07::1")!, get("independiente::1")!].map((x) => (
                  <div key={x.key}>
                    <h3>
                      {x.kind === "07"
                        ? "Tentativo"
                        : "Reconstrucción independiente"}
                    </h3>
                    <Diagram
                      item={x}
                      url={url}
                      jump={jump}
                      sync={sync}
                      setSync={setSync}
                    />
                    {trace(x)}
                  </div>
                ))}
              </div>
              {get("independiente::1") && (
                <details>
                  <summary>Matriz y decisiones de los analistas</summary>
                  <Fields
                    data={{
                      matriz: get("independiente::1")!.content.matriz,
                      decisiones: get("independiente::1")!.content.decisiones,
                    }}
                  />
                </details>
              )}
            </section>
          )}
          {current.filter((x) => x.kind === "08").map(card)}
        </>
      )}
      {step === 9 && (
        <>
          <div className="seg">
            {rounds.map((n) => (
              <button
                key={n}
                aria-pressed={n === chosen}
                onClick={() => setRound(n)}
              >
                Ronda {n}
              </button>
            ))}
          </div>
          {state.status === "pending" && (
            <p className="notice">
              Validación pendiente. Persisten observaciones al terminar cuatro
              rondas. Se conserva el último candidato.
            </p>
          )}
          <div className="cards">
            {people.map((a) => {
              const vote = votes.find(
                (x) => x.actor === a.actor && x.number === chosen,
              );
              return (
                <article key={a.actor}>
                  <b>
                    {a.institucion} · {a.actor}
                  </b>
                  {vote ? card(vote) : <p>Sin veredicto</p>}
                </article>
              );
            })}
          </div>
          {current
            .filter(
              (x) =>
                x.kind === "revision" &&
                (x.number === chosen || x.number === (chosen || 0) - 1),
            )
            .map(card)}
          {final && chosen === rounds.at(-1) && card(final)}
        </>
      )}
      {!current.length && (
        <section>A la espera del primer resultado de esta etapa.</section>
      )}
      <details>
        <summary>Actividad de la simulación ({at})</summary>
        {logs
          .filter((l) => l.seq <= at)
          .reverse()
          .map((l) => (
            <div key={l.seq}>
              <p>
                #{l.seq} · {labels[l.type] || l.type} ·{" "}
                {l.key || l.snapshot.key} {l.error}
              </p>
              {l.draft && (
                <details>
                  <summary>Borrador en revisión</summary>
                  <pre>{JSON.stringify(l.draft, null, 2)}</pre>
                </details>
              )}
            </div>
          ))}
      </details>
      {!replay && state.actions.length > 0 && (
        <aside className="monitor">
          <div className="row spread">
            <strong role="status">
              {labels[state.status]} · {state.stage} · {state.completed}/
              {state.total}
            </strong>
            <button
              aria-label={mini ? "Ampliar monitor" : "Minimizar monitor"}
              onClick={() => setMini(!mini)}
            >
              <ChevronDown />
            </button>
          </div>
          {!mini && (
            <>
              <p>
                {state.actor} · {labels[state.kind] || titles[+state.stage]} ·
                SSDM-{num(state.agent)}
              </p>
              <small>
                {state.model} ·{" "}
                {state.stopping
                  ? "Deteniendo al finalizar la operación"
                  : state.busy
                    ? "Procesando"
                    : waiting
                      ? "Esperando Siguiente"
                      : "Último estado guardado"}
              </small>
              <div className="row">
                {state.actions
                  .filter((a) => a !== "next")
                  .map((a) => (
                    <Button
                      variant="ghost"
                      disabled={busy}
                      key={a}
                      onClick={() => action(a)}
                    >
                      {labels[a]}
                    </Button>
                  ))}
              </div>
            </>
          )}
        </aside>
      )}
    </>
  );
}
function App() {
  const [health, setHealth] = useState<Health>(),
    [run, setRun] = useState<Run>(),
    [replay, setReplay] = useState(false),
    [error, fail] = useState("");
  useEffect(() => {
    function update() {
      api<Health>("/health")
        .then(setHealth)
        .catch(() => fail("No se pudo conectar con la API."));
    }
    update();
    const id = setInterval(update, 30000);
    return () => clearInterval(id);
  }, []);
  return (
    <>
      <header>
        <div className="row spread">
          <img width="215" src={logo} alt="SentinelNutri HVC" />
          <div className="row">
            {run && (
              <Button variant="ghost" onClick={() => setRun(undefined)}>
                <ArrowLeft size={16} /> Historial
              </Button>
            )}
            <a href={health?.dashboard || "http://localhost:8501"}>
              Volver al tablero <ArrowUpRight size={16} />
            </a>
          </div>
        </div>
      </header>
      <main>
        <div className="disclaimer">
          Simulación con IA ·{" "}
          {health?.fixture ? "Respuestas de prueba controladas · " : ""}Sin
          declaraciones institucionales ni aprobación humana
        </div>
        {error && (
          <p role="alert">
            {error} <button onClick={() => fail("")}>Cerrar</button>
          </p>
        )}
        {run ? (
          <Detail r={run} replay={replay} fail={fail} />
        ) : (
          <Home
            health={health}
            open={(r, b) => {
              setRun(r);
              setReplay(b);
              window.scrollTo(0, 0);
            }}
            fail={fail}
          />
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
