// ---- Chat & WebSocket ----

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

export interface AgentEvent {
  type: "agent_event";
  agent: string;
  phase: "Plan" | "Act" | "Reason";
  message: string;
  elapsed_seconds: number;
}

export interface GenerationComplete {
  type: "generation_complete";
  session_id: string;
  files_count: number;
  repo_path: string;
  github_url?: string;
}

export interface FileEntry {
  path: string;
  content?: string;
}

export type WSMessage =
  | { type: "chat_message"; role: string; content: string }
  | AgentEvent
  | GenerationComplete
  | { type: "error"; message: string };

// ---- Architecture ----

export interface EntityField {
  name: string;
  type: string;
  primary_key?: boolean;
  nullable?: boolean;
  max_length?: number;
  default?: string;
  allowed_values?: string[];
  foreign_key?: string;
}

export interface EntityRelationship {
  target: string;
  type: string;
  back_populates?: string;
}

export interface Entity {
  name: string;
  fields: EntityField[];
  relationships?: EntityRelationship[];
}

export interface Endpoint {
  method: string;
  path: string;
  description?: string;
  request_body?: string;
  response?: string;
}

export interface FileSpec {
  purpose: string;
  contains: string[];
}

export interface Module {
  name: string;
  description: string;
  files: string[];
  endpoints?: Endpoint[];
  file_specs?: Record<string, FileSpec>;
}

export interface Page {
  name: string;
  route: string;
  description: string;
  api_calls?: string[];
  components_needed?: string[];
  state?: string[];
}

export interface Architecture {
  app_name: string;
  description: string;
  modules: Module[];
  entities: Entity[];
  pages: Page[];
  tech_stack: Record<string, string>;
  constraints?: string[];
}

// ---- Product Backlog ----

export interface Epic {
  name: string;
  goal: string;
  priority: string;
}

export interface UserStory {
  id: string;
  title: string;
  as_a: string;
  i_want: string;
  so_that: string;
  acceptance_criteria: string[];
  priority: string;
}

export interface ProductBacklog {
  summary: string;
  epics: Epic[];
  user_stories: UserStory[];
  non_functional_requirements?: string[];
  assumptions?: string[];
}

// ---- Sprints ----

export interface Sprint {
  id: number;
  name: string;
  goal: string;
  module_names: string[];
  page_names?: string[];
  entities?: string[];
}

// ---- Pipeline ----

export type PipelineNodeStatus = "waiting" | "active" | "done" | "error" | "skipped";

export interface PipelineNode {
  id: string;
  label: string;
  group: "planning" | "sprint" | "finalization";
  status: PipelineNodeStatus;
}

// ---- Session State (from backend) ----

export interface SessionState {
  session_id: string;
  specs: string;
  product_backlog: ProductBacklog;
  architecture: Architecture;
  sprints: Sprint[];
  current_sprint_index: number;
  mode: string;
  errors: string[];
  test_errors: string[];
  api_contract: { method: string; path: string; handler: string }[];
  files_count: number;
  github_url: string;
}
