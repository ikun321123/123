import { RunDetailPage } from "@/src/components/runs/RunDetailPage";
import { getRunEvents, getRunSnapshot, getRunTasks } from "@/src/lib/api";

interface RunDetailRouteProps {
  params: Promise<{
    runId: string;
  }>;
}

export default async function RunDetailRoute({ params }: RunDetailRouteProps) {
  const { runId } = await params;
  const [run, events, tasks] = await Promise.all([
    getRunSnapshot(runId),
    getRunEvents(runId),
    getRunTasks(runId),
  ]);

  return <RunDetailPage run={run} events={events.events} tasks={tasks.tasks} />;
}
