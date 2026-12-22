import { Slot } from '@radix-ui/react-slot'
import { cva } from 'class-variance-authority'
import { cn } from '@/utils/cn'

const styles = cva('', {
  variants: {
    variant: { primary: 'primary', secondary: 'secondary', danger: 'danger', icon: 'icon' },
  },
  defaultVariants: { variant: 'primary' },
})

export function Button({ asChild, variant, className, ...props }) {
  const Component = asChild ? Slot : 'button'
  return <Component className={cn(styles({ variant }), className)} {...props} />
}
