import { useCopy } from '@/i18n/useCopy'
export function ToolExecution({ step, plan }) {
  const copy = useCopy()

  return (
    <details>
      <summary>{copy('inputs_and_execution_result')}</summary>
      <pre dir="ltr">
        {JSON.stringify(
          { arguments: plan.arguments, result: step?.result, attempts: step?.executions },
          null,
          2,
        )}
      </pre>
    </details>
  )
}
