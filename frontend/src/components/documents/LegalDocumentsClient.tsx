"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Download,
  FileCheck2,
  FileText,
  Landmark,
  Loader2,
  Plus,
  Send,
  X,
} from "lucide-react";
import { useActiveProject } from "@/context/ActiveProjectContext";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import { TermTooltip } from "@/components/ui/TermTooltip";
import {
  downloadGeneratedDocx,
  downloadGeneratedPdf,
  fetchProjectDocumentCenter,
  generateLegalDocument,
} from "@/controllers/documentController";
import {
  LegalDocumentType,
  ProjectDocumentCenter,
  ProjectSummary,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";

const TEMPLATE_CARDS: {
  type: LegalDocumentType;
  title: string;
  subtitle: string;
}[] = [
  {
    type: "bayana_patra",
    title: "Bayana Patra",
    subtitle: "Booking Form & Token Receipt",
  },
  {
    type: "allotment_letter",
    title: "Allotment Letter",
    subtitle: "Formal unit allotment + payment plan",
  },
  {
    type: "bba",
    title: "Builder-Buyer Agreement",
    subtitle: "BBA covenants & delivery terms",
  },
  {
    type: "bank_noc",
    title: "Bank Home Loan NOC",
    subtitle: "Mortgage permission for lending bank",
  },
  {
    type: "possession_letter",
    title: "Possession Letter",
    subtitle: "Final handover & key delivery",
  },
];

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

export function LegalDocumentsClient({
  projects,
  initialCenter,
  userRole,
}: {
  projects: ProjectSummary[];
  initialCenter: ProjectDocumentCenter | null;
  userRole: UserRole;
}) {
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialCenter?.project_id ?? 0);
  const [center, setCenter] = useState<ProjectDocumentCenter | null>(
    initialCenter
  );
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [docType, setDocType] = useState<LegalDocumentType>("allotment_letter");
  const [unitId, setUnitId] = useState(() =>
    String(
      initialCenter?.units.find((u) => u.has_buyer_kyc)?.unit_id ??
        initialCenter?.units[0]?.unit_id ??
        ""
    )
  );
  const [issueDate, setIssueDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [possessionDate, setPossessionDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [bankName, setBankName] = useState("");
  const [bankBranch, setBankBranch] = useState("");
  const [loanRef, setLoanRef] = useState("");
  const [overrideBalance, setOverrideBalance] = useState(false);
  const [notes, setNotes] = useState("");

  const selectedUnit = useMemo(() => {
    const idNum = Number(unitId);
    return center?.units.find((u) => u.unit_id === idNum) ?? null;
  }, [center, unitId]);

  const selectProject = useCallback(async (projectId: number) => {
    setLoading(true);
    setError(null);
    setBanner(null);
    try {
      const next = await fetchProjectDocumentCenter(projectId);
      setCenter(next);
      setUnitId(
        String(
          next.units.find((u) => u.has_buyer_kyc)?.unit_id ??
            next.units[0]?.unit_id ??
            ""
        )
      );
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to load legal document center."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void selectProject(activeProjectId);
  }, [activeProjectId, selectProject]);

  const openGenerator = (type: LegalDocumentType) => {
    setDocType(type);
    setError(null);
    setOverrideBalance(false);
    setModalOpen(true);
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!center || !unitId) return;
    setSaving(true);
    setError(null);
    setBanner(null);
    try {
      const created = await generateLegalDocument(center.project_id, {
        unit_id: Number(unitId),
        document_type: docType,
        issue_date: issueDate || null,
        possession_date:
          docType === "possession_letter" ? possessionDate || null : null,
        bank_name: docType === "bank_noc" ? bankName || null : null,
        bank_branch: docType === "bank_noc" ? bankBranch || null : null,
        loan_reference: docType === "bank_noc" ? loanRef || null : null,
        override_balance_warning: overrideBalance,
        notes: notes || null,
      });
      setCenter(await fetchProjectDocumentCenter(center.project_id));
      setBanner(
        `Generated ${created.document_number} (${created.document_title} v${created.version}) in both .docx and .pdf formats.`
      );
      setModalOpen(false);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Document generation blocked by readiness checks."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async (
    fmt: "docx" | "pdf",
    id: number,
    docNum: string,
    type: LegalDocumentType,
    version: number
  ) => {
    const key = `${fmt}-${id}`;
    setDownloadingKey(key);
    setError(null);
    try {
      if (fmt === "docx") {
        await downloadGeneratedDocx(id, docNum, type, version);
      } else {
        await downloadGeneratedPdf(id, docNum, type, version);
      }
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to download file."
      );
    } finally {
      setDownloadingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Legal Document Center
          </h1>
          <p className="text-sm text-spr-text-secondary">
            1-click editable Word (.docx) & print-ready (.pdf) generation for
            Bayana Patra, Allotment, BBA, Bank NOC & Possession Letters
          </p>
        </div>

        <button
          type="button"
          disabled={!center || center.units.length === 0}
          onClick={() => openGenerator("allotment_letter")}
          className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Generate Legal Document
        </button>
      </div>

      {/* 5 Core Templates */}
      {loading && (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface px-4 py-3 text-xs text-spr-text-muted">
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          Loading project legal documents...
        </div>
      )}

      {projects.length === 0 && !center ? (
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 text-sm text-spr-text-secondary">
          Create a project first to generate buyer legal documents.
        </div>
      ) : (
      <div className="space-y-4 rounded-2xl border border-spr-border bg-spr-surface p-4">

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {TEMPLATE_CARDS.map((card) => (
            <button
              key={card.type}
              type="button"
              disabled={!center || center.units.length === 0}
              onClick={() => openGenerator(card.type)}
              className="flex flex-col justify-between rounded-xl border border-spr-border bg-spr-subtle p-3.5 text-left transition hover:border-spr-accent hover:bg-spr-elevated disabled:opacity-50"
            >
              <div className="flex items-center justify-between">
                <FileText className="h-4 w-4 text-spr-accent" />
                <span className="text-[10px] font-semibold uppercase tracking-wide text-spr-accent">
                  .docx + .pdf
                </span>
              </div>
              <div className="mt-2.5">
                <p className="text-sm font-semibold text-spr-text-primary">
                  {card.title}
                </p>
                <p className="mt-0.5 text-[11px] text-spr-text-secondary">
                  {card.subtitle}
                </p>
              </div>
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3 border-t border-spr-border pt-3 text-xs text-spr-text-muted">
          <span className="font-medium text-spr-text-secondary">
            Template Glossary:
          </span>
          <TermTooltip term="bayana_patra" label="Bayana Patra" align="left" />
          <TermTooltip
            term="allotment_letter"
            label="Allotment Letter"
            align="left"
          />
          <TermTooltip term="bba" label="BBA" align="center" />
          <TermTooltip term="bank_noc" label="Bank NOC" align="right" />
          <TermTooltip
            term="possession_letter"
            label="Possession Letter"
            align="right"
          />
        </div>
      </div>
      )}

      {banner && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-sm text-spr-success">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{banner}</span>
        </div>
      )}

      {error && !modalOpen && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Versioned Document Audit Register */}
      {center && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold">
                Generated Document Audit Register ({center.documents.length})
              </h2>
              <p className="text-xs text-spr-text-muted">
                Every generated .docx (Word) and .pdf document is archived with
                incremental versioning per unit &amp; template.
              </p>
            </div>
          </div>

          {center.documents.length === 0 ? (
            <p className="text-sm text-spr-text-secondary">
              No legal documents generated yet for {center.project_name}. Select
              one of the 5 templates above to create a Buyer document.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                  <tr>
                    <th className="py-3 pl-4 pr-4">Doc # / Ver</th>
                    <th className="py-3 pr-4">Template</th>
                    <th className="py-3 pr-4">Unit & Buyer</th>
                    <th className="py-3 pr-4">Issue Date</th>
                    <th className="py-3 pr-4">Generated By</th>
                    <th className="py-3 pr-4 text-right">Downloads</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border/60">
                  {center.documents.map((doc) => {
                    const docxBusy = downloadingKey === `docx-${doc.id}`;
                    const pdfBusy = downloadingKey === `pdf-${doc.id}`;
                    return (
                      <tr key={doc.id} className="hover:bg-spr-subtle/50">
                        <td className="py-3 pl-4 pr-4">
                          <span className="font-mono text-xs font-semibold text-spr-accent">
                            {doc.document_number}
                          </span>
                          <span className="ml-1.5 rounded-full bg-spr-subtle px-2 py-0.5 text-[10px] font-semibold">
                            v{doc.version}
                          </span>
                        </td>
                        <td className="py-3 pr-4">
                          <p className="font-medium">{doc.document_title}</p>
                          {doc.bank_name && (
                            <p className="text-xs text-spr-text-muted">
                              {doc.bank_name} ({doc.loan_reference})
                            </p>
                          )}
                        </td>
                        <td className="py-3 pr-4">
                          <p className="font-medium">
                            Unit {doc.unit_number} · {doc.buyer_name}
                          </p>
                          <p className="text-xs text-spr-text-muted">
                            {doc.floor_name} · {doc.buyer_phone}
                          </p>
                        </td>
                        <td className="py-3 pr-4 text-xs">{doc.issue_date}</td>
                        <td className="py-3 pr-4 text-xs">
                          {doc.generated_by_name}
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex gap-1.5">
                            <button
                              type="button"
                              disabled={docxBusy}
                              onClick={() =>
                                handleDownload(
                                  "docx",
                                  doc.id,
                                  doc.document_number,
                                  doc.document_type,
                                  doc.version
                                )
                              }
                              className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium hover:bg-spr-elevated"
                            >
                              {docxBusy ? (
                                <Loader2 className="h-3 w-3 animate-spin" />
                              ) : (
                                <Download className="h-3 w-3" />
                              )}
                              .docx
                            </button>
                            <button
                              type="button"
                              disabled={pdfBusy}
                              onClick={() =>
                                handleDownload(
                                  "pdf",
                                  doc.id,
                                  doc.document_number,
                                  doc.document_type,
                                  doc.version
                                )
                              }
                              className="inline-flex items-center gap-1 rounded-lg bg-spr-inverse px-2.5 py-1 text-xs font-medium text-spr-text-inverse hover:opacity-90"
                            >
                              {pdfBusy ? (
                                <Loader2 className="h-3 w-3 animate-spin" />
                              ) : (
                                <Download className="h-3 w-3" />
                              )}
                              .pdf
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                setNotifyPreset({
                                  title: `Notify Buyer (${doc.document_number})`,
                                  eventKey: "legal_doc_shared",
                                  projectId: doc.project_id,
                                  defaultMode: "spr_whatsapp_with_sms_fallback",
                                  recipientName: doc.buyer_name,
                                  recipientPhone: doc.buyer_phone,
                                  recipientRole: "buyer",
                                  referenceType: "legal_document",
                                  referenceId: doc.id,
                                  initialMessage: `SPR Infra Homes (${doc.project_name} - Unit ${doc.unit_number}): Your ${doc.document_title} (#${doc.document_number}, v${doc.version}) dated ${doc.issue_date} is ready for review & signature.`,
                                })
                              }
                              className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                            >
                              <Send className="h-3 w-3 text-spr-accent" />
                              Notify
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Generator Modal */}
      {modalOpen && center && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="legal-doc-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-center justify-between">
              <h2
                id="legal-doc-modal-title"
                className="flex items-center gap-2 text-lg font-semibold"
              >
                <FileCheck2 className="h-5 w-5 text-spr-accent" />
                Generate Legal Document
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setModalOpen(false)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {error && (
              <div className="mt-3 flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-xs text-spr-error">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleGenerate} className="mt-4 space-y-3">
              <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                <select
                  value={docType}
                  onChange={(e) =>
                    setDocType(e.target.value as LegalDocumentType)
                  }
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {TEMPLATE_CARDS.map((t) => (
                    <option key={t.type} value={t.type}>
                      {t.title}
                    </option>
                  ))}
                </select>

                <select
                  required
                  value={unitId}
                  onChange={(e) => setUnitId(e.target.value)}
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {center.units.map((u) => (
                    <option key={u.unit_id} value={String(u.unit_id)}>
                      Unit {u.unit_number} ·{" "}
                      {u.buyer_name ?? "No KYC"} ({u.unit_status})
                    </option>
                  ))}
                </select>
              </div>

              {/* Unit Readiness Pill Indicator */}
              {selectedUnit && (
                <div className="space-y-1.5 rounded-xl border border-spr-border bg-spr-subtle p-3 text-xs">
                  <p className="font-semibold text-spr-text-primary">
                    <TermTooltip
                      term="kyc"
                      label={`Readiness Snapshot — Unit ${selectedUnit.unit_number}`}
                      align="left"
                    />
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        selectedUnit.has_buyer_kyc
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-error/15 text-spr-error"
                      }`}
                    >
                      {selectedUnit.has_buyer_kyc
                        ? "Buyer KYC Ready"
                        : "Missing Buyer KYC"}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        selectedUnit.has_cost_sheet
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-warning/15 text-spr-warning"
                      }`}
                    >
                      {selectedUnit.has_cost_sheet
                        ? "Cost Sheet Linked"
                        : "Indicative Pricing Only"}
                    </span>
                    <span className="rounded-full bg-spr-surface px-2 py-0.5 text-[11px] text-spr-text-secondary">
                      Collected {formatInr(selectedUnit.total_collected)} /{" "}
                      {formatInr(selectedUnit.total_unit_cost)}
                    </span>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                <div>
                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                    Issue Date
                  </label>
                  <input
                    type="date"
                    required
                    value={issueDate}
                    onChange={(e) => setIssueDate(e.target.value)}
                    className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                {docType === "possession_letter" && (
                  <div>
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Possession Date
                    </label>
                    <input
                      type="date"
                      value={possessionDate}
                      onChange={(e) => setPossessionDate(e.target.value)}
                      className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                )}
              </div>

              {docType === "bank_noc" && (
                <div className="space-y-2 rounded-xl border border-spr-border bg-spr-subtle p-3">
                  <p className="flex items-center gap-1.5 text-xs font-semibold text-spr-text-primary">
                    <Landmark className="h-3.5 w-3.5 text-spr-accent" />
                    Home Loan Bank Details (Required)
                  </p>
                  <input
                    type="text"
                    required
                    value={bankName}
                    onChange={(e) => setBankName(e.target.value)}
                    placeholder="Bank / HFC Name (e.g. SBI, HDFC Bank)"
                    className="w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                  />
                  <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      required
                      value={bankBranch}
                      onChange={(e) => setBankBranch(e.target.value)}
                      placeholder="Branch Name / City"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                    />
                    <input
                      type="text"
                      required
                      value={loanRef}
                      onChange={(e) => setLoanRef(e.target.value)}
                      placeholder="Loan App / Sanction Ref #"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                    />
                  </div>
                </div>
              )}

              {docType === "possession_letter" &&
                selectedUnit &&
                selectedUnit.outstanding_balance > 0 && (
                  <div className="space-y-2 rounded-xl border border-spr-warning/40 bg-spr-warning/10 p-3 text-xs text-spr-warning">
                    <p className="flex items-center gap-1.5 font-semibold">
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                      Outstanding Balance:{" "}
                      {formatInr(selectedUnit.outstanding_balance)}
                    </p>
                    {userRole === "owner" || userRole === "project_owner" ? (
                      <label className="flex items-center gap-2 text-spr-text-primary">
                        <input
                          type="checkbox"
                          checked={overrideBalance}
                          onChange={(e) => setOverrideBalance(e.target.checked)}
                        />
                        Owner / Project Owner Override: issue Possession Letter
                        despite balance
                      </label>
                    ) : (
                      <p>
                        Clear outstanding balance or ask Owner / Project Owner
                        to generate with override.
                      </p>
                    )}
                  </div>
                )}

              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Document notes / signatory instructions (optional)"
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
              />

              <button
                type="submit"
                disabled={saving}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
              >
                {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                Generate .docx & .pdf
              </button>
            </form>
          </div>
        </div>
      )}
      {notifyPreset ? (
        <SendNotificationModal
          preset={notifyPreset}
          onClose={() => setNotifyPreset(null)}
        />
      ) : null}
    </div>
  );
}
