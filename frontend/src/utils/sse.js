// Keep an event's name and text across arbitrary UTF-8 network chunks.
export async function consumeSSE(stream, onEvent) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let event = "message";
  let data = [];
  function lineReceived(line) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
    else if (!line) {
      if (data.length) {
        const raw = data.join("\n");
        let parsed = raw;
        try { parsed = JSON.parse(raw); } catch { /* Plain-text events are valid. */ }
        onEvent(event, parsed);
      }
      event = "message";
      data = [];
    }
  }
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() || "";
      lines.forEach(lineReceived);
      if (done) break;
    }
    if (buffer) lineReceived(buffer);
    lineReceived("");
  } finally {
    reader.releaseLock();
  }
}
