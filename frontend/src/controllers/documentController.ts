import {
  GeneratedDocumentItem,
  LegalDocumentGeneratePayload,
  LegalDocumentType,
  ProjectDocumentCenter,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchProjectDocumentCenter(
  projectId: number,
  sessionToken?: string
): Promise<ProjectDocumentCenter> {
  return backendApi.get<ProjectDocumentCenter>(
    `/api/v1/documents/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function generateLegalDocument(
  projectId: number,
  payload: LegalDocumentGeneratePayload
): Promise<GeneratedDocumentItem> {
  return backendApi.post<GeneratedDocumentItem>(
    `/api/v1/documents/projects/${projectId}/generate`,
    payload
  );
}

export async function downloadGeneratedDocx(
  docId: number,
  documentNumber: string,
  documentType: LegalDocumentType,
  version: number
): Promise<void> {
  return backendApi.downloadFile(
    `/api/v1/documents/${docId}/docx`,
    `${documentNumber}-${documentType}-v${version}.docx`
  );
}

export async function downloadGeneratedPdf(
  docId: number,
  documentNumber: string,
  documentType: LegalDocumentType,
  version: number
): Promise<void> {
  return backendApi.downloadFile(
    `/api/v1/documents/${docId}/pdf`,
    `${documentNumber}-${documentType}-v${version}.pdf`
  );
}
