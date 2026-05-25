import { RunDetailPage } from "@/src/components/runs/RunDetailPage";
import { getRunEvents, getRunSnapshot, getRunTasks } from "@/src/lib/api";

interface RunDetailRouteProps {
  params: Promise<{
    runId: string;
  }>;
}

export default async function RunDetailRoute({ params }: RunDetailRouteProps) {
  const { runId } = await params;
  try {
    const [run, events, tasks] = await Promise.all([
      getRunSnapshot(runId),
      getRunEvents(runId),
      getRunTasks(runId),
    ]);

    return <RunDetailPage run={run} events={events.events} tasks={tasks.tasks} />;
  } catch (error) {
    const errorMessage =
      error instanceof Error
        ? error.message
        : "由于后端 API 暂时不可用，任务详情未能成功加载。";

    return <RunDetailPage run={null} runId={runId} events={[]} tasks={[]} errorMessage={errorMessage} />;
  }
}
