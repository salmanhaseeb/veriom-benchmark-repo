// Mirrors apps/api/app/domain/enums.py. Kept in sync manually; if the API
// response shape changes, update both sides together.

export const MembershipRole = {
  OWNER: "owner",
  ADMIN: "admin",
  MEMBER: "member",
} as const;
export type MembershipRole = (typeof MembershipRole)[keyof typeof MembershipRole];

export const ProjectStatus = {
  ACTIVE: "active",
  ARCHIVED: "archived",
} as const;
export type ProjectStatus = (typeof ProjectStatus)[keyof typeof ProjectStatus];

export const JobStatus = {
  QUEUED: "queued",
  PROCESSING: "processing",
  COMPLETED: "completed",
  FAILED: "failed",
} as const;
export type JobStatus = (typeof JobStatus)[keyof typeof JobStatus];

export const WebhookDeliveryStatus = {
  PENDING: "pending",
  SUCCEEDED: "succeeded",
  FAILED: "failed",
} as const;
export type WebhookDeliveryStatus = (typeof WebhookDeliveryStatus)[keyof typeof WebhookDeliveryStatus];
