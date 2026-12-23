import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrandReadiness, brandCompletion } from '@/components/workflows/BrandReadiness'
import { brandFields } from '@/schemas/brandProfileSchema'

const mockSave = jest.fn()
const mockQuery = jest.fn()
let mockCan = true
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => mockCan }) }))
jest.mock('@/api/brandProfileApi', () => ({
  useGetBrandProfileQuery: (...args) => mockQuery(...args),
  useSaveBrandProfileMutation: () => [mockSave, {}],
}))

const site = { id: 'website-one', name: 'Site one', language: 'fa' }
const full = {
  ...Object.fromEntries(brandFields.map((f) => [f, ''])),
  primary_language: 'fa',
  brand_name: 'Brand',
  company_description: 'Business',
  industry: 'IT',
  services: 'Software',
  brand_tone: 'Friendly',
  content_guidelines: 'No invented claims',
  additional_instructions: 'Preserve this detail',
}
beforeEach(() => {
  mockSave.mockReset()
  mockQuery.mockReset()
  mockCan = true
})

test('completeness counts essential groups, not language defaults or spaces', () => {
  expect(brandCompletion({ primary_language: 'fa', brand_name: '  ' }).percent).toBe(0)
  expect(brandCompletion({ services: 'A', products: 'B' }).completed).toBe(1)
  expect(brandCompletion(full).percent).toBe(86)
  expect(brandCompletion({ ...full, target_audience: 'Customers' }).percent).toBe(100)
})

test('guided completion saves only at review and preserves other brand fields', async () => {
  mockQuery.mockReturnValue({ currentData: full })
  mockSave.mockImplementation(({ body }) => ({
    unwrap: async () => {
      mockQuery.mockReturnValue({ currentData: body })
      return body
    },
  }))
  const user = userEvent.setup()
  render(<BrandReadiness site={site} />)
  expect(screen.getByText('86%')).toBeVisible()
  expect(mockQuery).toHaveBeenLastCalledWith('website-one', expect.anything())
  await user.click(screen.getByRole('button', { name: 'brand_complete_answers' }))
  expect(screen.getByText('brand_question_audience')).toBeVisible()
  expect(screen.queryByLabelText('brand_field_brand_name')).not.toBeInTheDocument()
  await user.type(screen.getByLabelText('brand_field_target_audience'), 'Small businesses')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(mockSave).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'save_profile' }))
  await waitFor(() =>
    expect(mockSave).toHaveBeenCalledWith({
      id: 'website-one',
      body: expect.objectContaining({
        target_audience: 'Small businesses',
        additional_instructions: 'Preserve this detail',
        primary_language: 'fa',
        brand_name: 'Brand',
      }),
    }),
  )
  expect(screen.getByText('100%')).toBeVisible()
})

test('unavailable information is not shown as empty and read-only users cannot edit', () => {
  mockQuery.mockReturnValue({ isError: true, refetch: jest.fn() })
  const view = render(<BrandReadiness site={site} />)
  expect(screen.getByRole('alert')).toBeVisible()
  expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  mockQuery.mockReturnValue({ currentData: full })
  mockCan = false
  view.rerender(<BrandReadiness site={site} />)
  expect(screen.getByText('86%')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'brand_complete_answers' })).not.toBeInTheDocument()
})
