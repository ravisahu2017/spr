import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { PaymentApprovalsClient } from "@/components/approvals/PaymentApprovalsClient";
import { fetchPaymentApprovals } from "@/controllers/approvalController";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchMasterOptions } from "@/controllers/masterController";

export const dynamic = "force-dynamic";

export default async function PaymentApprovalsPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  if (user.role !== "owner" && user.role !== "project_owner") {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
        <ShieldAlert className="mx-auto h-8 w-8 text-spr-error" />
        <h1 className="mt-3 text-lg font-semibold">Access Restricted</h1>
        <p className="mt-1 text-sm text-spr-text-secondary">
          Multi-project payment approvals and consolidated cheque payouts are
          restricted to Owner / Super Admin and Project Owner accounts.
        </p>
      </div>
    );
  }

  const [initialBoard, masterOptions] = await Promise.all([
    fetchPaymentApprovals(undefined, token),
    fetchMasterOptions({ category: "payment_mode" }, token),
  ]);

  return (
    <PaymentApprovalsClient
      initialBoard={initialBoard}
      masterOptions={masterOptions}
      userRole={user.role}
    />
  );
}
