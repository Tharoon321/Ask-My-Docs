// Every call to the backend goes through here, so errors are handled in one place.
async function request(method, path, body) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body && { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });
  if (response.status === 401 && path !== "/login") {
    // The session ended. useAccount listens for this and shows the login page.
    window.dispatchEvent(new Event("logged-out"));
  }
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new Error(
      typeof detail === "string" ? detail : "The server rejected this request."
    );
  }
  return response.status === 204 ? null : response.json();
}

export const getAccount = () => request("GET", "/me");
export const getSignupOptions = () => request("GET", "/signup");
export const signUp = (details) => request("POST", "/signup", details);
export const logIn = (details) => request("POST", "/login", details);
export const logOut = () => request("POST", "/logout");

export const listDocuments = () => request("GET", "/documents");
export const uploadDocument = (name, text) => request("POST", "/documents", { name, text });
export const deleteDocument = (name) =>
  request("DELETE", `/documents/${encodeURIComponent(name)}`);
export const askQuestion = (question) => request("POST", "/ask", { question });
