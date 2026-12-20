import { Client } from "@gradio/client";

const SPACE = "zyadnabil/FormReady-AI";

let connection: ReturnType<typeof Client.connect> | null = null;

function getClient() {
  if (!connection) {
    connection = Client.connect(SPACE, {
      record_history: false,
    }).catch((error) => {
      connection = null;
      throw error;
    });
  }

  return connection;
}

async function call<T>(
  endpoint: string,
  args: (string | boolean)[]
): Promise<T> {
  try {
    const client = await getClient();
    const result = await client.predict(endpoint, args);

    const data: unknown = result.data;

    if (!Array.isArray(data) || data.length === 0) {
      throw new Error("Unexpected response from Cloud API.");
    }

    return data[0] as T;
  } catch (error) {
    connection = null;

    if (error instanceof Error) {
      throw error;
    }

    throw new Error("Cloud API request failed. Please retry.");
  }
}

function encodeFile(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = () => {
      const result = reader.result;

      if (typeof result !== "string" || !result.includes(",")) {
        reject(new Error("File encoding failed."));
        return;
      }

      resolve(result.slice(result.indexOf(",") + 1));
    };

    reader.onerror = () =>
      reject(new Error("File reading failed."));

    reader.readAsDataURL(file);
  });
}

export async function request<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  const url = new URL(path, "https://formready.example");

  if (url.pathname === "/health") {
    return call<T>("/health", []);
  }

  if (url.pathname === "/internships/search") {
    return call<T>("/search", [
      url.searchParams.get("q") || "",
    ]);
  }

  if (url.pathname.startsWith("/internships/")) {
    const id = decodeURIComponent(
      url.pathname.split("/").pop() || ""
    );

    return call<T>("/internship", [id]);
  }

  if (url.pathname === "/documents/extract") {
    if (!(init?.body instanceof FormData)) {
      throw new Error("Invalid document.");
    }

    const file = init.body.get("file");

    if (!(file instanceof File)) {
      throw new Error("No file selected.");
    }

    if (
      file.size === 0 ||
      file.size > 5 * 1024 * 1024
    ) {
      throw new Error("File must be nonempty and under 5 MB.");
    }

    if (
      !window.confirm(
        "Confirm this is a fictional demo file. It will be sent to the cloud for text extraction."
      )
    ) {
      throw new Error("Upload cancelled.");
    }

    return call<T>("/extract", [
      file.name,
      await encodeFile(file),
      true,
    ]);
  }

  if (url.pathname === "/analyze") {
    if (typeof init?.body !== "string") {
      throw new Error("Invalid application.");
    }

    const payload = JSON.parse(init.body);

    payload.fictional_demo = true;

    return call<T>("/analyze", [
      JSON.stringify(payload),
    ]);
  }

  throw new Error("Unsupported API endpoint.");
}