import { useState } from 'react'

/** Маленькие фото; по нажатию открывается крупное. */
export function PhotoGallery({ photos }: { photos: string[] }) {
  const [open, setOpen] = useState<string | null>(null)

  if (photos.length === 0) return null

  return (
    <>
      <div className="photo-row">
        {photos.map((photo, index) => (
          <button
            className="photo-thumb"
            type="button"
            key={index}
            onClick={() => setOpen(open === photo ? null : photo)}
          >
            <img src={photo} alt="" />
          </button>
        ))}
      </div>

      {open && <img className="photo-big" src={open} alt="" onClick={() => setOpen(null)} />}
    </>
  )
}
