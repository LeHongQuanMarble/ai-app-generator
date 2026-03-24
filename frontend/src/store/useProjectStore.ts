import { create } from "zustand";
import {
  AgentEvent,
  Architecture,
  Message,
  PipelineNodeStatus,
  ProductBacklog,
  Sprint,
  WSMessage,
} from "../types";

import { API_BASE, WS_URL } from "../config";

// ---- Team-based pipeline definition ----

export interface SubStep {
  id: string;
  label: string;
  status: PipelineNodeStatus;
}

export interface TeamAgent {
  id: string;
  name: string;
  role: string;
  icon: string; // lucide icon name
  status: PipelineNodeStatus;
  subSteps: SubStep[];
  currentAction: string | null; // latest trace message
  elapsedSeconds: number;
}

const TEAM_DEFINITION: Omit<TeamAgent, "status" | "currentAction" | "elapsedSeconds">[] = [
  {
    id: "architect",
    name: "Architect",
    role: "Analyses specs, designs architecture & plans sprints",
    icon: "building",
    subSteps: [
      { id: "architect", label: "Design Architecture", status: "waiting" },
      { id: "sprint_planner", label: "Plan Sprints", status: "waiting" },
    ],
  },
  {
    id: "setup",
    name: "Project Setup",
    role: "Scaffolds project structure & prepares sprint files",
    icon: "folder",
    subSteps: [
      { id: "initial_setup", label: "Init Project", status: "waiting" },
      { id: "setup_sprint_files", label: "Prepare Sprint Files", status: "waiting" },
    ],
  },
  {
    id: "backend",
    name: "Backend Dev",
    role: "Generates Python/FastAPI code, resolves imports & builds API contract",
    icon: "server",
    subSteps: [
      { id: "backend_dev", label: "Generate Code", status: "waiting" },
      { id: "build_api_contract", label: "Build API Contract", status: "waiting" },
    ],
  },
  {
    id: "frontend",
    name: "Frontend Dev",
    role: "Generates React/TypeScript code, applies safeguards & resolves imports",
    icon: "monitor",
    subSteps: [
      { id: "frontend_dev", label: "Generate Code", status: "waiting" },
      { id: "frontend_safeguard", label: "Apply Safeguards", status: "waiting" },
      { id: "resolve_imports", label: "Fix Imports", status: "waiting" },
    ],
  },
  {
    id: "qa",
    name: "QA Engineer",
    role: "Checks API coherence, cross-file consistency & compilation",
    icon: "shield-check",
    subSteps: [
      { id: "api_coherence", label: "Check API Paths", status: "waiting" },
      { id: "consistency_checker", label: "Cross-file Check", status: "waiting" },
      { id: "reviewer", label: "Compile & Review", status: "waiting" },
      { id: "fix_code", label: "Fix Issues", status: "waiting" },
    ],
  },
  {
    id: "tester",
    name: "Test Engineer",
    role: "Generates & runs pytest unit tests",
    icon: "test-tubes",
    subSteps: [
      { id: "test_agent", label: "Run Tests", status: "waiting" },
    ],
  },
  {
    id: "devops",
    name: "DevOps",
    role: "Git init, commits per sprint, CI/CD & Docker setup",
    icon: "git-branch",
    subSteps: [
      { id: "devops_init", label: "Init Repository", status: "waiting" },
      { id: "devops_commit", label: "Commit Sprint", status: "waiting" },
      { id: "devops_finalize", label: "CI/CD & Docker", status: "waiting" },
    ],
  },
  {
    id: "docwriter",
    name: "Doc Writer",
    role: "Generates README, C4 architecture docs & deployment guide",
    icon: "file-text",
    subSteps: [
      { id: "finalize", label: "Finalize Project", status: "waiting" },
      { id: "doc_agent", label: "Generate Docs", status: "waiting" },
    ],
  },
];

// Map trace agent names → substep IDs
const AGENT_TO_SUBSTEP: Record<string, string> = {
  // Architect
  "Architect": "architect",
  "Sprint Planner": "sprint_planner",
  // Project Setup
  "Initial Setup": "initial_setup",
  "Setup": "setup_sprint_files",
  "Sprint": "setup_sprint_files",
  // Backend Dev
  "Backend Dev": "backend_dev",
  "API Contract": "build_api_contract",
  // Frontend Dev
  "Frontend Dev": "frontend_dev",
  "Frontend Safeguard": "frontend_safeguard",
  "Import Resolver": "resolve_imports",
  "Import Fixer": "resolve_imports",
  // QA Engineer
  "API Checker": "api_coherence",
  "Consistency Checker": "consistency_checker",
  "Reviewer": "reviewer",
  "QA Fix": "fix_code",
  // Test Engineer
  "Test Agent": "test_agent",
  "Test Fix": "fix_code",
  // DevOps (3 distinct phases)
  "DevOps Init": "devops_init",
  "DevOps Commit": "devops_commit",
  "DevOps Finalize": "devops_finalize",
  // Doc Writer
  "Finalize": "finalize",
  "Doc Agent": "doc_agent",
};

// Map substep ID → team agent ID
function buildSubStepToTeam(): Record<string, string> {
  const map: Record<string, string> = {};
  for (const team of TEAM_DEFINITION) {
    for (const step of team.subSteps) {
      map[step.id] = team.id;
    }
  }
  return map;
}
const SUBSTEP_TO_TEAM = buildSubStepToTeam();

function freshTeam(): TeamAgent[] {
  return TEAM_DEFINITION.map((t) => ({
    ...t,
    status: "waiting",
    currentAction: null,
    elapsedSeconds: 0,
    subSteps: t.subSteps.map((s) => ({ ...s, status: "waiting" as PipelineNodeStatus })),
  }));
}

// ---- Store ----

interface ProjectStore {
  // Connection (singleton WebSocket)
  connected: boolean;
  setConnected: (v: boolean) => void;
  wsConnect: () => void;
  wsDisconnect: () => void;
  wsSend: (content: string) => void;

  // Session
  sessionId: string | null;
  setSessionId: (id: string) => void;

  // Chat messages
  messages: Message[];
  addMessage: (msg: Message) => void;

  // Agent events
  agentEvents: AgentEvent[];
  addAgentEvent: (evt: AgentEvent) => void;
  clearAgentEvents: () => void;

  // Pipeline visualization (team-based)
  team: TeamAgent[];
  activeSubStepId: string | null;
  initPipeline: () => void;

  // Generation state
  isGenerating: boolean;
  setIsGenerating: (v: boolean) => void;

  // Project data (from /api/sessions/{id}/state)
  architecture: Architecture | null;
  productBacklog: ProductBacklog | null;
  sprints: Sprint[];
  currentSprintIndex: number;
  errors: string[];
  testErrors: string[];
  filesCount: number;
  githubUrl: string;

  // Actions
  fetchSessionState: (sessionId: string) => Promise<void>;
  reset: () => void;
}

let messageCounter = 0;

// ---- Singleton WebSocket (outside React) ----
let _ws: WebSocket | null = null;
let _wsConnecting = false;

function _handleWsMessage(data: WSMessage, get: () => ProjectStore, set: (partial: Partial<ProjectStore>) => void) {
  const store = get();
  switch (data.type) {
    case "chat_message":
      store.addMessage(createMessage(data.role as "assistant", data.content));
      break;
    case "agent_event":
      store.addAgentEvent(data as AgentEvent);
      break;
    case "state_update": {
      // Real-time structured data from pipeline (architecture, sprints, etc.)
      const { data_type, payload } = data as { type: string; data_type: string; payload: unknown };
      switch (data_type) {
        case "architecture":
          set({ architecture: payload as Architecture });
          break;
        case "product_backlog":
          set({ productBacklog: payload as ProductBacklog });
          break;
        case "sprints":
          set({ sprints: payload as Sprint[] });
          break;
        case "current_sprint_index":
          set({ currentSprintIndex: payload as number });
          break;
      }
      break;
    }
    case "generation_complete":
      store.setIsGenerating(false);
      store.setSessionId(data.session_id);
      store.fetchSessionState(data.session_id);
      break;
    case "error":
      store.setIsGenerating(false);
      store.addMessage(createMessage("assistant", `Error: ${data.message}`));
      break;
  }
}

export const useProjectStore = create<ProjectStore>((set, get) => ({
  // Connection (singleton WebSocket)
  connected: false,
  setConnected: (v) => set({ connected: v }),

  wsConnect: () => {
    // Singleton guard — only one WebSocket ever
    if (_ws || _wsConnecting) return;
    _wsConnecting = true;

    const ws = new WebSocket(WS_URL);
    ws.onopen = () => {
      _ws = ws;
      _wsConnecting = false;
      set({ connected: true });
    };
    ws.onclose = () => {
      _ws = null;
      _wsConnecting = false;
      set({ connected: false });
    };
    ws.onerror = () => {
      _wsConnecting = false;
    };
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as WSMessage;
        _handleWsMessage(data, get, set);
      } catch {
        // ignore non-JSON
      }
    };
  },

  wsDisconnect: () => {
    if (_ws) {
      _ws.close();
      _ws = null;
    }
    _wsConnecting = false;
    set({ connected: false });
  },

  wsSend: (content: string) => {
    if (_ws?.readyState === WebSocket.OPEN) {
      _ws.send(JSON.stringify({ type: "user_message", content }));
    }
  },

  // Session
  sessionId: null,
  setSessionId: (id) => set({ sessionId: id }),

  // Chat
  messages: [],
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),

  // Agent events
  agentEvents: [],
  addAgentEvent: (evt) => {
    const state = get();
    const subStepId = AGENT_TO_SUBSTEP[evt.agent];

    if (subStepId) {
      const teamId = SUBSTEP_TO_TEAM[subStepId];
      const prevSubStepId = state.activeSubStepId;
      const prevTeamId = prevSubStepId ? SUBSTEP_TO_TEAM[prevSubStepId] : null;

      const updatedTeam = state.team.map((agent) => {
        // Mark previous team agent's substep as done
        if (prevTeamId && agent.id === prevTeamId && prevSubStepId !== subStepId) {
          const updatedSteps = agent.subSteps.map((s) =>
            s.id === prevSubStepId && s.status === "active"
              ? { ...s, status: "done" as PipelineNodeStatus }
              : s
          );
          const allDone = updatedSteps.every((s) => s.status === "done" || s.status === "skipped");
          return {
            ...agent,
            subSteps: updatedSteps,
            status: (allDone && agent.id !== teamId ? "done" : agent.status) as PipelineNodeStatus,
            currentAction: agent.id !== teamId ? null : agent.currentAction,
          };
        }
        // Activate current team agent + substep
        if (agent.id === teamId) {
          const updatedSteps = agent.subSteps.map((s) => {
            if (s.id === subStepId) return { ...s, status: "active" as PipelineNodeStatus };
            if (s.id === prevSubStepId && s.status === "active")
              return { ...s, status: "done" as PipelineNodeStatus };
            return s;
          });
          return {
            ...agent,
            status: "active" as PipelineNodeStatus,
            subSteps: updatedSteps,
            currentAction: evt.message,
            elapsedSeconds: evt.elapsed_seconds,
          };
        }
        return agent;
      });

      set({ team: updatedTeam, activeSubStepId: subStepId });
    }

    set((s) => ({ agentEvents: [...s.agentEvents, evt] }));
  },
  clearAgentEvents: () => set({ agentEvents: [], activeSubStepId: null }),

  // Pipeline
  team: freshTeam(),
  activeSubStepId: null,
  initPipeline: () => set({ team: freshTeam(), activeSubStepId: null }),

  // Generation
  isGenerating: false,
  setIsGenerating: (v) => {
    if (!v) {
      // Mark all active as done
      const state = get();
      const updated = state.team.map((agent) => ({
        ...agent,
        status: agent.status === "active" ? ("done" as PipelineNodeStatus) : agent.status,
        currentAction: agent.status === "active" ? null : agent.currentAction,
        subSteps: agent.subSteps.map((s) =>
          s.status === "active" ? { ...s, status: "done" as PipelineNodeStatus } : s
        ),
      }));
      set({ isGenerating: false, team: updated });
    } else {
      set({ isGenerating: true });
    }
  },

  // Project data
  architecture: null,
  productBacklog: null,
  sprints: [],
  currentSprintIndex: 0,
  errors: [],
  testErrors: [],
  filesCount: 0,
  githubUrl: "",

  fetchSessionState: async (sessionId: string) => {
    try {
      const res = await fetch(`${API_BASE}/api/sessions/${sessionId}/state`);
      if (!res.ok) return;
      const data = await res.json();
      set({
        architecture: data.architecture || null,
        productBacklog: data.product_backlog || null,
        sprints: data.sprints || [],
        currentSprintIndex: data.current_sprint_index || 0,
        errors: data.errors || [],
        testErrors: data.test_errors || [],
        filesCount: data.files_count || 0,
        githubUrl: data.github_url || "",
      });
    } catch {
      // silently fail
    }
  },

  reset: () => {
    messageCounter = 0;
    set({
      messages: [],
      agentEvents: [],
      sessionId: null,
      isGenerating: false,
      architecture: null,
      productBacklog: null,
      sprints: [],
      currentSprintIndex: 0,
      errors: [],
      testErrors: [],
      filesCount: 0,
      githubUrl: "",
      team: freshTeam(),
      activeSubStepId: null,
    });
  },
}));

export function createMessage(role: "user" | "assistant", content: string): Message {
  return {
    id: String(++messageCounter),
    role,
    content,
    timestamp: new Date(),
  };
}
