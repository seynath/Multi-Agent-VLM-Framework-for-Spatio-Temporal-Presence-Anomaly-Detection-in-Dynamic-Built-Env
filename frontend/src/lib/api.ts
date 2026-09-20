const API = import.meta.env.VITE_API_URL ?? "";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json() as Promise<T>;
}

export type Scenario = {
  id: string;
  title: string;
  time: string;
  role: string;
  scene_text: string;
  expected_alert: string | null;
  expected_action: string;
  notes?: string;
  camera_id?: string;
  image_path?: string;
  clip_dir?: string;
  cameras?: { id: string; clip_dir?: string }[];
};

export type Alert = {
  id: string;
  episode_id: string;
  type: string;
  zone: string;
  severity: string;
  explanation: string;
  evidence: { source: string; id: string }[];
  review: string;
  created_at: string | null;
};

export type Trace = {
  node: string;
  latency_ms: number;
  jev_called: boolean;
  output: Record<string, unknown>;
};

export type Rubric = {
  zone_time: number;
  rule: number;
  evidence: number;
  identity: number;
  action: number;
  notes?: string;
  scored_at?: string;
};

export type Run = {
  id: string;
  scenario: Scenario;
  status: string;
  adjudicator: string;
  decision: {
    action: string | null;
    conflict_type: string | null;
    policy_result: string | null;
    zone: string | null;
    jev_called: boolean;
    jev_confidence: number | null;
    explanation: string;
    citation: Record<string, unknown>;
    evidence: { source: string; id: string }[];
    rubric: Rubric | null;
    expected_alert: string | null;
    match: boolean | null;
  } | null;
  world: {
    perception?: Record<string, unknown>;
    graph?: GraphSnapshot;
    policy?: Record<string, unknown>;
    decision?: Record<string, unknown>;
    residual?: Record<string, unknown>[];
  };
  alerts: Alert[];
  traces: Trace[];
};

export type GraphSnapshot = {
  nodes: Record<
    string,
    {
      type?: string;
      access_roles?: string[];
      status?: string;
      temporary?: boolean;
    }
  >;
  edges: { from: string; to: string; blocked?: boolean }[];
};

export type GraphResponse = {
  version: number;
  snapshot: GraphSnapshot;
  changelog: Record<string, unknown>;
  created_at?: string | null;
};

export type GraphVersionMeta = {
  version: number;
  created_at: string | null;
  changelog: Record<string, unknown>;
};

export type GraphPatch = {
  clearance?: Record<string, string>;
  add_zone?: { id: string; type?: string; access_roles?: string[]; temporary?: boolean };
  close_edge?: { from: string; to: string };
  open_edge?: { from: string; to: string };
  remove_zone?: { id: string };
};

export type Camera = {
  id: string;
  zone: string;
};

export type WebcamPreview = {
  perception: {
    camera_id: string;
    timestamp: string;
    people: { local_id?: string; attributes?: Record<string, unknown>; activity?: string; zone_guess?: string | null }[];
    scene_summary: string;
    confidence: number;
    limitations: string[];
    perception_mode?: string;
  };
  zone: string;
  still: string;
};

export const api = {
  health: () => req<{ status: string }>("/health"),
  scenarios: () => req<Scenario[]>("/scenarios"),
  graph: () => req<GraphResponse>("/graph"),
  graphVersions: () => req<GraphVersionMeta[]>("/graph/versions"),
  graphVersion: (version: number) => req<GraphResponse>(`/graph/versions/${version}`),
  patchGraph: (body: GraphPatch) =>
    req<GraphResponse>("/graph/patches", { method: "POST", body: JSON.stringify(body) }),
  runs: () =>
    req<{ id: string; scenario_id: string; status: string; adjudicator: string; created_at: string | null }[]>(
      "/runs",
    ),
  startRun: (scenario_id: string, adjudicator = "jev") =>
    req<Run>("/runs", { method: "POST", body: JSON.stringify({ scenario_id, adjudicator }) }),
  getRun: (id: string) => req<Run>(`/runs/${id}`),
  alerts: () => req<Alert[]>("/alerts"),
  reviewAlert: (id: string, review: "accept" | "dismiss") =>
    req<Alert>(`/alerts/${id}/review`, { method: "POST", body: JSON.stringify({ review }) }),
  saveRubric: (runId: string, body: Omit<Rubric, "scored_at">) =>
    req<Run>(`/runs/${runId}/rubric`, { method: "POST", body: JSON.stringify(body) }),
  cameras: () => req<Camera[]>("/cameras"),
  webcamPreview: (body: { camera_id: string; image_base64: string; timestamp?: string }) =>
    req<WebcamPreview>("/perception/webcam", { method: "POST", body: JSON.stringify(body) }),
  webcamDelete: () =>
    req<{ deleted: boolean; still: string }>("/perception/webcam", { method: "DELETE" }),
};
