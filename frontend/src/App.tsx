import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  Bell,
  Camera,
  GitBranch,
  Play,
  Radio,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Sidebar, SidebarHeader, SidebarItem, SidebarNav } from "@/components/ui/sidebar";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, type Alert, type Camera as CameraRow, type GraphPatch, type GraphResponse, type GraphVersionMeta, type Rubric, type Run, type Scenario, type WebcamPreview } from "@/lib/api";
import { cn } from "@/lib/utils";

type View = "scenarios" | "graph" | "alerts" | "trace" | "webcam";

function mediaUrl(imagePath?: string, clipDir?: string) {
  if (imagePath?.includes("/sequences/")) {
    const parts = imagePath.split("/").filter(Boolean);
    const name = parts.pop();
    const camera = parts.pop();
    const seqId = parts.pop();
    return name && camera && seqId ? `/sequences/${seqId}/${camera}/${name}` : null;
  }
  if (imagePath?.includes("/clips/")) {
    const parts = imagePath.split("/").filter(Boolean);
    const name = parts.pop();
    const clipId = parts.pop();
    return name && clipId ? `/clips/${clipId}/${name}` : null;
  }
  if (clipDir) {
    const clipId = clipDir.split("/").filter(Boolean).pop();
    return clipId ? `/clips/${clipId}/f003.png` : null;
  }
  if (!imagePath) return null;
  const name = imagePath.split("/").pop();
  return name ? `/stills/${name}` : null;
}

function peopleCount(run: Run | null) {
  const people = run?.world.perception?.people;
  return Array.isArray(people) ? people.length : null;
}

function residualEvents(run: Run | null) {
  const events = run?.world.residual;
  if (!Array.isArray(events)) return [];
  return events.filter((e): e is Record<string, unknown> => !!e && typeof e === "object");
}

function trackIdList(run: Run | null) {
  const ids = run?.world.perception?.track_ids;
  return Array.isArray(ids) ? ids.map(String) : [];
}

function actionVariant(action: string | null | undefined) {
  if (action === "alert") return "alert" as const;
  if (action === "needs_review") return "review" as const;
  if (action === "no_alert") return "ok" as const;
  return "default" as const;
}

const RUBRIC_AXES: { id: keyof Omit<Rubric, "notes" | "scored_at">; label: string }[] = [
  { id: "zone_time", label: "Zone and time" },
  { id: "rule", label: "Rule" },
  { id: "evidence", label: "Evidence IDs" },
  { id: "identity", label: "No invented identity" },
  { id: "action", label: "Next action" },
];

export default function App() {
  const [view, setView] = useState<View>("scenarios");
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [graph, setGraph] = useState<GraphResponse | null>(null);
  const [versions, setVersions] = useState<GraphVersionMeta[]>([]);
  const [playback, setPlayback] = useState<GraphResponse | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [run, setRun] = useState<Run | null>(null);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<string>("checking");
  const [detail, setDetail] = useState<Scenario | null>(null);

  async function refresh() {
    const [s, g, a, v] = await Promise.all([api.scenarios(), api.graph(), api.alerts(), api.graphVersions()]);
    setScenarios(s);
    setGraph(g);
    setAlerts(a);
    setVersions(v);
  }

  useEffect(() => {
    api
      .health()
      .then(() => setHealth("ok"))
      .catch(() => setHealth("down"));
    (async () => {
      try {
        await refresh();
        const runs = await api.runs();
        if (runs[0]) setRun(await api.getRun(runs[0].id));
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      }
    })();
  }, []);

  async function runScenario(id: string) {
    setError(null);
    setRunningId(id);
    try {
      const result = await api.startRun(id, "jev");
      setRun(result);
      await refresh();
      if (result.alerts.length) setView("alerts");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunningId(null);
    }
  }

  async function saveRubric(runId: string, body: Omit<Rubric, "scored_at">) {
    setError(null);
    try {
      const result = await api.saveRubric(runId, body);
      setRun(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function review(id: string, decision: "accept" | "dismiss") {
    await api.reviewAlert(id, decision);
    const next = await api.alerts();
    setAlerts(next);
    if (run) setRun(await api.getRun(run.id));
  }

  async function patchGraph(body: GraphPatch) {
    setError(null);
    try {
      const next = await api.patchGraph(body);
      setGraph(next);
      setPlayback(null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function selectVersion(version: number) {
    setError(null);
    try {
      if (graph && version === graph.version) {
        setPlayback(null);
        return;
      }
      setPlayback(await api.graphVersion(version));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  const occupancyZone = run?.decision?.zone;
  const displayGraph = playback || graph;
  const graphSnap = displayGraph?.snapshot;

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar>
        <SidebarHeader>
          <div className="font-mono text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
            Stage 4
          </div>
          <div className="mt-1 text-sm font-semibold">Presence operator</div>
          <div className="mt-2 flex items-center gap-2 text-[11px] font-mono text-muted-foreground">
            <span className={cn("h-1.5 w-1.5 rounded-full", health === "ok" ? "bg-emerald-400" : "bg-destructive")} />
            API {health}
          </div>
        </SidebarHeader>
        <SidebarNav>
          <SidebarItem active={view === "scenarios"} onClick={() => setView("scenarios")}>
            <Play className="h-4 w-4" /> Scenarios
          </SidebarItem>
          <SidebarItem active={view === "graph"} onClick={() => setView("graph")}>
            <GitBranch className="h-4 w-4" /> Live graph
          </SidebarItem>
          <SidebarItem active={view === "alerts"} onClick={() => setView("alerts")}>
            <Bell className="h-4 w-4" /> Alerts
            {alerts.filter((a) => a.review === "pending").length > 0 && (
              <Badge variant="alert" className="ml-auto">
                {alerts.filter((a) => a.review === "pending").length}
              </Badge>
            )}
          </SidebarItem>
          <SidebarItem active={view === "trace"} onClick={() => setView("trace")}>
            <Activity className="h-4 w-4" /> Trace
          </SidebarItem>
          <SidebarItem active={view === "webcam"} onClick={() => setView("webcam")}>
            <Camera className="h-4 w-4" /> Webcam
          </SidebarItem>
        </SidebarNav>
        {run && (
          <div className="border-t p-3 text-[11px] font-mono text-muted-foreground">
            Last run {run.scenario.id}
            <div className="mt-1 text-foreground">{run.decision?.conflict_type || run.decision?.action}</div>
            {trackIdList(run).length || run.world.perception?.frame_count != null ? (
              <div className="mt-1">
                tracks {trackIdList(run).join(", ") || "—"} · {String(run.world.perception?.frame_count ?? "—")} frames
              </div>
            ) : null}
            {residualEvents(run).length ? (
              <div className="mt-1">
                residual{" "}
                {residualEvents(run)
                  .map((e) => `${String(e.type || "event")}${e.healthy === false ? " unhealthy" : ""}`)
                  .join(", ")}
              </div>
            ) : null}
          </div>
        )}
      </Sidebar>

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b px-5 py-3">
          <div>
            <h1 className="text-base font-semibold capitalize">{view.replace("_", " ")}</h1>
            <p className="text-xs text-muted-foreground">
              Rules first. YOLO then VLM JSON occupancy. Policy names C1–C7. Jev only on unknown / C5.
            </p>
          </div>
          {run?.decision && (
            <div className="flex items-center gap-2">
              <Badge variant={actionVariant(run.decision.action)}>{run.decision.action}</Badge>
              <Badge variant={run.decision.jev_called ? "review" : "skip"}>
                Jev {run.decision.jev_called ? "called" : "skipped"}
              </Badge>
              <Badge variant={run.decision.match ? "ok" : "outline"}>
                {run.decision.match ? "matches expected" : "differs from expected"}
              </Badge>
            </div>
          )}
        </header>

        {error && <div className="border-b border-destructive/40 bg-destructive/10 px-5 py-2 text-sm">{error}</div>}

        <div className="min-h-0 flex-1 overflow-auto p-5">
          {view === "scenarios" && (
            <ScenariosView
              scenarios={scenarios}
              runningId={runningId}
              lastRun={run}
              onRun={runScenario}
              onDetail={setDetail}
              onSaveRubric={saveRubric}
            />
          )}
          {view === "graph" && (
            <GraphView
              graph={graph}
              display={displayGraph}
              snap={graphSnap}
              occupancyZone={occupancyZone}
              run={run}
              versions={versions}
              playback={playback}
              onSelectVersion={selectVersion}
              onPatch={patchGraph}
            />
          )}
          {view === "alerts" && <AlertsView alerts={alerts} onReview={review} />}
          {view === "trace" && <TraceView run={run} />}
          {view === "webcam" && <WebcamView />}
        </div>
      </main>

      <Dialog open={!!detail} onOpenChange={() => setDetail(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="font-mono">{detail?.id}</DialogTitle>
            <DialogDescription>{detail?.title}</DialogDescription>
          </DialogHeader>
          {mediaUrl(detail?.image_path, detail?.clip_dir) && (
            <img
              src={mediaUrl(detail?.image_path, detail?.clip_dir) || ""}
              alt={detail?.id}
              className="max-h-56 w-full rounded-md border object-contain bg-secondary"
            />
          )}
          <p className="text-sm">{detail?.scene_text}</p>
          <div className="font-mono text-xs text-muted-foreground">
            {detail?.time} · {detail?.role}
            {detail?.camera_id ? ` · ${detail.camera_id}` : ""} · expected {detail?.expected_alert || "none"} /{" "}
            {detail?.expected_action}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function ScenariosView({
  scenarios,
  runningId,
  lastRun,
  onRun,
  onDetail,
  onSaveRubric,
}: {
  scenarios: Scenario[];
  runningId: string | null;
  lastRun: Run | null;
  onRun: (id: string) => void;
  onDetail: (s: Scenario) => void;
  onSaveRubric: (runId: string, body: Omit<Rubric, "scored_at">) => Promise<void> | void;
}) {
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle>Scenario pack</CardTitle>
          <CardDescription>
            Appendix A, stills, clips, residual, layout L01–L02, and multi-camera sequences V01–V03 (current sim; no Isaac). Policy names C1–C7; Jev is not a caption classifier. Gold labels assume the seed graph; live edits can change the next run (RQ2).
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Title</TableHead>
                <TableHead>Expected</TableHead>
                <TableHead>Last actual</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {scenarios.map((s) => {
                const last = lastRun?.scenario.id === s.id ? lastRun : null;
                return (
                  <TableRow key={s.id}>
                    <TableCell className="font-mono text-xs">{s.id}</TableCell>
                    <TableCell>
                      <button className="text-left hover:underline" onClick={() => onDetail(s)}>
                        {s.title}
                      </button>
                      <div className="text-[11px] text-muted-foreground">
                        {s.time} · {s.role}
                        {s.cameras?.length
                          ? ` · sequence · ${s.cameras.length} cameras`
                          : s.clip_dir
                            ? " · clip"
                            : s.image_path
                              ? " · still"
                              : ""}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={actionVariant(s.expected_action)}>{s.expected_alert || "none"}</Badge>
                    </TableCell>
                    <TableCell>
                      {last?.decision ? (
                        <div className="flex items-center gap-2">
                          <Badge variant={actionVariant(last.decision.action)}>
                            {last.decision.conflict_type || last.decision.action}
                          </Badge>
                          {last.decision.match ? <Badge variant="ok">match</Badge> : <Badge variant="alert">mismatch</Badge>}
                        </div>
                      ) : (
                        <span className="text-muted-foreground">—</span>
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button size="sm" onClick={() => onRun(s.id)} disabled={runningId === s.id}>
                        <Radio className="h-3.5 w-3.5" />
                        {runningId === s.id ? "Running" : "Run"}
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {lastRun?.decision && (
        <Card>
          <CardHeader>
            <CardTitle>Last decision</CardTitle>
            <CardDescription>
              Expected {lastRun.decision.expected_alert || "none"} vs actual {lastRun.decision.conflict_type || "none"}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {mediaUrl(lastRun.scenario.image_path, lastRun.scenario.clip_dir) && (
              <img
                src={mediaUrl(lastRun.scenario.image_path, lastRun.scenario.clip_dir) || ""}
                alt={lastRun.scenario.id}
                className="max-h-48 w-full rounded-md border object-contain bg-secondary"
              />
            )}
            <p>{lastRun.decision.explanation}</p>
            {lastRun.world.perception && (
              <div className="rounded-md border bg-secondary/40 p-3 font-mono text-[11px] text-muted-foreground">
                <div>
                  people {peopleCount(lastRun) ?? "—"} · boxes {String(lastRun.world.perception.box_count ?? "—")} · frames{" "}
                  {String(lastRun.world.perception.frame_count ?? "—")} · tracks {trackIdList(lastRun).join(", ") || "—"}{" "}
                  · mode {String(lastRun.world.perception.perception_mode || "—")} · camera{" "}
                  {Array.isArray(lastRun.world.perception.camera_ids) && lastRun.world.perception.camera_ids.length
                    ? (lastRun.world.perception.camera_ids as unknown[]).map(String).join(", ")
                    : String(lastRun.world.perception.camera_id || "—")}
                </div>
                <div className="mt-1 text-foreground">{String(lastRun.world.perception.scene_summary || "")}</div>
                <div className="mt-1">
                  limitations {Array.isArray(lastRun.world.perception.limitations) ? lastRun.world.perception.limitations.join(", ") : "none"}
                </div>
                <div className="mt-1">
                  residual{" "}
                  {residualEvents(lastRun).length
                    ? residualEvents(lastRun)
                        .map((e) => `${String(e.type || "event")}:${String(e.zone || "zone")}${e.healthy === false ? " unhealthy" : ""}`)
                        .join(", ")
                    : "none"}
                </div>
              </div>
            )}
            <div className="font-mono text-[11px] text-muted-foreground">
              evidence {(lastRun.decision.evidence || []).map((e) => e.id).join(", ") || "none"}
            </div>
            <div className="rounded-md border bg-secondary/40 p-3 text-xs">
              <div className="font-medium">Citation-check (auxiliary)</div>
              <div className="mt-1 text-muted-foreground">
                {String(lastRun.decision.citation?.label || "n/a")}
                {lastRun.decision.citation?.invents_identity != null
                  ? ` · invents_identity ${String(lastRun.decision.citation.invents_identity)}`
                  : ""}
                . Does not replace the human 1–5 score and cannot change the decision.
              </div>
            </div>
            <RubricForm run={lastRun} onSave={onSaveRubric} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function RubricForm({
  run,
  onSave,
}: {
  run: Run;
  onSave: (runId: string, body: Omit<Rubric, "scored_at">) => Promise<void> | void;
}) {
  const saved = run.decision?.rubric;
  const [draft, setDraft] = useState<Partial<Rubric>>(() => saved ?? {});
  const [notes, setNotes] = useState(saved?.notes ?? "");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setDraft(run.decision?.rubric ?? {});
    setNotes(run.decision?.rubric?.notes ?? "");
  }, [run.id, run.decision?.rubric]);

  const ready = RUBRIC_AXES.every((axis) => {
    const value = draft[axis.id];
    return typeof value === "number" && value >= 1 && value <= 5;
  });
  const mean = ready
    ? (RUBRIC_AXES.reduce((sum, axis) => sum + Number(draft[axis.id]), 0) / RUBRIC_AXES.length).toFixed(2)
    : null;

  return (
    <div className="space-y-3 rounded-md border p-3">
      <div>
        <div className="text-sm font-medium">Explanation rubric</div>
        <p className="text-[11px] text-muted-foreground">
          Human 1–5 scores. Citation-check above is auxiliary. Mean is display-only, not a paper metric.
        </p>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {RUBRIC_AXES.map((axis) => (
          <label key={axis.id} className="flex items-center justify-between gap-2 text-xs">
            <span>{axis.label}</span>
            <select
              className="h-8 w-16 rounded-md border bg-background px-2 font-mono"
              value={draft[axis.id] ?? ""}
              onChange={(event) => {
                const next = event.target.value ? Number(event.target.value) : undefined;
                setDraft((prev) => ({ ...prev, [axis.id]: next }));
              }}
            >
              <option value="">—</option>
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <textarea
        className="min-h-16 w-full rounded-md border bg-background px-2 py-1 text-xs"
        placeholder="Optional notes"
        value={notes}
        onChange={(event) => setNotes(event.target.value)}
      />
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-[11px] text-muted-foreground">
          mean {mean ?? "—"} {saved?.scored_at ? `· saved ${saved.scored_at}` : ""}
        </span>
        <Button
          size="sm"
          disabled={!ready || saving}
          onClick={async () => {
            if (!ready) return;
            setSaving(true);
            try {
              await onSave(run.id, {
                zone_time: Number(draft.zone_time),
                rule: Number(draft.rule),
                evidence: Number(draft.evidence),
                identity: Number(draft.identity),
                action: Number(draft.action),
                notes,
              });
            } finally {
              setSaving(false);
            }
          }}
        >
          {saving ? "Saving" : "Save rubric"}
        </Button>
      </div>
    </div>
  );
}

function GraphView({
  graph,
  display,
  snap,
  occupancyZone,
  run,
  versions,
  playback,
  onSelectVersion,
  onPatch,
}: {
  graph: GraphResponse | null;
  display: GraphResponse | null;
  snap: GraphResponse["snapshot"] | undefined;
  occupancyZone?: string | null;
  run: Run | null;
  versions: GraphVersionMeta[];
  playback: GraphResponse | null;
  onSelectVersion: (version: number) => void;
  onPatch: (body: GraphPatch) => void;
}) {
  const [zoneId, setZoneId] = useState("EVENT_HOLD");
  const nodes = snap?.nodes || {};
  const edges = snap?.edges || [];
  const zoneIds = Object.keys(nodes);
  const temporary = zoneIds.filter((id) => nodes[id]?.temporary);
  const blocked = useMemo(
    () => new Set(edges.filter((e) => e.blocked).map((e) => `${e.from}->${e.to}`)),
    [edges],
  );
  const viewingLatest = !playback || playback.version === graph?.version;
  const changelog = (display?.changelog?.applied as { op?: string; zone?: string; from?: string; to?: string; status?: string }[] | undefined) || [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
        <label className="flex items-center gap-2">
          Version
          <select
            className="h-8 rounded-md border bg-background px-2 font-mono text-xs"
            value={display?.version ?? ""}
            onChange={(e) => onSelectVersion(Number(e.target.value))}
          >
            {versions.map((v) => (
              <option key={v.version} value={v.version}>
                v{v.version}
                {v.version === graph?.version ? " live" : ""}
              </option>
            ))}
          </select>
        </label>
        {!viewingLatest && <Badge variant="review">playback v{display?.version}</Badge>}
        {run && <span>occupancy overlay from {run.scenario.id}</span>}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Live edits</CardTitle>
          <CardDescription>
            Patches write a new graph version. The next Run uses that snapshot. Gold labels assume the seed layout.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <input
            className="h-8 w-36 rounded-md border bg-background px-2 font-mono text-xs"
            value={zoneId}
            onChange={(e) => setZoneId(e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, "_"))}
            aria-label="Temporary zone id"
          />
          <Button
            size="sm"
            variant="secondary"
            disabled={!viewingLatest || !zoneId}
            onClick={() =>
              onPatch({
                add_zone: { id: zoneId, type: "temporary", access_roles: ["supervisor"], temporary: true },
              })
            }
          >
            Add temporary zone
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={!viewingLatest}
            onClick={() => onPatch({ close_edge: { from: "CORRIDOR_1", to: "LOBBY" } })}
          >
            Close CORRIDOR_1→LOBBY
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={!viewingLatest}
            onClick={() => onPatch({ open_edge: { from: "CORRIDOR_1", to: "LOBBY" } })}
          >
            Open CORRIDOR_1→LOBBY
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={!viewingLatest}
            onClick={() => onPatch({ clearance: { LAB_A: "cleared" } })}
          >
            Clear LAB_A
          </Button>
          {temporary.map((id) => (
            <Button
              key={id}
              size="sm"
              variant="outline"
              disabled={!viewingLatest}
              onClick={() => onPatch({ remove_zone: { id } })}
            >
              Remove {id}
            </Button>
          ))}
        </CardContent>
      </Card>

      {changelog.length > 0 && (
        <div className="font-mono text-[11px] text-muted-foreground">
          changelog {changelog.map((item) => item.op + (item.zone ? `:${item.zone}` : item.from ? `:${item.from}->${item.to}` : "")).join(", ")}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {Object.entries(nodes).map(([id, node]) => {
          const occupied = occupancyZone === id;
          return (
            <Card key={id} className={cn(occupied && "ring-1 ring-primary")}>
              <CardHeader className="pb-2">
                <CardTitle className="font-mono text-xs">{id}</CardTitle>
                <CardDescription>
                  {node.type}
                  {node.temporary ? " · temporary" : ""}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="flex flex-wrap gap-1">
                  <Badge variant={node.status === "cleared" ? "review" : "default"}>{node.status || "occupied"}</Badge>
                  {occupied && <Badge variant="alert">occupancy</Badge>}
                </div>
                <div className="text-[11px] text-muted-foreground">
                  {(node.access_roles || []).join(", ") || "no roles"}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Edges</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>From</TableHead>
                <TableHead>To</TableHead>
                <TableHead>State</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {edges
                .filter((e, i, all) => all.findIndex((x) => x.from === e.from && x.to === e.to) === i)
                .map((e) => (
                  <TableRow key={`${e.from}-${e.to}`}>
                    <TableCell className="font-mono text-xs">{e.from}</TableCell>
                    <TableCell className="font-mono text-xs">{e.to}</TableCell>
                    <TableCell>
                      {blocked.has(`${e.from}->${e.to}`) ? (
                        <Badge variant="alert">closed</Badge>
                      ) : (
                        <Badge variant="ok">open</Badge>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function AlertsView({
  alerts,
  onReview,
}: {
  alerts: Alert[];
  onReview: (id: string, review: "accept" | "dismiss") => void;
}) {
  if (!alerts.length) {
    return <p className="text-sm text-muted-foreground">No alerts yet. Run a prohibited or C5 scenario.</p>;
  }
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Type</TableHead>
          <TableHead>Zone</TableHead>
          <TableHead>Evidence</TableHead>
          <TableHead>Explanation</TableHead>
          <TableHead>Review</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {alerts.map((a) => (
          <TableRow key={a.id}>
            <TableCell>
              <Badge variant={a.severity === "high" ? "alert" : "review"}>{a.type}</Badge>
            </TableCell>
            <TableCell className="font-mono text-xs">{a.zone}</TableCell>
            <TableCell className="font-mono text-[11px]">
              {(a.evidence || []).map((e) => e.id).join(", ") || "—"}
            </TableCell>
            <TableCell className="max-w-md text-xs">{a.explanation}</TableCell>
            <TableCell>
              {a.review === "pending" ? (
                <div className="flex gap-2">
                  <Button size="sm" variant="secondary" onClick={() => onReview(a.id, "accept")}>
                    Accept
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => onReview(a.id, "dismiss")}>
                    Dismiss
                  </Button>
                </div>
              ) : (
                <Badge variant={a.review === "accept" ? "ok" : "skip"}>{a.review}</Badge>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function TraceView({ run }: { run: Run | null }) {
  if (!run) {
    return <p className="text-sm text-muted-foreground">Run a scenario to see the LangGraph node timeline.</p>;
  }
  return (
    <Tabs defaultValue="timeline">
      <TabsList>
        <TabsTrigger value="timeline">Node timeline</TabsTrigger>
        <TabsTrigger value="json">Raw outputs</TabsTrigger>
      </TabsList>
      <TabsContent value="timeline">
        <ol className="space-y-2">
          {run.traces.map((t, i) => (
            <li key={`${t.node}-${i}`} className="flex items-start gap-3 rounded-md border bg-card p-3">
              <div className="w-6 font-mono text-xs text-muted-foreground">{i + 1}</div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm">{t.node}</span>
                  <Badge variant={t.jev_called ? "review" : "skip"}>
                    {t.node === "jev" ? (t.jev_called ? "Jev called" : "Jev skipped") : `${t.latency_ms} ms`}
                  </Badge>
                </div>
                <pre className="mt-2 overflow-auto text-[11px] text-muted-foreground">
                  {JSON.stringify(t.output, null, 2)}
                </pre>
              </div>
            </li>
          ))}
        </ol>
      </TabsContent>
      <TabsContent value="json">
        <pre className="overflow-auto rounded-md border bg-card p-4 text-[11px]">
          {JSON.stringify(run, null, 2)}
        </pre>
      </TabsContent>
    </Tabs>
  );
}

function webcamErrorMessage(err: unknown) {
  const name = err instanceof DOMException ? err.name : "";
  if (name === "NotAllowedError" || name === "PermissionDeniedError") {
    return "Camera permission denied. Grant access and try Start preview again.";
  }
  if (name === "NotFoundError" || name === "DevicesNotFoundError") {
    return "No camera device found.";
  }
  return err instanceof Error ? err.message : String(err);
}

function WebcamView() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameras, setCameras] = useState<CameraRow[]>([]);
  const [cameraId, setCameraId] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [perceiving, setPerceiving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [frame, setFrame] = useState<string | null>(null);
  const [preview, setPreview] = useState<WebcamPreview | null>(null);

  useEffect(() => {
    api
      .cameras()
      .then((list) => {
        setCameras(list);
        setCameraId((current) => current || list[0]?.id || "");
      })
      .catch((err) => setMessage(err instanceof Error ? err.message : String(err)));
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, []);

  async function startPreview() {
    setMessage(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setStreaming(true);
    } catch (err) {
      setStreaming(false);
      setMessage(webcamErrorMessage(err));
    }
  }

  function stopPreview() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setStreaming(false);
  }

  async function capture() {
    const video = videoRef.current;
    if (!video || !cameraId) {
      setMessage("Start the preview and pick a camera_id before capturing.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      setMessage("Could not draw a still from the preview.");
      return;
    }
    ctx.drawImage(video, 0, 0);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
    setFrame(dataUrl);
    setBusy(true);
    setPerceiving(true);
    setMessage(null);
    try {
      const now = new Date();
      const timestamp = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
      const result = await api.webcamPreview({
        camera_id: cameraId,
        image_base64: dataUrl,
        timestamp,
      });
      setPreview(result);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
      setPerceiving(false);
    }
  }

  async function deleteStill() {
    setBusy(true);
    setMessage(null);
    try {
      await api.webcamDelete();
      setFrame(null);
      setPreview(null);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  const selectedZone = cameras.find((cam) => cam.id === cameraId)?.zone;
  const people = preview?.perception.people.length ?? null;
  const limitations = preview?.perception.limitations ?? [];

  return (
    <div className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
      <Card>
        <CardHeader>
          <CardTitle>Local capture</CardTitle>
          <CardDescription>
            Preview-only still. YOLO then VLM JSON occupancy, then the same policy tick. Overwrites webcam_last.jpg. Does not start a Suite A run.
            Delete still honors the deletion policy. No capture has started. Not caption-to-Jev.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <label className="flex items-center justify-between gap-2 text-sm">
            <span>camera_id</span>
            <select
              className="h-8 min-w-40 rounded-md border bg-background px-2 font-mono text-xs"
              value={cameraId}
              onChange={(event) => setCameraId(event.target.value)}
            >
              {cameras.map((cam) => (
                <option key={cam.id} value={cam.id}>
                  {cam.id} · {cam.zone}
                </option>
              ))}
            </select>
          </label>
          <div className="flex gap-2">
            {streaming ? (
              <Button type="button" variant="outline" onClick={stopPreview}>
                Stop preview
              </Button>
            ) : (
              <Button type="button" onClick={startPreview}>
                Start preview
              </Button>
            )}
            <Button type="button" onClick={capture} disabled={!streaming || busy || !cameraId}>
              {perceiving ? "Perceiving…" : "Capture"}
            </Button>
            <Button type="button" variant="outline" onClick={deleteStill} disabled={busy}>
              Delete still
            </Button>
          </div>
          {message && <p className="text-sm text-destructive">{message}</p>}
          <video ref={videoRef} className="w-full rounded-md border bg-secondary" muted playsInline />
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Last still</CardTitle>
          <CardDescription>People come from perception. Empty list is fail-safe, not an occupant.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          {frame ? (
            <img src={frame} alt="Last webcam still" className="max-h-48 w-full rounded-md border object-contain bg-secondary" />
          ) : (
            <p className="text-muted-foreground">No capture yet.</p>
          )}
          <div className="rounded-md border bg-secondary/40 p-3 font-mono text-[11px] text-muted-foreground">
            <div>people {people ?? "—"} · zone {preview?.zone || selectedZone || "—"}</div>
            <div className="mt-1 text-foreground">{preview?.perception.scene_summary || "No perception yet."}</div>
            <div className="mt-1">limitations {limitations.length ? limitations.join(", ") : "none"}</div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
