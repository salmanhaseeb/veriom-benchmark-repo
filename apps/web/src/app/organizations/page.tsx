"use client";

import type { Organization } from "@veriom/shared";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card, ErrorText, Input } from "@/components/ui";

export default function OrganizationsPage() {
  const { user, accessToken, isLoading } = useAuth();
  const router = useRouter();
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isCreating, setIsCreating] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<Organization[]>("/organizations", { token: accessToken }).then(setOrganizations).catch(() => {});
  }, [accessToken]);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    setError(null);
    setIsCreating(true);
    try {
      const org = await apiFetch<Organization>("/organizations", {
        method: "POST",
        token: accessToken,
        body: { name },
      });
      setOrganizations((prev) => [...prev, org]);
      setName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create organization");
    } finally {
      setIsCreating(false);
    }
  }

  if (!user) return null;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Your organizations</h1>
        <p className="text-sm text-slate-600">Organizations you belong to. Each has its own isolated data.</p>
      </div>

      <Card>
        <h2 className="mb-4 text-lg font-medium">Create an organization</h2>
        <form onSubmit={handleCreate} className="flex gap-2">
          <Input placeholder="Organization name" required value={name} onChange={(e) => setName(e.target.value)} />
          <Button type="submit" disabled={isCreating}>
            {isCreating ? "Creating..." : "Create"}
          </Button>
        </form>
        <ErrorText>{error}</ErrorText>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2">
        {organizations.map((org) => (
          <Link key={org.id} href={`/organizations/${org.id}`}>
            <Card className="transition hover:border-slate-400">
              <h3 className="font-medium">{org.name}</h3>
              <p className="text-sm text-slate-500">{org.slug}</p>
            </Card>
          </Link>
        ))}
        {organizations.length === 0 && <p className="text-sm text-slate-500">No organizations yet.</p>}
      </div>
    </div>
  );
}
