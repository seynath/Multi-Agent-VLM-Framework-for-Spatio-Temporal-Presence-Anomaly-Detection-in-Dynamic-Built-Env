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
    expected_alert: string | null;
    match: boolean | null;
  } | null;
  world: {
    perception?: Record<string, unknown>;
    graph?: GraphSnapshot;
    policy?: Record<string, unknown>;
    decision?: Record<string, unknown>;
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
};

export const api = {
  health: () => req<{ status: string }>("/health"),
  scenarios: () => req<Scenario[]>("/scenarios"),
  graph: () => req<GraphResponse>("/graph"),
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
};
