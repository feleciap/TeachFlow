import type { HomeworkParent, HomeworkStaff, Message, StudentOverview } from '../types'
import { api } from './client'

// --- задания: сотрудники ---

export const getHomework = (from: string, to: string) =>
  api<HomeworkStaff[]>(`/homework?from=${from}&to=${to}`)

export const createHomework = (data: {
  start: string
  student_id: number | null
  text: string
  due_date?: string
  photos?: string[]
}) => api<HomeworkStaff>('/homework', { method: 'POST', body: data })

export const deleteHomework = (id: number) => api<void>(`/homework/${id}`, { method: 'DELETE' })

// --- задания: родитель ---

export const getMyHomework = (from: string, to: string) =>
  api<HomeworkParent[]>(`/my/homework?from=${from}&to=${to}`)

export const setHomeworkDone = (id: number, studentId: number, done: boolean, photos?: string[]) =>
  api<void>(`/my/homework/${id}/done`, {
    method: 'PUT',
    body: photos ? { student_id: studentId, done, photos } : { student_id: studentId, done },
  })

// --- страница ученика ---

export const getStudentOverview = (studentId: number) =>
  api<StudentOverview>(`/students/${studentId}/overview`)

// --- переписка по ученику ---

export const getMessages = (studentId: number) =>
  api<Message[]>(`/students/${studentId}/messages`)

export const sendMessage = (studentId: number, text: string) =>
  api<Message>(`/students/${studentId}/messages`, { method: 'POST', body: { text } })

export const deleteMessage = (id: number) => api<void>(`/messages/${id}`, { method: 'DELETE' })
