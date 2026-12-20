import React, { useState, useEffect, useRef } from "react";
import {
  ReactFlow,
  Background,
  MarkerType,
  BaseEdge,
  Position,
  type Node,
  type Edge,
  type EdgeProps,
  type Viewport,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import ELK, { type ElkNode } from "elkjs/lib/elk.bundled.js";
import { Maximize2, Minus, Plus } from "lucide-react";
import { Button } from "./ui/button";
export type Item = {
  key: string;
  stage: string;
  actor: string;
  number: number;
  kind: string;
  agent: number;
  model: string;
  execution: string;
  inputs: string[];
  version: string;
  seq: number;
  evaluator: string;
  content: Record<string, any>;
};
type Activity = {
  id: string;
  tipo: string;
  texto: string;
  fuentes: string[];
  razon: string;
};
type Relation = {
  origen: string;
  destino: string;
  tipo: string;
  razon: string;
};
type GraphData = {
  nodes: Activity[];
  edges: Relation[];
  inputs: { texto: string; nodo: string }[];
  outputs: { texto: string; nodo: string }[];
};
const elk = new ELK();
function Control({
  sourceX: x,
  sourceY: y,
  targetX: a,
  targetY: b,
  markerEnd,
}: EdgeProps) {
  const path = Array.from(
    { length: 15 },
    (_, i) =>
      "L" +
      (x + ((a - x) * (i + 1)) / 16 + (i % 2 ? 6 : -6)) +
      " " +
      (y + ((b - y) * (i + 1)) / 16),
  ).join(" ");
  return (
    <BaseEdge
      path={"M" + x + " " + y + path + " L" + a + " " + b}
      markerEnd={markerEnd}
      style={{ stroke: "#693b92", strokeWidth: 2 }}
    />
  );
}
const edgeTypes = { control: Control };
async function layout(g: GraphData) {
  const links = [...g.edges];
  const points = g.nodes.map((p, i) => ({
    id: p.id,
    label: i + 1 + " · " + p.tipo + " · " + p.texto,
    kind: p.tipo,
  }));
  for (const [key, list] of [
    ["entrada", g.inputs],
    ["salida", g.outputs],
  ] as const) {
    list.forEach((p, i) => {
      const id = "@" + key + i;
      points.push({ id, label: key + " · " + p.texto, kind: key });
      links.push({
        origen: key === "entrada" ? id : p.nodo,
        destino: key === "entrada" ? p.nodo : id,
        tipo: key,
        razon: p.texto,
      });
    });
  }
  const edges: Edge[] = links.map((e, i) => ({
    id: "e" + i,
    source: e.origen,
    target: e.destino,
    markerEnd: { type: MarkerType.ArrowClosed, color: "#234769" },
    type: e.tipo === "control" ? "control" : "default",
    style: {
      stroke: e.tipo === "refuerzo" ? "#b94b16" : "#234769",
      strokeWidth: 2,
    },
  }));
  const result: ElkNode = await elk.layout({
    id: "root",
    layoutOptions: {
      "elk.algorithm": "layered",
      "elk.direction": "RIGHT",
      "elk.spacing.nodeNode": "36",
      "elk.layered.spacing.nodeNodeBetweenLayers": "76",
    },
    children: g.nodes.map((n) => ({ id: n.id, width: 258, height: 130 })),
    edges: g.edges.map((e, i) => ({
      id: String(i),
      sources: [e.origen],
      targets: [e.destino],
    })),
  });
  const width = (result.width || 500) + 60,
    height = Math.max(
      (result.height || 400) + 60,
      Math.max(g.inputs.length, g.outputs.length) * 156,
    );
  const nodes: Node[] = [
    {
      id: "@bounds",
      position: { x: 300, y: 12 },
      data: { label: "" },
      className: "bounds",
      selectable: false,
      focusable: false,
      style: { width, height, pointerEvents: "none" },
    },
  ];
  points.forEach((p, i) => {
    const n = result.children?.find((c) => c.id === p.id);
    const position = n
      ? { x: 330 + n.x!, y: 42 + n.y! }
      : {
          x: p.kind === "entrada" ? 0 : width + 350,
          y: 36 + Number(p.id.at(-1)) * 156,
        };
    nodes.push({
      id: p.id,
      data: { label: p.label },
      position,
      className: "activity " + p.kind,
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
      type:
        p.kind === "entrada"
          ? "input"
          : p.kind === "salida"
            ? "output"
            : "default",
      ariaLabel: p.label,
    });
  });
  return { nodes, edges, width: width + 650, height: height + 32 };
}
export function Diagram({
  item,
  url,
  jump,
  sync,
  setSync,
}: {
  item: Item;
  url: string;
  jump: (key: string, node?: string) => void;
  sync?: Viewport;
  setSync?: (v: Viewport) => void;
}) {
  const g = item.content as GraphData;
  const [view, setView] = useState<Viewport>({ x: 8, y: 8, zoom: 0.68 });
  const [data, setData] = useState<Awaited<ReturnType<typeof layout>>>();
  const [active, setActive] = useState("");
  const box = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const current = sync || view,
    change = setSync || setView;
  function fit(d = data) {
    if (d && box.current)
      change({
        x: 10,
        y: 10,
        zoom: Math.min(
          1,
          (box.current.clientWidth - 24) / d.width,
          (box.current.clientHeight - 24) / d.height,
        ),
      });
  }
  useEffect(() => {
    let ok = true;
    setActive("");
    setData(undefined);
    layout(g)
      .then((d) => {
        if (ok) {
          setData(d);
          fit(d);
        }
      })
      .catch(() => setData(undefined));
    return () => {
      ok = false;
    };
  }, [item.key]);
  useEffect(() => {
    function listener() {
      setFull(Boolean(document.fullscreenElement));
    }
    document.addEventListener("fullscreenchange", listener);
    return () => document.removeEventListener("fullscreenchange", listener);
  }, []);
  function focus(id: string) {
    setActive(id);
    const node = data?.nodes.find((n) => n.id === id);
    if (node && box.current)
      change({
        zoom: 0.95,
        x: box.current.clientWidth / 2 - (node.position.x + 129) * 0.95,
        y: box.current.clientHeight / 2 - (node.position.y + 65) * 0.95,
      });
  }
  function zoom(factor: number) {
    const z = Math.min(2, Math.max(0.04, current.zoom * factor)),
      x = (box.current?.clientWidth || 0) / 2,
      y = (box.current?.clientHeight || 0) / 2;
    change({
      zoom: z,
      x: x + ((current.x - x) * z) / current.zoom,
      y: y + ((current.y - y) * z) / current.zoom,
    });
  }
  const node = g.nodes.find((p) => p.id === active);
  return (
    <article className="model">
      <p>{item.content.descripcion}</p>
      <div className="row">
        <strong>
          {item.key} · v{item.number}
        </strong>
        {["svg", "png"].map((f) => (
          <a
            key={f}
            href={
              url + "/exports/" + f + "?model=" + encodeURIComponent(item.key)
            }
          >
            {f.toUpperCase()} ↓
          </a>
        ))}
      </div>
      <div className="canvasWrap">
        <div className="row tools">
          <Button
            variant="outline"
            aria-label="Acercar"
            onClick={() => zoom(1.4)}
          >
            <Plus size={16} />
          </Button>
          <Button
            variant="outline"
            aria-label="Alejar"
            onClick={() => zoom(0.7)}
          >
            <Minus size={16} />
          </Button>
          <Button variant="outline" onClick={() => fit()}>
            Ajustar
          </Button>
          <Button
            variant="outline"
            aria-label="Alternar pantalla completa"
            onClick={() =>
              full
                ? document.exitFullscreen()
                : box.current?.parentElement?.requestFullscreen()
            }
          >
            <Maximize2 size={16} />
          </Button>
        </div>
        <div className="canvas" ref={box}>
          {data && (
            <ReactFlow
              nodes={data.nodes}
              edges={data.edges}
              edgeTypes={edgeTypes}
              viewport={current}
              onViewportChange={change}
              minZoom={0.03}
              maxZoom={2}
              nodesDraggable={false}
              nodesConnectable={false}
              onNodeClick={(_, n) => setActive(n.id)}
              edgesFocusable={false}
              zoomOnScroll={false}
              preventScrolling={false}
            >
              <Background />
            </ReactFlow>
          )}
        </div>
      </div>
      <p className="legend">
        ● Proceso azul · Central ámbar · Control morado · Entrada turquesa ·
        Salida coral
      </p>
      {node && (
        <div className="notice" aria-live="polite">
          <b>{node.texto}</b>
          <p>{node.razon}</p>
          {node.fuentes.map((s) => {
            const [a, n] = s.split("/");
            return a.startsWith("STK") ? (
              <span key={s}>
                <button onClick={() => jump("04:" + a + ":1")}>{a} · O4</button>{" "}
                <button onClick={() => jump("06:" + a + ":1", n)}>
                  O6 / {n}
                </button>{" "}
              </span>
            ) : a.startsWith("O") ? (
              <button
                key={s}
                onClick={() =>
                  jump("0" + a.slice(1) + ":" + item.actor + ":1", n)
                }
              >
                {s}
              </button>
            ) : (
              <span key={s}>{s} </span>
            );
          })}
        </div>
      )}
      <div className="scroll">
        <table>
          <caption>Actividades y dependencias</caption>
          <thead>
            <tr>
              <th>Actividad</th>
              <th>Depende de</th>
              <th>Entradas y salidas</th>
              <th>Procedencia</th>
            </tr>
          </thead>
          <tbody>
            {g.nodes.map((n, i) => (
              <tr
                id={item.key + "-" + n.id}
                key={n.id}
                className={n.id === active ? "selected" : ""}
              >
                <td>
                  <button onClick={() => focus(n.id)}>
                    {i + 1} · {n.id} · {n.tipo}
                    <br />
                    {n.texto}
                  </button>
                </td>
                <td>
                  {g.edges
                    .filter((e) => e.destino === n.id)
                    .map((e) => (
                      <div key={e.origen}>
                        <button onClick={() => focus(e.origen)}>
                          {e.origen} · {e.tipo}
                        </button>
                        <p>{e.razon}</p>
                      </div>
                    ))}
                </td>
                <td>
                  {g.inputs
                    .filter((e) => e.nodo === n.id)
                    .map((e) => "Entrada · " + e.texto)
                    .join(", ")}
                  <br />
                  {g.outputs
                    .filter((e) => e.nodo === n.id)
                    .map((e) => "Salida · " + e.texto)
                    .join(", ")}
                </td>
                <td>
                  {item.kind === "07" &&
                    (n.fuentes.length > 1
                      ? "Fusión · "
                      : n.fuentes.length
                        ? "Exclusivo · "
                        : "Adición · ")}
                  {n.fuentes.join(", ")}
                  <p>{n.razon}</p>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}
