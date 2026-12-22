import { useAppDispatch } from '@/redux/hooks'

export function useMutationDispatcher() {
  const dispatch = useAppDispatch()
  return async (endpoint, arg) => dispatch(endpoint.initiate(arg, { track: false })).unwrap()
}
