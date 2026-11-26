const configured: string | undefined = import.meta.env.VITE_API_URL

export const API_URL = (configured || '/api').replace(/\/$/, '')
