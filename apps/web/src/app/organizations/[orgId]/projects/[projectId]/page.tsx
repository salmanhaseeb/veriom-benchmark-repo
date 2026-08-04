"use client";

import type { DocumentRecord } from "@veriom/shared";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card, ErrorText } from "@/components/ui";

export default function ProjectDocumentsPage() {
  const { orgId, projectId } = useParams<{ orgId: string; projectId: string }>();
  const { accessToken } = useAuth();
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const documentsUrl = `/organizations/${orgId}/projects/${projectId}/documents`;

  useEffect(() => {
    if (!accessToken) return;
    apiFetch<DocumentRecord[]>(documentsUrl, { token: accessToken })
      .then(setDocuments)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load documents"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken, orgId, projectId]);

  async function handleUpload(event: React.FormEvent) {
    event.preventDefault();
    const file = fileInputRef.current?.files?.[0];
    if (!accessToken || !file) return;

    setError(null);
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const result = await apiFetch<{ document: DocumentRecord }>(documentsUrl, {
        method: "POST",
        token: accessToken,
        body: formData,
        isFormData: true,
      });
      setDocuments((prev) => [...prev, result.document]);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-semibold">Documents</h1>

      <Card>
        <h2 className="mb-4 text-lg font-medium">Upload a document</h2>
        <form onSubmit={handleUpload} className="flex items-center gap-3">
          <input ref={fileInputRef} type="file" required className="text-sm" />
          <Button type="submit" disabled={isUploading}>
            {isUploading ? "Uploading..." : "Upload"}
          </Button>
        </form>
        <ErrorText>{error}</ErrorText>
      </Card>

      <div className="space-y-2">
        {documents.map((doc) => (
          <Card key={doc.id} className="flex items-center justify-between">
            <div>
              <p className="font-medium">{doc.original_filename}</p>
              <p className="text-sm text-slate-500">
                {doc.content_type} &middot; {(doc.size_bytes / 1024).toFixed(1)} KB
              </p>
            </div>
          </Card>
        ))}
        {documents.length === 0 && <p className="text-sm text-slate-500">No documents uploaded yet.</p>}
      </div>
    </div>
  );
}
