import Image from 'next/image'

export function BrandMark({ size = 40 }) {
  return (
    <Image
      className="webo-brand-mark"
      src="/icons/webo-character-mark.svg"
      width={size}
      height={size}
      alt=""
      unoptimized
    />
  )
}
