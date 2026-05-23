import { RunHistoryPage } from "@/src/components/runs/RunHistoryPage";
import { listRuns } from "@/src/lib/api";

export default async function RunsPage() {
  const data = await listRuns();

  return <RunHistoryPage runs={data.runs} />;
}
