// Shared TypeScript types

export interface Topic {
  topic_id: string;
  name: string;
  description: string;
  domain: string;
  status: string;
  quality_score: number;
  created_at: string;
  updated_at: string;
}

export interface EvidencePack {
  pack_id: string;
  topic_id: string;
  sources: SourceRecord[];
  quality_score: number;
  created_at: string;
}

export interface SourceRecord {
  url: string;
  title: string;
  authority: string;
}

export interface AuditEvent {
  event_id: string;
  principal_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
}

export interface PipelineRun {
  pipeline_id: string;
  topic_id: string;
  status: string;
  stages_completed: string[];
  verification_score: number;
  started_at: string;
  completed_at?: string;
}
