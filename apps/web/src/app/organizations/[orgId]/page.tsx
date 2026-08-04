"use client";

import type { Project } from "@veriom/shared";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card, ErrorText, Input } from "@/components/ui";

export default function OrganizationProjectsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { accessToken } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isCreating, setIsCreating] = useState(false);

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<Project[]>(`/organizations/${orgId}/projects`, { token: accessToken })
      .then(setProjects)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load projects"));
  }, [accessToken, orgId]);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    setError(null);
    setIsCreating(true);
    try {
      const project = await apiFetch<Project>(`/organizations/${orgId}/projects`, {
        method: "POST",
        token: accessToken,
        body: { name, description: description || undefined },
      });
      setProjects((prev) => [...prev, project]);
      setName("");
      setDescription("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setIsCreating(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Projects</h1>
        <Link href={`/organizations/${orgId}/settings`} className="text-sm text-slate-600 underline">
          Organization settings
        </Link>
      </div>

      <Card>
        <h2 className="mb-4 text-lg font-medium">Create a project</h2>
        <form onSubmit={handleCreate} className="space-y-3">
          <Input placeholder="Project name" required value={name} onChange={(e) => setName(e.target.value)} />
          <Input
            placeholder="Description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <Button type="submit" disabled={isCreating}>
            {isCreating ? "Creating..." : "Create project"}
          </Button>
        </form>
        <ErrorText>{error}</ErrorText>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2">
        {projects.map((project) => (
          <Link key={project.id} href={`/organizations/${orgId}/projects/${project.id}`}>
            <Card className="transition hover:border-slate-400">
              <div className="flex items-center justify-between">
                <h3 className="font-medium">{project.name}</h3>
                <span
                  className={`rounded-full px-2 py-0.5 text-xs ${
                    project.status === "archived" ? "bg-slate-200 text-slate-600" : "bg-green-100 text-green-700"
                  }`}
                >
                  {project.status}
                </span>
              </div>
              {project.description && <p className="mt-1 text-sm text-slate-500">{project.description}</p>}
            </Card>
          </Link>
        ))}
        {projects.length === 0 && <p className="text-sm text-slate-500">No projects yet.</p>}
      </div>
    </div>
  );
}
