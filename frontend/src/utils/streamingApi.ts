export async function* streamEvents(
  url: string,
  init: RequestInit = {}
): AsyncGenerator<string, void, unknown> {
  const response = await fetch(url, {
    ...init,
    credentials: "include",
  });

  if (!response.ok || !response.body) {
    throw new Error(`Streaming request failed (${response.status})`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    yield decoder.decode(value, { stream: true });
  }
}
