import { api, type Analyst, type ResearchJob, type Source } from "@/lib/api";

/**
 * Each signed-in user's finished reports, stored in the Neon `reports` table.
 * The API writes a row when a run completes and only ever returns or deletes the
 * signed-in user's own reports.
 */
export type HistoryEntry = {
  thread_id: string;
  topic: string;
  created_at: string;
  completed_at: string;
  analysts: Analyst[];
  sources: Source[];
};

export type HistoryReport = HistoryEntry & { final_report: string };

function fail(action: string, error: unknown): never {
  const message = error instanceof Error ? error.message : "Something went wrong.";
  throw new Error(`Couldn't ${action}: ${message}`);
}

/** Newest first, without report bodies so the list stays light. */
export async function listHistory(): Promise<HistoryEntry[]> {
  try {
    return await api.listReports<HistoryEntry[]>();
  } catch (error) {
    fail("load your history", error);
  }
}

export async function getHistoryReport(threadId: string): Promise<HistoryReport | null> {
  try {
    return await api.getReport<HistoryReport>(threadId);
  } catch (error) {
    if (error instanceof Error && "status" in error && error.status === 404) return null;
    fail("open that report", error);
  }
}

export async function removeFromHistory(threadId: string): Promise<void> {
  try {
    await api.deleteReport(threadId);
  } catch (error) {
    fail("delete that report", error);
  }
}

export function jobFromHistory(entry: HistoryReport): ResearchJob {
  return {
    thread_id: entry.thread_id,
    status: "completed",
    topic: entry.topic,
    max_analysts: entry.analysts.length,
    max_num_turns: 0,
    analysts: entry.analysts,
    progress: [],
    activity: [],
    sources: entry.sources,
    sections_count: entry.analysts.length,
    total_sections: entry.analysts.length,
    final_report: entry.final_report,
    error: null,
    created_at: entry.created_at,
    updated_at: entry.completed_at,
  };
}
