import type { Availability, Booking, BookingStatus, DayOff, Lesson, SlotTemplate } from '../types'
import { api } from './client'

/** Свободные места видны без входа. */
export const getAvailability = (from: string, to: string) =>
  api<Availability>(`/public/availability?from=${from}&to=${to}`, { auth: false })

export const getBookings = (from: string, to: string) =>
  api<Booking[]>(`/bookings?from=${from}&to=${to}`)

export const createBooking = (data: { start: string; student_id: number; note?: string }) =>
  api<Booking>('/bookings', { method: 'POST', body: data })

export const setBookingStatus = (id: number, status: BookingStatus) =>
  api<Booking>(`/bookings/${id}/status`, { method: 'PATCH', body: { status } })

// --- сотрудники ---

export const getLessons = (from: string, to: string) =>
  api<Lesson[]>(`/schedule/lessons?from=${from}&to=${to}`)

export const addLesson = (data: { start: string; end: string; capacity: number; title?: string }) =>
  api<Lesson>('/schedule/lessons', { method: 'POST', body: data })

export const patchLesson = (data: {
  start: string
  cancelled?: boolean
  capacity?: number
  title?: string
}) => api<Lesson>('/schedule/lessons', { method: 'PATCH', body: data })

export const getSlots = () => api<SlotTemplate[]>('/schedule/slots')

export const saveSlots = (items: SlotTemplate[]) =>
  api<SlotTemplate[]>('/schedule/slots', { method: 'PUT', body: { items } })

export const getDaysOff = (from: string, to: string) =>
  api<DayOff[]>(`/schedule/days-off?from=${from}&to=${to}`)

export const addDayOff = (day: string, note?: string) =>
  api<DayOff>('/schedule/days-off', { method: 'POST', body: { day, note } })

export const removeDayOff = (day: string) =>
  api<void>(`/schedule/days-off/${day}`, { method: 'DELETE' })
