"use client";

import type { ApiKey, ApiKeyCreateResponse, AuditLogEntry, Membership, WebhookEndpoint } from "@veriom/shared";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card, ErrorText, Input } from "@/components/ui";

export default function OrganizationSettingsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { accessToken } = useAuth();

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-semibold">Organization settings</h1>
      <MembersSection orgId={orgId} accessToken={accessToken} />
      <ApiKeysSection orgId={orgId} accessToken={accessToken} />
      <WebhooksSection orgId={orgId} accessToken={accessToken} />
      <AuditLogSection orgId={orgId} accessToken={accessToken} />
    </div>
  );
}

function MembersSection({ orgId, accessToken }: { orgId: string; accessToken: string | null }) {
  const [members, setMembers] = useState<Membership[]>([]);
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<Membership[]>(`/organizations/${orgId}/members`, { token: accessToken }).then(setMembers).catch(() => {});
  }, [accessToken, orgId]);

  async function handleInvite(event: React.FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    setError(null);
    try {
      const membership = await apiFetch<Membership>(`/organizations/${orgId}/members`, {
        method: "POST",
        token: accessToken,
        body: { email, role: "member" },
      });
      setMembers((prev) => [...prev, membership]);
      setEmail("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to invite member");
    }
  }

  return (
    <Card>
      <h2 className="mb-4 text-lg font-medium">Members</h2>
      <ul className="mb-4 space-y-1 text-sm">
        {members.map((m) => (
          <li key={m.id} className="flex justify-between">
            <span>{m.user_id}</span>
            <span className="text-slate-500">{m.role}</span>
          </li>
        ))}
      </ul>
      <form onSubmit={handleInvite} className="flex gap-2">
        <Input
          type="email"
          placeholder="Invite by email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Button type="submit">Invite</Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

function ApiKeysSection({ orgId, accessToken }: { orgId: string; accessToken: string | null }) {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [name, setName] = useState("");
  const [plainKey, setPlainKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<ApiKey[]>(`/organizations/${orgId}/api-keys`, { token: accessToken }).then(setKeys).catch(() => {});
  }, [accessToken, orgId]);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    setError(null);
    try {
      const response = await apiFetch<ApiKeyCreateResponse>(`/organizations/${orgId}/api-keys`, {
        method: "POST",
        token: accessToken,
        body: { name },
      });
      setKeys((prev) => [...prev, response.api_key]);
      setPlainKey(response.plain_key);
      setName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create API key");
    }
  }

  async function handleRevoke(id: string) {
    if (!accessToken) return;
    await apiFetch(`/organizations/${orgId}/api-keys/${id}`, { method: "DELETE", token: accessToken });
    setKeys((prev) => prev.map((k) => (k.id === id ? { ...k, revoked_at: new Date().toISOString() } : k)));
  }

  return (
    <Card>
      <h2 className="mb-4 text-lg font-medium">API keys</h2>
      {plainKey && (
        <div className="mb-4 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
          <p className="font-medium">Copy this key now &mdash; it will not be shown again:</p>
          <code className="break-all">{plainKey}</code>
        </div>
      )}
      <ul className="mb-4 space-y-1 text-sm">
        {keys.map((key) => (
          <li key={key.id} className="flex items-center justify-between">
            <span>
              {key.name} ({key.key_prefix}...)
            </span>
            {key.revoked_at ? (
              <span className="text-slate-400">revoked</span>
            ) : (
              <button onClick={() => handleRevoke(key.id)} className="text-red-600 underline">
                Revoke
              </button>
            )}
          </li>
        ))}
      </ul>
      <form onSubmit={handleCreate} className="flex gap-2">
        <Input placeholder="Key name" required value={name} onChange={(e) => setName(e.target.value)} />
        <Button type="submit">Create key</Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

function WebhooksSection({ orgId, accessToken }: { orgId: string; accessToken: string | null }) {
  const [endpoints, setEndpoints] = useState<WebhookEndpoint[]>([]);
  const [url, setUrl] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<WebhookEndpoint[]>(`/organizations/${orgId}/webhooks`, { token: accessToken })
      .then(setEndpoints)
      .catch(() => {});
  }, [accessToken, orgId]);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    setError(null);
    try {
      const endpoint = await apiFetch<WebhookEndpoint>(`/organizations/${orgId}/webhooks`, {
        method: "POST",
        token: accessToken,
        body: { url },
      });
      setEndpoints((prev) => [...prev, endpoint]);
      setUrl("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register webhook");
    }
  }

  return (
    <Card>
      <h2 className="mb-4 text-lg font-medium">Webhooks</h2>
      <ul className="mb-4 space-y-1 text-sm">
        {endpoints.map((endpoint) => (
          <li key={endpoint.id}>{endpoint.url}</li>
        ))}
      </ul>
      <form onSubmit={handleCreate} className="flex gap-2">
        <Input
          type="url"
          placeholder="https://example.com/webhook"
          required
          value={url}
          onChange={(e) => setUrl(e.target.value)}
        />
        <Button type="submit">Register</Button>
      </form>
      <ErrorText>{error}</ErrorText>
    </Card>
  );
}

function AuditLogSection({ orgId, accessToken }: { orgId: string; accessToken: string | null }) {
  const [entries, setEntries] = useState<AuditLogEntry[]>([]);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<AuditLogEntry[]>(`/organizations/${orgId}/audit-logs`, { token: accessToken })
      .then(setEntries)
      .catch(() => {});
  }, [accessToken, orgId]);

  return (
    <Card>
      <h2 className="mb-4 text-lg font-medium">Audit log</h2>
      <ul className="space-y-1 text-sm">
        {entries.map((entry) => (
          <li key={entry.id} className="flex justify-between text-slate-600">
            <span>{entry.action}</span>
            <span>{new Date(entry.created_at).toLocaleString()}</span>
          </li>
        ))}
        {entries.length === 0 && <p className="text-slate-500">No activity recorded yet.</p>}
      </ul>
    </Card>
  );
}
