const MAX_SIDE = 320
const MAX_LENGTH = 140_000

function load(file: File): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new Image()

    image.onload = () => {
      URL.revokeObjectURL(url)
      resolve(image)
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('Image failed to load'))
    }
    image.src = url
  })
}

/** Сжимает фото в маленький квадрат (JPEG, data URL), чтобы его можно было хранить в базе. */
export async function imageToDataUrl(file: File): Promise<string> {
  const image = await load(file)

  // Берём центральный квадрат и уменьшаем до MAX_SIDE.
  const side = Math.min(image.naturalWidth, image.naturalHeight)
  const target = Math.min(MAX_SIDE, side)
  const canvas = document.createElement('canvas')

  canvas.width = target
  canvas.height = target

  const context = canvas.getContext('2d')

  if (!context) throw new Error('Canvas is not available')

  context.drawImage(
    image,
    (image.naturalWidth - side) / 2,
    (image.naturalHeight - side) / 2,
    side,
    side,
    0,
    0,
    target,
    target,
  )

  for (const quality of [0.85, 0.75, 0.65, 0.5, 0.4]) {
    const result = canvas.toDataURL('image/jpeg', quality)

    if (result.length <= MAX_LENGTH) return result
  }

  throw new Error('Image is too large')
}

const PHOTO_SIDE = 900
const PHOTO_MAX_LENGTH = 140_000

/** Сжимает снимок для отзыва: пропорции сохраняются (скриншот не обрезается), JPEG, до ~100 КБ. */
export async function photoToDataUrl(file: File): Promise<string> {
  const image = await load(file)
  const scale = Math.min(1, PHOTO_SIDE / Math.max(image.naturalWidth, image.naturalHeight))
  const canvas = document.createElement('canvas')

  canvas.width = Math.max(1, Math.round(image.naturalWidth * scale))
  canvas.height = Math.max(1, Math.round(image.naturalHeight * scale))

  const context = canvas.getContext('2d')

  if (!context) throw new Error('Canvas is not available')

  context.fillStyle = '#fff'
  context.fillRect(0, 0, canvas.width, canvas.height)
  context.drawImage(image, 0, 0, canvas.width, canvas.height)

  for (const quality of [0.8, 0.7, 0.6, 0.5, 0.4, 0.3]) {
    const result = canvas.toDataURL('image/jpeg', quality)

    if (result.length <= PHOTO_MAX_LENGTH) return result
  }

  throw new Error('Image is too large')
}
