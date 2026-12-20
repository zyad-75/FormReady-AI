"use client";

import {
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type FormEvent,
  type ReactNode,
} from "react";

import {
  AlertCircle,
  ArrowDownToLine,
  ArrowRight,
  CheckCircle2,
  ChevronRight,
  CircleDot,
  ClipboardCheck,
  FileCheck2,
  FileText,
  FolderOpen,
  Loader2,
  Search,
  ShieldCheck,
  UploadCloud,
  X,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import { request } from "@/lib/formready-cloud";

// Types

type Opportunity = {
  id: string;
  title: string;
  content: string;
  source_type: string;
};

type Internship = {
  id: string;
  title: string;
  category: string;
  required_documents: string[];
  requirements: string[];
  source_type: string;
  source_url: string | null;
};

type Draft = {
  document_id: string;
  filename: string;
  text: string;
  truncated: boolean;
  pages_without_text: number[];
  ocr_used: boolean;
};

type Analysis = {
  internship: string;
  source_type: string;
  source_url: string | null;
  document_completion_score: number | null;

  report: {
    extracted_documents: {
      document_id: string;
      document_type: string;
      extracted_name: string;
    }[];

    missing_documents: string[];

    inconsistencies: {
      document_id: string;
      field: string;
      expected: string;
      found: string;
    }[];

    is_complete: boolean;
    is_consistent: boolean;
    ready_to_apply: boolean;
  };
};

// Helpers

const errorMessage = (e: unknown) =>
  e instanceof Error
    ? e.message
    : "Unable to complete the request.";

const primary =
  "bg-teal-700 text-white hover:bg-teal-800 rounded-xl shadow-sm h-11 px-4 font-medium disabled:opacity-50";

const secondary =
  "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 rounded-xl h-10 px-3.5";

const field =
  "h-11 rounded-xl bg-white border-slate-200 text-slate-900 focus-visible:ring-teal-500 placeholder:text-slate-400";

function Panel({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-2xl border border-slate-200 bg-white shadow-[0_2px_12px_rgba(15,23,42,0.035)] ${className}`}
    >
      {children}
    </section>
  );
}

function Heading({
  icon,
  title,
  description,
}: {
  icon: ReactNode;
  title: string;
  description?: string;
}) {
  return (
    <div className="flex items-start gap-3">
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
        {icon}
      </div>

      <div>
        <h2 className="text-lg font-semibold tracking-tight text-slate-900">
          {title}
        </h2>

        {description && (
          <p className="mt-1 text-sm leading-relaxed text-slate-500">
            {description}
          </p>
        )}
      </div>
    </div>
  );
}

// Main Component

export default function FormReady() {
  const [query, setQuery] = useState(
    "AI Engineering Internship"
  );

  const [opportunities, setOpportunities] =
    useState<Opportunity[]>([]);

  const [selected, setSelected] =
    useState<Internship | null>(null);

  const [name, setName] = useState("");

  const [documents, setDocuments] =
    useState<Draft[]>([]);

  const [analysis, setAnalysis] =
    useState<Analysis | null>(null);

  const [confirmed, setConfirmed] = useState(false);

  const [busy, setBusy] = useState<
    null | "search" | "select" | "upload" | "analyze" | "demo"
  >(null);

  const [error, setError] = useState("");

  const [searched, setSearched] = useState(false);

  const [online, setOnline] = useState<
    "checking" | "online" | "offline"
  >("checking");

  const fileInput = useRef<HTMLInputElement>(null);

  const nextId = useRef(1);

  // Backend Health Check

  async function checkHealth() {
    setOnline("checking");

    try {
      await request("/health");
      setOnline("online");
    } catch {
      setOnline("offline");
    }
  }

  useEffect(() => {
    let live = true;

    request("/health")
      .then(() => {
        if (live) setOnline("online");
      })
      .catch(() => {
        if (live) setOnline("offline");
      });

    return () => {
      live = false;
    };
  }, []);

  function invalidate() {
    setAnalysis(null);
    setConfirmed(false);
  }

  // Search Internships

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (query.trim().length < 2) return;

    setBusy("search");
    setError("");

    try {
      const data = await request<{
        results: Opportunity[];
      }>(
        "/internships/search?q=" +
          encodeURIComponent(query.trim())
      );

      setOpportunities(data.results);
      setSearched(true);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  // Retrieve Requirements

  async function selectOpportunity(id: string) {
    setBusy("select");
    setError("");

    try {
      const data = await request<Internship>(
        "/internships/" + encodeURIComponent(id)
      );

      setSelected(data);
      invalidate();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  // Load Fictional Demo

  async function loadDemo() {
    setBusy("demo");
    setError("");

    try {
      const [searchResult, details] = await Promise.all([
        request<{ results: Opportunity[] }>(
          "/internships/search?q=AI%20Engineering%20Internship"
        ),

        request<Internship>("/internships/INT001"),
      ]);

      setQuery("AI Engineering Internship");
      setOpportunities(searchResult.results);
      setSearched(true);

      setSelected(details);
      setName("Test Applicant");

      setDocuments([
        {
          document_id: "DOC001",
          filename: "sample_cv.txt",
          text:
            "Document: CV\n" +
            "Full Name: Test Applicant\n" +
            "Skills: Python, Machine Learning",

          truncated: false,
          pages_without_text: [],
          ocr_used: false,
        },

        {
          document_id: "DOC002",
          filename: "sample_transcript.txt",
          text:
            "Document: Academic Transcript\n" +
            "Full Name: Different Applicant",

          truncated: false,
          pages_without_text: [],
          ocr_used: false,
        },
      ]);

      nextId.current = 3;

      invalidate();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  // Document Upload

  async function upload(
    event: ChangeEvent<HTMLInputElement>
  ) {
    const files = Array.from(event.target.files || []);

    event.target.value = "";

    if (!files.length) return;

    if (documents.length + files.length > 5) {
      setError(
        "You can review at most five documents at a time."
      );
      return;
    }

    if (files.some((file) => file.size > 5 * 1024 * 1024)) {
      setError("Each file must be 5 MB or smaller.");
      return;
    }

    setBusy("upload");
    setError("");
    invalidate();

    try {
      for (const file of files) {
        const form = new FormData();

        form.append("file", file);

        const data = await request<
          Omit<Draft, "document_id">
        >("/documents/extract", {
          method: "POST",
          body: form,
        });

        const document_id =
          "DOC" +
          String(nextId.current++).padStart(3, "0");

        setDocuments((current) => [
          ...current,
          { ...data, document_id },
        ]);
      }
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  // AI Application Analysis

  async function analyze() {
    if (
      !selected ||
      !name.trim() ||
      !confirmed ||
      documents.length === 0 ||
      documents.some((doc) => !doc.text.trim())
    ) {
      return;
    }

    setBusy("analyze");
    setError("");
    setAnalysis(null);

    try {
      const data = await request<Analysis>("/analyze", {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          internship_id: selected.id,

          fictional_demo: true,

          applicant_name: name.trim(),

          submitted_documents: documents.map(
            ({ document_id, text }) => ({
              document_id,
              text: text.trim(),
            })
          ),
        }),
      });

      setAnalysis(data);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  // Export JSON Report

  function downloadReport() {
    if (!analysis) return;

    const href = URL.createObjectURL(
      new Blob([JSON.stringify(analysis, null, 2)], {
        type: "application/json",
      })
    );

    const link = document.createElement("a");

    link.href = href;
    link.download = "formready-application-report.json";

    document.body.appendChild(link);

    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(href), 1000);
  }

  const score = analysis?.document_completion_score;

  const canAnalyze =
    !!selected &&
    !!name.trim() &&
    documents.length > 0 &&
    documents.every((doc) => !!doc.text.trim()) &&
    confirmed &&
    !busy;

  return (
    <div className="min-h-screen bg-[#f5f7f8] text-slate-900 antialiased">
      {/* Navigation */}

      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-[72px] max-w-[1480px] items-center justify-between gap-4 px-5 sm:px-8">
          <a
            href="#"
            className="flex shrink-0 items-center gap-2.5"
          >
            <span className="flex h-10 w-10 items-center justify-center rounded-[13px] bg-teal-800 text-white">
              <FileCheck2 size={23} strokeWidth={2} />
            </span>

            <span className="text-xl font-semibold tracking-[-0.055em] text-slate-900">
              FormReady
              <span className="ml-1 text-teal-700">AI</span>
            </span>
          </a>

          <nav className="hidden items-center gap-7 text-sm font-medium sm:flex">
            <a href="#workspace" className="text-teal-800">
              Workspace
            </a>

            <a
              href="#evaluation"
              className="text-slate-600 hover:text-teal-800"
            >
              Model evaluation
            </a>
          </nav>

          <button
            onClick={checkHealth}
            className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-white"
            aria-label="Refresh API connection"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                online === "online"
                  ? "bg-emerald-500"
                  : online === "offline"
                    ? "bg-rose-500"
                    : "bg-amber-400"
              }`}
            />

            {online === "online"
              ? "API connected"
              : online === "offline"
                ? "API offline"
                : "Checking API"}
          </button>
        </div>
      </header>

      {/* Workspace */}

      <main
        id="workspace"
        className="mx-auto max-w-[1480px] px-4 pb-20 pt-8 sm:px-8 sm:pt-10"
      >
        <div className="mb-7 flex flex-col justify-between gap-5 md:flex-row md:items-end">
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-[.13em] text-teal-700">
              Application workspace
            </p>

            <h1 className="text-3xl font-semibold tracking-[-0.045em] sm:text-[42px] sm:leading-[1.12]">
              Be ready before you apply.
            </h1>

            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-600 sm:text-base">
              Find an opportunity, review your documents, and
              check what is missing before submission.
            </p>
          </div>

          <Button
            variant="outline"
            onClick={loadDemo}
            disabled={!!busy}
            className={secondary}
          >
            {busy === "demo" ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <FolderOpen size={16} />
            )}

            Load demo application
          </Button>
        </div>

        {/* Demo Privacy Notice */}

        <div className="mb-6 flex items-start gap-3 rounded-xl border border-amber-200/80 bg-amber-50/75 px-4 py-3 text-sm text-amber-900">
          <ShieldCheck size={18} className="mt-0.5 shrink-0" />

          <p>
            <strong className="font-semibold">
              Demo workspace.
            </strong>{" "}
            Opportunities are synthetic. Use fictional documents
            only; files are sent to the cloud for text extraction,
            and reviewed text is sent to the remote model for
            analysis.
          </p>
        </div>

        {/* Error Message */}

        {error && (
          <div
            role="alert"
            className="mb-5 flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
          >
            <AlertCircle size={18} className="shrink-0" />

            <span className="flex-1">{error}</span>

            <button
              aria-label="Dismiss error"
              onClick={() => setError("")}
            >
              <X size={17} />
            </button>
          </div>
        )}

        <div className="grid items-start gap-5 lg:grid-cols-[minmax(300px,0.82fr)_minmax(0,1.48fr)]">
          {/* Left Column */}

          <div className="space-y-5">
            <Panel className="p-5 sm:p-6">
              <Heading
                icon={<Search size={20} />}
                title="Find an opportunity"
                description="Search the requirements database in English or Arabic."
              />

              <form onSubmit={search} className="mt-5 flex gap-2">
                <Input
                  aria-label="Search internships"
                  dir="auto"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  disabled={!!busy}
                  placeholder="Search internships"
                  className={field}
                />

                <Button
                  type="submit"
                  disabled={!!busy || query.trim().length < 2}
                  className={primary}
                  aria-label="Search internships"
                >
                  {busy === "search" ? (
                    <Loader2
                      size={17}
                      className="animate-spin"
                    />
                  ) : (
                    <Search size={17} />
                  )}
                </Button>
              </form>

              <div className="mt-5 space-y-2">
                {opportunities.length > 0 ? (
                  opportunities.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      disabled={!!busy}
                      onClick={() => selectOpportunity(item.id)}
                      className={`flex w-full items-center gap-3 rounded-xl border p-3.5 text-left transition-colors ${
                        selected?.id === item.id
                          ? "border-teal-500 bg-teal-50/70"
                          : "border-slate-200 hover:border-teal-300 hover:bg-slate-50"
                      }`}
                    >
                      <div
                        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                          selected?.id === item.id
                            ? "bg-teal-700 text-white"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        <FileText size={17} />
                      </div>

                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-semibold">
                          {item.title}
                        </span>

                        <span className="mt-1 block text-xs text-slate-500">
                          {item.source_type === "synthetic"
                            ? "Demo opportunity"
                            : "Requirements source"}
                        </span>
                      </span>

                      {selected?.id === item.id ? (
                        <CheckCircle2
                          size={17}
                          className="shrink-0 text-teal-700"
                        />
                      ) : (
                        <ChevronRight
                          size={16}
                          className="shrink-0 text-slate-400"
                        />
                      )}
                    </button>
                  ))
                ) : (
                  <div className="rounded-xl border border-dashed border-slate-200 px-4 py-6 text-center text-sm text-slate-500">
                    {searched
                      ? "No opportunities found. Try another search."
                      : "Search for an internship to view its requirements."}
                  </div>
                )}
              </div>
            </Panel>

            {/* Requirements */}

            <Panel className="p-5 sm:p-6">
              <Heading
                icon={<ClipboardCheck size={20} />}
                title="Requirements"
              />

              {selected ? (
                <div className="mt-5">
                  <p className="font-semibold text-slate-900">
                    {selected.title}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    {selected.category}
                  </p>

                  <div className="mt-5 space-y-2.5">
                    {selected.required_documents.map((doc) => (
                      <div
                        key={doc}
                        className="flex items-center gap-3 rounded-lg bg-slate-50 px-3 py-2.5 text-sm font-medium text-slate-700"
                      >
                        <CircleDot
                          size={15}
                          className="shrink-0 text-teal-600"
                        />

                        {doc}
                      </div>
                    ))}

                    {selected.required_documents.length === 0 && (
                      <p className="text-sm text-slate-500">
                        No required documents recorded.
                      </p>
                    )}
                  </div>

                  {selected.requirements.length > 0 && (
                    <div className="mt-5 border-t border-slate-100 pt-4">
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Skills & eligibility
                      </p>

                      <ul className="mt-3 space-y-2 text-sm text-slate-600">
                        {selected.requirements.map(
                          (requirement) => (
                            <li
                              key={requirement}
                              className="flex items-start gap-2"
                            >
                              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-500" />

                              {requirement}
                            </li>
                          )
                        )}
                      </ul>
                    </div>
                  )}

                  <p className="mt-5 text-xs leading-relaxed text-slate-500">
                    {selected.source_type === "synthetic"
                      ? "Synthetic requirements for demonstration, not an official posting."
                      : "Review the original posting before applying."}
                  </p>

                  {selected.source_url &&
                    /^https?:\/\//i.test(selected.source_url) && (
                      <a
                        href={selected.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-teal-700 underline"
                      >
                        View source <ArrowRight size={14} />
                      </a>
                    )}
                </div>
              ) : (
                <p className="mt-5 text-sm text-slate-500">
                  Select an opportunity to view its required
                  documents.
                </p>
              )}
            </Panel>
          </div>

          {/* Right Column */}

          <div className="space-y-5">
            {/* Prepare Documents */}

            <Panel className="p-5 sm:p-7">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <Heading
                  icon={<UploadCloud size={21} />}
                  title="Prepare your documents"
                  description="Extract and review the text before sending it for analysis."
                />

                <span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
                  {documents.length} / 5 documents
                </span>
              </div>

              <label
                htmlFor="applicant-name"
                className="mt-6 block text-sm font-semibold text-slate-700"
              >
                Applicant name
              </label>

              <Input
                id="applicant-name"
                dir="auto"
                value={name}
                maxLength={120}
                disabled={!!busy}
                onChange={(e) => {
                  setName(e.target.value);
                  invalidate();
                }}
                placeholder="Test Applicant"
                className={`mt-2 ${field}`}
              />

              <input
                type="file"
                ref={fileInput}
                onChange={upload}
                multiple
                accept=".pdf,.txt,.png,.jpg,.jpeg"
                className="hidden"
              />

              <button
                type="button"
                onClick={() => fileInput.current?.click()}
                disabled={!!busy || documents.length >= 5}
                className="mt-5 flex w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed border-teal-200 bg-[#f3faf8] px-4 py-7 text-center transition-colors hover:border-teal-500 hover:bg-teal-50 disabled:opacity-60"
              >
                <span className="mb-2.5 rounded-xl bg-white p-3 text-teal-700 shadow-sm">
                  {busy === "upload" ? (
                    <Loader2
                      size={24}
                      className="animate-spin"
                    />
                  ) : (
                    <UploadCloud size={24} />
                  )}
                </span>

                <span className="text-sm font-semibold text-teal-900">
                  {busy === "upload"
                    ? "Extracting text…"
                    : "Choose documents"}
                </span>

                <span className="mt-1.5 text-xs text-slate-500">
                  PDF, TXT, PNG, JPG · up to 5 MB each
                </span>
              </button>

              {/* Extracted Documents */}

              {documents.length > 0 && (
                <div className="mt-5 space-y-3">
                  {documents.map((doc) => (
                    <div
                      key={doc.document_id}
                      className="rounded-xl border border-slate-200 p-3.5 sm:p-4"
                    >
                      <div className="mb-3 flex items-center justify-between gap-2">
                        <span className="flex min-w-0 items-center gap-2 text-sm font-semibold">
                          <FileText
                            size={16}
                            className="shrink-0 text-teal-700"
                          />

                          <span className="truncate">
                            {doc.filename}
                          </span>
                        </span>

                        <div className="flex shrink-0 items-center gap-2">
                          {doc.ocr_used && (
                            <span className="rounded bg-teal-50 px-2 py-1 text-xs font-medium text-teal-800">
                              OCR
                            </span>
                          )}

                          <button
                            disabled={!!busy}
                            className="rounded-md p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-700"
                            aria-label={`Remove ${doc.filename}`}
                            onClick={() => {
                              setDocuments((current) =>
                                current.filter(
                                  (item) =>
                                    item.document_id !==
                                    doc.document_id
                                )
                              );

                              invalidate();
                            }}
                          >
                            <X size={16} />
                          </button>
                        </div>
                      </div>

                      {(doc.truncated ||
                        doc.pages_without_text.length > 0) && (
                        <p className="mb-2 text-xs leading-relaxed text-amber-800">
                          Extraction may be incomplete. Review the
                          content and add any important missing
                          text (1,500 character limit).
                        </p>
                      )}

                      <Textarea
                        aria-label={`Review text from ${doc.filename}`}
                        dir="auto"
                        maxLength={1500}
                        disabled={!!busy}
                        value={doc.text}
                        onChange={(event) => {
                          setDocuments((current) =>
                            current.map((item) =>
                              item.document_id === doc.document_id
                                ? {
                                    ...item,
                                    text: event.target.value,
                                  }
                                : item
                            )
                          );

                          invalidate();
                        }}
                        className="min-h-[110px] resize-y rounded-lg border-slate-200 bg-slate-50/60 text-sm text-slate-800 focus-visible:ring-teal-500"
                      />

                      <p className="mt-1.5 text-right text-xs text-slate-400">
                        {doc.text.length} / 1500
                      </p>
                    </div>
                  ))}
                </div>
              )}

              {/* Privacy Confirmation */}

              <label className="mt-5 flex cursor-pointer items-start gap-2.5 rounded-xl border border-slate-200 bg-white p-3 text-sm leading-relaxed text-slate-600">
                <input
                  type="checkbox"
                  checked={confirmed}
                  disabled={!!busy || documents.length === 0}
                  onChange={(e) => setConfirmed(e.target.checked)}
                  className="mt-1 h-4 w-4 shrink-0 accent-teal-700"
                />

                <span>
                  I reviewed the extracted text, removed any
                  personal information, and confirm that these
                  are fictional demo documents. The reviewed
                  text will be sent to the remote AI model.
                </span>
              </label>

              <Button
                type="button"
                disabled={!canAnalyze}
                onClick={analyze}
                className={`${primary} mt-4 h-12 w-full`}
              >
                {busy === "analyze" ? (
                  <>
                    <Loader2
                      size={17}
                      className="animate-spin"
                    />

                    Analyzing documents…
                  </>
                ) : (
                  <>
                    Analyze application
                    <ArrowRight size={17} />
                  </>
                )}
              </Button>

              {!selected && (
                <p className="mt-2 text-center text-xs text-slate-500">
                  Choose an opportunity before analyzing.
                </p>
              )}
            </Panel>

            {/* Application Report */}

            <Panel className="overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-3 p-5 sm:px-7 sm:py-6">
                <Heading
                  icon={<FileCheck2 size={20} />}
                  title="Application report"
                  description="Review completion, extracted details, and inconsistencies."
                />

                {analysis && (
                  <Button
                    variant="outline"
                    onClick={downloadReport}
                    className={secondary}
                  >
                    <ArrowDownToLine size={16} />
                    Export JSON
                  </Button>
                )}
              </div>

              {analysis ? (
                <div className="space-y-5 border-t border-slate-100 px-5 pb-6 pt-5 sm:px-7">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-[1.2fr_1fr]">
                    {/* Document Completion */}

                    <div className="rounded-2xl bg-[#103e3b] p-5 text-white">
                      <p className="text-sm font-medium text-teal-100">
                        Document completion
                      </p>

                      <p className="mt-3 text-[44px] font-semibold leading-none tracking-[-0.05em]">
                        {score !== null && score !== undefined
                          ? `${score.toFixed(score % 1 ? 2 : 0)}%`
                          : "—"}
                      </p>

                      <div
                        className="mt-4 h-2 overflow-hidden rounded-full bg-white/20"
                        role="progressbar"
                        aria-label="Document completion"
                        aria-valuenow={score ?? undefined}
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
                        <div
                          className="h-full rounded-full bg-teal-200 transition-all"
                          style={{ width: `${score ?? 0}%` }}
                        />
                      </div>

                      <p className="mt-3 text-xs text-teal-100/85">
                        Required documents found, not admission
                        likelihood.
                      </p>
                    </div>

                    {/* Readiness Status */}

                    <div
                      className={`flex flex-col justify-center rounded-2xl border p-5 ${
                        analysis.report.ready_to_apply
                          ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                          : "border-amber-200 bg-amber-50 text-amber-950"
                      }`}
                    >
                      {analysis.report.ready_to_apply ? (
                        <CheckCircle2 size={24} />
                      ) : (
                        <AlertCircle size={24} />
                      )}

                      <p className="mt-3 text-lg font-semibold">
                        {analysis.report.ready_to_apply
                          ? "Checks complete"
                          : "Review needed"}
                      </p>

                      <p className="mt-1 text-xs leading-relaxed">
                        {analysis.report.ready_to_apply
                          ? "No missing files or name differences detected."
                          : "Resolve the issues below before you apply."}
                      </p>
                    </div>
                  </div>

                  {/* Missing Documents and Inconsistencies */}

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-xl border border-slate-200 p-4">
                      <p className="mb-3 text-sm font-semibold">
                        Missing documents
                      </p>

                      {analysis.report.missing_documents.length ? (
                        <ul className="space-y-2">
                          {analysis.report.missing_documents.map(
                            (doc) => (
                              <li
                                key={doc}
                                className="flex items-start gap-2 rounded-lg bg-rose-50 px-2.5 py-2 text-sm text-rose-800"
                              >
                                <AlertCircle
                                  size={15}
                                  className="mt-0.5 shrink-0"
                                />

                                {doc}
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className="flex items-center gap-2 text-sm text-emerald-700">
                          <CheckCircle2 size={16} />
                          None detected
                        </p>
                      )}
                    </div>

                    <div className="rounded-xl border border-slate-200 p-4">
                      <p className="mb-3 text-sm font-semibold">
                        Name differences
                      </p>

                      {analysis.report.inconsistencies.length ? (
                        <ul className="space-y-2">
                          {analysis.report.inconsistencies.map(
                            (item, i) => (
                              <li
                                key={i}
                                className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900"
                              >
                                <p className="font-medium">
                                  {item.document_id}
                                </p>

                                <p className="mt-1 break-words text-xs">
                                  Expected: {item.expected}
                                </p>

                                <p className="break-words text-xs">
                                  Found: {item.found}
                                </p>
                              </li>
                            )
                          )}
                        </ul>
                      ) : (
                        <p className="flex items-center gap-2 text-sm text-emerald-700">
                          <CheckCircle2 size={16} />
                          None detected
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Extracted Documents Table */}

                  <div className="overflow-hidden rounded-xl border border-slate-200">
                    <div className="border-b border-slate-200 bg-slate-50 px-4 py-3 text-sm font-semibold">
                      Extracted documents
                    </div>

                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead className="text-xs font-medium text-slate-500">
                          <tr>
                            <th className="px-4 py-3">ID</th>
                            <th className="px-4 py-3">Type</th>

                            <th className="px-4 py-3">
                              Extracted name
                            </th>
                          </tr>
                        </thead>

                        <tbody className="divide-y divide-slate-100">
                          {analysis.report.extracted_documents.map(
                            (doc) => (
                              <tr key={doc.document_id}>
                                <td className="whitespace-nowrap px-4 py-3 font-medium text-teal-700">
                                  {doc.document_id}
                                </td>

                                <td className="px-4 py-3">
                                  {doc.document_type}
                                </td>

                                <td
                                  dir="auto"
                                  className="px-4 py-3"
                                >
                                  {doc.extracted_name ||
                                    "Not found"}
                                </td>
                              </tr>
                            )
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  <p className="text-xs leading-relaxed text-slate-500">
                    AI results require review. This tool checks
                    document completeness and consistency; it
                    does not verify authenticity or predict
                    acceptance.
                  </p>
                </div>
              ) : (
                <div className="m-5 mt-0 flex min-h-[180px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/60 p-6 text-center sm:m-7 sm:mt-0">
                  {busy === "analyze" ? (
                    <Loader2
                      size={30}
                      className="mb-3 animate-spin text-teal-700"
                    />
                  ) : (
                    <ClipboardCheck
                      size={28}
                      className="mb-3 text-slate-400"
                    />
                  )}

                  <p className="text-sm font-semibold text-slate-700">
                    {busy === "analyze"
                      ? "Analyzing your reviewed documents"
                      : "Your report will appear here"}
                  </p>

                  <p className="mt-1 max-w-[300px] text-xs leading-relaxed text-slate-500">
                    {busy === "analyze"
                      ? "This can take several seconds while the remote model processes your text."
                      : "Select an opportunity, prepare documents, and run the analysis."}
                  </p>
                </div>
              )}
            </Panel>
          </div>
        </div>

        {/* Model Evaluation */}

        <Panel className="mt-6 p-5 sm:p-7">
          <div id="evaluation" className="scroll-mt-24">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <Heading
                icon={<CheckCircle2 size={20} />}
                title="Model evaluation"
                description="Base Qwen model compared with the QLoRA fine-tuned model."
              />

              <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600">
                30 synthetic test samples
              </span>
            </div>

            <div className="mt-6 overflow-x-auto">
              <table className="w-full min-w-[440px] text-left text-sm">
                <thead className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="pb-3 pr-4">Metric</th>
                    <th className="pb-3 pr-4">Base</th>
                    <th className="pb-3">Fine-tuned</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {[
                    ["Strict JSON validity", "0%", "100%"],

                    [
                      "Schema validity after normalization",
                      "93.33%",
                      "100%",
                    ],

                    [
                      "Missing document accuracy",
                      "46.67%",
                      "100%",
                    ],

                    [
                      "Readiness accuracy",
                      "83.33%",
                      "100%",
                    ],

                    [
                      "Name inconsistency accuracy",
                      "56.67%",
                      "100%",
                    ],

                    [
                      "Document extraction F1",
                      "70.83%",
                      "100%",
                    ],

                    [
                      "Average generation time",
                      "10.29s",
                      "14.94s",
                    ],
                  ].map(([label, base, tuned]) => (
                    <tr key={label}>
                      <td className="py-3 pr-4 font-medium text-slate-700">
                        {label}
                      </td>

                      <td className="py-3 pr-4 tabular-nums text-slate-500">
                        {base}
                      </td>

                      <td
                        className={`py-3 font-semibold tabular-nums ${
                          label === "Average generation time"
                            ? "text-slate-700"
                            : "text-teal-800"
                        }`}
                      >
                        {tuned}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="mt-4 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-600">
              Paired evaluation on 30 held-out synthetic test
              samples using identical prompts and generation
              settings. Timing measures generation on Kaggle,
              not API latency. These results do not establish
              real-world accuracy.
            </p>
          </div>
        </Panel>

        {/* Footer */}

        <footer className="mt-7 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-5 text-xs text-slate-500">
          <span>FormReady AI · Internship project</span>

          <span>
            Cloud-connected prototype · No real personal documents
          </span>
        </footer>
      </main>
    </div>
  );
}