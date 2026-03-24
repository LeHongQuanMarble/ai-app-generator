import { create } from "zustand";
import {
  AgentEvent,
  Architecture,
  Message,
  PipelineNodeStatus,
  ProductBacklog,
  Sprint,
} from "../types";

import { API_BASE } from "../config";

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
  "Architect": "architect",
  "Sprint Planner": "sprint_planner",
  "Initial Setup": "initial_setup",
  "Pipeline": "setup_sprint_files",
  "Backend Developer": "backend_dev",
  "API Contract": "build_api_contract",
  "Frontend Developer": "frontend_dev",
  "Frontend Safeguard": "frontend_safeguard",
  "Import Resolver": "resolve_imports",
  "API Coherence": "api_coherence",
  "Consistency Checker": "consistency_checker",
  "Reviewer": "reviewer",
  "Fix": "fix_code",
  "Test Agent": "test_agent",
  "DevOps": "devops_init",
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
  // Connection
  connected: boolean;
  setConnected: (v: boolean) => void;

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

export const useProjectStore = create<ProjectStore>((set, get) => ({
  // Connection
  connected: false,
  setConnected: (v) => set({ connected: v }),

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
