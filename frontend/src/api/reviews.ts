import type { Review, Reviews } from '../types'
import { api } from './client'

export const getPublicReviews = (slug: string) => api<Reviews>(`/public/${encodeURIComponent(slug)}/reviews`)

export const getManageReviews = () => api<Reviews>('/reviews/manage')

export const getMyReview = () => api<Review | null>('/reviews/mine')

export const saveMyReview = (data: { rating: number; text: string; photos: string[] }) =>
  api<Review>('/reviews/mine', { method: 'PUT', body: data })

export const deleteMyReview = () => api<void>('/reviews/mine', { method: 'DELETE' })

export interface ExternalReviewInput {
  author_name: string
  text?: string
  source?: string
  link?: string
  rating?: number
  photos: string[]
}

export const addExternalReview = (data: ExternalReviewInput) =>
  api<Review>('/reviews/external', { method: 'POST', body: data })

export const setReviewHidden = (id: number, hidden: boolean) =>
  api<Review>(`/reviews/${id}`, { method: 'PATCH', body: { hidden } })

export const deleteReview = (id: number) => api<void>(`/reviews/${id}`, { method: 'DELETE' })
