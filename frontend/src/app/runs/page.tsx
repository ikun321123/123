import { RunHistoryPage } from "@/src/components/runs/RunHistoryPage";
import { listRuns } from "@/src/lib/api";

export default async function RunsPage() {
  try {
    const data = await listRuns();

    return <RunHistoryPage runs={data.runs} />;
  } catch (error) {
    const errorMessage =
      error instanceof Error
        ? error.message
        : "Run history could not be loaded because the backend API is unavailable.";

    return <RunHistoryPage runs={[]} errorMessage={errorMessage} />;
  }
}
