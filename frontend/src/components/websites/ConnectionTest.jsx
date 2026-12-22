'use client'
import { useCopy } from '@/i18n/useCopy'

import { websiteApi } from '@/api/websiteApi'
import { Feedback } from '@/components/common/Feedback'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'

export function ConnectionTest({ id }) {
  const copy = useCopy()

  const action = useAction()
  const mutate = useMutationDispatcher()
  return (
    <>
      <Button
        disabled={action.busy}
        onClick={() =>
          action.run(
            () => mutate(websiteApi.endpoints.testConnection, id),
            copy('connection_verified'),
          )
        }
      >
        {copy('test_connection')}
      </Button>
      <Feedback action={action} />
    </>
  )
}
