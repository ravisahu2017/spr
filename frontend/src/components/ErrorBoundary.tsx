"use client";

import React from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallbackTitle?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="rounded-xl border border-spr-border bg-spr-surface p-6 text-spr-text-primary shadow-sm">
          <div className="flex items-start gap-3">
            <AlertTriangle className="mt-0.5 h-5 w-5 text-spr-error" />
            <div className="space-y-2">
              <h2 className="text-base font-semibold">
                {this.props.fallbackTitle ?? "Something went wrong"}
              </h2>
              <p className="text-sm text-spr-text-secondary">
                {this.state.message || "An unexpected interface error occurred."}
              </p>
              <button
                type="button"
                onClick={() => this.setState({ hasError: false, message: "" })}
                className="inline-flex items-center gap-2 rounded-lg border border-spr-border bg-spr-subtle px-3 py-1.5 text-sm font-medium text-spr-text-primary hover:bg-spr-elevated"
              >
                <RotateCcw className="h-4 w-4" />
                Retry
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
