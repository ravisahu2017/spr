import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { LoggedInShell } from "@/app/(loggedIn)/loggedInShell";
import { fetchCurrentUserServer } from "@/controllers/authController";

export const dynamic = "force-dynamic";

export default async function LoggedInLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const cookieStore = await cookies();
  const sessionToken = cookieStore.get("session_token")?.value;

  if (!sessionToken) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(sessionToken);
  if (!user) {
    redirect("/auth");
  }

  return <LoggedInShell user={user}>{children}</LoggedInShell>;
}
