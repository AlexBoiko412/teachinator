interface Props { text: string }

export default function NarrativeBlock({ text }: Props) {
  if (!text) return null
  return (
    <div className="narrative-block">
      {text}
    </div>
  )
}
