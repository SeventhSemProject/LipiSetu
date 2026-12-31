// Text always goes in as a text node, so nothing in the data can run as HTML.
export function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null));
  return node;
}

// Nepali first, English below it.
export const both = (tag, nepali, english) =>
  el("div", {}, el(tag, {}, nepali), el("div", { className: "en", lang: "en" }, english));

export const button = (text, onclick, className = "") =>
  el("button", { type: "button", onclick, className }, text);

export function show(...children) {
  const main = document.getElementById("main");
  main.replaceChildren(...children.filter((child) => child !== null));
  message("");
}

export function message(text) {
  document.getElementById("message").textContent = text;
}

export async function api(path, body) {
  let response;
  try {
    response = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("इन्टरनेट जोडिएन। फेरि प्रयास गर्नुहोस्। / No connection. Please try again.");
  }
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof result.detail === "string" ? result.detail : "Something went wrong.";
    throw Object.assign(new Error(detail), { status: response.status });
  }
  return result;
}

// Runs an action, shows its error, and ignores a second tap while it is running.
let busy = false;
export const run = (action) => async (event) => {
  event?.preventDefault?.();
  if (busy) return;
  busy = true;
  message("");
  try {
    await action();
  } catch (error) {
    message(error.message);
  } finally {
    busy = false;
  }
};
