"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Loader2,
  Upload,
  X,
} from "lucide-react";
import {
  BulkCsvKind,
  downloadBulkCsv,
  uploadBulkCsv,
} from "@/controllers/bulkCsvController";
import { BulkCsvImportResult } from "@/models/models";
import { ApiError } from "@/utils/api";

interface BulkCsvImportModalProps {
  kind: BulkCsvKind;
  projectId?: number;
  allowUpdateExisting?: boolean;
  title: string;
  description: string;
  onClose: () => void;
  onImported: () => Promise<void> | void;
}

export function BulkCsvImportModal({
  kind,
  projectId,
  allowUpdateExisting = true,
  title,
  description,
  onClose,
  onImported,
}: BulkCsvImportModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [updateExisting, setUpdateExisting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [downloadingTpl, setDownloadingTpl] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BulkCsvImportResult | null>(null);

  const handleDownloadTemplate = async () => {
    setDownloadingTpl(true);
    setError(null);
    try {
      await downloadBulkCsv(kind, true, projectId);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to download template."
      );
    } finally {
      setDownloadingTpl(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Choose a .csv file to upload first.");
      return;
    }
    setUploading(true);
    setError(null);
    setResult(null);
    try {
      const res = await uploadBulkCsv(kind, file, updateExisting, projectId);
      setResult(res);
      if (res.created_count > 0 || res.updated_count > 0) {
        await onImported();
      }
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to import CSV file."
      );
    } finally {
      setUploading(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="bulk-csv-modal-title"
      className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
    >
      <div className="flex max-h-[92dvh] w-full flex-col overflow-hidden rounded-t-2xl border border-spr-border bg-spr-surface sm:max-w-lg sm:rounded-2xl">
        <div className="flex shrink-0 items-center justify-between border-b border-spr-border px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className="h-4 w-4 text-spr-accent" />
            <h2 id="bulk-csv-modal-title" className="text-base font-semibold">
              {title}
            </h2>
          </div>
          <button
            type="button"
            aria-label="Close modal"
            onClick={onClose}
            className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6">
          <p className="text-xs text-spr-text-secondary">{description}</p>

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-spr-border bg-spr-subtle p-3">
            <span className="text-xs font-medium text-spr-text-primary">
              Need the column format?
            </span>
            <button
              type="button"
              disabled={downloadingTpl}
              onClick={() => void handleDownloadTemplate()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs font-semibold text-spr-accent hover:bg-spr-elevated disabled:opacity-60"
            >
              {downloadingTpl ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Download className="h-3.5 w-3.5" />
              )}
              Download Sample CSV
            </button>
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-xs text-spr-error">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="space-y-1">
              <label
                htmlFor="bulk-csv-file-input"
                className="block text-xs font-medium text-spr-text-secondary"
              >
                Select CSV File (.csv, max 2 MB / 500 rows) *
              </label>
              <input
                id="bulk-csv-file-input"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null);
                  setError(null);
                  setResult(null);
                }}
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary file:mr-3 file:rounded-lg file:border-0 file:bg-spr-surface file:px-2.5 file:py-1 file:text-xs file:font-semibold file:text-spr-text-primary"
              />
            </div>

            {allowUpdateExisting ? (
              <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-spr-border bg-spr-subtle/60 px-3 py-2 text-xs text-spr-text-primary">
                <input
                  type="checkbox"
                  checked={updateExisting}
                  onChange={(e) => setUpdateExisting(e.target.checked)}
                  className="h-4 w-4 rounded border-spr-border accent-spr-accent"
                />
                <span>
                  Update existing records when Name / Code already matches
                </span>
              </label>
            ) : (
              <p className="rounded-xl border border-spr-border bg-spr-subtle/60 px-3 py-2 text-[11px] text-spr-text-secondary">
                New bills are created in <strong>Pending Approval</strong>{" "}
                status. Already-existing bill numbers / invoices are safely
                skipped.
              </p>
            )}

            <button
              type="submit"
              disabled={uploading || !file}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-semibold text-spr-text-inverse shadow-xs transition hover:bg-spr-accent-hover disabled:opacity-50"
            >
              {uploading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Upload className="h-4 w-4" />
              )}
              Upload &amp; Import CSV
            </button>
          </form>

          {result && (
            <div className="space-y-2.5 rounded-xl border border-spr-border bg-spr-subtle p-3.5 text-xs">
              <div className="flex items-center gap-2 font-semibold text-spr-text-primary">
                <CheckCircle2 className="h-4 w-4 text-spr-success" />
                <span>Import Summary</span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-spr-surface p-2">
                  <p className="text-[10px] uppercase text-spr-text-muted">
                    Added
                  </p>
                  <p className="font-mono text-base font-bold text-spr-success">
                    {result.created_count}
                  </p>
                </div>
                <div className="rounded-lg bg-spr-surface p-2">
                  <p className="text-[10px] uppercase text-spr-text-muted">
                    Updated
                  </p>
                  <p className="font-mono text-base font-bold text-spr-info">
                    {result.updated_count}
                  </p>
                </div>
                <div className="rounded-lg bg-spr-surface p-2">
                  <p className="text-[10px] uppercase text-spr-text-muted">
                    Skipped
                  </p>
                  <p className="font-mono text-base font-bold text-spr-text-secondary">
                    {result.skipped_count}
                  </p>
                </div>
              </div>

              {result.errors.length > 0 && (
                <div className="space-y-1.5 pt-1">
                  <p className="font-semibold text-spr-error">
                    {result.errors.length} row(s) could not be imported:
                  </p>
                  <div className="max-h-40 space-y-1 overflow-y-auto rounded-lg border border-spr-error/30 bg-spr-surface p-2">
                    {result.errors.map((err) => (
                      <div
                        key={`${err.row_number}-${err.identifier}`}
                        className="text-[11px] text-spr-error"
                      >
                        <strong>Row {err.row_number}</strong> ({err.identifier}
                        ): {err.reason}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
