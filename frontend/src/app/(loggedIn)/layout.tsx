import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { LoggedInShell } from "@/app/(loggedIn)/loggedInShell";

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

  return <LoggedInShell>{children}</LoggedInShell>;
}
