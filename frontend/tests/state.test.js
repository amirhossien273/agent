/** @jest-environment node */

import { makeStore } from '@/redux/store'
import { workspaceActivated } from '@/redux/slices/workspaceSlice'
import { websiteSelected } from '@/redux/slices/websiteSlice'
import { agentSelected } from '@/redux/slices/agentSlice'
import { sessionCleared, sessionReceived } from '@/redux/slices/authSlice'
import { contentEditSchema } from '@/schemas/contentSchema'
import { editWebsiteSchema } from '@/schemas/websiteSchema'
import { chatSchema } from '@/schemas/agentSchema'

test('store instances are isolated and workspace transitions reset selections', () => {
  const first = makeStore({ locale: 'fa', theme: 'dark' })
  const second = makeStore({ locale: 'en' })
  first.dispatch(sessionReceived('memory-only'))
  first.dispatch(workspaceActivated('one'))
  first.dispatch(websiteSelected('website'))
  first.dispatch(agentSelected('agent'))
  first.dispatch(workspaceActivated('two'))
  expect(first.getState().website.selectedId).toBe('')
  expect(first.getState().agent.selectedId).toBe('')
  expect(first.getState().auth.accessToken).toBe('memory-only')
  expect(second.getState().workspace.id).toBeNull()
  expect(second.getState().auth.accessToken).toBeNull()
  first.dispatch(sessionCleared())
  expect(first.getState().workspace.id).toBeNull()
  expect(first.getState().settings.theme).toBe('dark')
})

test('form schemas reject incomplete credentials, blank content and non-object structured parameters', () => {
  const site = {
    name: 'Example',
    url: 'https://example.com',
    username: '',
    application_password: '',
    active: true,
    timezone: 'UTC',
    default_status: 'draft',
    website_type: 'blog',
    language: 'en',
  }
  expect(editWebsiteSchema.safeParse(site).success).toBe(true)
  expect(editWebsiteSchema.safeParse({ ...site, username: 'admin' }).success).toBe(false)
  expect(
    contentEditSchema.safeParse({
      title: '',
      slug: '',
      excerpt: '',
      html: '',
      seo_title: '',
      meta_description: '',
    }).success,
  ).toBe(false)
  expect(
    chatSchema.safeParse({ mode: 'review', instruction: 'Draft a page', parameters: '[]' }).success,
  ).toBe(false)
})
