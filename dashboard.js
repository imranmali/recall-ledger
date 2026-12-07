const token = location.hash.slice(1);
history.replaceState(null, "", "/");
const status = document.querySelector("#status");
const matches = document.querySelector("#matches");
let pendingCapture;

async function call(name, args) {
  const response = await fetch("/api/tool", {
    method: "POST",
    headers: {"Content-Type": "application/json", "Authorization": "Bearer " + token},
    body: JSON.stringify({name, arguments: args}),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error ?? "The request failed.");
  return result;
}

function bind(form, operation) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await operation(Object.fromEntries(new FormData(form)));
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
}

const capture = document.querySelector("#capture");
bind(capture, async (args) => {
  const fingerprint = JSON.stringify(args);
  if (pendingCapture?.fingerprint !== fingerprint) {
    pendingCapture = {fingerprint, key: crypto.randomUUID()};
  }
  const receipt = await call("remember", {...args, idempotency_key: pendingCapture.key});
  pendingCapture = undefined;
  capture.reset();
  status.textContent = "Saved revision " + receipt.revision + " in " + receipt.project + ".";
});

bind(document.querySelector("#search"), async (args) => {
  if (!args.as_of) delete args.as_of;
  matches.replaceChildren();
  const result = await call("recall", args);
  for (const match of result.matches) {
    const article = document.createElement("article");
    const content = document.createElement("p");
    const citation = document.createElement("small");
    content.textContent = match.content;
    citation.textContent = match.source + " · revision " + match.revision + " · " + match.id;
    article.append(content, citation);
    matches.append(article);
  }
  const count = result.matches.length;
  status.textContent = count ? count + " matching memories in " + result.project + "." : "No matching memories.";
});

if (!token) status.textContent = "Open the full dashboard link from your terminal to connect.";
