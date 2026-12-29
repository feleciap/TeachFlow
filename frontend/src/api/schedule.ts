import type { Availability, Booking, BookingStatus, DayOff, Enrollment, Lesson, PackageSummary, SlotTemplate } from '../types'
import { api } from './client'

/** Свободные места видны без входа. slug: код учителя из его ссылки. */
export const getAvailability = (slug: string, from: string, to: string) =>
  api<Availability>(`/public/${encodeURIComponent(slug)}/availability?from=${from}&to=${to}`, {
    auth: false,
  })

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

export const moveLesson = (data: { start: string; new_start: string; new_end: string }) =>
  api<Lesson>('/schedule/lessons/move', { method: 'POST', body: data })

export const getSlots = () => api<SlotTemplate[]>('/schedule/slots')

export const saveSlots = (items: SlotTemplate[]) =>
  api<SlotTemplate[]>('/schedule/slots', { method: 'PUT', body: { items } })

export const getDaysOff = (from: string, to: string) =>
  api<DayOff[]>(`/schedule/days-off?from=${from}&to=${to}`)

export const addDayOff = (day: string, note?: string) =>
  api<DayOff>('/schedule/days-off', { method: 'POST', body: { day, note } })

export const removeDayOff = (day: string) =>
  api<void>(`/schedule/days-off/${day}`, { method: 'DELETE' })

/** Цена и отметка «оплачено» (сотрудники). */
export const setPayment = (id: number, data: { paid?: boolean; price?: number }) =>
  api<Booking>(`/bookings/${id}/payment`, { method: 'PATCH', body: data })

// --- постоянное время ученика ---

export const getEnrollments = (studentId: number) =>
  api<Enrollment[]>(`/students/${studentId}/enrollments`)

export const addEnrollment = (studentId: number, data: { weekday: number; start: string; until?: string }) =>
  api<Enrollment[]>(`/students/${studentId}/enrollments`, { method: 'POST', body: data })

export const removeEnrollment = (id: number) => api<void>(`/enrollments/${id}`, { method: 'DELETE' })

// --- оплаты ---

export const addPayment = (studentId: number, data: { amount: number; note?: string }) =>
  api<{ id: number }>(`/students/${studentId}/payments`, { method: 'POST', body: data })

export const removePayment = (id: number) => api<void>(`/payments/${id}`, { method: 'DELETE' })

// --- абонементы ---

export const addPackage = (studentId: number, data: { lessons: number; amount?: number; note?: string }) =>
  api<PackageSummary>(`/students/${studentId}/packages`, { method: 'POST', body: data })

export const removePackage = (id: number) => api<void>(`/packages/${id}`, { method: 'DELETE' })
