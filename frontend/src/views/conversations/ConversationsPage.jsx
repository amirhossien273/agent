'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useGetConversationsQuery } from '@/api/conversationApi'
import { Badge, DateLabel, Header, State, Table } from '@/components/common'
import { routes } from '@/constants/routes'

export default function ConversationsPage() {
  const copy = useCopy()

  const query = useGetConversationsQuery()
  return (
    <>
      <Header
        title={copy('conversations')}
        description={copy('open_a_conversation_to_continue_working_with_its_website_and_agent')}
      >
        <Link className="primary" href={routes.chat}>
          {copy('new_conversation')}
        </Link>
      </Header>
      <State query={query}>
        {(data) => (
          <Table
            columns={[copy('conversation'), copy('agent'), copy('created')]}
            rows={data.items}
            render={(row) => [
              <Link key="0" className="text-link" href={routes.conversations + '/' + row.id}>
                {row.title}
              </Link>,
              row.agent_id ? <Badge>configured</Badge> : 'Default',
              <DateLabel key="2" value={row.created_at} />,
            ]}
          />
        )}
      </State>
    </>
  )
}
