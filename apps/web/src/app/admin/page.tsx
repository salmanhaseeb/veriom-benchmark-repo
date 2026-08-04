"use client";

import type { Organization, User } from "@veriom/shared";
import { useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Card } from "@/components/ui";

export default function AdminPage() {
  const { user, accessToken } = useAuth();
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    Promise.all([
      apiFetch<Organization[]>("/admin/organizations", { token: accessToken }),
      apiFetch<User[]>("/admin/users", { token: accessToken }),
    ])
      .then(([orgs, allUsers]) => {
        setOrganizations(orgs);
        setUsers(allUsers);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load admin data"));
  }, [accessToken]);

  // The frontend hides this link for non-admins as a convenience, but the
  // real authorization boundary is the backend's `require_system_admin`
  // dependency: even if a non-admin navigates here directly, every request
  // above will be rejected with 403 by the API.
  if (user && !user.is_system_admin) {
    return <p className="text-sm text-slate-600">You do not have access to this page.</p>;
  }

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-semibold">System admin</h1>
      {error && <p className="text-sm text-red-600">{error}</p>}

      <Card>
        <h2 className="mb-4 text-lg font-medium">All organizations ({organizations.length})</h2>
        <ul className="space-y-1 text-sm">
          {organizations.map((org) => (
            <li key={org.id}>{org.name}</li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="mb-4 text-lg font-medium">All users ({users.length})</h2>
        <ul className="space-y-1 text-sm">
          {users.map((u) => (
            <li key={u.id}>{u.email}</li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
