// Every call to the backend goes through here, so errors are handled in one place.
async function request(path, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(`/api${path}`, options);
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new Error(
      typeof detail === "string" ? detail : "The server rejected this request."
    );
  }
  return response.json();
}

export const listDocuments = () => request("/documents");
export const uploadDocument = (name, text) => request("/documents", { name, text });
export const askQuestion = (question) => request("/ask", { question });
