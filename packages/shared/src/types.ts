// Mirrors the Pydantic response schemas in apps/api/app/schemas/*.py.

import type { JobStatus, MembershipRole, ProjectStatus, WebhookDeliveryStatus } from "./enums";

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_system_admin: boolean;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
}

export interface Membership {
  id: string;
  user_id: string;
  organization_id: string;
  role: MembershipRole;
}

export interface Project {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  status: ProjectStatus;
}

export interface DocumentRecord {
  id: string;
  project_id: string;
  uploaded_by_user_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
}

export interface ProcessingJob {
  id: string;
  document_id: string;
  status: JobStatus;
  attempts: number;
  error_message: string | null;
}

export interface ApiKey {
  id: string;
  organization_id: string;
  name: string;
  key_prefix: string;
  last_used_at: string | null;
  revoked_at: string | null;
}

export interface ApiKeyCreateResponse {
  api_key: ApiKey;
  plain_key: string;
}

export interface WebhookEndpoint {
  id: string;
  organization_id: string;
  url: string;
  is_active: boolean;
}

export interface WebhookDelivery {
  id: string;
  endpoint_id: string;
  event_type: string;
  status: WebhookDeliveryStatus;
  attempts: number;
  response_status_code: number | null;
  last_error: string | null;
}

export interface AuditLogEntry {
  id: string;
  organization_id: string;
  actor_user_id: string | null;
  action: string;
  metadata_json: string | null;
  created_at: string;
}

export interface ApiError {
  detail: string;
}
