import { ExecutionPlan } from '@/components/agents/ExecutionPlan'

export function TaskTimeline({ task, steps }) {
  return <ExecutionPlan plan={task.plan} steps={steps} />
}
