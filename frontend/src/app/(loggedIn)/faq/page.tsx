import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchFaqs } from "@/controllers/faqController";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { FaqCenterClient } from "@/components/faq/FaqCenterClient";

export const dynamic = "force-dynamic";

export default async function FaqPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  const initialFaqs = await fetchFaqs(
    { includeInactive: user.role === "owner" },
    token
  );

  return (
    <ErrorBoundary>
      <FaqCenterClient initialFaqs={initialFaqs} userRole={user.role} />
    </ErrorBoundary>
  );
}
