import type {
  Availability,
  Booking,
  BookingStatus,
  WorkingHours,
  WorkingHoursItem,
} from '../types'
import { api } from './client'

/** Свободное время видно без входа. */
export function getAvailability(from: string, to: string): Promise<Availability> {
  return api<Availability>(`/public/availability?from=${from}&to=${to}`, { auth: false })
}

export function getBookings(from: string, to: string): Promise<Booking[]> {
  return api<Booking[]>(`/bookings?from=${from}&to=${to}`)
}

export function createBooking(data: {
  start: string
  child_id?: number
  note?: string
}): Promise<Booking> {
  return api<Booking>('/bookings', { method: 'POST', body: data })
}

export function setBookingStatus(id: number, status: BookingStatus): Promise<Booking> {
  return api<Booking>(`/bookings/${id}/status`, { method: 'PATCH', body: { status } })
}

export function getWorkingHours(): Promise<WorkingHours> {
  return api<WorkingHours>('/schedule/working-hours')
}

export function saveWorkingHours(items: WorkingHoursItem[]): Promise<WorkingHours> {
  return api<WorkingHours>('/schedule/working-hours', { method: 'PUT', body: { items } })
}
